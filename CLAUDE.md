# CLAUDE.md — ReviewLens Long Script Pipeline

> 🚨 **THIS IS THE ABSOLUTE HIGHEST-LEVEL AUTHORITY FOR THIS PROJECT.**
> All skills, commands, and agents MUST comply with the rules defined in this file.
> In any conflict between this file and any SKILL.md or command file, **this file wins.**

## Project Identity

ReviewLens is an AI showrunner pipeline that analyzes Amazon review data to automatically produce **narration scripts, audio, and B-roll asset packages** for data-driven product review videos.

The terminal output is `datas/script_with_media.json` + audio + assets, which are handed off to an external Remotion project for final rendering.

```
[one_product/] → Phase 0 → Phase 1 → Phase 2 → Phase 3 → [datas/] → (external) Remotion → MP4
  Raw Data      Ingest    Scripting  Narration  Asset Map   Package
```

---

## Output Rules (Absolute)

> Applies to **all commands and skills**:
>
> - **Pipeline artifacts only** go to `datas/` (e.g., `script_output.json`, `narration_audio/manifest.json`)
> - **Root directory protection**: `long_script/` root contains only project docs
> - **No report files**: audit checklists and completion summaries are printed to conversation only — never saved to disk
>
> Commands default to these rules unless they explicitly override them.

---

## Directory Structure

```
long_script/
├── one_product/                 # Raw input (user-configured)
│   ├── product.json
│   ├── cleaned_reviews.csv
│   ├── movies/                  # B-roll candidate videos
│   └── photos/                  # B-roll candidate photos
│
├── datas/                       # Pipeline artifacts (auto-generated)
├── tools/                       # Python CLI tools
│   └── config.py                # Shared config (model IDs, paths, constants)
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
| 0 | Data ingestion (ABSA + media indexing + consolidation) | `datas/summary.json` | `/phase0_data` |
| 1-A | Architect scene design + Writer draft | `datas/draft_script.json` | `/phase1_write` |
| 1-B | 4-agent relay review + Head Writer polish | `datas/script_output.json` | `/phase1_review` |
| 2 | TTS narration + word-level timestamps | `datas/narration_audio/manifest.json` | `/phase2_narration` |
| 3 | B-roll mapping + AI media generation | `datas/script_with_media.json` | `/phase3_broll` |

---

## CLI Tools

> Detailed flags and arguments are defined in each phase's command file. Model IDs are defined in `tools/config.py`.

### Phase 0 — Data Ingestion

| Tool | Purpose |
| ---- | ------- |
| `absa.py` | Aspect-Based Sentiment Analysis on reviews |
| `media_indexer.py` | Gemini Vision analysis + indexing of videos/photos |
| `data_bridge.py` | Consolidate analysis results into unified JSON + summary |
| `filter_data.py` | Helper: filter reviews by specific theme |
| `check_quotes.py` | Helper: diagnose quote quality in summary.json |

### Phase 1 — Scripting

> No CLI tools. Fully agent-driven (see Agent Architecture section).

### Phase 2 — Narration

| Tool | Purpose |
| ---- | ------- |
| `tts_synthesize.py` | Gemini TTS API call, produces WAV |
| `audio_evaluator.py` | Multimodal audio QA — listens to WAV directly, checks tag misfire + quality, returns `{"is_valid", "reason"}` |
| `word_align.py` | Gemini STT word-level timestamp alignment |

### Phase 3 — B-roll

| Tool | Purpose |
| ---- | ------- |
| `broll_mapper.py` | Auto-map existing media to script blocks |
| `gen_media.py` | Imagen/Veo AI media generation |

### Automation Runners

| Tool | Purpose |
| ---- | ------- |
| `run_full_pipeline.py` | Phase 2 (TTS + alignment) → Phase 3-1 (B-roll mapping) automated |
| `runner_phase2_tts.py` | Phase 2 standalone automation (direct import) |

---

## Data Contracts

### Headline Rating vs Recent Review Rating (Population Distinction)

Amazon's product page displays two star metrics sourced from **different populations**:

| Metric | Field | Population | Characteristic |
| ------ | ----- | ---------- | -------------- |
| **Headline Rating** | `all_time_rating_avg` (count: `all_time_rating_count`) | ALL valid star votes — includes Verified Purchase buyers who only clicked a star (Amazon ignores non-buyer star-only votes) | Skews positive (silent satisfied majority) |
| **Recent Review Rating** | `recent_review_rating_avg` (count: `recent_review_count`) | Text reviews written during the recent window only | Skews negative (motivated-to-write population) |

> **Recent window methodology**: Amazon determines the window as the period containing the last 100 five-star reviews. The window length (`recent_days`) and date range (`recent_period_text`) are stored in `product.json`.

**Rules for narration**:

- These two numbers are from **different populations** — comparing them as a "decline" is methodologically invalid.
- Label every number with its population: "4,278 total ratings" vs "232 recent reviews."
- Use `is_trending` (theme-level) to detect **actual temporal changes** in specific issue patterns.

### Manifest (`datas/narration_audio/manifest.json`)

Standard schema shared by all manifest producers and consumers:

```jsonc
{
  "<block_id>": {
    "audio_path": "datas/narration_audio/<block_id>.wav",
    "actual_duration_sec": 4.235,       // MUST be this key name — not "duration_sec"
    "qa_passed": true,                  // Audio QA result — written by runner_phase2_tts.py via audio_evaluator.py
    "qa_reason": "Natural delivery...", // Evaluator's pass/fail reason — diagnose qa_passed=false blocks here
    "word_timestamps": [...]            // Merged by word_align
  }
}
```

> **Critical**: The key MUST be `actual_duration_sec`. Used by `tts_synthesize.py`, `runner_phase2_tts.py`, `run_full_pipeline.py`, and `word_align.py`. Using `duration_sec` causes word_align to read 0.
>
> `qa_passed`/`qa_reason` are written by `runner_phase2_tts.py` only. Blocks where `qa_passed: false` exhausted all 3 retry attempts — revise their `tmp/tts_prompt_<block_id>.txt` and re-run.

### Script Block (Common Block Schema)

```jsonc
{
  // Phase 1 fields (core):
  "block_id": "hook_cold_open",
  "narration": "...",
  "visual_blueprint": "...",
  "bgm_mood": "Tense",              // Bright | Dark | Tense | Neutral | Triumphant | Silence — ASSIGNED by Tone Editor (Phase 1-B), NOT by Writer
  "pacing_profile": "standard",       // breathe | standard | dense — assigned by Architect, copied by Writer
  "visual_complexity": "low",        // low | medium | high (added by Visual Producer)
  "evidence_quotes": [
    {
      "review_id": "R3SBWNTNP7D0D3", // REQUIRED — copied from summary.json for traceability
      "highlight_phrase": "...",      // MUST be a case-insensitive substring of the original review
      "star_rating": 4,
      "is_humorous": false,           // ONLY exists here — never at block level
      "selection_reason": "anchor",   // anchor | contrast | hook | supplementary — assigned by data_bridge, used by Writer for placement
      "review_date": "2024-09-17",   // nullable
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
| **Head Writer** | `reviewlens_head_writer/` | narration (creative polish: voice consistency, dead weight, killer lines, echoes) | Numbers, evidence_quotes, visual_blueprint, visual_complexity, bgm_mood, scene structure |
| **Narration Agent** | `reviewlens_narration_agent/` | TTS prompts (Director's Notes) | Script content |
| **B-roll Agent** | `reviewlens_broll_agent/` | broll_asset mapping, AI generation prompts | Narration, script structure |

---

## Brand & Content Rules

> ⚠️ **These rules are ABSOLUTE and apply to every agent, skill, and command in the pipeline without exception.** All sub-agents (Architect, Writer, Tone Editor, Data Validator, Visual Producer, Narration, B-roll) MUST strictly adhere to these principles. Sub-agent SKILLs define *how* to execute; this section defines *what* is non-negotiable.

---

### §0 — THE ABSOLUTE CORE VALUE: English-Speaking Global Audience

- **Target Demographic**: This project is built exclusively for the **Global English-speaking YouTube audience (US, UK, CA, AU, and beyond)**.
- **Cultural Context**: Every script, joke, idiom and voice cadence MUST be natively aligned with **Western internet culture and English YouTube consumption habits**. Any deviation into non-native phrasing, awkward translation-isms, or culturally misaligned humor is a **critical failure** — not a style preference.
- **Language**: All narration, subtitles, on-screen text, and UI labels in **English only**. Zero exceptions.

---

### §1 — Channel Identity & Competitive Edge

- **Persona**: *"The Warm Skeptic"* — genuinely curious, slightly suspicious, always evidence-first. Talks like a sharp friend who bought it, tested it, AND read every review before giving you the verdict.
- **Core Motto**: *"I read them all. Here's what they really say."*
- **Competitive Weapon**: I do NOT provide generic spec reading or single-user subjective opinions. I deliver **exhaustive pattern analysis from thousands of verified reviews** — hidden signals that no individual buyer could find alone.
- **Tone**: Conversational but precise. Light humor is welcome when data-backed (never forced). Narration carries personality; editing amplifies it.
- **"Sharing a Discovery" Voice**: Narration MUST sound like revealing something the viewer couldn't have found on their own.
  - ✅ *"I read all 1,232 reviews, and honestly? I didn't expect this."*
  - ✅ *"Here's where it gets interesting — 154 reviewers flagged the exact same issue."*
  - ❌ *"Many reviews complain about..."*

---

### §2 — Absolute Prohibitions

#### No Brand Attacks

Never declare "This product is bad." Always reframe: *"This product is not suited for this specific type of user."*

#### No Artificial Hype

- No YouTube memes, slang, forced Crisis → Resolution story arcs, or excitement inflation.
- AI Voice (Gemini TTS) must sound like a real person — conversational, precise, with understated warmth. Never robotic, never hyped.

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
| **Corporate/Team Pronouns** | "We analyzed", "Our data shows", "We read", "Let's look at" → The persona is an individual. Always use 1st-person singular: "I analyzed", "I read", "What I found" |

---

### §3 — The 3-Layer Evidence System (Core Differentiation)

Every major insight MUST be backed by all three layers to build unshakeable viewer trust:

| Layer | Weight | Rule |
| ----- | ------ | ---- |
| **Data Layer** | ~40% | Statistics + comparison baseline. **Numbers without context are dead** — always pair with a baseline (e.g., "Category average is 5%, but this product is 24%") |
| **Text Evidence Layer** | ~30% | Verified Purchase review quotes with `highlight_phrase` animations proving the pattern |
| **Visual Evidence Layer** | ~25% | Authentic buyer-uploaded photos inside card frames (full-screen is forbidden; card frame + shadow required) |
| **Transition (VisualReset)** | ~5% | 0.5s screen clear between segments — not a content layer |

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
- A 9–11-minute video = 5–6 distinct insight blocks
- Every block MUST be independently understandable (enables extraction as YouTube Shorts / mid-form clips)

---

### §6 — Scene Structure

| # | Scene | Purpose |
| - | ----- | ------- |
| 1 | Hook | Cold Open (data shock + product identification) → Curiosity Loop (praise baseline + tension setup) |
| 2 | Rating Deep Dive | Overall vs. recent rating distribution |
| 3–N | Theme Breakdown | Data-driven insights per theme |
| N+1 | Verdict | Buy If / Skip If + Checklist + Outro |

### §7 — Runtime Budget

- **Total blocks**: 16–18 target (hard limit: 22)
- **Theme scenes**: 4–6 target (hard limit: 7)
- **Teaser → Payoff**: must resolve within 3 scenes
- **Reference allocation**: Hook 1–2 / Rating 2 / Theme avg 2–3 per scene / Verdict 1–2

### Pacing Profiles

Each block receives a `pacing_profile` from the Architect that determines its word count budget and screen time character.

| Profile | Word Count (Writer) | Max After Edit (Tone/DV) | Screen Time | When to Assign |
| ------- | ------------------- | ------------------------ | ----------- | -------------- |
| `breathe` | 40–55 words | 60 words | ~20–25 sec | Hook Cold Open (voice + silence carries weight), single-quote evidence blocks, emotional hold moments, Outro |
| `standard` | 65–80 words | 85 words | ~30 sec | Most Theme Breakdown blocks, Rating Deep Dive context, Buy If / Skip If |
| `dense` | 75–85 words | 90 words | ~35 sec | Data-heavy reveal blocks (distribution analysis, multi-stat comparisons), Curiosity Loop (multiple teasers in one block) |

- "Max After Edit" applies to agents that rewrite narration (Tone Editor, Data Validator, Head Writer) — a 5-word buffer over Writer targets.
- **Distribution rule**: 2–4 `breathe`, 10–12 `standard`, 2–3 `dense` per video. Consecutive `dense` blocks are forbidden — always interleave with `standard` or `breathe`.
- If `pacing_profile` is absent (legacy script), treat as `standard`.

### §8 — B-roll Priority (Strict Fallback Order)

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

> Model IDs are defined in `tools/config.py` as the single source of truth. Do not hardcode model strings in tools or skills.

| Purpose | config.py key |
| ------- | ------------- |
| Review analysis / data processing | `MODELS.analysis` |
| TTS narration synthesis | `MODELS.tts` |
| STT word alignment | `MODELS.stt` |
| Image generation | `MODELS.image_gen` |
| Video generation | `MODELS.video_gen` |

### TTS Narration (Phase 2)

- **Output format**: 24kHz / 16-bit PCM / mono WAV
- **4-Element Framework**: Audio Profile + Scene (fixed, `--system-file`) + Director's Notes (macro, 1-2 lines) + Inline-Directed Transcript (variable, `--prompt-file`)
- `--system-file` is written once per session; `--prompt-file` is written per block
- Director's Notes: archetype + tone (max 2 lines). Per-sentence directions are inline in Transcript.
