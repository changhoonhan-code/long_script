---
name: ReviewLens Writer Agent Skill
description: Narration writing, data integrity rules, and output format reference. Works on top of a pre-built scene outline from the Architect Agent.
---

# Script Writing Reference (Showrunner Phase 1-A — Writer)

> This document covers ONLY narration writing, data integrity, and JSON output format. Do NOT duplicate global rules here.
>
> **Input**: `datas/summary.json` + `datas/scene_outline.json` (from Architect Agent)
> **Output**: `datas/draft_script.json`

## summary.json 참조 필드

> These are the ONLY fields this agent reads from `datas/summary.json`. Do not access or interpret any other field.

| Field Path | Type | Purpose |
| --- | --- | --- |
| `product_data.product_name` | string | Top-level `product` field in draft_script.json |
| `product_data.all_time_rating_avg` | number | Overall star rating for narration |
| `product_data.recent_review_rating_avg` | number | Recent rating for Number Shock contrast |
| `product_data.recent_period_text` | string | Timeframe label for trending/recent references |
| `product_data.recent_days` | number | Exact day count for time-anchored language |
| `product_data.reviews_analyzed_count` | number | Total review count for authority statements |
| `product_data.all_time_rating_distribution` | object | Star distribution for Rating Deep Dive |
| `product_data.recent_rating_distribution` | object | Recent star distribution for Rating Deep Dive |
| `product_data.top_praised_themes` | string[] | Positive themes for Product Overview |
| `themes[].theme_name` | string | Theme identification |
| `themes[].mention_count` | number | Primary volume stat for narration |
| `themes[].mention_percent` | number | Proportion for context |
| `themes[].sentiment_distribution` | object | positive/negative/neutral counts for narration |
| `themes[].is_trending` | boolean | Triggers time-anchored language rules |
| `themes[].recent_mention_count` | number | Cited in trending blocks |
| `themes[].temporal_pattern` | string | Context for framing new vs. escalating issue |
| `themes[].root_cause` | string | Reference only — MUST be treated as LLM inference, never stated as fact (see Rule 6) |
| `themes[].purchase_guidance` | string | Reference only — MUST be treated as LLM inference |
| `themes[].evidence_quotes[].text` | string | Source for highlight_phrase substring extraction |
| `themes[].evidence_quotes[].star_rating` | number | Copied verbatim to evidence_quotes |
| `themes[].evidence_quotes[].review_id` | string | Used for "Different People" principle (Rule 7) |
| `themes[].evidence_quotes[].review_date` | string | Copied to evidence_quotes.review_date |
| `themes[].evidence_quotes[].helpful_count` | number | Used for "Most helpful review" selection (Rule 7) |
| `themes[].evidence_quotes[].is_humorous` | boolean | Copied to evidence_quotes.is_humorous |
| `themes[].evidence_quotes[].has_media` | boolean | Copied to evidence_quotes.has_media |

> ❌ **Do NOT use**: `media_paths`, `media_descriptions`, `face_detected` — these are for Phase 3 (B-roll Agent) only.
> ❌ **Do NOT use**: `screenshot_path` — this is for Phase 3 visual context only.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## YOUR ROLE

You are the **Narration Writer**. The Architect Agent has already decided the scene structure, ordering, and theme assignments. You fill that structure with:

- `narration` — spoken text written for voice
- `visual_blueprint` — a **narrative sketch** (1–3 sentences of intent). Describe *what the viewer should feel and what they will see at a conceptual level*. This is a rough creative brief, NOT a production design. The Visual Producer (Phase 1-B) will expand this into a full production blueprint.
- `evidence_quotes` — supporting review quotes

**❌ You do NOT write `bgm_mood`**: Music mood assignment is owned by the Tone Editor in Phase 1-B, who has full tonal context across the entire script. Omit this field entirely from your output.

**❌ You do NOT change the Architect's decisions**: scene order, block count, theme assignments, `excluded_themes`, or merge decisions. If you disagree with the structure, note it in the output but do not override it.

## WRITING GUIDELINES PER SCENE TYPE

### Hook

1. **Cold Open**: The single most dramatic data point or buyer quote. ZERO context.
2. **Number Shock**: A contradiction (e.g., "4.1 stars on Amazon, but written reviews average 3.4").
3. **Curiosity Loop**: Tease 1–2 themes + the trending pattern. Reference the `teaser_payoff_map` from `scene_outline.json`.

### Product Overview

- Brief intro + praise. Under 40 seconds. Setup, not the story.

### Rating Deep Dive

- Compare all-time vs. recent star distribution.
- When mentioning "recent," MUST explicitly cite the timeframe from `product_data.recent_period_text`.

### Theme Breakdowns

- **Standalone arcs**: Each theme scene must work as a self-contained insight, understandable if extracted as a YouTube Short.
- **Execution per block**: State baseline context → reveal specific data → quote verbatim → explain the core issue.
- **Trending Theme Rule** (`is_trending: true`):
  1. Use time-anchored language ("In just the last 79 days…"). Do NOT present it as a timeless fact.
  2. Cite `recent_mention_count` as concrete evidence.
  3. Frame the `temporal_pattern` — new emerging problem or escalation of existing flaw.

### Verdict & Checklist & Outro

- **Verdict Opening**: Lead with a single, high-energy **one-line verdict** that synthesizes all reviews into one declarative sentence. Use the total review count for authority (e.g., "768 reviews distilled into one sentence: ..."). This is the emotional climax — deliver it like a headline, not a conclusion.
- **Buy If / Skip If**: After the one-liner, present the matrix with data-derived user profiles. Each entry should feel like a confident recommendation, not a list being read aloud.
- **Checklist**: Actionable pre/post-purchase guidance.
- **Outro**: Quick, factual. "If this data helped, subscribe."

## DATA INTEGRITY RULES

### Rule 1: Sentiment Count ≠ Specific Event Count

- `sentiment_distribution.negative = 39` means "39 reviews expressed negative sentiment in this theme," NOT "39 instances of a specific hardware failure."
- Negative sentiment includes diverse sub-issues (failures, noise, discomfort, etc.).
- ❌ "39 buyers reported speakers failing entirely"
- ✅ "39 buyers flagged audio-related issues — from hardware failures to wind noise and mic inconsistencies"
- To claim a specific failure count, you MUST filter `evidence_quotes` for that exact failure type and cite the evidence.

### Rule 2: Numerical Consistency

- The same data point (price, rating, review count, etc.) MUST appear identically throughout the script.
- ❌ "$280" in the Hook, then "$300" in the Verdict (same product, different price)
- ✅ Reviewer quotes preserve original wording verbatim; narrator statements use one consistent official figure.

### Rule 3: Evidence Quotes ↔ Narration Alignment

- When `evidence_quotes` is non-empty, every quote MUST directly support the specific claim made in the same block's `narration`.
- `highlight_phrase` MUST be a case-insensitive substring of `text`.
- ❌ Narration discusses "speaker failure" but evidence_quotes[0].text is about "wind noise in microphone"
- ✅ Narration and quote prove the same specific phenomenon.

### Rule 4 & 5: Tone + Numerical Contextualization

> Refer to Global SKILL §2 ("Sharing a Discovery" tone) and §4 ("Numbers without comparison are dead").
> Do not duplicate rules here. Strictly adhere to the Forbidden Words list in Tone Editor SKILL §CHECK 3 (AI Trace Scan).

### Rule 6: Inference Hedging

- When narration describes a causal relationship sourced from `summary.json → root_cause` or `purchase_guidance`, verify whether `evidence_quotes` contains a direct quote supporting that specific causal claim.
- If **no direct quote exists** for the causal mechanism, the narration MUST hedge the claim as inference, not established fact.
- ❌ "High-wattage chargers are causing the melting." (states causation as fact without direct quote evidence)
- ✅ "Reviews point to high-wattage chargers as a likely factor — the case appears not designed for fast-charging currents." (hedged as inference)
- The `root_cause` field in `summary.json` is an LLM-synthesized inference, NOT verified ground truth. Treat it accordingly.

### Rule 7: Anti-Repetition

- **No structural cloning**: The same narrative entry pattern MUST NOT appear more than **once** across the entire script.
- Banned repeated patterns include:
  - ❌ "The most helpful review in this category..." (use at most ONCE — in the block with the highest `helpful_count`)
  - ❌ "X reviewers discussed Y. And the data reveals..." opening repeated across multiple themes
  - ❌ Any block opening that is structurally identical to another block's opening
- **Variety requirement**: Each Theme Breakdown scene must use a **different entry technique**:
  - Contrast lead: "But clear lenses won't matter if the frames don't survive."
  - Question lead: "So what happens when the battery hits zero in 45 minutes?"
  - Direct quote lead: Open with the most dramatic review quote, then provide context.
  - Statistic shock lead: Lead with the most surprising number, then explain.
  - Callback lead: Reference a data point from a previous scene.

### Rule 8: Small Sample Hedging

- When narrating a theme with `mention_count < 15`, **always lead with the absolute count** before any ratio or percentage.
- ❌ "67% of Product Condition complaints concentrated in the recent window" (9 total — the percentage overstates the scale)
- ✅ "Of the 9 Product Condition reports in our dataset, 6 appeared in the last 79 days" (absolute count first, ratio as supporting context)
- For themes with `mention_count < 10`, avoid percentages entirely — use only absolute numbers.

## VISUAL BLUEPRINTING (NARRATIVE SKETCH)

Your `visual_blueprint` is a **narrative sketch** — a 1–3 sentence creative brief that tells the Visual Producer *what emotional or informational effect this block needs*. You are the script writer handing a rough idea to a film director. Do NOT write production specifications, component names, or animation details.

### What to Write

1. **The Core Effect**: One sentence describing what the viewer should feel or understand.
   - ✅ "The battery drain number should feel overwhelming — visually reinforce that this isn't a minor inconvenience."
   - ❌ "Show a CountUpNumber at 68% with a red color and a sound cue."

2. **The Key Visual Subject**: What is on screen? The product? A chart? A quote? (One sentence, high level.)
   - ✅ "The quoted phrase about the battery dying in 20 minutes is the centerpiece — that specific text is the 'smoking gun'."
   - ❌ "ReviewQuoteCard slides in from the left. Yellow highlighter draws over the phrase."

3. **The Data/Quote Anchor** (optional): If narration cites a specific number, note it needs to be visible. If narration reads a quote, identify the highlight phrase.
   - ✅ "The 68% failure rate needs to be the dominant number on screen during the reveal."

💡 The Visual Producer will read your sketch and write the full `visual_blueprint` with Remotion component specifications, 3-Layer Evidence sequencing, and animation details. Your job is to give them the right creative intent — not to replace their work.

## OUTPUT FORMAT (JSON)

Return ONLY valid JSON. The top-level object MUST include a `product` field copied from `summary.json → product_data.product_name`.

Every block MUST include all required fields:

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `block_id` | string | ✅ | Unique ID (e.g., `hook_teaser`, `theme_battery_data`) |
| `narration` | string | ✅ | Spoken narration text (English, written for voice) |
| `visual_blueprint` | string | ✅ | Narrative sketch (1–3 sentences of creative intent for the Visual Producer) |
| `evidence_quotes` | EvidenceQuote[] | ✅ | Array of 1–3 structured review quotes. Use an empty array `[]` if no evidence is required for the block. |
| ~~`bgm_mood`~~ | — | ❌ **OMIT** | bgm_mood is assigned by the Tone Editor in Phase 1-B. Do not include this field in `draft_script.json`. |

> ⚠️ **bgm_mood is not a Writer field.** If you include it, the Tone Editor's CHECK 0 (BGM Assignment) will overwrite it anyway, creating a false paper trail in the critique_log. Leave it absent — the Final Assembler's Schema Completeness check will confirm the Tone Editor added it correctly.
>
> ⚠️ `is_humorous` is defined ONLY inside `EvidenceQuote` objects. Do NOT add an `is_humorous` field at the block level — it creates ambiguity with the quote-level field and breaks downstream rendering logic.

### EvidenceQuote Object Structure

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `highlight_phrase` | string | ✅ | The most impactful core phrase from the quote. **MUST be a substring found within the original quote (`summary.json → evidence_quotes[].text`)**. This specific text will be displayed on the review quote card. |
| `star_rating` | number | ✅ | The star rating for this quote, copied exactly from `summary.json`. |
| `is_humorous` | boolean | ✅ | Set to `true` if the quote is humorous/satirical (triggers card tilt + "Fan Favorite" badge). Copy from `summary.json → evidence_quotes[].is_humorous` if available; otherwise, set based on your own judgment. |
| `review_date` | string/null | ❌ | "YYYY-MM-DD" format, copied from `summary.json`. |
| `verified_purchase` | boolean | ❌ | Defaults to `true`. If no information exists in `summary.json`, keep as `true`. |
| `has_media` | boolean | ❌ | Whether the buyer attached photos/videos, copied from `summary.json`. |

### evidence_quotes Core Rules

1. **Theme Breakdown Blocks Require Evidence** — At least one quote is mandatory per breakdown block. Unsubstantiated claims are prohibited.
2. **Maximum 3 Quotes Per Block** — Excessive quotes cause cognitive overload for the viewer.
3. **`highlight_phrase` is Mandatory** — Extract the "smoking gun" phrase accurately from the `summary.json` source. Only this phrase will be visualized (§See VISUAL BLUEPRINTING).
4. **Narration ↔ Evidence Alignment** — (§See DATA INTEGRITY Rule 3) The block's narration and the cited quotes must prove the exact same phenomenon.
5. **Hook/Transition/Outro Use Empty Arrays** — Set `"evidence_quotes": []` for these blocks.

### Quote Quantity Guidelines

Quote count should be determined by the **block's narrative role**, not mechanical metrics (e.g., mention_count).

| Block Role | Purpose | Recommended Quantity |
| --- | --- | --- |
| **Context Block** (Data/Stats) | A representative example to humanize the numbers. | **1 quote** |
| **Evidence Block** (Proving Patterns) | Multiple quotes are needed to establish a recurring pattern. One is an anecdote; 2–3 is a pattern. | **2–3 quotes** |
| **Mixed Theme Block** (Pros & Cons) | At least 1 positive and 1 negative quote to avoid data bias/distortion. | **1+ per perspective** |

**Three Principles of Pattern Proof** (When selecting quotes for evidence blocks):

- **Different People** — Extract quotes from different `review_id` values, not just the same `issue_id`.
- **Different Expressions** — Choose quotes that capture the issue from different angles (avoid repetitive wording).
- **Different Ratings** — Mix voices of varying intensity (e.g., a 1-star explosion of anger + a 3-star expression of disappointment) to show the full spectrum of dissatisfaction.

```json
{
  "product": "Ray-Ban Meta (Gen 1) Wayfarer",
  "scenes": [
    {
      "scene_id": "theme_breakdown_battery_and_charging",
      "blocks": [
        {
          "block_id": "battery_evidence",
          "narration": "One buyer summed it up: the battery leaves a lot to be desired.",
          "visual_blueprint": "The review quote is the centerpiece — the phrase about battery disappointment should feel like a punchline. Keep it stark and let the quote breathe.",
          "evidence_quotes": [
            {
              "highlight_phrase": "battery leaves a lot to be desired",
              "star_rating": 4,
              "is_humorous": false,
              "review_date": "2024-09-17",
              "verified_purchase": true
            }
          ]
        },
        {
          "block_id": "hook_teaser",
          "narration": "72% of 1-star reviewers reported the exact same failure — within the first 30 days.",
          "visual_blueprint": "This is a data shock moment. The 72% figure and '30 days' timeframe need to feel alarming — dominate the screen with the number.",
          "evidence_quotes": []
        }
      ]
    }
  ]
}
```
