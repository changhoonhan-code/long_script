---
description: ReviewLens Phase 2 - Narration + Timestamp Sync
---

# Phase 2: Narration & Timestamp Sync

This workflow generates block-level TTS narration based on the finalized script and aligns word-level timestamps.

## Prerequisite Check

Verify the existence of the following file:

- `datas/script_output.json`

> [!WARNING]
> If the above is missing, output a **warning message**: "Phase 1 (Creative Writing) is not complete. Please run `/phase1_write` (new session) then `/phase1_review` first."

---

## Step 0: Session Cleanup

Remove stale artifacts from any previous Phase 2 session to prevent carry-over contamination:

```bash
rm -f ./tmp/flat_text_flags.json
rm -f ./tmp/head_writer_changelog.txt
```

---

## Step 0.5: System Prompt Setup

1. Load `reviewlens_narration_agent/SKILL.md` — this is the complete authoring reference for all steps below (prompt format, directing vocabulary, pacing archetypes, block-type map, anti-patterns).
2. Write the **Audio Profile + Scene** template from SKILL §2 to `./tmp/tts_system.txt`. This file is used for every block and does not change.

```bash
# Verify the system prompt file exists
cat ./tmp/tts_system.txt
```

---

## Step 1: Per-Block Prompt Writing

Load `datas/script_output.json` and write `./tmp/tts_prompt_{block_id}.txt` for every block across all scenes.

Each prompt file has two layers:

- **Director's Notes (macro)** — archetype label, tone, tonal context from previous block (max 2 lines). See SKILL §2 Step 2, §5 (archetypes), §6 (bgm_mood alignment).
- **Inline-Directed Transcript (micro)** — narration text with per-sentence bracket directions. See SKILL §4 (directing vocabulary), §3 (bracket tags), §7 (anti-patterns).

> **Key rules**: no copy-paste opening brackets across blocks — every block's opening direction must be unique. See SKILL §7 Anti-Patterns for full checklist.

---

## Step 2: Synthesis

After writing **all** `tmp/tts_prompt_*.txt` files, run the automation runner:

```bash
python tools/runner_phase2_tts.py
```

The runner handles synthesis + QA + retries + manifest in a single pass:

- Each block synthesized, then evaluated by `audio_evaluator.py` (Gemini multimodal)
- QA checks: **tag misfire** (bracket tags read aloud) + **monotone/quality** + **completeness**
- Up to **3 attempts** per block (initial + 2 retries)
- Writes `datas/narration_audio/manifest.json` with `qa_passed` and `qa_reason` per block

**Manual single-block fallback** (re-generating one specific block only):

```bash
python tools/tts_synthesize.py \
    --prompt-file  ./tmp/tts_prompt_{BLOCK_ID}.txt \
    --system-file  ./tmp/tts_system.txt \
    --output       datas/narration_audio/{BLOCK_ID}.wav \
    --model        gemini-2.5-pro-preview-tts
```

**Manifest schema**:

```jsonc
{
  "<block_id>": {
    "audio_path": "datas/narration_audio/<block_id>.wav",
    "actual_duration_sec": 4.235,       // MUST be this key — not "duration_sec"
    "qa_passed": true,                  // false = exhausted all 3 retry attempts
    "qa_reason": "Natural delivery..."  // evaluator's reason — use to diagnose failures
  }
}
```

> [!IMPORTANT]
> The manifest key **must** be `actual_duration_sec` (not `duration_sec`). This is the standard schema shared by `tts_synthesize.py`, `word_align.py`, and all runner scripts.

---

## Step 3: Quality Check & Re-generation

Tag misfire and monotone/quality checks are automated by `audio_evaluator.py` inside the runner. Remaining manual checks:

1. **QA failures**: Scan `manifest.json` for `qa_passed: false` — these exhausted all 3 retries. Read `qa_reason` to diagnose, revise prompt, re-generate.
2. **Block count**: Manifest entries = blocks in `script_output.json`.
3. **File integrity**: All WAV files non-zero bytes.

   ```bash
   # List WAV files with sizes — any 0-byte file is a failure
   ls -la datas/narration_audio/*.wav
   ```

4. **File size**: Flag any WAV under **10 KB** — silent or corrupt.
5. **Duration range**: `actual_duration_sec` must be **2.0 – 90.0 seconds**.
6. **Pacing sanity**: `word_count / actual_duration_sec` must be **1.5 – 4.0 words/sec** (English TTS ~130–160 wpm).

7. **Flat text flags**: Check `tmp/flat_text_flags.json` (written by the Narration Agent in Step 1).
   - `minor` flags: The Narration Agent compensated through directing. Note them but no action required.
   - `major` flags: The narration text itself is too flat for TTS direction to save. **Action**: Manually revise the `narration` field in `datas/script_output.json` for the flagged block(s), then re-write the TTS prompt and re-run synthesis for those blocks only.

   ```bash
   # After revising narration in script_output.json, re-write the prompt and re-synthesize:
   # 1. Rewrite tmp/tts_prompt_{block_id}.txt with updated narration
   # 2. Re-run single-block synthesis:
   python tools/tts_synthesize.py \
       --prompt-file  ./tmp/tts_prompt_{BLOCK_ID}.txt \
       --system-file  ./tmp/tts_system.txt \
       --output       datas/narration_audio/{BLOCK_ID}.wav
   ```

### Re-generation

For any flagged block:

1. Read `qa_reason` in manifest — tag misfire vs. monotone vs. other.
2. Revise `./tmp/tts_prompt_{block_id}.txt` per SKILL §4 Directing Vocabulary.
3. Re-run manual single-block fallback (Step 2) and update `manifest.json`.

---

## Step 4: Word-Level Timestamp Alignment

```bash
python tools/word_align.py \
    --audio-dir    datas/narration_audio/ \
    --manifest     datas/narration_audio/manifest.json \
    --script       datas/script_output.json \
    --output       datas/word_timestamps.json \
    --updated-script datas/final_script_with_narration.json
```

Produces:

- `datas/word_timestamps.json` — per-word `start` / `end` timestamps (seconds, 3 decimal places)
- `datas/final_script_with_narration.json` — script with `narration_audio` field, `absolute_start_sec` / `absolute_end_sec` timeline, and `total_duration_sec`

---

## Completion Criteria

All of the following must be true:

- [ ] `datas/narration_audio/manifest.json` exists
- [ ] `datas/word_timestamps.json` exists
- [ ] `datas/final_script_with_narration.json` exists
- [ ] Manifest block count = `script_output.json` block count
- [ ] All WAV files referenced in the manifest are non-zero bytes
- [ ] No identical opening direction brackets across any two blocks (spot-check `./tmp/tts_prompt_*.txt`)
