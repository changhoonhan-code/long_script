"""
Data bridge CLI Tool — data aggregation and preparation.
Migrated from pipeline/skills/data_bridge.py.
"""
import argparse
import glob
import json
import logging
import math
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
from google import genai
from config import MODELS, PROJ_ROOT
from filter_summary import filter_summary as apply_filter, PROFILES as FILTER_PROFILES

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)
 
# 트렌딩 테마 판별 기준
TRENDING_RATIO_THRESHOLD = 2.0
MIN_RECENT_MENTIONS = 3


# ── Media Index ────────────────────────────────────────────────────────────────

def build_media_index(
    movies_meta_glob: str,
    photos_meta_glob: str,
    input_dir: str = "one_product",
    output_dir: str = "datas"
) -> Dict[str, List[Dict[str, Any]]]:
    """_meta.json 사이드카 파일을 읽어 review_id → [media_info] 매핑을 구축.
    이 과정에서 매칭된 미디어 파일을 output_dir/media/로 복사함.
    """
    media_index: Dict[str, List[Dict]] = {}
    
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    dest_media_dir = output_path / "media"
    dest_media_dir.mkdir(parents=True, exist_ok=True)

    # 비디오 메타데이터 처리
    for path_str in glob.glob(movies_meta_glob):
        path = Path(path_str)
        try:
            with path.open("r", encoding="utf-8") as f:
                m = json.load(f)
            if isinstance(m, list):
                m = m[0] if m else {}
            
            rid = m.get("review_id")
            if rid:
                filename = str(m.get("video_filename", ""))
                src_path = input_path / "movies" / filename
                dest_path = dest_media_dir / filename
                
                if src_path.exists():
                    shutil.copy2(src_path, dest_path)
                    
                    media_index.setdefault(rid, []).append({
                        "path": f"{output_dir}/media/{filename}",
                        "broll_description": m.get("broll_description", ""),
                        "visual_evidence": m.get("visual_evidence", ""),
                        "shot_type": m.get("shot_type", ""),
                        "is_funny": m.get("is_funny", False),
                        "text_in_image": m.get("text_in_image", ""),
                    })
        except Exception as e:
            logger.error(f"Error loading {path}: {e}")

    # 사진 메타데이터 처리
    for path_str in glob.glob(photos_meta_glob):
        path = Path(path_str)
        try:
            with path.open("r", encoding="utf-8") as f:
                m = json.load(f)
            if isinstance(m, list):
                m = m[0] if m else {}
            
            rid = m.get("review_id")
            if rid:
                filename = str(m.get("image_filename", ""))
                src_path = input_path / "photos" / filename
                dest_path = dest_media_dir / filename
                
                if src_path.exists():
                    shutil.copy2(src_path, dest_path)
                    
                    media_index.setdefault(rid, []).append({
                        "path": f"{output_dir}/media/{filename}",
                        "broll_description": m.get("broll_description", ""),
                        "visual_evidence": m.get("visual_evidence", ""),
                        "shot_type": m.get("shot_type", ""),
                        "is_funny": m.get("is_funny", False),
                        "text_in_image": m.get("text_in_image", ""),
                    })
        except Exception as e:
            logger.error(f"Error loading {path}: {e}")

    return media_index


def build_review_lookup(original_csv_path: str) -> Tuple[Dict[str, Optional[str]], Dict[str, Optional[int]], Dict[str, int]]:
    """원본 CSV에서 review_id → 날짜, 평점, 도움주기(helpful) 횟수 조회 테이블을 구축."""
    date_map: Dict[str, Optional[str]] = {}
    rating_map: Dict[str, Optional[int]] = {}
    helpful_map: Dict[str, int] = {}

    csv_path = Path(original_csv_path)
    if not csv_path.exists():
        logger.warning(f"Original reviews CSV not found at {csv_path}. Dates/ratings will be null.")
        return date_map, rating_map, helpful_map

    orig_df = pd.read_csv(csv_path)
    for _, row in orig_df.iterrows():
        rid = str(row.get("review_id", ""))
        if rid:
            date_val = row.get("date")
            date_map[rid] = str(date_val) if pd.notna(date_val) else None
            rating_val = row.get("rating")
            rating_map[rid] = int(rating_val) if pd.notna(rating_val) else None
            helpful_val = row.get("helpful", 0)
            helpful_map[rid] = int(helpful_val) if pd.notna(helpful_val) else 0

    logger.info(f"Loaded metadata for {len(date_map)} reviews from {csv_path.name}.")
    return date_map, rating_map, helpful_map

# ── LLM Theme Insights ─────────────────────────────────────────────────────────

_THEME_SUMMARIZER_PROMPT = """You are an expert review data analyst producing content for a video buying guide.
Analyze ALL the reviews below for the theme "{theme}" and return ONLY a valid JSON object.
Theme trending status: {is_trending}
Recent mentions in recent period: {recent_mention_count} ({recent_period_text})

INSTRUCTIONS:
1. First, analyze the patterns to form your insights (root_cause, affected_user_profile, temporal_pattern, purchase_guidance).
   - If is_trending is True, your temporal_pattern MUST explicitly state whether this is a NEW emerging issue or an ESCALATION of a pre-existing problem. This distinction is critical for the narrator.
2. Then, select between 2 and 5 evidence_quotes using the SEQUENTIAL GREEDY method below.
   Fewer is better — only include a quote if it adds a perspective not already covered.
   - Written in English only.

   SEQUENTIAL GREEDY SELECTION (follow this exact order):
   a) ANCHOR (1st pick): The review with the highest Helpful count. This is the community-validated core evidence.
      → selection_reason: "anchor"
   b) CONTRAST (2nd pick): From the remaining reviews, pick the one with the OPPOSITE sentiment to the anchor AND the most specific/vivid detail. If the anchor is positive, this must be negative (or vice versa).
      → selection_reason: "contrast"
   c) HOOK (3rd pick, optional): From the remaining reviews, pick the most humorous, ironic, or memorably witty quote. If no genuinely funny quote exists, SKIP this — do not force it.
      → selection_reason: "hook"
   d) SUPPLEMENTARY (4th-5th picks, optional): Only if the theme has high review volume AND a remaining quote adds a genuinely new user context (e.g., different use environment, different failure mode) not covered by the first 2-3 picks.
      → selection_reason: "supplementary"

3. For each selected quote, copy the text EXACTLY as written — do not paraphrase.
4. For each quote, set is_humorous to true if the quote contains genuinely funny, ironic, or memorably witty phrasing that would make a viewer smile. Examples:
   - A product's headline feature being its biggest flaw (e.g., "disable the AI to save battery")
   - Unintentionally comedic reviewer phrasing or absurd situations
   - Dark humor about product failures
   Do NOT force humor — only tag quotes that are naturally amusing.

OUTPUT JSON STRUCTURE (strictly follow this):
{{
  "root_cause": "Core technical or behavioral reason this theme emerged",
  "affected_user_profile": "Type of user most affected",
  "temporal_pattern": "When this issue typically occurs",
  "purchase_guidance": "Direct actionable advice for potential buyers",
  "evidence_quotes": [
    {{"review_id": "exact ID", "text": "exact quote verbatim", "is_humorous": false, "selection_reason": "anchor"}},
    {{"review_id": "exact ID", "text": "exact quote verbatim", "is_humorous": false, "selection_reason": "contrast"}},
    {{"review_id": "exact ID", "text": "exact quote verbatim", "is_humorous": true, "selection_reason": "hook"}}
  ]
}}

Reviews for theme "{theme}" (sorted by community helpfulness, highest first):
{reviews}
"""

def get_theme_insights_from_llm(
    theme: str,
    group: pd.DataFrame,
    helpful_map: Dict[str, int],
    rating_map: Dict[str, Optional[int]],
    media_index: Dict[str, List[Dict[str, Any]]],
    client: genai.Client,
    model_id: str,
    is_trending: bool = False,
    recent_mention_count: int = 0,
    recent_period_text: str = "",
) -> Dict:
    """전체 리뷰를 helpful 순으로 정렬해 LLM에 전달, 인사이트 + evidence_quotes 3개 통합 생성."""

    # helpful 순으로 정렬 (내림차순), evidence_quote 있는 행 우선
    group_sorted = group.copy()
    group_sorted["helpful_count"] = group_sorted["review_id"].map(
        lambda rid: helpful_map.get(str(rid), 0)
    )
    group_sorted = group_sorted.sort_values(
        by=["helpful_count", "evidence_quote"],
        ascending=[False, True],  # helpful 높을수록 위, quote 있는 것 우선(NaN이 True로 정렬됨)
    )

    # 리뷰 텍스트 포맷 구성
    docs = []
    for _, r in group_sorted.iterrows():
        quote = str(r.get("evidence_quote", "") or "").strip()
        if not quote:
            continue
        rid = str(r.get("review_id", ""))
        stars = rating_map.get(rid)
        star_str = str(stars) if stars is not None else "N/A"
        helpful = helpful_map.get(rid, 0)
        has_images = rid in media_index
        docs.append(
            f'- [ID: {rid}] | Stars: {star_str} | Helpful: {helpful} | Has_Images: {has_images} | Text: "{quote}"'
        )

    if not docs:
        return {
            "root_cause": "No data", "affected_user_profile": "No data",
            "temporal_pattern": "No data", "purchase_guidance": "No data",
            "evidence_quotes": [],
        }

    prompt = _THEME_SUMMARIZER_PROMPT.format(
        theme=theme, reviews="\n".join(docs),
        is_trending=is_trending,
        recent_mention_count=recent_mention_count,
        recent_period_text=recent_period_text,
    )
    try:
        response = client.models.generate_content(model=model_id, contents=prompt)
        text = response.text.replace("```json", "").replace("```", "").strip()
        result = json.loads(text)
        # evidence_quotes가 없으면 빈 리스트 보장
        if "evidence_quotes" not in result:
            result["evidence_quotes"] = []
        return result
    except Exception as e:
        print(f"  -> Error getting LLM insight for '{theme}': {e}")
        return {
            "root_cause": "Generation Error",
            "affected_user_profile": "Generation Error",
            "temporal_pattern": "Generation Error",
            "purchase_guidance": "Generation Error",
            "evidence_quotes": [],
        }


# ── Product Data ───────────────────────────────────────────────────────────────

def _convert_rating_dist(dist_dict: dict) -> dict:
    return {k[0]: v.get("count", 0) for k, v in dist_dict.items() if k.endswith("star")}


def generate_product_data_dict(
    df: pd.DataFrame,
    top_themes: List[str],
    product_json_path: str,
) -> Dict[str, Any]:
    """script_agent를 위한 product_data 딕셔너리를 생성."""
    prod: Dict[str, Any] = {}
    json_path = Path(product_json_path)
    if json_path.exists():
        with json_path.open("r", encoding="utf-8") as f:
            prod = json.load(f)

    return {
        "product_name": prod.get("product_title", "Unknown Product"),
        "all_time_rating_count": int(prod.get("all_time_rating_count", 0)),
        "all_time_rating_avg": prod.get("all_time_rating_avg", 0.0),
        "all_time_rating_distribution": _convert_rating_dist(prod.get("all_time_rating_distribution", {})),
        "recent_review_count": int(prod.get("recent_review_count", 0)),
        "recent_review_rating_avg": prod.get("recent_review_rating_avg", 0.0),
        "recent_review_rating_distribution": _convert_rating_dist(prod.get("recent_rating_distribution", {})),
        "recent_period_text": prod.get("recent_period_text", ""),
        "recent_days": int(prod.get("recent_days", 0)),
        "population_gap": prod.get("rating_drop", 0.0),
        "population_gap_percent": prod.get("rating_drop_percent", 0),
        "reviews_analyzed_count": prod.get("reviews_analyzed_count", len(df)),
        "top_praised_themes": top_themes,
    }


def compute_top_themes(df: pd.DataFrame, n: int = 3) -> List[str]:
    """Return the top N most positively-mentioned canonical themes."""
    if "canonical_theme" not in df.columns:
        return []
    stats = []
    for theme_name, group in df.groupby("canonical_theme"):
        if not isinstance(theme_name, str) or not theme_name.strip():
            continue
        pos_count = len(group[group["sentiment"] == "Positive"])
        stats.append((theme_name, pos_count))
    stats.sort(key=lambda x: x[1], reverse=True)
    return [t[0] for t in stats[:n]]


# ── Theme Analysis ─────────────────────────────────────────────────────────────

def generate_theme_analysis_list(
    df: pd.DataFrame,
    media_index: Dict[str, List[Dict]],
    date_map: Dict[str, Optional[str]],
    rating_map: Dict[str, Optional[int]],
    helpful_map: Dict[str, int],
    client: genai.Client,
    model_id: str,
    recent_start_date: Optional[str] = None,
    recent_period_text: str = "",
) -> List[Dict[str, Any]]:
    """테마별 LLM 통합 호출로 인사이트와 evidence_quotes 3개를 생성한다.
    최근 리뷰 비중이 급상승한 테마를 감지하여 is_trending 플래그를 부여한다."""
    total_reviews = len(df)
    if "canonical_theme" not in df.columns:
        logger.error("'canonical_theme' column not found. Did review_analyzer finish?")
        return []

    themes_df = df[df["canonical_theme"].notna() & (df["canonical_theme"] != "")]
    # LLM 환각 방지: 실제 존재하는 review_id 셋
    valid_rids = set(df["review_id"].astype(str).tolist())

    # ── 최근 리뷰 필터링 ──────────────────────────────────────────────────────
    recent_rids: set = set()
    if recent_start_date:
        for rid, d in date_map.items():
            if d and d >= recent_start_date:
                recent_rids.add(rid)
        print(f" -> 최근 기간({recent_start_date}~) 리뷰 수: {len(recent_rids)}")
    total_recent = len(recent_rids) if recent_rids else 0

    # ── 테마별 점수 계산 (All-time + Recent) ──────────────────────────────────
    theme_scores = []
    for theme_name, group in themes_df.groupby("canonical_theme"):
        unique_rids = group["review_id"].unique()
        # All-time 영향력 점수
        impact_score = sum(math.log(1 + helpful_map.get(str(rid), 0)) for rid in unique_rids)
        alltime_score = len(group) + impact_score

        # 최근 기간 내 언급 횟수
        recent_count = 0
        if recent_rids:
            recent_count = int(group[group["review_id"].astype(str).isin(recent_rids)].shape[0])

        # 트렌딩 판별: 최근 비중이 전체 비중의 2배 이상이면 급상승
        is_trending = False
        if total_recent > 0 and total_reviews > 0 and recent_count > 0:
            recent_ratio = recent_count / total_recent
            alltime_ratio = len(group) / total_reviews
            # 최근 비중 ÷ 전체 비중 ≥ 2.0 → 트렌딩 (최소 3건 이상)
            if alltime_ratio > 0 and (recent_ratio / alltime_ratio) >= TRENDING_RATIO_THRESHOLD and recent_count >= MIN_RECENT_MENTIONS:
                is_trending = True

        theme_scores.append({
            "theme_name": theme_name,
            "group": group,
            "alltime_score": alltime_score,
            "recent_mention_count": recent_count,
            "is_trending": is_trending,
        })

    # ── 상위 10개 선정 + 트렌딩 테마 강제 포함 ────────────────────────────────
    theme_scores.sort(key=lambda x: x["alltime_score"], reverse=True)
    top10 = theme_scores[:10]
    top10_names = {t["theme_name"] for t in top10}

    # Top 10 밖이지만 트렌딩인 테마를 강제 삽입
    for t in theme_scores[10:]:
        if t["is_trending"] and t["theme_name"] not in top10_names:
            top10.append(t)
            logger.info(f"📈 트렌딩 테마 강제 포함: {t['theme_name']} "
                        f"(최근 {t['recent_mention_count']}건, 전체 {len(t['group'])}건)")

    top_themes_list = top10
    
    # ── 테마별 인사이트 병렬 처리 ──────────────────────────────────────────────
    logger.info(f"Generating insights for {len(top_themes_list)} themes (parallel)...")
    
    def process_item(item):
        theme_name = item["theme_name"]
        group = item["group"]
        is_trending = item["is_trending"]
        recent_mention_count = item["recent_mention_count"]

        # LLM 호출
        result = get_theme_insights_from_llm(
            theme_name, group, helpful_map, rating_map, media_index,
            client, model_id,
            is_trending=is_trending,
            recent_mention_count=recent_mention_count,
            recent_period_text=recent_period_text,
        )

        mention_count = len(group)
        mention_percent = round((mention_count / total_reviews) * 100, 1) if total_reviews else 0
        sc = group["sentiment"].value_counts()
        sent_dist = {
            "positive": int(sc.get("Positive", 0)),
            "negative": int(sc.get("Negative", 0)),
            "neutral": int(sc.get("Neutral", 0)),
        }

        # evidence_quotes 가공
        llm_quotes = result.get("evidence_quotes", [])
        evidence_quotes = []
        seen_rids: set = set()
        for eq in llm_quotes:
            rid = str(eq.get("review_id", "")).strip()
            text = str(eq.get("text", "")).strip()

            if not rid or rid not in valid_rids or rid in seen_rids:
                continue
            seen_rids.add(rid)

            has_media = rid in media_index
            media_info = []
            if has_media:
                for m in media_index[rid]:
                    media_info.append({
                        "path": m["path"],
                        "broll_description": m["broll_description"],
                        "visual_evidence": m["visual_evidence"],
                        "shot_type": m["shot_type"],
                        "is_funny": m["is_funny"],
                        "text_in_image": m.get("text_in_image", ""),
                        "face_detected": False # Placeholder
                    })

            # 원본 데이터에서 텍스트와 감정/평점 정보를 정확히 가져옴 (Verbatim Enforcement)
            row_match = group[group["review_id"].astype(str) == rid]
            if row_match.empty:
                # valid_rids 체크를 거치므로 여기 올 가능성은 희박함
                actual_text = text
                sentiment = "Neutral"
            else:
                actual_text = str(row_match["evidence_quote"].iloc[0]).strip()
                sentiment = str(row_match["sentiment"].iloc[0])
            
            star_rating = rating_map.get(rid)
            if star_rating is None:
                star_rating = 5 if sentiment == "Positive" else (1 if sentiment == "Negative" else 3)

            evidence_quotes.append({
                "text": actual_text,
                "sentiment": sentiment,
                "star_rating": int(star_rating),
                "review_id": rid,
                "review_date": date_map.get(rid),
                "helpful_count": helpful_map.get(rid, 0),
                "is_humorous": bool(eq.get("is_humorous", False)),
                "selection_reason": str(eq.get("selection_reason", "anchor")),
                "has_media": has_media,
                "media_info": media_info,
            })

        return {
            "theme_name": str(theme_name),
            "mention_count": int(mention_count),
            "mention_percent": float(mention_percent),
            "sentiment_distribution": sent_dist,
            "is_trending": is_trending,
            "recent_mention_count": int(recent_mention_count),
            "root_cause": result.get("root_cause", ""),
            "affected_user_profile": result.get("affected_user_profile", ""),
            "temporal_pattern": result.get("temporal_pattern", ""),
            "purchase_guidance": result.get("purchase_guidance", ""),
            "evidence_quotes": evidence_quotes,
        }

    # ThreadPoolExecutor를 사용한 병렬 처리 (최대 테마 수만큼 쓰레드 생성)
    with ThreadPoolExecutor(max_workers=min(len(top_themes_list), 10)) as executor:
        results = list(executor.map(process_item, top_themes_list))

    return results

def main():
    parser = argparse.ArgumentParser(description="ReviewLens: Generate Hierarchical Summary JSON")
    parser.add_argument("--input-dir", type=str, default="one_product")
    parser.add_argument("--output-dir", type=str, default="datas")
    args = parser.parse_args()

    client = genai.Client()
    model_id = MODELS["analysis"]

    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    
    extracted_csv = output_dir / "buying_guide_extracted.csv"
    cleaned_csv = input_dir / "cleaned_reviews.csv"
    product_json = input_dir / "product.json"

    if not extracted_csv.exists():
        logger.error(f"{extracted_csv} not found. Please run absa.py first.")
        sys.exit(1)

    df = pd.read_csv(extracted_csv)

    media_index = build_media_index(
        str(output_dir / "movies_meta" / "*_meta.json"),
        str(output_dir / "photos_meta" / "*_meta.json"),
        input_dir=str(input_dir),
        output_dir=str(output_dir)
    )

    date_map, rating_map, helpful_map = build_review_lookup(str(cleaned_csv))

    logger.info("Computing top themes...")
    top_themes = compute_top_themes(df, n=3)
    
    logger.info("Generating product data dict...")
    product_data = generate_product_data_dict(df, top_themes, str(product_json))

    # product.json에서 최근 기간 정보 로드
    prod_meta: Dict[str, Any] = {}
    if product_json.exists():
        with product_json.open("r", encoding="utf-8") as f:
            prod_meta = json.load(f)
    
    recent_start_date = prod_meta.get("recent_start_date")
    recent_period_text = prod_meta.get("recent_period_text", "")

    logger.info("Generating theme analysis list (LLM 통합 호출 — 테마별 병렬 처리)...")
    theme_analysis = generate_theme_analysis_list(
        df=df,
        media_index=media_index,
        date_map=date_map,
        rating_map=rating_map,
        helpful_map=helpful_map,
        client=client,
        model_id=model_id,
        recent_start_date=recent_start_date,
        recent_period_text=recent_period_text,
    )

    final_output = {
        "product_data": product_data,
        "themes": theme_analysis
    }

    out_path = output_dir / "summary.json"
    output_dir.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(final_output, f, ensure_ascii=False, indent=2)

    logger.info(f"✅ Hierarchical summary saved to {out_path}")

    # Agent별 필터링된 summary 파일 생성
    original_size = out_path.stat().st_size
    logger.info(f"Generating agent-filtered summary files (source: {original_size:,} bytes)...")
    for profile_name, profile_def in FILTER_PROFILES.items():
        filtered = apply_filter(final_output, profile_def)
        filter_path = output_dir / f"summary_{profile_name}.json"
        with filter_path.open("w", encoding="utf-8") as f:
            json.dump(filtered, f, ensure_ascii=False, indent=2)
        filtered_size = filter_path.stat().st_size
        reduction = round(100 * (1 - filtered_size / original_size), 1)
        logger.info(f"  ✅ {filter_path.name}: {filtered_size:,} bytes ({reduction}% reduction)")

if __name__ == "__main__":
    main()
