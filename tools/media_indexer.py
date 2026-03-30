import argparse
import asyncio
import io
import json
import os
import time
from typing import List, Literal, Optional

import pandas as pd
from google import genai
from google.genai import types
from PIL import Image, ImageOps
from pydantic import BaseModel, Field
import re

from config import MODELS, MAX_RETRIES

# ── Pydantic Models ────────────────────────────────────────────────────────────
class VideoFeature(BaseModel):
    video_filename: str = Field(..., description="Name of the video file")
    review_id: str = Field(..., description="The ID of the review this video belongs to")
    is_helpful_for_guide: bool = Field(...)
    core_aspect: Optional[str] = Field(None)
    sentiment: Optional[Literal["Positive", "Negative", "Neutral", "Mixed"]] = Field(None)
    visual_evidence: Optional[str] = Field(None)
    user_profile: Optional[str] = Field(None)
    broll_start_time: Optional[str] = Field(None)
    broll_end_time: Optional[str] = Field(None)
    broll_description: Optional[str] = Field(None)
    search_keywords: List[str] = Field(default_factory=list)
    shot_type: Optional[Literal["Close-up", "Medium shot", "Wide shot", "First-person POV", "Screen recording", "Other"]] = Field(None)
    is_funny: bool = Field(False)

class VideoAnalysisResponse(BaseModel):
    results: List[VideoFeature]

class ImageFeature(BaseModel):
    image_filename: str = Field(..., description="Name of the image file")
    review_id: str = Field(..., description="The ID of the review this image belongs to")
    is_helpful_for_guide: bool = Field(...)
    image_type: Literal["product_in_use", "defect_closeup", "packaging", "screenshot_ui", "accessory", "other"] = Field(...)
    core_aspect: Optional[str] = Field(None)
    sentiment: Optional[Literal["Positive", "Negative", "Neutral", "Mixed"]] = Field(None)
    visual_evidence: Optional[str] = Field(None)
    search_keywords: List[str] = Field(default_factory=list)
    text_in_image: Optional[str] = Field(None)

class ImageAnalysisResponse(BaseModel):
    results: List[ImageFeature]

# ── Shared Helper ──────────────────────────────────────────────────────────────
def _build_claims_text(review_id: str, context_rows: pd.DataFrame) -> str:
    if context_rows.empty:
        return "NO TEXT CLAIMS FOUND FOR THIS REVIEW. Analyze purely on visual merits."
    lines = [f"REVIEWER'S EXTRACTED CLAIMS (from text for Review {review_id}):"]
    for _, row in context_rows.iterrows():
        lines.append(
            f'- Claim: [Aspect: {row.get("core_aspect", "")}] '
            f'[Sentiment: {row.get("sentiment", "")}] '
            f'-> Quote: "{row.get("evidence_quote", "")}"'
        )
    return "\n".join(lines)

# ── Video Analysis ─────────────────────────────────────────────────────────────
async def analyze_video(client: genai.Client, video_path: str, review_id: str, context_rows: pd.DataFrame, product_name: str, semaphore: asyncio.Semaphore, config: dict) -> Optional[List[VideoFeature]]:
    filename = os.path.basename(video_path)
    model_id = config.get("model_id", "gemini-3-flash-preview")
    temperature = config.get("temperature", 0.1)
    max_retries = config.get("max_retries", 3)
    polling_timeout = config.get("polling_timeout_sec", 300)

    claims_text = _build_claims_text(review_id, context_rows)

    async with semaphore:
        print(f"\n🎬 [분석 시작] {filename} (Review ID: {review_id})")

        print("   ↳ 파일 업로드 중...")
        try:
            myfile = await asyncio.to_thread(client.files.upload, file=video_path)
            print(f"   ↳ 업로드 완료 (URI: {myfile.uri})")
        except Exception as e:
            print(f"   ❌ 업로드 에러: {e}")
            return None

        print("   ↳ 비디오 인덱싱 대기 중", end="", flush=True)
        start = time.time()
        try:
            while True:
                if time.time() - start > polling_timeout:
                    print("\n   ❌ 타임아웃 (5분 초과)")
                    return None
                check = await asyncio.to_thread(client.files.get, name=myfile.name)
                if check.state.name == "ACTIVE":
                    print("\n   ↳ 분석 준비 완료!")
                    break
                elif check.state.name == "FAILED":
                    print("\n   ❌ 비디오 프로세싱 실패")
                    return None
                else:
                    print(".", end="", flush=True)
                    await asyncio.sleep(2)
        except Exception as e:
            print(f"\n   ❌ 상태 확인 에러: {e}")
            return None

        prompt = f"""You are an expert product reviewer, B-roll finder, and Visual Evidence Validator AI.
This video was attached to an Amazon review by a customer for the product: [{product_name}].

Your task is to act as a VALIDATOR: Does this video visually or acoustically PROVE or SHOW what the reviewer complained/praised?

{claims_text}

# CORE RULES
1. Match the video contents to ONE or MORE of the "REVIEWER'S EXTRACTED CLAIMS" provided above.
2. `core_aspect` MUST exactly match the aspect from the claim.
3. If the video shows multiple distinct claims, return multiple features with accurate timestamps.
4. `visual_evidence` must describe exactly what is seen or heard to prove the claim.
5. If the video is generic, black screen, or proves nothing, set `is_helpful_for_guide: false`.
6. `is_funny`: If the video shows humorous usage, funny accidents, or the reviewer is jokes/sarcastic, set `is_funny: true`.
7. English Only: All extractions MUST be in precise English.

# FIELD DEFINITIONS
- video_filename: Must be exactly "{filename}"
- review_id: Must be exactly "{review_id}"
- broll_start_time / broll_end_time: Timestamps (MM:SS) of the best 2-5 second clip.
- search_keywords: 3-5 standard B-roll SEO nouns based on visual prominence.
"""
        features = None
        try:
            for attempt in range(1, max_retries + 1):
                try:
                    print(f"   ↳ Validator 추출 중 (시도 {attempt})...")
                    response = await client.aio.models.generate_content(
                        model=model_id,
                        contents=[myfile, prompt],
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=VideoAnalysisResponse,
                            temperature=temperature,
                        ),
                    )
                    raw = getattr(response, "text", "")
                    if raw.startswith("```json"):
                        raw = raw.split("```json", 1)[1]
                    if raw.endswith("```"):
                        raw = raw.rsplit("```", 1)[0]
                    parsed = json.loads(raw.strip())
                    features = [VideoFeature(**x) for x in parsed.get("results", [])]
                    print(f"   ↳ 추출 성공 ({len(features)}개 피처)")
                    break
                except Exception as e:
                    print(f"   ⚠️ API 호출 실패 (시도 {attempt}): {e}")
                    wait = 2 ** attempt if ("429" in str(e) or "503" in str(e)) else 2 * attempt
                    await asyncio.sleep(wait)
        finally:
            try:
                await asyncio.to_thread(client.files.delete, name=myfile.name)
                print("   ↳ 서버 파일 정리 완료")
            except Exception as e:
                print(f"   ⚠️ 파일 삭제 에러: {e}")

        return features

# ── Image Analysis ─────────────────────────────────────────────────────────────
def _resize_image_sync(image_path: str, max_size: int = 1024) -> bytes:
    with Image.open(image_path) as img:
        # EXIF 회전 정보 보정
        img = ImageOps.exif_transpose(img)
        
        img.thumbnail((max_size, max_size))
        if img.mode != "RGB":
            img = img.convert("RGB")
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85)
        return buf.getvalue()

async def analyze_image(client: genai.Client, image_path: str, review_id: str, context_rows: pd.DataFrame, product_name: str, semaphore: asyncio.Semaphore, config: dict) -> Optional[List[ImageFeature]]:
    filename = os.path.basename(image_path)
    model_id = config.get("model_id", "gemini-3.1-flash-lite-preview")
    temperature = config.get("temperature", 0.1)
    max_retries = config.get("max_retries", 3)

    claims_text = _build_claims_text(review_id, context_rows)

    async with semaphore:
        print(f"\n📸 [분석 시작] {filename} (Review: {review_id})")

        try:
            image_data = await asyncio.to_thread(_resize_image_sync, image_path)
        except Exception as e:
            print(f"   ❌ 이미지 변환 에러: {e}")
            return None

        prompt = f"""You are an expert product reviewer and Visual Evidence Validation AI.
This image was attached to an Amazon review by a customer (Review ID: {review_id}) for the product: [{product_name}].

Your task is to act as a VALIDATOR: Does this image visually PROVE or SHOW what the reviewer complained/praised?

{claims_text}

# CORE RULES
1. Match the image contents to ONE or MORE of the "REVIEWER'S EXTRACTED CLAIMS".
2. `core_aspect` MUST exactly match the aspect from the claim.
3. If the image shows multiple distinct claims, return multiple features.
4. `visual_evidence` must describe exactly what is seen in the image.
5. If the image is generic (box, selfie, etc.) that proves nothing, set `is_helpful_for_guide: false`.
6. `is_funny`: If there's something humorous or remarkable (in a funny way) in the image, set `is_funny: true`.

# FIELD DEFINITIONS
- image_filename: Exactly "{filename}"
- review_id: Exactly "{review_id}"
- search_keywords: 3-5 standard B-roll SEO nouns (e.g. ["case", "scratch", "close-up"])
"""
        features = None
        for attempt in range(1, max_retries + 1):
            try:
                response = await client.aio.models.generate_content(
                    model=model_id,
                    contents=[
                        prompt,
                        types.Part.from_bytes(data=image_data, mime_type="image/jpeg"),
                    ],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=ImageAnalysisResponse,
                        temperature=temperature,
                    ),
                )
                raw = getattr(response, "text", "")
                if raw.startswith("```json"):
                    raw = raw.split("```json", 1)[1]
                if raw.endswith("```"):
                    raw = raw.rsplit("```", 1)[0]
                parsed = json.loads(raw.strip())
                features = [ImageFeature(**x) for x in parsed.get("results", [])]
                print(f"   ↳ 완료: {len(features)}개 피처 매핑 성공")
                break
            except Exception as e:
                print(f"   ⚠️ API 재시도 (시도 {attempt}): {e}")
                wait = 2 ** attempt if ("429" in str(e) or "503" in str(e)) else 2 * attempt
                await asyncio.sleep(wait)

        return features

# ── Main Indexer Logic ────────────────────────────────────────────────────────
class MediaIndexer:
    def __init__(self, input_dir: str, output_dir: str):
        self.input_dir = input_dir
        self.output_dir = output_dir
        self.movies_dir = os.path.join(input_dir, "movies")
        self.images_dir = os.path.join(input_dir, "photos")
        self.movies_meta_dir = os.path.join(output_dir, "movies_meta")
        self.photos_meta_dir = os.path.join(output_dir, "photos_meta")
        self.csv_path = os.path.join(output_dir, "buying_guide_extracted.csv")
        self.config = {
            "model_id": MODELS["analysis"],
            "temperature": 0.1,
            "max_retries": MAX_RETRIES,
            "max_concurrent_videos": 3,
            "max_concurrent_images": 5,
            "polling_timeout_sec": 300
        }
        self.client = genai.Client()

    def log(self, msg: str):
        print(f"[MediaIndexer] {msg}")

    def _load_product_name(self) -> Optional[str]:
        path = os.path.join(self.input_dir, "product.json")
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)["product_title"]
        except Exception as e:
            self.log(f"ERROR: Cannot read product.json — {e}")
            return None

    def _load_guide_df(self) -> pd.DataFrame:
        if os.path.exists(self.csv_path):
            try:
                df = pd.read_csv(self.csv_path)
                self.log(f"Loaded buying guide CSV ({len(df)} rows) for context injection.")
                return df
            except Exception as e:
                self.log(f"WARNING: Could not load guide CSV — {e}")
        else:
            self.log(f"WARNING: {self.csv_path} not found. Running without text context.")
        return pd.DataFrame()

    async def _analyze_one_video(self, filename: str, guide_df: pd.DataFrame, product_name: str, semaphore: asyncio.Semaphore) -> Optional[List[VideoFeature]]:
        video_path = os.path.join(self.movies_dir, filename)
        
        # 파일명에서 Review ID 추출 (예: R12345_xxx.mp4 -> R12345)
        match = re.match(r'^([A-Z0-9]+)', filename)
        review_id = match.group(1) if match else (filename.split("_")[0] if "_" in filename else os.path.splitext(filename)[0])
        
        context_rows = guide_df[guide_df["review_id"] == review_id] if not guide_df.empty and "review_id" in guide_df.columns else pd.DataFrame()
        
        features = await analyze_video(self.client, video_path, review_id, context_rows, product_name, semaphore, self.config)

        if features:
            os.makedirs(self.movies_meta_dir, exist_ok=True)
            base = os.path.splitext(filename)[0]
            sidecar = os.path.join(self.movies_meta_dir, f"{base}_meta.json")
            with open(sidecar, "w", encoding="utf-8") as f:
                json.dump([x.model_dump() for x in features], f, ensure_ascii=False, indent=2)
        return features

    async def _analyze_one_image(self, filename: str, guide_df: pd.DataFrame, product_name: str, semaphore: asyncio.Semaphore) -> Optional[List[ImageFeature]]:
        image_path = os.path.join(self.images_dir, filename)
        
        # 파일명에서 Review ID 추출
        match = re.match(r'^([A-Z0-9]+)', filename)
        review_id = match.group(1) if match else (filename.split("_")[0] if "_" in filename else os.path.splitext(filename)[0])
        
        context_rows = guide_df[guide_df["review_id"] == review_id] if not guide_df.empty and "review_id" in guide_df.columns else pd.DataFrame()
        
        features = await analyze_image(self.client, image_path, review_id, context_rows, product_name, semaphore, self.config)

        if features:
            os.makedirs(self.photos_meta_dir, exist_ok=True)
            base = os.path.splitext(filename)[0]
            sidecar = os.path.join(self.photos_meta_dir, f"{base}_meta.json")
            with open(sidecar, "w", encoding="utf-8") as f:
                json.dump([x.model_dump() for x in features], f, ensure_ascii=False, indent=2)
        return features

    async def _run_video_analysis(self, product_name: str, guide_df: pd.DataFrame) -> bool:
        if not os.path.exists(self.movies_dir):
            self.log(f"Video dir not found: {self.movies_dir} — skipping video analysis.")
            return False

        video_files = [f for f in os.listdir(self.movies_dir) if f.lower().endswith((".mp4", ".mov"))]
        if not video_files:
            self.log(f"No video files found in {self.movies_dir} — skipping.")
            return False

        self.log(f"Analyzing {len(video_files)} videos (max {self.config['max_concurrent_videos']} concurrent)...")
        semaphore = asyncio.Semaphore(int(self.config["max_concurrent_videos"]))
        tasks = [self._analyze_one_video(f, guide_df, product_name, semaphore) for f in video_files]
        results = await asyncio.gather(*tasks)

        all_features = [f for r in results if r for f in r]
        if all_features:
            os.makedirs(self.movies_meta_dir, exist_ok=True)
            agg_path = os.path.join(self.movies_meta_dir, "movie_metadata_extracted.json")
            with open(agg_path, "w", encoding="utf-8") as f:
                json.dump([x.model_dump() for x in all_features], f, ensure_ascii=False, indent=2)
            self.log(f"Video analysis done — {len(all_features)} B-roll assets → {agg_path}")
        return bool(all_features)

    async def _run_image_analysis(self, product_name: str, guide_df: pd.DataFrame) -> bool:
        if not os.path.exists(self.images_dir):
            self.log(f"Image dir not found: {self.images_dir} — skipping image analysis.")
            return False

        image_files = [f for f in os.listdir(self.images_dir) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))]
        if not image_files:
            self.log(f"No image files found in {self.images_dir} — skipping.")
            return False

        self.log(f"Analyzing {len(image_files)} images (max {self.config['max_concurrent_images']} concurrent)...")
        semaphore = asyncio.Semaphore(int(self.config["max_concurrent_images"]))
        tasks = [self._analyze_one_image(f, guide_df, product_name, semaphore) for f in image_files]
        results = await asyncio.gather(*tasks)

        all_features = [f for r in results if r for f in r]
        if all_features:
            os.makedirs(self.photos_meta_dir, exist_ok=True)
            agg_path = os.path.join(self.photos_meta_dir, "photos_metadata_extracted.json")
            with open(agg_path, "w", encoding="utf-8") as f:
                json.dump([x.model_dump() for x in all_features], f, ensure_ascii=False, indent=2)
            self.log(f"Image analysis done — {len(all_features)} visual assets → {agg_path}")
        return bool(all_features)

    async def run(self) -> bool:
        product_name = self._load_product_name()
        if not product_name:
            return False

        guide_df = self._load_guide_df()

        self.log("Launching video & image analysis in parallel...")
        video_ok, image_ok = await asyncio.gather(
            self._run_video_analysis(product_name, guide_df),
            self._run_image_analysis(product_name, guide_df),
        )

        if not video_ok:
            self.log("WARNING: Video analysis returned no results (may be OK if no videos).")
        if not image_ok:
            self.log("WARNING: Image analysis returned no results (may be OK if no images).")

        return True

async def main():
    parser = argparse.ArgumentParser(description="Media Indexer Tool: Analyzes videos and images concurrently.")
    parser.add_argument("--input-dir", type=str, required=True, help="Path to input directory (containing product.json, movies/, photos/)")
    parser.add_argument("--output-dir", type=str, required=True, help="Path to output directory (datas/)")
    args = parser.parse_args()

    indexer = MediaIndexer(input_dir=args.input_dir, output_dir=args.output_dir)
    success = await indexer.run()
    if not success:
        print("[MediaIndexer] Finished with some errors or missing data.")

if __name__ == "__main__":
    asyncio.run(main())
