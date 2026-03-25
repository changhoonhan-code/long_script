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

## Step 0: System Prompt Setup

1. Review `reviewlens_narration_agent/SKILL.md` — absorb the 4-Element Framework (§3), Directing Vocabulary (§4), and Block-Type Directing Map (§6).
2. Write the **Audio Profile + Scene** template from SKILL §2 to `./tmp/tts_system.txt`. This file is used for every block and does not change.

```bash
# Verify the system prompt file exists
cat ./tmp/tts_system.txt
```

---

## Step 1: Per-Block TTS Prompt Writing & Synthesis

Load `datas/script_output.json` and iterate through every block across all scenes.

### 1.1 Prompt Authoring Rules

Each prompt file has two layers: **Director's Notes (macro)** and **Inline-Directed Transcript (micro)**.

#### Director's Notes (1-2 lines)

1. **Select archetype** from the Pacing Archetypes (SKILL §5) — label it in Notes.
2. **Read `bgm_mood`** and align the tone line:
   - `Bright` / `Neutral` → Warm, conversational, Vocal Smile territory
   - `Tense` / `Dark` → Gravitas Drop territory, slower pace
   - `Silence` → Voice carries ALL emotion — Archetypes A or C only
   - `Triumphant` → Firm confidence, slightly elevated energy
3. **Context line**: Include the previous block's last sentence. Omit for first block.
4. **Max 2 lines** (excluding Context) — the macro layer must stay concise.

#### Inline Directions (per-sentence)

1. **Write a natural-language bracket before each sentence** describing the specific delivery: pitch, pace, breath, emphasis. Be precise — name specific words.
2. **Name specific words** for emphasis — never write "emphasize the number" without specifying which number and which technique.
3. **NO copy-paste**: Every block must have unique opening direction brackets. Check the Anti-Pattern table (SKILL §7) before finalizing.
4. **Naturalness over precision** — inline directions should read like a director talking to an actor, not a specification document.

### 1.2 Tonal Context Rules

- **First block**: Omit the Context line in Director's Notes.
- **Subsequent blocks**: Include the previous block's last sentence as the Context line.
- **Tonal transitions**: When `bgm_mood` changes between consecutive blocks (e.g., Bright → Tense), signal the shift in the opening bracket of the Transcript:

```text
[Shift from warm overview energy to analytical precision. Measured, clinical opening.]
```

### 1.3 Prompt File Assembly & TTS Invocation

Save each block's prompt to `./tmp/tts_prompt_{block_id}.txt` following SKILL §2 format.

**Inline direction example** — sprint scaffolding → slow reveal:

```text
[Speed up noticeably — rapid-fire through these numbers as scaffolding] 5-star reviews account for 67% of all ratings — 2,866 buyers.
4-star: 427.
3-star: 256.
2-star: 128.
[Full stop. Drop to half speed, weight every digit with sharp consonants] And 598 one-star reviews — a 14% share.
```

**em-dash warning** — em-dashes do **not** reliably trigger pause behavior in Gemini TTS. Apply the following rules:

- **Parenthetical em-dashes** (e.g., "mounted off-center — to the left side") → keep as `—`. Short declarative sentences already handle rhythm.
- **Intentional dramatic pause** → use an inline direction: `[Brief pause, then drop pitch]`. Only when preceded by a fast section — isolated pauses create drag, not contrast.

Then invoke:

```bash
python tools/tts_synthesize.py \
    --prompt-file  ./tmp/tts_prompt_{BLOCK_ID}.txt \
    --system-file  ./tmp/tts_system.txt \
    --output       datas/narration_audio/{BLOCK_ID}.wav \
    --model        gemini-2.5-pro-preview-tts
```

The tool outputs JSON to stdout:

```json
{"audio_path": "datas/narration_audio/{BLOCK_ID}.wav", "actual_duration_sec": 4.235}
```

**Collect every block's output** — you will need `actual_duration_sec` for the manifest.

---

## Step 2: Manifest Build

After all blocks are synthesized, build `datas/narration_audio/manifest.json` from the collected TTS outputs:

```jsonc
{
  "<block_id>": {
    "audio_path": "datas/narration_audio/<block_id>.wav",
    "actual_duration_sec": 4.235
  },
  // ... one entry per block
}
```

> [!IMPORTANT]
> The manifest key **must** be `actual_duration_sec` (not `duration_sec`). This is the standard schema shared by `tts_synthesize.py`, `word_align.py`, and all runner scripts.

Save the manifest file before proceeding to Step 3.

---

## Step 3: Quality Check & Re-generation

Before running timestamp alignment, verify the TTS outputs:

1. **File integrity**: Confirm all WAV files in `datas/narration_audio/` are non-zero bytes.
   ```bash
   # Windows (bash): list WAV files with sizes — any 0-byte file is a failure
   ls -la datas/narration_audio/*.wav
   ```
2. **Block count**: Confirm the manifest contains the same number of entries as blocks in `script_output.json`.
3. **File size check**: Flag any WAV file under **10 KB** — this almost always indicates a silent or corrupt file.
4. **Duration range check**: For each block in the manifest, verify `actual_duration_sec` is within **2.0 – 90.0 seconds**. Values outside this range indicate a TTS failure.
5. **Duration vs. narration length** (pacing sanity): A rough check — English TTS reads approximately 130–160 words per minute (≈ 0.375–0.46 sec/word). For any block:
   - Calculate: `word_count / actual_duration_sec`
   - Flag if result is outside **1.5 – 4.0 words/sec** (too fast = garbled, too slow = padded silence).

### Re-generation Procedure

For any flagged block:
1. Revise the inline directions in `./tmp/tts_prompt_{block_id}.txt` — make directions more specific, referencing Directing Vocabulary (SKILL §4).
2. Re-run `tts_synthesize.py` for that block only.
3. Update the block's `actual_duration_sec` in `manifest.json`.

---

## Step 4: Word-Level Timestamp Alignment

Once all blocks pass quality check, synchronize word-level timestamps:

```bash
python tools/word_align.py \
    --audio-dir    datas/narration_audio/ \
    --manifest     datas/narration_audio/manifest.json \
    --script       datas/script_output.json \
    --output       datas/word_timestamps.json \
    --updated-script datas/final_script_with_narration.json
```

This produces:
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
