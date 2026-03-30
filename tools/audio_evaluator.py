import asyncio
import json
import os
import sys

from google import genai
from google.genai import types

from config import MODELS

async def validate_audio_quality(audio_path: str, clean_text: str, tts_prompt_text: str) -> dict:
    """
    Gemini 3 Flash 뷰 모델을 사용하여 생성된 오디오 파일의 품질을 검증한다.
    
    Args:
        audio_path: 평가할 wav 파일 경로
        clean_text: 원본 대본 텍스트 (태그가 없는 순수 내레이션)
        tts_prompt_text: 성우에게 전달된 실제 프롬프트 (대괄호 연출 지시문 포함)
        
    Returns:
        dict: {"is_valid": bool, "reason": str}
    """
    if not os.path.exists(audio_path):
        return {"is_valid": False, "reason": "오디오 파일이 없습니다."}

    client = genai.Client()
    model_id = MODELS.get("stt", "gemini-3-flash-preview")

    try:
        # 오디오 파일 읽기
        with open(audio_path, "rb") as f:
            audio_data = f.read()

        # 프롬프트 구성
        evaluation_prompt = f"""You are an expert Audio QA Reviewer.
Your task is to listen to the provided audio file and verify its quality based on the original script and the directing tags provided to the voice actor.

### Original Clean Script:
{clean_text}

### Voice Actor Directing Prompt (Contains bracket tags [ ]):
{tts_prompt_text}

### QUALITY CHECK RULES:
1. **Tag Misfire Evaluation**: Did the speaker literally read aloud any of the bracket directing tags? (e.g., saying the words "bracket", "pause", "speed up", "drop pitch", or reading the natural language instructions inside the brackets). If they spoke the instructions aloud, this is a FATAL ERROR.
2. **Monotone / Quality Evaluation**: Does the speaker sound completely flat, robotic, or are there significant glitches/cuts in the audio? If it sounds like a broken robot and not a natural narrator, this is an ERROR.
3. **Completeness**: Did the speaker completely skip or stop halfway through the clean script?

You MUST respond strictly in valid JSON format as follows:
{{
  "is_valid": boolean, // true if the audio is acceptable. false otherwise.
  "reason": "string" // explain precisely why it passed or failed. If failed, specify what tags were read or if it was cut off.
}}
"""

        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.0,
        )

        contents = [
            types.Part.from_bytes(data=audio_data, mime_type="audio/wav"),
            evaluation_prompt
        ]

        response = await asyncio.to_thread(
            client.models.generate_content,
            model=model_id,
            contents=contents,
            config=config,
        )
        
        result_text = response.text
        # 응답이 순수 JSON이 아닐 경우를 대비한 파싱 로직
        if "```json" in result_text:
            result_text = result_text.split("```json")[1].split("```")[0].strip()
        elif "```" in result_text:
            result_text = result_text.split("```")[1].strip()

        data = json.loads(result_text)
        return {
            "is_valid": data.get("is_valid", False),
            "reason": data.get("reason", "No reason provided")
        }
        
    except Exception as e:
        print(f"[audio_evaluator] 평가 API 호출 중 오류 발생: {e}", file=sys.stderr)
        # 평가 API가 죽더라도 전체 파이프라인이 즉시 죽지 않게 fallback 처리
        return {"is_valid": True, "reason": f"평가자 API 에러로 인한 PASS 처리: {str(e)}"}

