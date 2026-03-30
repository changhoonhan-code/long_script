"""
TTS Synthesize CLI Tool — 쇼러너(LLM)가 작성한 프롬프트를 받아 Gemini TTS API를 호출하는 순수 도구.

Migrated from pipeline/agents/narration.py + pipeline/skills/narration.py
핵심 변경: build_tts_prompt() 제거. 프롬프트 작성은 쇼러너가 직접 담당.

사용법:
    python tools/tts_synthesize.py \
        --prompt-file  ./tmp/tts_prompt_block_01.txt \
        --system-file  ./tmp/tts_system.txt \
        --output       datas/narration_audio/hook_01.wav \
        --voice        Kore \
        --model        gemini-2.5-pro-preview-tts
"""
import argparse
import asyncio
import json
import os
import subprocess
import sys
import wave

from google import genai
from google.genai import types

from config import MODELS, TTS_VOICE, TTS_SPEED, TTS_SAMPLE_RATE, TTS_SAMPLE_WIDTH, TTS_CHANNELS, MAX_RETRIES, RETRY_BASE_DELAY


# ── 상수 ──────────────────────────────────────────────────────────────────────

DEFAULT_TTS_MODEL = MODELS["tts"]
DEFAULT_VOICE = TTS_VOICE
DEFAULT_SPEED = TTS_SPEED
SAMPLE_RATE = TTS_SAMPLE_RATE
SAMPLE_WIDTH = TTS_SAMPLE_WIDTH
CHANNELS = TTS_CHANNELS


# ── TTS API 호출 ─────────────────────────────────────────────────────────────

async def generate_tts(
    client: genai.Client,
    prompt: str,
    system_instruction: str = "",
    model: str = DEFAULT_TTS_MODEL,
    voice: str = DEFAULT_VOICE,
) -> bytes:
    """Gemini TTS API를 호출하여 raw PCM 바이트를 반환한다.

    Gemini SDK는 동기 전용이므로 asyncio.to_thread로 감싸서 호출.
    """
    # ⚠️ TTS 모델은 system_instruction을 지원하지 않음 → system_instruction을 prompt 앞에 prepend
    full_prompt = prompt
    if system_instruction:
        full_prompt = f"{system_instruction}\n\n---\n\n{prompt}"

    config = types.GenerateContentConfig(
        temperature=1.5,
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(
                    voice_name=voice,
                )
            )
        ),
    )

    response = await asyncio.to_thread(
        client.models.generate_content,
        model=model,
        contents=full_prompt,
        config=config,
    )

    return response.candidates[0].content.parts[0].inline_data.data


# ── WAV 저장 ─────────────────────────────────────────────────────────────────

def save_wav(pcm_data: bytes, output_path: str, speed: float = 1.0) -> float:
    """Raw PCM 데이터를 WAV 파일로 저장하고 길이(초)를 반환한다.

    speed > 1.0 이면 FFmpeg atempo 필터로 재생 속도를 높인다.
    speed == 1.0 이면 후처리 없이 그대로 저장.
    """
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with wave.open(output_path, "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(SAMPLE_WIDTH)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm_data)

    if speed != 1.0:
        tmp_path = output_path + ".tmp.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", output_path,
             "-filter:a", f"atempo={speed}",
             tmp_path],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            check=True,
        )
        os.replace(tmp_path, output_path)
        print(f"[tts_synthesize] 🎚️  atempo={speed} 적용 완료", file=sys.stderr, flush=True)

    with wave.open(output_path) as wf:
        return wf.getnframes() / wf.getframerate()


# ── 재시도 포함 메인 로직 ────────────────────────────────────────────────────

async def synthesize(
    prompt: str,
    system_instruction: str,
    output_path: str,
    voice: str,
    model: str,
    speed: float = 1.0,
) -> dict:
    """TTS 생성을 재시도 로직과 함께 실행하고 결과 dict를 반환한다."""
    client = genai.Client()

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            print(f"[tts_synthesize] 시도 {attempt}/{MAX_RETRIES} — 모델: {model}, 음성: {voice}", file=sys.stderr, flush=True)
            pcm_data = await generate_tts(
                client, prompt,
                system_instruction=system_instruction,
                model=model,
                voice=voice,
            )
            duration = save_wav(pcm_data, output_path, speed=speed)
            duration_rounded = float(round(duration, 3))
            print(f"[tts_synthesize] ✅ 저장 완료: {output_path} ({duration:.2f}초)", file=sys.stderr, flush=True)
            return {
                "audio_path": output_path,
                "actual_duration_sec": duration_rounded,
            }
        except Exception as e:
            print(f"[tts_synthesize] ❌ 시도 {attempt} 실패: {e}", file=sys.stderr, flush=True)
            if attempt < MAX_RETRIES:
                delay = RETRY_BASE_DELAY * attempt
                print(f"[tts_synthesize] ⏳ {delay}초 후 재시도...", file=sys.stderr, flush=True)
                await asyncio.sleep(delay)
            else:
                print(f"[tts_synthesize] 🚨 {MAX_RETRIES}회 시도 후 최종 실패.", file=sys.stderr, flush=True)
                sys.exit(1)

    # 여기에 도달할 수 없지만 lint 경고 방지용 명시적 반환
    return {"audio_path": "", "actual_duration_sec": 0.0}


# ── CLI 진입점 ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="ReviewLens TTS Synthesize Tool — 쇼러너가 작성한 프롬프트로 Gemini TTS API를 호출하여 WAV 오디오를 생성한다.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""사용 예시:
  python tools/tts_synthesize.py \\
      --prompt-file ./tmp/tts_prompt.txt \\
      --system-file ./tmp/tts_system.txt \\
      --output datas/narration_audio/hook_01.wav

출력 (stdout):
  {"audio_path": "datas/narration_audio/hook_01.wav", "actual_duration_sec": 4.2}
""",
    )
    parser.add_argument(
        "--prompt-file", required=True,
        help="쇼러너가 작성한 TTS 프롬프트 텍스트 파일 경로 (5요소 프레임워크의 Director's Notes + Transcript 등)",
    )
    parser.add_argument(
        "--system-file", default=None,
        help="TTS 시스템 명령(Audio Profile + Scene) 텍스트 파일 경로. 미지정 시 시스템 명령 없이 호출.",
    )
    parser.add_argument(
        "--output", required=True,
        help="생성될 WAV 오디오 파일 저장 경로",
    )
    parser.add_argument(
        "--voice", default=DEFAULT_VOICE,
        help=f"TTS 음성 이름 (기본값: {DEFAULT_VOICE})",
    )
    parser.add_argument(
        "--model", default=DEFAULT_TTS_MODEL,
        help=f"TTS 모델 ID (기본값: {DEFAULT_TTS_MODEL})",
    )
    parser.add_argument(
        "--speed", type=float, default=DEFAULT_SPEED,
        help=f"FFmpeg atempo 재생 속도 배율 (기본값: config.TTS_SPEED={DEFAULT_SPEED}, 예: 1.2)",
    )

    args = parser.parse_args()

    # 프롬프트 파일 읽기
    if not os.path.exists(args.prompt_file):
        print(f"[tts_synthesize] ERROR: 프롬프트 파일을 찾을 수 없음: {args.prompt_file}", file=sys.stderr)
        sys.exit(1)
    with open(args.prompt_file, "r", encoding="utf-8") as f:
        prompt = f.read().strip()
    if not prompt:
        print("[tts_synthesize] ERROR: 프롬프트 파일이 비어있음", file=sys.stderr)
        sys.exit(1)

    # 시스템 명령 파일 읽기 (선택)
    system_instruction = ""
    if args.system_file:
        if not os.path.exists(args.system_file):
            print(f"[tts_synthesize] ERROR: 시스템 명령 파일을 찾을 수 없음: {args.system_file}", file=sys.stderr)
            sys.exit(1)
        with open(args.system_file, "r", encoding="utf-8") as f:
            system_instruction = f.read().strip()

    # TTS 실행
    result = asyncio.run(synthesize(
        prompt=prompt,
        system_instruction=system_instruction,
        output_path=args.output,
        voice=args.voice,
        model=args.model,
        speed=args.speed,
    ))

    # 결과를 stdout에 JSON으로 출력 (쇼러너가 파싱)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
