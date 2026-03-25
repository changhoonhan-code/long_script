"""
Data bridge CLI Tool — data aggregation and preparation.
Migrated from pipeline/skills/data_bridge.py.
"""
import argparse
import glob
import json
import math
import os
import sys
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import shutil
from google import genai

from config import MODELS


# ── Media Index ────────────────────────────────────────────────────────────────

def build_media_index(
    movies_meta_glob: str,
    photos_meta_glob: str,
    input_dir: str = "one_product",
    output_dir: str = "datas"
) -> Dict[str, List[Dict[str, Any]]]:
    """Build review_id → [media_info] lookup from _meta.json sidecar files.
    Copies matched media files to output_dir/media/.
    """
    media_index: Dict[str, List[Dict]] = {}
    
    # Ensure destination media directory exists
    dest_media_dir = os.path.join(output_dir, "media")
    os.makedirs(dest_media_dir, exist_ok=True)

    for path in glob.glob(movies_meta_glob):
        try:
            with open(path, "r", encoding="utf-8") as f:
                m = json.load(f)
            if isinstance(m, list):
                m = m[0] if m else {}
            rid = m.get("review_id")
            if rid:
                filename = str(m.get("video_filename", ""))
                src_path = os.path.join(input_dir, "movies", filename)
                dest_path = os.path.join(dest_media_dir, filename)
                
                # Copy file if it exists
                if os.path.exists(src_path):
                    shutil.copy2(src_path, dest_path)
                    
                media_index.setdefault(rid, []).append({
                    "path": os.path.join(output_dir, "media", filename).replace("\\", "/"),
                    "desc": m.get("broll_description", m.get("visual_evidence", "")),
                })
        except Exception as e:
            print(f"Error loading {path}: {e}")

    for path in glob.glob(photos_meta_glob):
        try:
            with open(path, "r", encoding="utf-8") as f:
                m = json.load(f)
            if isinstance(m, list):
                m = m[0] if m else {}
            rid = m.get("review_id")
            if rid:
                filename = str(m.get("image_filename", ""))
                src_path = os.path.join(input_dir, "photos", filename)
                dest_path = os.path.join(dest_media_dir, filename)
                
                # Copy file if it exists
                if os.path.exists(src_path):
                    shutil.copy2(src_path, dest_path)
                    
                media_index.setdefault(rid, []).append({
                    "path": os.path.join(output_dir, "media", filename).replace("\\", "/"),
                    "desc": m.get("text_in_image", m.get("visual_evidence", "")),
                })
        except Exception as e:
            print(f"Error loading {path}: {e}")

    return media_index


def build_review_lookup(original_csv_path: str) -> Tuple[Dict[str, Optional[str]], Dict[str, Optional[int]], Dict[str, int]]:
    """Build review_id → date, rating, helpful_count lookup tables from original CSV."""
    date_map: Dict[str, Optional[str]] = {}
    rating_map: Dict[str, Optional[int]] = {}
    helpful_map: Dict[str, int] = {}  # review_id → raw helpful count

    if not os.path.exists(original_csv_path):
        print(f"Warning: Original reviews CSV not found at {original_csv_path}. Dates/ratings will be null.")
        return date_map, rating_map, helpful_map

    orig_df = pd.read_csv(original_csv_path)
    for _, row in orig_df.iterrows():
        rid = str(row.get("review_id", ""))
        if rid:
            date_val = row.get("date")
            date_map[rid] = str(date_val) if pd.notna(date_val) else None
            rating_val = row.get("rating")
            rating_map[rid] = int(rating_val) if pd.notna(rating_val) else None
            helpful_val = row.get("helpful", 0)
            helpful_map[rid] = int(helpful_val) if pd.notna(helpful_val) else 0

    print(f" -> Loaded date/rating/helpful for {len(date_map)} reviews from original CSV.")
    return date_map, rating_map, helpful_map




# ── LLM Theme Insights ─────────────────────────────────────────────────────────

# 인사이트 + evidence_quotes 3개를 한번에 생성하는 통합 프롬프트
_THEME_SUMMARIZER_PROMPT = """You are an expert review data analyst producing content for a video buying guide.
Analyze ALL the reviews below for the theme "{theme}" and return ONLY a valid JSON object.
{trending_context}
INSTRUCTIONS:
1. First, analyze the patterns to form your insights (root_cause, affected_user_profile, temporal_pattern, purchase_guidance).
2. Then, using those insights, select exactly 3 reviews as evidence_quotes that best represent this theme for a narrator to read aloud on camera. Prioritize quotes that are:
   - Specific and vivid (concrete details, numbers, anecdotes)
   - Diverse in sentiment (aim for at least 1 positive and 1 negative if available)
   - High in community validation (higher helpful count = more credible)
   - Written in English only
   - Humorous or ironic when available (unintentionally funny phrasing, absurd situations, dark humor — these boost viewer retention)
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
    {{"review_id": "exact ID from input", "text": "exact quote copied verbatim", "is_humorous": false}},
    {{"review_id": "exact ID from input", "text": "exact quote copied verbatim", "is_humorous": false}},
    {{"review_id": "exact ID from input", "text": "exact quote copied verbatim", "is_humorous": true}}
  ]
}}

Reviews for theme "{theme}" (sorted by community helpfulness, highest first):
{reviews}
"""


def get_theme_insights_from_llm(
    theme: str,
    group: pd.DataFrame,
    helpful_map: Dict[str, int],
    client: genai.Client,
    model_id: str,
    is_trending: bool = False,
    recent_mention_count: int = 0,
    recent_period_text: str = "",
) -> Dict:
    """전체 리뷰를 helpful 순으로 정렬해 LLM에 전달, 인사이트 + evidence_quotes 3개 통합 생성."""

    # 최근 급상승 테마일 경우 LLM에 추가 컨텍스트 제공
    if is_trending:
        trending_context = (
            f"\n⚠️ TRENDING ALERT: This theme is surging in RECENT reviews. "
            f"{recent_mention_count} mentions appeared in just the recent period ({recent_period_text}). "
            f"In your temporal_pattern, explicitly state whether this is a NEW emerging issue "
            f"or an ESCALATION of a pre-existing problem. This distinction is critical for the narrator.\n"
        )
    else:
        trending_context = ""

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
        helpful = helpful_map.get(rid, 0)
        sentiment = str(r.get("sentiment", "") or "")
        user = str(r.get("user_profile", "") or "")
        time_ctx = str(r.get("time_context", "") or "")
        docs.append(
            f"[ID:{rid} | helpful:{helpful} | {sentiment}]\n"
            f"  quote: \"{quote}\"\n"
            + (f"  user: {user}\n" if user else "")
            + (f"  time: {time_ctx}\n" if time_ctx else "")
        )

    if not docs:
        return {
            "root_cause": "No data", "affected_user_profile": "No data",
            "temporal_pattern": "No data", "purchase_guidance": "No data",
            "evidence_quotes": [],
        }

    prompt = _THEME_SUMMARIZER_PROMPT.format(
        theme=theme, reviews="\n".join(docs), trending_context=trending_context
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
    """Build the product_data dict for the script agent."""
    prod: Dict[str, Any] = {}
    if os.path.exists(product_json_path):
        with open(product_json_path, "r", encoding="utf-8") as f:
            prod = json.load(f)

    return {
        "product_name": prod.get("product_title", "Unknown Product"),
        "all_time_rating_avg": prod.get("all_time_rating_avg", 0.0),
        "all_time_rating_distribution": _convert_rating_dist(prod.get("all_time_rating_distribution", {})),
        "recent_review_rating_avg": prod.get("recent_review_rating_avg", 0.0),
        "recent_rating_distribution": _convert_rating_dist(prod.get("recent_rating_distribution", {})),
        "recent_period_text": prod.get("recent_period_text", ""),
        "recent_days": int(prod.get("recent_days", 0)),
        "rating_drop": prod.get("rating_drop", 0.0),
        "rating_drop_percent": prod.get("rating_drop_percent", 0),
        "reviews_analyzed_count": prod.get("reviews_analyzed_count", len(df)),
        "top_praised_themes": top_themes,
        "screenshot_path": "one_product/amazon_page.png",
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
        print("Error: 'canonical_theme' column not found. Did review_analyzer finish?")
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
            if alltime_ratio > 0 and (recent_ratio / alltime_ratio) >= 2.0 and recent_count >= 3:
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
            print(f"  📈 트렌딩 테마 강제 포함: {t['theme_name']} "
                  f"(최근 {t['recent_mention_count']}건, 전체 {len(t['group'])}건)")

    top_themes_list = top10
    
    results = []
    for item in top_themes_list:
        theme_name = item["theme_name"]
        group = item["group"]
        is_trending = item["is_trending"]
        recent_mention_count = item["recent_mention_count"]

        trend_tag = " 📈 TRENDING" if is_trending else ""
        print(f"  -> Processing Theme: {theme_name} ({len(group)} reviews, "
              f"recent: {recent_mention_count}){trend_tag}")

        mention_count = len(group)
        mention_percent = round((mention_count / total_reviews) * 100, 1) if total_reviews else 0

        sc = group["sentiment"].value_counts()
        sent_dist = {
            "positive": int(sc.get("Positive", 0)),
            "negative": int(sc.get("Negative", 0)),
            "neutral": int(sc.get("Neutral", 0)),
        }

        # 전체 리뷰를 helpful 순으로 LLM에 전달 → 인사이트 + evidence_quotes 3개 통합 생성
        result = get_theme_insights_from_llm(
            theme_name, group, helpful_map, client, model_id,
            is_trending=is_trending,
            recent_mention_count=recent_mention_count,
            recent_period_text=recent_period_text,
        )

        # LLM이 선택한 review_id 기반으로 메타데이터 조인
        llm_quotes = result.get("evidence_quotes", [])
        evidence_quotes = []
        seen_rids: set = set()
        for eq in llm_quotes:
            rid = str(eq.get("review_id", "")).strip()
            text = str(eq.get("text", "")).strip()

            # LLM 환각 방지: 실제 존재하지 않는 review_id 무시
            if not rid or rid not in valid_rids:
                print(f"    ⚠️  LLM이 없는 review_id 반환: '{rid}' — 건너뜀")
                continue
            # 중복 review_id 방지
            if rid in seen_rids:
                continue
            seen_rids.add(rid)

            has_media = rid in media_index
            m_paths = [m["path"] for m in media_index[rid]] if has_media else []
            m_descs = [m["desc"] for m in media_index[rid]] if has_media else []

            # 해당 review_id의 sentiment 조회
            row_match = group[group["review_id"].astype(str) == rid]
            sentiment = str(row_match["sentiment"].iloc[0]) if not row_match.empty else "Neutral"

            star_rating = rating_map.get(rid)
            if star_rating is None:
                star_rating = 5 if sentiment == "Positive" else (1 if sentiment == "Negative" else 3)

            evidence_quotes.append({
                "text": text,
                "sentiment": sentiment,
                "star_rating": int(star_rating),
                "review_id": rid,
                "review_date": date_map.get(rid),
                "helpful_count": helpful_map.get(rid, 0),
                "is_humorous": bool(eq.get("is_humorous", False)),
                "has_media": has_media,
                "media_paths": m_paths,
                "media_descriptions": m_descs,
                "face_detected": [False] * len(m_paths),
            })

        results.append({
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
        })

    return results

def main():
    parser = argparse.ArgumentParser(description="ReviewLens: Generate Hierarchical Summary JSON")
    parser.add_argument("--input-dir", type=str, default="one_product")
    parser.add_argument("--output-dir", type=str, default="datas")
    args = parser.parse_args()

    client = genai.Client()
    model_id = MODELS["analysis"]

    extracted_csv = os.path.join(args.output_dir, "buying_guide_extracted.csv")
    cleaned_csv = os.path.join(args.input_dir, "cleaned_reviews.csv")
    product_json = os.path.join(args.input_dir, "product.json")

    if not os.path.exists(extracted_csv):
        print(f"Error: {extracted_csv} not found. Please run absa.py first.")
        sys.exit(1)

    df = pd.read_csv(extracted_csv)

    media_index = build_media_index(
        os.path.join(args.output_dir, "movies_meta", "*_meta.json"),
        os.path.join(args.output_dir, "photos_meta", "*_meta.json"),
        input_dir=args.input_dir,
        output_dir=args.output_dir
    )

    date_map, rating_map, helpful_map = build_review_lookup(cleaned_csv)

    print("Computing top themes...")
    top_themes = compute_top_themes(df, n=3)
    
    print("Generating product data dict...")
    product_data = generate_product_data_dict(df, top_themes, product_json)

    # product.json에서 최근 기간 정보 로드
    prod: Dict[str, Any] = {}
    if os.path.exists(product_json):
        with open(product_json, "r", encoding="utf-8") as f:
            prod = json.load(f)
    recent_start_date = prod.get("recent_start_date")  # "2025-10-31" 형태
    recent_period_text = prod.get("recent_period_text", "")

    print("Generating theme analysis list (LLM 통합 호출 — 테마당 1회)...")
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

    out_path = os.path.join(args.output_dir, "summary.json")
    os.makedirs(args.output_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(final_output, f, ensure_ascii=False, indent=2)

    print(f"✅ Hierarchical summary saved to {out_path}")

if __name__ == "__main__":
    main()
