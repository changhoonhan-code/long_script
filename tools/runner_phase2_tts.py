"""Phase 2 자동 실행 스크립트 (직접 import 방식).

run_full_pipeline.py와 달리 tts_synthesize를 직접 import하여
subprocess 오버헤드 없이 TTS를 생성한다.

사용법:
    python tools/runner_phase2_tts.py
"""
import json
import os
import re
import sys
import asyncio

from config import PROJ_ROOT, DATAS_DIR, TOOLS_DIR, TMP_DIR, TTS_SPEED
import tts_synthesize


# ── 블록 타입 추론 ────────────────────────────────────────────────────────────

def infer_block_type(block_id: str, scene_id: str) -> str:
    """block_id / scene_id 키워드로 블록 타입을 추론한다.

    Returns one of:
        hook_cold_open | hook_number_shock | hook_curiosity_loop |
        product_overview | rating_deep_dive |
        theme_data | theme_evidence_quote | theme_positive | theme_negative |
        verdict_oneliner | verdict_buy_skip | verdict_checklist | outro
    """
    bid = block_id.lower()
    sid = scene_id.lower()

    if "cold_open" in bid or "cold" in bid:
        return "hook_cold_open"
    if "number_shock" in bid or "shock" in bid:
        return "hook_number_shock"
    if "curiosity" in bid or "loop" in bid or "teaser" in bid:
        return "hook_curiosity_loop"
    if "hook" in bid or "hook" in sid:
        # 첫 번째 hook 블록은 cold_open 취급
        return "hook_cold_open"
    if "overview" in bid or "overview" in sid or "intro" in bid:
        return "product_overview"
    if "rating" in bid or "rating" in sid:
        return "rating_deep_dive"
    if "verdict" in bid or "verdict" in sid:
        if "buy" in bid or "skip" in bid or "who" in bid:
            return "verdict_buy_skip"
        if "checklist" in bid or "list" in bid:
            return "verdict_checklist"
        if "one" in bid or "summary" in bid or "final" in bid:
            return "verdict_oneliner"
        return "verdict_oneliner"
    if "outro" in bid or "outro" in sid:
        return "outro"
    # 테마 블록 — narration 내용으로 세분화는 아래에서 처리
    if "positive" in bid or "praise" in bid or "pro" in bid:
        return "theme_positive"
    if "negative" in bid or "flaw" in bid or "con" in bid or "fail" in bid:
        return "theme_negative"
    if "quote" in bid or "review" in bid or "evidence" in bid:
        return "theme_evidence_quote"
    return "theme_data"


# ── narration에서 핵심 숫자/단어 추출 ────────────────────────────────────────

def extract_key_terms(narration: str) -> list[str]:
    """narration 텍스트에서 강조할 숫자/통계 표현을 추출한다."""
    # 숫자 패턴: 퍼센트, 별점, 정수, 소수점
    numbers: list[str] = re.findall(r'\b\d+(?:\.\d+)?(?:\s*%|(?:\s*out\s*of\s*5))?', narration)
    return numbers[:3]  # 최대 3개


# ── Tonal Transition Hint 생성 ───────────────────────────────────────────────

_MOOD_GROUP = {
    "Bright": "warm",
    "Neutral": "warm",
    "Tense": "critical",
    "Dark": "critical",
    "Silence": "silence",
    "Triumphant": "triumphant",
}

def get_tonal_hint(prev_mood: str | None, curr_mood: str) -> str | None:
    """연속 블록 간 bgm_mood 변화 시 Tonal Transition Hint를 반환한다.

    변화가 없거나 미미하면 None 반환.
    """
    if prev_mood is None:
        return None
    prev_group = _MOOD_GROUP.get(prev_mood, "warm")
    curr_group = _MOOD_GROUP.get(curr_mood, "warm")
    if prev_group == curr_group:
        return None

    if prev_group == "warm" and curr_group == "critical":
        return "[Tone shifts from warm overview to critical analysis]"
    if prev_group == "critical" and curr_group == "warm":
        return "[Tone shifts from critical analysis to silver lining]"
    if prev_group == "silence":
        return "[Tone recovers from emotional peak]"
    if curr_group == "silence":
        return "[Tone drops to silence — voice carries all emotional weight]"
    if curr_group == "triumphant":
        return "[Tone shifts to authoritative, confident conclusion]"
    return f"[Tone shifts from {prev_mood} to {curr_mood}]"


# ── Director's Notes 생성 (SKILL §4.3 기반) ─────────────────────────────────

def build_directors_notes(
    block_type: str,
    block_id: str,
    mood: str,
    narration: str,
    is_first: bool,
    is_last: bool,
    scene_id: str,
) -> str:
    """SKILL §4.3 Block-Type Directing Map 기반으로 블록별 고유 Director's Notes를 생성한다.

    SKILL §4.4 금지 패턴을 회피하고 단어 레벨 specificity를 유지한다.
    """
    key_terms = extract_key_terms(narration)
    key_term_str = f'"{key_terms[0]}"' if key_terms else "the key statistic"
    second_term_str = f'"{key_terms[1]}"' if len(key_terms) > 1 else None

    # ── Hook — Cold Open ──────────────────────────────────────────────────────
    if block_type == "hook_cold_open":
        notes = (
            "### DIRECTOR'S NOTES\n"
            "- Style: Cold open — drop the viewer straight into the data with zero warmup. "
            f"The stat should land like a headline. No introduction, no buildup.\n"
            f"- Pacing: Measured, almost slow. Let each word carry its full weight.\n"
        )
        if key_terms:
            notes += f"- Emphasis: Gravitas Drop on {key_term_str}. Micro-pause immediately before it — let the number form in the listener's mind first.\n"
        else:
            notes += "- Emphasis: Gravitas Drop on the core data point. Micro-pause before the number.\n"
        return notes

    # ── Hook — Number Shock ───────────────────────────────────────────────────
    if block_type == "hook_number_shock":
        notes = (
            "### DIRECTOR'S NOTES\n"
            "- Style: Controlled disbelief — you've just found a contradiction in the data. "
            "The listener should feel the gap between expectation and reality.\n"
            "- Pacing: Tempo Drop 20% between the two contrasted figures.\n"
        )
        if second_term_str:
            notes += f"- Emphasis: Punchy Consonants on both {key_term_str} and {second_term_str} — the contrast does the punching.\n"
        elif key_terms:
            notes += f"- Emphasis: Punchy Consonants on {key_term_str}. Let the contradiction land.\n"
        return notes

    # ── Hook — Curiosity Loop ─────────────────────────────────────────────────
    if block_type == "hook_curiosity_loop":
        return (
            "### DIRECTOR'S NOTES\n"
            "- Style: Rising intrigue — you're laying out a question the viewer needs answered. "
            "Forward-leaning energy without revealing the answer yet.\n"
            "- Pacing: Slight tempo increase as the curiosity builds. Upward inflection on teasers.\n"
            "- Emphasis: Warm Connective on bridging sentences to pull the viewer into the next block.\n"
        )

    # ── Product Overview ──────────────────────────────────────────────────────
    if block_type == "product_overview":
        notes = (
            "### DIRECTOR'S NOTES\n"
            "- Style: The 'friendly expert' baseline — warm, authoritative, no performance. "
            "You're orienting the viewer before the data deep-dive begins.\n"
            "- Pacing: Conversational baseline pace. Smooth and natural.\n"
        )
        if mood in ("Bright", "Neutral"):
            notes += "- Dynamics: Vocal Smile on positive baseline figures. Let the warmth come through naturally.\n"
        return notes

    # ── Rating Deep Dive ──────────────────────────────────────────────────────
    if block_type == "rating_deep_dive":
        notes = (
            "### DIRECTOR'S NOTES\n"
            "- Style: Analytical precision — you're presenting a comparison, not a judgment. "
            "The numbers are the story; let them speak.\n"
        )
        if key_terms:
            notes += f"- Emphasis: Punchy Consonants on {key_term_str}"
            if second_term_str:
                notes += f" and {second_term_str} — the comparison must land clearly"
            notes += ". Micro-pause between the two compared figures.\n"
        else:
            notes += "- Emphasis: Punchy Consonants on all rating figures. Micro-pause between compared numbers.\n"
        notes += "- Pacing: Measured, even tempo. No rush past the data points.\n"
        return notes

    # ── Theme — Evidence Quote ────────────────────────────────────────────────
    if block_type == "theme_evidence_quote":
        return (
            "### DIRECTOR'S NOTES\n"
            "- Style: Shift into 'reading someone else's words' — slight register change signals you're "
            "quoting a real buyer, not narrating. Return to narrator register immediately after.\n"
            "- Pacing: Slight slowdown on the quoted text. Let the buyer's voice feel distinct.\n"
            "- Emphasis: Vocal Shift on the exact quoted phrase. The quote should feel like evidence, not filler.\n"
        )

    # ── Theme — Positive ─────────────────────────────────────────────────────
    if block_type == "theme_positive":
        notes = (
            "### DIRECTOR'S NOTES\n"
            "- Style: Genuine brightness — not hype, but real data-backed praise. "
            "You're delivering good news that the evidence supports.\n"
            "- Pacing: Slightly elevated tempo, warm and flowing.\n"
            "- Dynamics: Vocal Smile throughout. Warm vowels on positive descriptors.\n"
        )
        if key_terms:
            notes += f"- Emphasis: Vocal Smile peaks on {key_term_str} — this number is the proof of quality.\n"
        return notes

    # ── Theme — Negative ─────────────────────────────────────────────────────
    if block_type == "theme_negative":
        notes = (
            "### DIRECTOR'S NOTES\n"
            "- Style: Understated gravity — the data is devastating enough. "
            "No emotional excess. You are the unflinching messenger, not the prosecutor.\n"
            "- Pacing: Tempo Drop 20% compared to the previous block. Hold space around the failure data.\n"
        )
        if key_terms:
            notes += f"- Emphasis: Punchy Consonants on {key_term_str} — this is the failure count. Let it land.\n"
        notes += "- Dynamics: Volume Taper at the end of the climax sentence — understated disappointment hits harder than emphasis.\n"
        return notes

    # ── Theme — Data / Default Theme ─────────────────────────────────────────
    if block_type == "theme_data":
        mood_direction = ""
        if mood in ("Tense", "Dark"):
            mood_direction = "Gravitas Drop territory — serious but not grim. "
        elif mood == "Silence":
            mood_direction = "Maximum vocal impact — no music, voice carries all emotion. "
        elif mood in ("Bright", "Neutral"):
            mood_direction = "Informative gravity — the data is the star, not the delivery. "

        notes = (
            "### DIRECTOR'S NOTES\n"
            f"- Style: {mood_direction}You're sharing a discovery the viewer couldn't have found alone.\n"
            "- Pacing: Tempo Drop before the key statistic. Hold silence after the number — let the contrast register.\n"
        )
        if key_terms:
            notes += f"- Emphasis: Micro-pause before {key_term_str}, then let it sit for one beat.\n"
        return notes

    # ── Verdict — One-liner ───────────────────────────────────────────────────
    if block_type == "verdict_oneliner":
        return (
            "### DIRECTOR'S NOTES\n"
            "- Style: Declarative authority — this is the headline moment. "
            "Shift from the intensity of the data climax to trusted-advisor calm.\n"
            "- Pacing: Return to the comfortable baseline pace from the overview.\n"
            "- Emphasis: Slight Elongation on the verdict sentence itself. Let it carry its weight without rushing.\n"
        )

    # ── Verdict — Buy If / Skip If ────────────────────────────────────────────
    if block_type == "verdict_buy_skip":
        return (
            "### DIRECTOR'S NOTES\n"
            "- Style: Trusted advisor giving honest final guidance — not a prosecutor delivering a sentence.\n"
            "- Pacing: Steady, even baseline. No rush.\n"
            "- Dynamics: Vocal Smile on 'Buy If' items — genuine helpfulness. "
            "Level and neutral on 'Skip If' — no judgment, just facts.\n"
        )

    # ── Verdict — Checklist ───────────────────────────────────────────────────
    if block_type == "verdict_checklist":
        return (
            "### DIRECTOR'S NOTES\n"
            "- Style: Efficient, actionable, clear — you're giving the viewer their final decision toolkit.\n"
            "- Pacing: Moderate, consistent pace. Clean separation between checklist items.\n"
            "- Emphasis: Punchy Consonants on each checklist item's key noun. Crisp diction throughout.\n"
        )

    # ── Outro ─────────────────────────────────────────────────────────────────
    if block_type == "outro":
        return (
            "### DIRECTOR'S NOTES\n"
            "- Style: Quick, warm, no lingering — you've done your job and the viewer has what they need.\n"
            "- Pacing: Brisk, natural sign-off pace.\n"
            "- Dynamics: Vocal Smile. Light energy. No dramatic fade — just a clean, genuine close.\n"
        )

    # ── Fallback ──────────────────────────────────────────────────────────────
    return (
        "### DIRECTOR'S NOTES\n"
        "- Style: Analytical and warm. The 'sharing a discovery' voice — "
        "you found something the viewer couldn't have found alone.\n"
        "- Pacing: Measured pace. Hold space around key data points.\n"
    )


# ── 메인 로직 ────────────────────────────────────────────────────────────────

async def run_all():
    script_path = os.path.join(DATAS_DIR, "script_output.json")
    with open(script_path, "r", encoding="utf-8") as f:
        script = json.load(f)

    os.makedirs(TMP_DIR, exist_ok=True)
    audio_dir = os.path.join(DATAS_DIR, "narration_audio")
    os.makedirs(audio_dir, exist_ok=True)

    sys_path = os.path.join(TMP_DIR, "tts_system.txt")
    if not os.path.exists(sys_path):
        print(f"[runner_phase2] ERROR: {sys_path} 없음 — Phase 2 Step 0에서 tts_system.txt를 먼저 작성하세요.", file=sys.stderr)
        sys.exit(1)
    with open(sys_path, "r", encoding="utf-8") as f:
        system_instruction = f.read().strip()

    prev_narration: str | None = None
    prev_mood: str | None = None
    is_first = True
    manifest = {}
    failed_blocks = []

    # 전체 블록 플래튼
    all_blocks = [
        (scene["scene_id"], block)
        for scene in script["scenes"]
        for block in scene["blocks"]
    ]
    total = len(all_blocks)

    for idx, (scene_id, block) in enumerate(all_blocks):
        block_id = block["block_id"]
        mood = block.get("bgm_mood", "Neutral")
        narration = block["narration"]
        is_last = (idx == total - 1)

        # 블록 타입 추론
        block_type = infer_block_type(block_id, scene_id)

        # Director's Notes 생성 (SKILL §4.3)
        notes = build_directors_notes(
            block_type=block_type,
            block_id=block_id,
            mood=mood,
            narration=narration,
            is_first=is_first,
            is_last=is_last,
            scene_id=scene_id,
        )

        # Sample Context 조립 (SKILL §5)
        sample_section = ""
        if prev_narration is not None:
            tonal_hint = get_tonal_hint(prev_mood, mood)
            sample_section = "\n### SAMPLE CONTEXT\n"
            if tonal_hint:
                sample_section += f"{tonal_hint}\n"
            # 이전 블록이 길면 마지막 1~2문장만
            sentences: list[str] = [s.strip() for s in prev_narration.split(".") if s.strip()]
            n = len(sentences)
            tail = [sentences[i] for i in range(max(0, n - 2), n)]
            context_text = ". ".join(tail) + "." if n > 2 else prev_narration
            sample_section += f"{context_text}\n"

        prompt_file = os.path.join(TMP_DIR, f"tts_prompt_{block_id}.txt")
        if os.path.exists(prompt_file):
            print(f"[runner_phase2] Using pre-crafted prompt for {block_id}", file=sys.stderr, flush=True)
            with open(prompt_file, "r", encoding="utf-8") as f:
                prompt = f.read().strip()
        else:
            prompt = notes + sample_section + f"\n#### TRANSCRIPT\n{narration}"
            with open(prompt_file, "w", encoding="utf-8") as f:
                f.write(prompt)

        out_path = os.path.join(audio_dir, f"{block_id}.wav")
        print(f"[runner_phase2] Synthesizing [{idx+1}/{total}] {block_id} (type={block_type}, mood={mood})", flush=True)

        result = await tts_synthesize.synthesize(
            prompt=prompt,
            system_instruction=system_instruction,
            output_path=out_path,
            voice=tts_synthesize.DEFAULT_VOICE,
            model=tts_synthesize.DEFAULT_TTS_MODEL,
            speed=TTS_SPEED,
        )

        actual_dur = result.get("actual_duration_sec", 0.0)
        if actual_dur == 0.0:
            print(f"[runner_phase2] ERROR: {block_id} duration=0 — WAV가 비어있거나 API 오류", file=sys.stderr, flush=True)
            failed_blocks.append(block_id)

        manifest[block_id] = {
            "audio_path": result.get("audio_path", out_path),
            "actual_duration_sec": actual_dur,
        }

        prev_narration = narration
        prev_mood = mood
        is_first = False

    # manifest 저장
    manifest_path = os.path.join(audio_dir, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"[runner_phase2] Manifest saved: {manifest_path} ({len(manifest)} blocks)", flush=True)

    # 실패 블록 검사
    if failed_blocks:
        print(f"\n[FATAL] {len(failed_blocks)} 블록의 duration이 0입니다:", file=sys.stderr, flush=True)
        for bid in failed_blocks:
            print(f"  - {bid}", file=sys.stderr, flush=True)
        print("word_align 실행 전 해당 블록의 WAV를 재생성하세요.", file=sys.stderr, flush=True)
        sys.exit(1)


def main():
    asyncio.run(run_all())
    print("[runner_phase2] TTS synthesis complete.")

    audio_dir = os.path.join(DATAS_DIR, "narration_audio")
    import subprocess
    cmd = [
        "python", os.path.join(TOOLS_DIR, "word_align.py"),
        "--audio-dir", audio_dir,
        "--manifest", os.path.join(audio_dir, "manifest.json"),
        "--script", os.path.join(DATAS_DIR, "script_output.json"),
        "--output", os.path.join(DATAS_DIR, "word_timestamps.json"),
        "--updated-script", os.path.join(DATAS_DIR, "final_script_with_narration.json"),
    ]
    subprocess.run(cmd, check=True)
    print("[runner_phase2] Phase 2 complete.")


if __name__ == "__main__":
    main()
