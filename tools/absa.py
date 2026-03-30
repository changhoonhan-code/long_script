"""
Review Analysis CLI Tool — ABSA extraction + hybrid clustering.
Migrated from pipeline/agents/review_analysis.py and pipeline/skills/absa.py.
"""
import argparse
import asyncio
import json
import os
import sys
from typing import Dict, List, Literal, Optional

import pandas as pd
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from sentence_transformers import SentenceTransformer
from sklearn.cluster import AgglomerativeClustering

from config import MODELS, MAX_CONCURRENT, MAX_RETRIES


# ── Pydantic Models ────────────────────────────────────────────────────────────

class ReviewFeature(BaseModel):
    review_id: str = Field(..., description="The exact ID from input data.")
    is_helpful_for_guide: bool = Field(
        ..., description="True if the review contains specific, actionable facts."
    )
    core_aspect: Optional[str] = Field(None)
    sentiment: Optional[Literal["Positive", "Negative", "Neutral"]] = Field(None)
    time_context: Optional[str] = Field(None)
    user_profile: Optional[str] = Field(None)
    compared_to: Optional[str] = Field(None)
    evidence_quote: Optional[str] = Field(None)


class MapResponse(BaseModel):
    results: List[ReviewFeature]


class ClusterNamingItem(BaseModel):
    cluster_id: int
    canonical_name: str


class ClusterNamingResponse(BaseModel):
    names: List[ClusterNamingItem]


# ── Map Prompt ─────────────────────────────────────────────────────────────────

_MAP_PROMPT_TEMPLATE = """You are an expert Aspect-Based Sentiment Analysis (ABSA) data extraction algorithm analyzing reviews for: [{product_name}].
Your task is to analyze a batch of Amazon product reviews and deconstruct them into granular, actionable data points. 
# CORE RULES (ABSOLUTE)
1. **Multi-Aspect Extraction**: A single review often discusses multiple features. You MUST create a separate JSON object for EACH distinct aspect mentioned.
2. **Strict Noise Filtering & Negative Insight**: Set `is_helpful_for_guide: False` unless the review contains a SPECIFIC, VERIFIABLE claim.
   - **Filter Noise**: Pure sentiment without detail (e.g., "terrible", "don't buy", "regret this", "love it", "works great") MUST be filtered ❌.
   - **Extract Evidence**: Prioritize specific failure modes, design flaws, or performance limitations (e.g., "the plastic clip snapped under light pressure", "gets uncomfortably hot after 20 mins of use") ✅.
   - A review is ONLY guide-worthy if it describes a specific feature behavior, a concrete failure mode, a measurable outcome, or a direct comparison.
3. **English Only (Verbatim)**: All extractions MUST be in the exact original English. Do not translate or summarize.
4. **Zero Omission**: Process and return every single `review_id`. Return noise reviews with `is_helpful_for_guide: False`.
5. **JSON Only (Strict)**: Return ONLY a valid JSON object matching the schema. No markdown code blocks, no preamble.
# FIELD DEFINITIONS (STRICT BOUNDARIES)
- **core_aspect**: The specific product feature. Use a noun phrase, lowercase, 2-4 words. (e.g., "battery longevity", "noise cancellation", "material durability")
- **time_context**: ONLY temporal/duration info. "after 3 months of use" ✅ | "during a workout" ❌ (that is user_profile)
- **user_profile**: ONLY user traits or usage environment. "frequent traveler" ✅ | "after two weeks" ❌ (that is time_context)
- **compared_to**: ONLY a specific brand or model name. "Logitech MX Master 3" ✅ | "the older model" ❌ | "competitors" ❌
- **evidence_quote**: The verbatim sentence(s) from the review describing the `core_aspect`. 
   - **CRITICAL**: For negative reviews, focus on the "WHY" (the objective cause of failure) rather than the "WHAT" (the subjective feeling).
   - **Example**: Extract "The power button requires multiple presses to register" ✅ instead of "The button is annoying" ❌.
   - Copy the exact original text. Set to null only if no such sentence exists.
# INPUT
{reviews_json}
"""


# ── Map ────────────────────────────────────────────────────────────────────────

async def map_reviews_with_retry(
    chunk_df: pd.DataFrame,
    product_name: str,
    client: genai.Client,
    config: dict,
) -> List[ReviewFeature]:
    """Map stage: extract ABSA features from a review batch. Auto-retries on missing IDs."""
    model_id = config.get("model_id", "gemini-3.1-flash-lite-preview")
    temperature = config.get("temperature", 0.1)
    max_retries = config.get("max_retries", 5)
    max_output_tokens = config.get("max_output_tokens", 65536)

    target_ids = set(chunk_df["review_id"].tolist())
    all_extracted: List[ReviewFeature] = []

    for attempt in range(1, max_retries + 1):
        pending_df = chunk_df[chunk_df["review_id"].isin(target_ids)]
        if pending_df.empty:
            break

        print(f"   ↳ [시도 {attempt}] {len(target_ids)}개 리뷰 분석 요청 중...", flush=True)

        reviews_json = json.dumps(
            [{"review_id": r["review_id"], "review": r["comment"]}
             for _, r in pending_df.iterrows()],
            ensure_ascii=False,
        )
        prompt = _MAP_PROMPT_TEMPLATE.format(product_name=product_name, reviews_json=reviews_json)

        try:
            print("     [API] Gemini 모델 호출 시도 중...", flush=True)
            response = await client.aio.models.generate_content(
                model=model_id,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=MapResponse,
                    temperature=temperature,
                    max_output_tokens=max_output_tokens,
                ),
            )
            print("     [API] 모델 응답 수신 완료.", flush=True)

            raw = getattr(response, "text", "")
            if not raw:
                raise ValueError("Empty response text")
            raw = raw.strip()

            parsed = json.loads(raw)
            if isinstance(parsed, dict) and "results" in parsed:
                items = parsed["results"]
            elif isinstance(parsed, list):
                items = parsed
            else:
                raise ValueError("JSON must be a list of objects")

            results = [ReviewFeature(**x) for x in items]
            all_extracted.extend(results)
            target_ids -= {f.review_id for f in results}
            await asyncio.sleep(1)

        except Exception as e:
            print(f"❌ [Map 에러] API 호출 실패 (재시도 예정): {e}", flush=True)
            await asyncio.sleep(3 * attempt)

    if target_ids:
        print(f"🚨 [치명적 경고] {max_retries}번 재시도 후에도 미처리 ID: {target_ids}", flush=True)

    return all_extracted


# ── Reduce ─────────────────────────────────────────────────────────────────────

async def reduce_keywords_hybrid(
    unique_keywords: List[str],
    product_name: str,
    client: genai.Client,
    config: dict,
) -> Dict[str, str]:
    """Hybrid Reduce: embedding clustering (Step 1) + LLM naming (Step 2)."""
    if not unique_keywords:
        return {}
    if len(unique_keywords) == 1:
        names = await _name_clusters_with_llm({0: unique_keywords}, product_name, client, config)
        return {unique_keywords[0]: names.get(0, unique_keywords[0])}

    print("   📐 [Reduce Step 1] 임베딩 클러스터링 시작...", flush=True)
    embed_model = SentenceTransformer(config.get("embedding_model", "all-MiniLM-L6-v2"))
    embeddings = embed_model.encode(unique_keywords, normalize_embeddings=True)

    clustering = AgglomerativeClustering(
        n_clusters=None,
        distance_threshold=config.get("cluster_distance_threshold", 0.35), # 0.7 보다 더 촘촘하게 하는것이 다음단계 LLM이 더 잘 분류함
        metric="cosine",
        linkage="average",
    )
    labels = clustering.fit_predict(embeddings)

    clusters: Dict[int, List[str]] = {}
    for kw, label in zip(unique_keywords, labels):
        clusters.setdefault(int(label), []).append(kw)

    print(f"   ✅ {len(unique_keywords)}개 키워드 → {len(clusters)}개 클러스터로 그룹핑 완료.", flush=True)
    for cid, members in sorted(clusters.items()):
        print(f"      Cluster {cid}: {members}", flush=True)

    cluster_names = await _name_clusters_with_llm(clusters, product_name, client, config)

    theme_map: Dict[str, str] = {}
    for label, members in clusters.items():
        canonical = cluster_names.get(label, members[0])
        for kw in members:
            theme_map[kw] = canonical

    return theme_map


async def _name_clusters_with_llm(
    clusters: Dict[int, List[str]],
    product_name: str,
    client: genai.Client,
    config: dict,
) -> Dict[int, str]:
    """Assign professional canonical names to clusters via LLM. Includes retry logic."""
    model_id = config.get("model_id", "gemini-3.1-flash-lite-preview")
    temperature = config.get("temperature", 0.1)
    max_retries = config.get("max_retries", 5)

    desc = "\n".join(
        f"Cluster {cid}: [{', '.join(members)}]"
        for cid, members in sorted(clusters.items())
    )
    prompt = f"""You are the Lead Editor of the Buying Guide for [{product_name}].
Below are clusters of related keywords extracted from Amazon reviews.
For each cluster, provide ONE clean, professional specification category name in English.

The name should be:
- Specific to the product domain (not generic like "Quality" or "Performance")
- A real buying criterion that consumers would recognize
- Concise (2-4 words)

{desc}
"""

    for attempt in range(1, max_retries + 1):
        try:
            print(f"   🏷️ [Reduce Step 2] 클러스터 네이밍 LLM 호출 (시도 {attempt})...", flush=True)
            response = await client.aio.models.generate_content(
                model=model_id,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=ClusterNamingResponse,
                    temperature=temperature,
                ),
            )
            print("   ✅ 클러스터 네이밍 응답 수신 완료.", flush=True)
            if getattr(response, "parsed", None) is None or not hasattr(response.parsed, "names"):
                await asyncio.sleep(2 * attempt)
                continue
            return {item.cluster_id: item.canonical_name for item in response.parsed.names}
        except Exception as e:
            print(f"   ❌ [Reduce 에러] 네이밍 API 호출 실패: {e}", flush=True)
            await asyncio.sleep(3 * attempt)

    print("   🚨 클러스터 네이밍 실패. 폴백: 첫 번째 키워드를 대표명으로 사용합니다.", flush=True)
    return {}


# ── Helpfulness Validation ─────────────────────────────────────────────────────

def validate_helpfulness_filter(
    mapped_df: pd.DataFrame,
    guide_df: pd.DataFrame,
    config: dict,
) -> None:
    """Statistical guard: detects abnormal is_helpful_for_guide ratios."""
    total = len(mapped_df)
    helpful = len(guide_df)
    ratio = helpful / total if total > 0 else 0

    print(f"\n📊 [is_helpful_for_guide 검증]", flush=True)
    print(f"   전체 추출 속성: {total}개 | 유용: {helpful}개 ({ratio:.1%}) | 노이즈: {total - helpful}개", flush=True)

    warn_low = config.get("helpfulness_warn_low", 0.10)
    warn_high = config.get("helpfulness_warn_high", 0.95)

    if ratio < warn_low:
        print(f"   ⚠️ [경고] 유용 비율 {ratio:.1%} — 비정상적으로 낮음 (LLM 과필터링 의심)", flush=True)
    elif ratio > warn_high:
        print(f"   ⚠️ [경고] 유용 비율 {ratio:.1%} — 비정상적으로 높음 (노이즈 필터링 미작동 의심)", flush=True)
    else:
        print(f"   ✅ 유용 비율 {ratio:.1%} — 정상 범위입니다.", flush=True)

    noise_df = mapped_df[mapped_df["is_helpful_for_guide"] == False]
    if not noise_df.empty:
        sample = noise_df.sample(n=min(3, len(noise_df)), random_state=42)
        print(f"\n   🔍 [노이즈 샘플 {len(sample)}개] (수동 검증용):", flush=True)
        for _, row in sample.iterrows():
            print(f"      - ID: {row.get('review_id', 'N/A')} | Quote: {str(row.get('evidence_quote', ''))[:80]}", flush=True)


# ── CLI Orchestration (from ReviewAnalysisAgent) ────────────────────────────────

async def _process_chunk(
    idx: int,
    chunk: pd.DataFrame,
    product_name: str,
    client: genai.Client,
    semaphore: asyncio.Semaphore,
    intermediate_dir: str,
    total: int,
    config: dict
) -> List[ReviewFeature]:
    inter_path = os.path.join(intermediate_dir, f"chunk_{idx:04d}.json")

    if os.path.exists(inter_path):
        print(f"   ♻️ Chunk {idx + 1}/{total} — 캐시 발견, 스킵", flush=True)
        with open(inter_path, "r", encoding="utf-8") as f:
            return [ReviewFeature(**x) for x in json.load(f)]

    async with semaphore:
        print(f"▶️ Chunk {idx + 1}/{total} 시작...", flush=True)
        result = await map_reviews_with_retry(chunk, product_name, client, config)
        print(f"✅ Chunk {idx + 1}/{total} 완료 — {len(result)}개 피처", flush=True)

    os.makedirs(intermediate_dir, exist_ok=True)
    with open(inter_path, "w", encoding="utf-8") as f:
        json.dump([x.model_dump() for x in result], f, ensure_ascii=False, indent=2)
    return result


async def run_analysis(input_dir: str, config: dict):
    """Orchestrates Map -> Filter -> Reduce -> Save pipeline."""
    app_logger = lambda msg: print(f"[Review Analysis] {msg}", flush=True)
    client = genai.Client()

    product_json_path = os.path.join(input_dir, "product.json")
    csv_path = os.path.join(input_dir, "cleaned_reviews.csv")
    output_dir = config.get("output_dir", "datas")
    intermediate_dir = config.get("intermediate_dir", os.path.join(output_dir, "intermediate"))

    try:
        with open(product_json_path, "r", encoding="utf-8") as f:
            product_name = json.load(f)["product_title"]
        app_logger(f"Product: [{product_name}]")
    except Exception as e:
        app_logger(f"ERROR: Cannot read product.json — {e}")
        sys.exit(1)

    try:
        df = pd.read_csv(csv_path)
        df = df.dropna(subset=["comment"])
        app_logger(f"Loaded {len(df)} reviews from CSV.")
    except Exception as e:
        app_logger(f"ERROR: Cannot read {csv_path} — {e}")
        sys.exit(1)

    if not {"review_id", "comment"}.issubset(df.columns):
        app_logger("ERROR: CSV missing required columns: review_id, comment")
        sys.exit(1)

    chunk_size = config.get("chunk_size", 30)
    chunks = [df[i : i + chunk_size] for i in range(0, len(df), chunk_size)]
    app_logger(f"{len(df)} reviews → {len(chunks)} chunks (size={chunk_size})")

    app_logger("Starting Map stage (concurrent ABSA)...")
    semaphore = asyncio.Semaphore(config.get("max_concurrent_chunks", 5))
    tasks = [
        _process_chunk(idx, chunk, product_name, client, semaphore, intermediate_dir, len(chunks), config)
        for idx, chunk in enumerate(chunks)
    ]
    chunk_results = await asyncio.gather(*tasks)

    # Merge
    mapped_data = [item.model_dump() for sublist in chunk_results for item in sublist]
    os.makedirs(output_dir, exist_ok=True)
    mapped_path = os.path.join(output_dir, "mapped_data.json")
    with open(mapped_path, "w", encoding="utf-8") as f:
        json.dump(mapped_data, f, ensure_ascii=False, indent=2)
    mapped_df = pd.DataFrame(mapped_data)

    if mapped_df.empty:
        app_logger("WARNING: No data extracted. Check API responses.")
        sys.exit(1)

    # Filter
    guide_df = mapped_df[mapped_df["is_helpful_for_guide"] == True].copy()
    app_logger(f"Filter: {len(mapped_df)} aspects → {len(guide_df)} guide-worthy")
    validate_helpfulness_filter(mapped_df, guide_df, config)

    if guide_df.empty:
        app_logger("WARNING: No guide-worthy reviews found.")
        sys.exit(1)

    # Reduce (hybrid clustering)
    app_logger("Starting Reduce stage (embedding cluster + LLM naming)...")
    unique_kws = [
        kw for kw in guide_df["core_aspect"].unique()
        if kw and str(kw).lower() not in ("none", "null")
    ]
    theme_map = await reduce_keywords_hybrid(unique_kws, product_name, client, config)

    unmapped = [kw for kw in unique_kws if kw not in theme_map]
    if unmapped:
        app_logger(f"WARNING: {len(unmapped)} unmapped keywords: {unmapped[:5]}")

    # Save final CSV
    guide_df["canonical_theme"] = guide_df["core_aspect"].map(theme_map).fillna("Other (Unmapped)")
    final_df = guide_df[
        ["review_id", "canonical_theme", "core_aspect", "sentiment",
         "time_context", "user_profile", "compared_to", "evidence_quote"]
    ].sort_values(by=["canonical_theme", "review_id"])

    out_path = os.path.join(output_dir, "buying_guide_extracted.csv")
    final_df.to_csv(out_path, index=False, encoding="utf-8-sig")
    app_logger(f"Saved → {out_path} ({len(final_df)} rows)")

    # theme_analysis.json 생성 (Phase 3 broll_mapper 등에서 사용)
    theme_summary = []
    for theme, group in guide_df.groupby("canonical_theme"):
        quotes = group.replace({pd.NA: None, float('nan'): None}).to_dict(orient="records")
        theme_summary.append({
            "theme": theme,
            "count": len(group),
            "evidence_quotes": quotes
        })
    
    theme_analysis_path = os.path.join(output_dir, "theme_analysis.json")
    with open(theme_analysis_path, "w", encoding="utf-8") as f:
        json.dump({"themes": theme_summary}, f, ensure_ascii=False, indent=2)
    app_logger(f"Saved → {theme_analysis_path} ({len(theme_summary)} themes)")


def main():
    parser = argparse.ArgumentParser(description="ReviewLens: Run ABSA Extraction Pipeline")
    parser.add_argument("--input-dir", type=str, default="one_product", help="Input directory containing product.json and cleaned_reviews.csv")
    parser.add_argument("--output-dir", type=str, default="datas", help="Output directory for generated files")
    
    args = parser.parse_args()
    
    config = {
        "model_id": "gemini-3.1-flash-lite-preview",
        "temperature": 0.1,
        "chunk_size": 30,
        "max_retries": MAX_RETRIES,
        "max_concurrent_chunks": MAX_CONCURRENT,
        "max_output_tokens": 65536,
        "embedding_model": "all-MiniLM-L6-v2",
        "cluster_distance_threshold": 0.35,
        "helpfulness_warn_low": 0.10,
        "helpfulness_warn_high": 0.95,
        "output_dir": args.output_dir,
    }
    
    asyncio.run(run_analysis(args.input_dir, config))

if __name__ == "__main__":
    main()
