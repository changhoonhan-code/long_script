---
description: ReviewLens Phase 3 - B-roll Mapping & AI Media Generation
---

# Phase 3: B-roll Mapping & AI Media Generation

> **This is the final phase of the pipeline.** The output `datas/script_with_media.json` is a complete media package that will be handed off to an external Remotion rendering project.

This workflow maps B-roll assets to the finalized narration script and generates missing media using AI generation tools.

## Prerequisite Check

Verify the existence of the following files:
- `datas/script_output.json`
- `datas/narration_audio/manifest.json`
- `datas/word_timestamps.json`

> [!WARNING]
> If any of the above are missing, output a **warning message**: "Phase 2 (Narration) is not complete. Please run `/phase2_narration` first."

## Step 0: Prepare Filtered Data

Generate B-roll agent-specific filtered view of summary.json (keeps only `has_media: true` quotes with media paths):

```bash
python tools/filter_summary.py --profile broll
```

## Execution Procedure (Showrunner Action)

### 3-1. B-roll Mapping

```bash
python tools/broll_mapper.py \
    --script       datas/script_output.json \
    --media-dir    datas/ \
    --theme-analysis datas/theme_analysis.json \
    --output       datas/script_with_media.json
```

### 3-2. AI Media Generation (For Gaps)

> ⚠️ **Policy**: Every script block must be filled; do not leave empty B-roll slots.

```bash
# Image Generation
python tools/gen_media.py \
    --type         image \
    --prompt-file  ./tmp/gen_prompt_block_XX.txt \
    --output       datas/generated_media/images/block_XX.png \
    --aspect-ratio 16:9 \
    --model        gemini-3.1-flash-image-preview

# Video Generation
python tools/gen_media.py \
    --type         video \
    --prompt-file  ./tmp/gen_prompt_block_XX.txt \
    --output       datas/generated_media/videos/block_XX.mp4 \
    --aspect-ratio 16:9 \
    --model        veo-3 \
    --timeout      300
```

## Completion Criteria

- `datas/script_with_media.json` successfully saved.
- All blocks have a `broll_asset` path — no empty slots remain.
- **Pipeline complete.** Hand off the `datas/` directory to the external Remotion rendering project.
