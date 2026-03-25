# CLAUDE.md — ReviewLens Long Script Pipeline

> 🚨 **THIS IS THE ABSOLUTE HIGHEST-LEVEL AUTHORITY FOR THIS PROJECT.**
> All skills, commands, and agents MUST comply with the rules defined in this file.
> In any conflict between this file and any SKILL.md or command file, **this file wins.**

## Project Identity

ReviewLens is an AI showrunner pipeline that analyzes Amazon review data to automatically produce **narration scripts, audio, and B-roll asset packages** for data-driven product review videos.

This project **does not render video.** The terminal output is `datas/script_with_media.json` + audio + assets, which are handed off to an external Remotion project for final rendering.

```
[one_product/] → Phase 0 → Phase 1 → Phase 2 → Phase 3 → [datas/] → (external) Remotion → MP4
  Raw Data      Ingest    Scripting  Narration  Asset Map   Package
```

---

## Quick Start

```bash
# Full pipeline (Phase 0 → 3)
/generate_review_video

# Individual phases
/phase0_data          # Data ingestion
/phase1_write         # Draft script (Architect → Writer)
/phase1_review        # Script review (Validator → Tone → Visual → Assembler) — MUST be a new session
/phase2_narration     # TTS narration + word timestamps
/phase3_broll         # B-roll mapping + AI media generation
```

---

## Output Rules (Absolute)

> Applies to **all commands and skills**:
>
> - **Pipeline artifacts only** go to `datas/` (e.g., `script_output.json`, `narration_audio/manifest.json`)
> - **Root directory protection**: `long_script/` root contains only Python scripts, config files, and project docs
> - **No report files**: audit checklists, completion summaries, and critique logs are printed to conversation only — never saved to disk
>
> Commands default to these rules unless they explicitly override them.

---

## Directory Structure

```
long_script/
├── one_product/                 # Raw input (user-configured)
│   ├── product.json             # Product metadata
│   ├── cleaned_reviews.csv      # Preprocessed reviews (required columns: review_id, comment)
│   ├── movies/                  # B-roll candidate videos
│   └── photos/                  # B-roll candidate photos
│
├── datas/                       # Pipeline artifacts (auto-generated)
│   ├── theme_analysis.json      # Phase 0 — ABSA sentiment analysis
│   ├── media_index.json         # Phase 0 — Media vision index
│   ├── mapped_data.json         # Phase 0 — Consolidated data
│   ├── summary.json             # Phase 0 — Product summary
│   ├── scene_outline.json       # Phase 1-A — Scene structure
│   ├── draft_script.json        # Phase 1-A — Writer draft
│   ├── script_output.json       # Phase 1-B — Reviewed final script
│   ├── narration_audio/         # Phase 2 — TTS audio
│   │   ├── manifest.json        # Per-block audio paths + durations
│   │   └── *.wav
│   ├── word_timestamps.json     # Phase 2 — Word-level timestamps
│   ├── final_script_with_narration.json  # Phase 2 — Script merged with timestamps
│   ├── script_with_media.json   # Phase 3 — Final deliverable
│   └── generated_media/         # Phase 3 — AI-generated media
│
├── tools/                       # Python CLI tools
│   ├── config.py                # Shared config (model IDs, paths, constants)
│   └── ...
├── tmp/                         # Temp files (TTS prompts, etc.)
├── .gitignore
├── requirements.txt
└── .claude/                     # Agent skills + commands
    ├── skills/
    └── commands/
```

---

## Phase Pipeline

| Phase | Description | Completion Marker | Command |
| ----- | ----------- | ----------------- | ------- |
| 0 | Data ingestion (ABSA + media indexing + consolidation) | `datas/mapped_data.json` | `/phase0_data` |
| 1-A | Architect scene design + Writer draft | `datas/draft_script.json` | `/phase1_write` |
| 1-B | 4-agent relay review (**new session required**) | `datas/script_output.json` | `/phase1_review` |
| 2 | TTS narration + word-level timestamps | `datas/narration_audio/manifest.json` | `/phase2_narration` |
| 3 | B-roll mapping + AI media generation | `datas/script_with_media.json` (no empty slots) | `/phase3_broll` |

---

## CLI Tools

### Phase 0 — Data Ingestion

| Tool | Command | Purpose |
| ---- | ------- | ------- |
| `absa.py` | `python tools/absa.py --input-dir one_product/ --output-dir datas/` | Aspect-Based Sentiment Analysis on reviews |
| `media_indexer.py` | `python tools/media_indexer.py --input-dir one_product/ --output-dir datas/` | Gemini Vision analysis + indexing of videos/photos |
| `data_bridge.py` | `python tools/data_bridge.py --input-dir one_product/ --output-dir datas/` | Consolidate analysis results into unified JSON + summary |
| `filter_data.py` | `python tools/filter_data.py --input <csv> --theme <name> --top_n 15 --output <path>` | Helper: filter reviews by specific theme |
| `check_quotes.py` | `python tools/check_quotes.py` | Helper: diagnose quote quality in summary.json |

### Phase 2 — Narration

| Tool | Command | Purpose |
| ---- | ------- | ------- |
| `tts_synthesize.py` | `python tools/tts_synthesize.py --prompt-file <txt> --system-file <txt> --output <wav>` | Gemini TTS API call, produces WAV |
| `word_align.py` | `python tools/word_align.py --audio-dir <dir> --manifest <json> --script <json> --output <json>` | Gemini STT word-level timestamp alignment |

### Phase 3 — B-roll

| Tool | Command | Purpose |
| ---- | ------- | ------- |
| `broll_mapper.py` | `python tools/broll_mapper.py --script <json> --media-dir datas/ --theme-analysis <json> --output <json>` | Auto-map existing media to script blocks |
| `gen_media.py` | `python tools/gen_media.py --type image\|video --prompt-file <txt> --output <path>` | Imagen/Veo AI media generation |

### Automation Runners

| Tool | Purpose |
| ---- | ------- |
| `run_full_pipeline.py` | Phase 2 (TTS + alignment) → Phase 3-1 (B-roll mapping) automated |
| `runner_phase2_tts.py` | Phase 2 standalone automation (direct import) |

---

## Data Contracts

### Manifest (`datas/narration_audio/manifest.json`)

Standard schema shared by all manifest producers and consumers:

```jsonc
{
  "<block_id>": {
    "audio_path": "datas/narration_audio/<block_id>.wav",
    "actual_duration_sec": 4.235,       // MUST be this key name — not "duration_sec"
    "word_timestamps": [...]            // Merged by word_align
  }
}
```

> **Critical**: The key MUST be `actual_duration_sec`. Used by `tts_synthesize.py`, `runner_phase2_tts.py`, `run_full_pipeline.py`, and `word_align.py`. Using `duration_sec` causes word_align to read 0.

### Script Block (Common Block Schema)

```jsonc
{
  // Phase 1 fields (core):
  "block_id": "hook_cold_open",
  "narration": "...",
  "visual_blueprint": "...",
  "bgm_mood": "Tense",              // Bright | Dark | Tense | Neutral | Triumphant | Silence — ASSIGNED by Tone Editor (Phase 1-B), NOT by Writer
  "visual_complexity": "low",        // low | medium | high (added by Visual Producer)
  "evidence_quotes": [
    {
      "highlight_phrase": "...",      // MUST be a case-insensitive substring of the original review
      "star_rating": 4,
      "is_humorous": false,           // ONLY exists here — never at block level
      "review_date": "2024-09-17",   // nullable
      "verified_purchase": true,
      "has_media": false
    }
  ],

  // Phase 2 fields (added after narration):
  "narration_audio": {
    "path": "narration_audio/<block_id>.wav",
    "actual_duration_sec": 4.235,
    "format": "wav"
  },
  "duration_sec": 4.735,            // actual + padding
  "absolute_start_sec": 12.500,     // Cumulative timeline position
  "absolute_end_sec": 17.235,

  // Phase 3 fields (added after B-roll mapping):
  "broll_asset": { "type": "video", "filepath": "...", ... }
}
```

---

## Agent Architecture

The pipeline uses a multi-agent relay. Each agent **modifies only its owned fields** and must not touch others.

| Agent | Skill | Owns | Must Not Touch |
| ----- | ----- | ---- | -------------- |
| **Architect** | `reviewlens_architect_agent/` | Scene structure, block count, theme assignment | All content fields (narration, visual, etc.) |
| **Writer** | `reviewlens_writer_agent/` | narration, visual_blueprint (narrative sketch only), evidence_quotes | Architect's structural decisions, bgm_mood |
| **Data Validator** | `reviewlens_data_validator/` | Numbers in narration, evidence_quotes metadata | Tone, visual, bgm, scene order |
| **Tone Editor** | `reviewlens_tone_editor/` | bgm_mood (primary assignment), narration tone/phrasing, is_humorous | visual_blueprint, evidence_quotes, numbers |
| **Visual Producer** | `reviewlens_visual_producer/` | visual_blueprint (expand sketch → full production blueprint), visual_complexity | narration, evidence_quotes, bgm_mood |
| **Narration Agent** | `reviewlens_narration_agent/` | TTS prompts (Director's Notes) | Script content |
| **B-roll Agent** | `reviewlens_broll_agent/` | broll_asset mapping, AI generation prompts | Narration, script structure |

---

## Brand & Content Rules

> ⚠️ **These rules are ABSOLUTE and apply to every agent, skill, and command in the pipeline without exception.** All sub-agents (Architect, Writer, Tone Editor, Data Validator, Visual Producer, Narration, B-roll) MUST strictly adhere to these principles. Sub-agent SKILLs define *how* to execute; this section defines *what* is non-negotiable.

---

### §0 — THE ABSOLUTE CORE VALUE: English-Speaking Global Audience

- **Target Demographic**: This project is built exclusively for the **Global English-speaking YouTube audience (US, UK, CA, AU, and beyond)**.
- **Cultural Context**: Every script, joke, idiom, UI text, and voice cadence MUST be natively aligned with **Western internet culture and English YouTube consumption habits**. Any deviation into non-native phrasing, awkward translation-isms, or culturally misaligned humor is a **critical failure** — not a style preference.
- **Language**: All narration, subtitles, on-screen text, and UI labels in **English only**. Zero exceptions.

---

### §1 — Channel Identity & Competitive Edge

- **Persona**: *"The Data Investigator"* — your smart, analytical friend who already did all the homework. Approachable but strictly factual.
- **Core Motto**: *"The data speaks, I deliver."* The viewer judges; we provide the evidence.
- **Competitive Weapon**: We do NOT provide generic spec reading or single-user subjective opinions. We deliver **exhaustive pattern analysis from thousands of verified reviews** — hidden signals that no individual buyer could find alone.
- **Tone**: "Cold Data, Warm Editing" — The narration is rational and documentary-like; the editing rhythm and sound design carry the emotional weight.
- **"Sharing a Discovery" Voice**: Narration MUST sound like revealing something the viewer couldn't have found on their own.
  - ✅ *"We read all 1,232 reviews, and an interesting pattern emerged."*
  - ❌ *"Many reviews complain about..."*

---

### §2 — Absolute Prohibitions

#### No Brand Attacks

Never declare "This product is bad." Always reframe: *"This product is not suited for this specific type of user."*

#### No Artificial Hype

- No YouTube memes, slang, forced Crisis → Resolution story arcs, or excitement inflation.
- AI Voice (Gemini TTS, voice: Kore) must maintain a cold, rational, documentary tone.

#### No Amazon Branding

Amazon logo, "Amazon Ember" font, and exact Amazon Orange (`#FF9900`) are **legally and stylistically forbidden**.

#### Banned Word Categories (Zero Tolerance — enforced by Tone Editor SKILL §CHECK 3)

| Category | Banned Examples |
| -------- | --------------- |
| **Lazy Transitions** | "Moving on to", "Next", "Next up", "Furthermore", "Moreover", "Additionally", "In conclusion", "To sum up", "Lastly", "Finally" |
| **AI Hype / Corporate Jargon** | "Game-changer", "Revolutionary", "Crucial", "Vital", "Imperative", "Delve", "Dive deep", "Navigating", "Testament", "Unveil", "Shed light on", "Ultimately" |
| **Vague Quantifiers** | "Many users", "Some buyers", "A lot of", "Several", "A few", "Most people" → **always use specific numbers**: "154 buyers", "68 reviewers" |
| **Emotional Filler** | "It's important to note", "It's worth mentioning", "Needless to say", "At the end of the day", "Picture this", "Imagine", "When it comes to", "In the realm of" |
| **Courtroom Drama** | "Crime scene", "Damning evidence", "Indictment", "Prosecution", "Case dismissed", "Evidence room" → This is a product review, not a criminal trial |

---

### §3 — The 3-Layer Evidence System (Core Differentiation)

Every major insight MUST be backed by all three layers to build unshakeable viewer trust:

| Layer | Weight | Rule |
| ----- | ------ | ---- |
| **Data Layer** | ~40% | Statistics + comparison baseline. **Numbers without context are dead** — always pair with a baseline (e.g., "Category average is 5%, but this product is 24%") |
| **Text Evidence Layer** | ~30% | Verified Purchase review quotes with `highlight_phrase` animations proving the pattern |
| **Visual Evidence Layer** | ~25% | Authentic buyer-uploaded photos inside card frames (full-screen is forbidden; card frame + shadow required) |
| **Bridge** | ~5% | `VisualReset` — 0.5s screen clear between segments |

---

### §4 — Data Integrity Rules

1. `sentiment_distribution.negative` ≠ specific event count — it is a broad negative sentiment aggregate
2. The same data point (price, rating, review count) MUST use identical numbers throughout the entire script
3. `evidence_quotes` must directly support the specific claim in the same block's narration
4. `highlight_phrase` must be a case-insensitive substring of the original review text
5. `root_cause` is LLM inference — express as speculation, not fact (hedging required: "likely", "appears to", "reviews suggest")
6. `mention_count < 15`: lead with absolute count, ratio as supplement / `< 10`: no percentages at all
7. Anti-Repetition: never reuse the same narrative entry pattern across blocks

---

### §5 — Visual & Sound Directing Rhythm

#### The 3-Step Information Reveal (Mandatory Order)

Every data point must appear in this exact sequence:

1. **Context (2–3s)**: Establish the baseline on screen (e.g., "Category average is 5%")
2. **Reveal (1–2s)**: Product's actual data + `CountUpNumber` + Signature Sound Cue
3. **Hold (1–2s)**: Number stays visible — never rush past data. Let the contrast land.

#### Editing Rhythm — Standalone Block Logic

- Each block delivers **one complete, self-contained insight** (~90 seconds)
- A 12-minute video = 7–8 distinct insight blocks
- Every block MUST be independently understandable (enables extraction as YouTube Shorts / mid-form clips)

#### Sound Design — The AI Emotional Anchor

Since AI TTS has limited emotional range, **music and SFX must carry the emotional weight**:

| Element | Rule |
| ------- | ---- |
| **BGM Style** | Minimal electronic or ambient. Clean, slightly futuristic "Data Investigator" aesthetic |
| **BGM Dynamics** | Low energy during context → High energy during data reveals → **BGM Drop (Sudden Silence)** during critical review quotes |
| **SFX Identity** | Strict signature sound language — viewers must recognize data events by sound alone. Recurring SFX for: number appearance, graph animation, review card pop-ups |

#### Reference DNA (Editing Benchmark)

| Channel | Technique to Emulate |
| ------- | -------------------- |
| **Vox** | Precise narration-to-visual synchronization; sophisticated highlighter effects timed to exact narration timestamp |
| **Wendover** | Data labels anchored directly to chart objects (never floating); thematic bridges connecting segments |
| **Kurzgesagt** | Progressive build-up of visual elements; stagger animations ≥15-frame intervals; strict color consistency |

---

### §6 — UI Architecture (Amazon-Inspired, NOT Cloned)

- **E-Commerce Aesthetic**: Borrow familiar patterns — Review Cards, Rating Bars, Verified badges, Helpful counters — as primary design tokens. Viewers instantly recognize these layouts.
- **Legal Safety**: NEVER use official Amazon logo, "Amazon Ember" font, or `#FF9900` (Amazon Orange).

#### Strict 4-Color Semantic Palette (all agents must respect)

| Color | Semantic Meaning | Use For |
| ----- | ---------------- | ------- |
| 🟢 **Green** | Positive Performance | Safe points, high ratings, praise highlights |
| 🔴 **Red** | Negative / Critical Warning | Failure data, critical flaws, warning callouts |
| 🔵 **Blue** | Foundational Information | Baseline context, broad statistics, product overview |
| ⚫ **Gray** | Neutral / Structural | Supporting data, UI scaffolding, secondary elements |

---

### §7 — Scene Structure

| # | Scene | Purpose |
| - | ----- | ------- |
| 1 | Hook | Cold Open → Number Shock → Curiosity Loop (3 blocks) |
| 2 | Product Overview | Brief intro + praise baseline (1–2 blocks) |
| 3 | Rating Deep Dive | Overall vs. recent rating distribution (2 blocks) |
| 4–N | Theme Breakdown | Data-driven insights per theme (1–3 blocks each) |
| N+1 | Verdict | Buy If / Skip If + Checklist + Outro (3 blocks) |

### §8 — Runtime Budget

- **Total blocks**: 20–22 target (hard limit: 24)
- **Theme scenes**: 5–7 target (hard limit: 8)
- **Teaser → Payoff**: must resolve within 3 scenes

### §9 — B-roll Priority (Strict Fallback Order)

1. Existing video (`one_product/movies/`) — keyword/LLM match
2. Photo montage (`one_product/photos/`) — Ken Burns effect inside card frame
3. AI-generated (`gen_media.py`) — only when no existing assets match

---

## Coding Conventions

### Python Tools

- **Python 3.10+**, async/await pattern
- **Shared config**: `tools/config.py` centralizes model IDs, path constants, TTS/concurrency params (`from config import MODELS, PROJ_ROOT, DATAS_DIR`)
- **Pydantic** models for structured LLM response parsing
- **Progress logs** → stderr (`print(..., file=sys.stderr)`)
- **Machine-parseable results** → stdout (JSON)
- **Retries**: max 3 with exponential backoff (`config.MAX_RETRIES`, `config.RETRY_BASE_DELAY`)
- **Concurrency**: `asyncio.Semaphore` limits Gemini API parallelism (`config.MAX_CONCURRENT`)
- **Path resolution**: use `config.py` constants — `PROJ_ROOT`, `DATAS_DIR`, `TOOLS_DIR`, `TMP_DIR`

### Gemini API Models

| Purpose | Model ID |
| ------- | -------- |
| Review analysis / data processing | `gemini-3.1-flash-lite-preview` |
| TTS narration synthesis | `gemini-2.5-pro-preview-tts` |
| STT word alignment | `gemini-3.1-flash-lite-preview` |
| Image generation | `gemini-3.1-flash-image-preview` |
| Video generation | `veo-3.1-generate-preview` |

### TTS Narration (Phase 2)

- **Output format**: 24kHz / 16-bit PCM / mono WAV
- **4-Element Framework**: Audio Profile + Scene (fixed, `--system-file`) + Director's Notes (macro, 1-2 lines) + Inline-Directed Transcript (variable, `--prompt-file`)
- `--system-file` is written once per session; `--prompt-file` is written per block
- Director's Notes: archetype + tone (max 2 lines). Per-sentence directions are inline in Transcript.

---

## Key Pitfalls

1. **Phase 1-B requires a new session**: running `/phase1_write` and `/phase1_review` in the same conversation causes confirmation bias
2. **Manifest key is `actual_duration_sec`**: using `duration_sec` causes word_align to read duration as 0
3. **`is_humorous` is quote-level only**: adding it at block level breaks rendering logic
4. **No full-screen photos**: all photos must be displayed inside a card frame (rounded corners + shadow)
5. **Phase 3 completion gate**: `script_with_media.json` must have `broll_asset` populated in **every** block (empty slot = incomplete)
6. **No naked numbers**: "4.1 stars" alone is forbidden — always compare against a baseline (e.g., category average)
7. **Veo video generation via gen_media.py**: SDK limitations may produce dummy files — always validate output file integrity

---

## Environment

- **Platform**: Windows 11
- **Shell**: bash
- **API**: Google Gemini SDK (`google-genai`)
- **Dependencies**: pandas, pydantic, google-genai, asyncio
