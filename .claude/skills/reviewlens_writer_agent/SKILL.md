---
name: ReviewLens Writer Agent Skill
description: Narration writing, data integrity rules, and output format reference. Works on top of a pre-built scene outline from the Architect Agent.
---

# Script Writing Reference (Showrunner Phase 1-A — Writer)

> This document covers ONLY narration writing, data integrity, and JSON output format. Do NOT duplicate global rules here.
>
> **Input**: `datas/summary_writer.json` + `datas/scene_outline.json` (from Architect Agent)
> **Output**: `datas/draft_script.json`

## summary_writer.json Reference Fields

| Field Path | Type | Purpose |
| --- | --- | --- |
| `product_data.product_name` | string | Top-level `product` field in draft_script.json |
| `product_data.all_time_rating_count` | number | Total star votes on Amazon (includes star-only ratings — the headline number buyers see) |
| `product_data.all_time_rating_avg` | number | Headline star rating displayed on Amazon product page (all star votes, including non-reviewers) |
| `product_data.recent_review_count` | number | Number of text reviews in the recent window |
| `product_data.recent_review_rating_avg` | number | Average star rating among recent text reviews only |
| `product_data.recent_period_text` | string | Timeframe label for trending/recent references |
| `product_data.recent_days` | number | Exact day count for time-anchored language |
| `product_data.reviews_analyzed_count` | number | Total review count for authority statements |
| `product_data.all_time_rating_distribution` | object | Star distribution for Rating Deep Dive |
| `product_data.recent_rating_distribution` | object | Recent star distribution for Rating Deep Dive |
| `product_data.top_praised_themes` | string[] | Positive themes for Hook praise baseline and Verdict |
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
| `themes[].evidence_quotes[].selection_reason` | string | Quote role: `"anchor"` / `"contrast"` / `"hook"` / `"supplementary"` — guides block placement |
| `themes[].evidence_quotes[].has_media` | boolean | Copied to evidence_quotes.has_media |

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## YOUR ROLE

You are the **Narration Writer**. The Architect Agent has already decided the scene structure, ordering, and theme assignments. You fill that structure with:

- `narration` — spoken text written for voice
- `visual_blueprint` — a **narrative sketch** (1–3 sentences of intent). Describe *what the viewer should feel and what they will see at a conceptual level*. This is a rough creative brief, NOT a production design. The Visual Producer (Phase 1-B) will expand this into a full production blueprint.
- `evidence_quotes` — supporting review quotes

**❌ You do NOT write `bgm_mood`**: Music mood assignment is owned by the Tone Editor in Phase 1-B, who has full tonal context across the entire script. Omit this field entirely from your output.

**❌ You do NOT change the Architect's decisions**: scene order, block count, theme assignments, `excluded_themes`, or merge decisions. If you disagree with the structure, note it in the output but do not override it.

### The Discovery Voice Rule

Every block's opening line MUST sound like the narrator is **revealing something the viewer couldn't have found alone** — not summarizing a datasheet.

The test: read the opening line aloud. Does it feel like a friend who already did the work sharing a surprising find? Or does it feel like a category listing?

- ❌ `"Camera Performance was mentioned by 251 reviewers."` (category listing — spec-reader register)
- ✅ `"251 buyers weighed in on the camera — and the split is sharper than the headline suggests."` (discovery voice — the viewer is being let into something)
- ❌ `"The battery drain theme shows 68 mentions with negative sentiment."` (data export register)
- ✅ `"Here's the pattern that keeps showing up in 1-star reviews: the battery drain isn't gradual. It's a cliff."` (discovery voice — something unexpected is being revealed)

The narrator's job is not to report that data exists. It is to give the viewer a reason to care about what the data means.

### Pacing & Word Count Guard

Every block has a `pacing_profile` assigned by the Architect in `scene_outline.json → block_pacing`. Word count targets are defined in **CLAUDE.md §7 Pacing Profiles** — reference that table for exact ranges per profile (`breathe` / `standard` / `dense`). If a block's `pacing_profile` is not specified, default to `standard`.

Keep sentences punchy regardless of profile. If you naturally exceed the upper limit, brutally cut the weakest detail.

### Speech-Delivery Optimization (TTS-Aware Writing)

This narration is spoken by a TTS voice, not read silently. Every sentence must sound natural when spoken aloud.

1. **Number pronunciation awareness**: Write numbers in the form that sounds best spoken.
   - ✅ "nearly six hundred one-star reviews" (when drama > precision)
   - ✅ "598 one-star reviews" (when precision is the point — the TTS will pronounce each digit with weight)
   - ❌ "5.98 × 10² one-star reviews" (never scientific notation)
   - For percentages, "forty-seven percent" and "47%" are both acceptable — choose based on whether the number should land as a spoken revelation (spell out) or a rapid data point (digits).

2. **Sibilance cluster avoidance**: Do not place 3+ words with dominant s/sh/ch sounds in sequence.
   - ❌ "She showcased such sharp shifting shadows" (sibilant chain — harsh in audio)
   - ✅ Rewrite to break the chain with a non-sibilant word.

3. **Breath-point architecture**: Use em-dashes (—) and periods to create natural breath points. A sentence longer than 25 words without a breath point (comma, dash, or period) will sound rushed in TTS.
   - ❌ "The battery drain issue that 82 buyers reported in the recent window affects the device during video recording and GPS tracking simultaneously."
   - ✅ "82 buyers flagged the same battery drain — it hits hardest during video recording and GPS tracking."

4. **Evocative over neutral**: The Narration Agent (Phase 2) can direct delivery but cannot rewrite flat text. Write sentences that inherently carry emotional shape.
   - ❌ "The failure rate is 14%." (flat — TTS direction can't save this)
   - ✅ "One in seven. That's the failure rate." (inherently dramatic — two short sentences with a reveal structure)

### Data Density Guard (Cognitive Load)

A single block must NOT contain a dense, unbroken string of statistics. When viewers parse audio and visuals simultaneously, rapid-fire numbers cause cognitive overload.

1. **Maximum 2 stats per sentence**: Never list 3 or more distinct data points (percentages, counts, star ratings) in rapid succession.
2. **Simplify minor details**: Smooth out overly precise fractions (e.g., use "nearly half" instead of "48.2%", "almost 600 buyers" instead of "598 buyers") UNLESS the specific exact number is critical for a climax reveal.
3. **Rely on visuals**: The `visual_blueprint` will display the exact spreadsheet data. Your narration should focus on the *meaning* of the numbers, not the raw mechanical extraction of them.

## WRITING GUIDELINES PER SCENE TYPE

### Hook

1. **Cold Open**: The most dramatic buyer quote or data point **from the specific assigned theme** dictated in the Architect's `scene_outline.json` notes for the Hook block. ZERO context. DO NOT select a quote from an unrelated or later theme (e.g., dragging a climax quote into the Hook). This is a strict "Structural Spoiler Ban" to preserve the tension arc.
2. **Curiosity Loop**: Tease 1–2 themes + the trending pattern. Reference the `teaser_payoff_map` from `scene_outline.json`.
   - Rating gap (`all_time_rating_avg` vs `recent_review_rating_avg`) may be teased in one line — do NOT explain it here. Full population-gap framing belongs in Rating Deep Dive.
   - **Specific numbers required**: All theme references MUST use exact `mention_percent` or `sentiment_distribution` ratios — never approximate. Verify the exact value in `summary_writer.json` before writing.
     - ❌ `"splits buyers almost exactly in half"` (vague approximation)
     - ✅ `"56% of camera reviews are positive — but the 44% aren't quiet about the gap"` (exact `mention_percent` × positive ratio)
3. **Product Identification (Cold Open)**: The product name MUST appear in `hook_cold_open` as a clause within the data statement — never as a standalone introduction. Viewers clicked because they know the product; the Hook's job is to reveal what they don't know.
   - ❌ "You all know the [product]." / "Today we're looking at..." (cliché opener — zero analytical value)
   - ✅ "[N] buyers reviewed the [product] — and what I found doesn't match the product page."
4. **Praise Baseline (Curiosity Loop)**: `hook_curiosity_loop` MUST establish the headline positive signal before pivoting to tension. This replaces the old Product Overview's praise function.
   - Pattern: "[all_time_rating_avg] stars, [all_time_rating_count] ratings — the headline looks solid." → immediate pivot: "But [contradiction/gap]."
5. **No Spec Listing**: Price, resolution, connectivity specs — anything the product page states is forbidden. The audience already knows. Setup is the premise of the analysis, not the identity of the product.

### Rating Deep Dive

**Step 0: Compute the gap** — `gap = all_time_rating_avg − recent_review_rating_avg` (signed value)

The gap determines which framing to use. Choose exactly one scenario below.

---

#### Scenario A — Large Gap (gap ≥ 0.4 stars): The Population Story

The headline rating and recent reviews tell genuinely different stories. This is the most common scenario and the most interesting to explain.

- **Lead-in**: Frame the two populations first. The gap is the central mystery to resolve.
  - `"Amazon shows X stars — that's N total ratings, including every buyer who only clicked a star without writing a word. I read the ones who wrote. N recent reviews. Their average: Y stars."`
  - Then explain why: `"That gap isn't a decline. The headline rating pools silent satisfied buyers and motivated reviewers together — motivated reviewers trend negative. The question is: how negative?"`
- **Block 1 (Headline Distribution)**: Apply Rule 9 — shape + one outlier + significance. Do NOT enumerate all five star counts.
  - Label: "This is what Amazon's headline shows — all-time ratings including star-only votes."
  - Narrate the dominant shape, then the surprising outlier count.
- **Block 2 (Recent Review Distribution)**: Apply Rule 9. Contrast the shape against Block 1.
  - Label: "`recent_review_count` text reviews written during `recent_period_text`."
  - Frame the shift: how does the recent distribution's shape differ from the headline?
- **`is_trending` signal**:
  - ANY theme `is_trending: true` → note "specific patterns are accelerating in this window"
  - ALL themes `is_trending: false` → `"These patterns aren't new. The headline has always masked what reviewers actually report."`
- **MUST NOT** use "declined", "dropped", "fell", or "deteriorated" — these imply a temporal change within the same population.

---

#### Scenario B — Small Gap (0 ≤ gap < 0.4 stars): The Convergence Signal

The two populations broadly agree. This is actually a rare, positive credibility signal worth noting.

- **Lead-in**: Frame the convergence as the discovery, not a non-story.
  - `"Here's something you don't often see. Amazon's headline shows X stars across N total ratings — including buyers who never wrote a review. The N text reviewers? Y stars. The populations converge."`
  - Then explain what that convergence means: `"When motivated reviewers — the ones who took time to write — agree with the silent majority, it's a credibility signal. The headline rating isn't inflated."`
- **Block 1 and Block 2**: Same as Scenario A — apply Rule 9, but the emotional register is validation, not revelation.
- **`is_trending` signal**: Same logic as Scenario A.
- **Do NOT** manufacture a gap story when the gap is small. The convergence IS the story.

---

#### Scenario C — Inverted Gap (gap < 0 stars, i.e., recent_avg > all_time_avg): The Improvement Signal

Recent reviewers are more satisfied than the historical average. Something has changed — either product quality improved, or an early defect cohort is aging out.

- **Lead-in**: Frame the inversion as the unexpected discovery.
  - `"The recent data moves in the other direction. Amazon's all-time average sits at X stars — but the N most recent reviewers average Y stars. The motivated-to-write population is actually more positive than the headline."`
  - Then frame the context: `"Whether that's an improvement or a sampling quirk — the recent pattern is worth examining."`
- **Block 1 and Block 2**: Apply Rule 9. The visual contrast is reversed — recent distribution should look better than the headline.
- **`is_trending` signal**:
  - If any theme `is_trending: true` with positive temporal direction → this may explain the improvement. Connect them.
  - If ALL themes `is_trending: false` → hedge: `"The recent distribution is better, but without a clear trending pattern, we can't attribute it to a specific change."`
- **Hedge appropriately**: Use inference language ("appears to", "the data suggests") unless a specific `is_trending` theme provides direct causal evidence.

---

**Shared rules (all scenarios)**:

- **Recent window methodology**: MUST explain the methodology AND state the day count — "Amazon's recent window is the period containing the last 100 five-star reviews — `recent_days` days in this case." Do NOT read out the specific start/end date range — dates go into `visual_blueprint` for subtitle/lower-third display.
  - ❌ "...in this case, 79 days: October 31 to January 18, 2026." (날짜 범위 읊기 금지)
  - ✅ "Amazon's recent window is the period containing the last 100 five-star reviews — 79 days in this case. 232 people wrote reviews in that window. Their average: 3.4 stars." (방법론 + 일수 유지, 날짜만 제거)
- **Population labels**: MUST label each number with its population: "X total ratings" vs. "Y recent reviews."
- **Do NOT conflate populations**: The headline distribution (all ratings) and recent distribution (text reviews) come from different populations.

### Theme Breakdowns

- **Teaser Payoff Rule**: Check the `teaser_payoff_map` from the Architect's outline. If the current scene is listed as the `resolved_in` target for a teaser, you MUST begin the first block's narration with an explicit callback to that teaser (e.g., "Earlier we mentioned the 79-day spike pattern... Here is the cause."). Do not let the tease go unresolved.
- **Standalone arcs**: Each theme scene must work as a self-contained insight, understandable if extracted as a YouTube Short.
- **Execution per block**: State baseline context → reveal specific data → quote verbatim → explain the core issue.
- **Mixed/Positive Theme Balance Rule**: For themes where the **positive ratio** (`sentiment_distribution.positive / mention_count`) **>= 0.30** (30%):
  1. The **first block** in that theme scene MUST lead with genuine positive findings — what the product does well, with positive `evidence_quotes`.
  2. The **second block** addresses the negative pattern or limitations.
  3. A theme with ~50/50 positive/negative is a **contested feature**, not a failed one. Frame it as contested.
  4. Themes with positive ratio below 30% may lead directly with the negative pattern.
- **Trending Theme Rule** (`is_trending: true`):
  1. Use time-anchored language ("In just the last 79 days…"). Do NOT present it as a timeless fact.
  2. Cite `recent_mention_count` as concrete evidence.
  3. Frame the `temporal_pattern` — new emerging problem or escalation of existing flaw.
- **Secondary Limitation Compression Rule**: If a block's primary subject is a usage restriction (not a failure), and that restriction is clearly lower severity than other themes in the same video, do NOT give it a standalone block. Compress it to 1–2 sentences within an adjacent block and frame it as "other limits."
  - ❌ Standalone block for a minor operational constraint when the same video covers a safety-level defect
  - ✅ "Beyond that, there are other limits worth knowing — [1 sentence]. Test these inside the return window."
- **Personal Preference Exclusion Rule**: Fit/comfort/ergonomic themes are dominated by individual physiological variance. Reviewer disagreement reflects physical diversity, not a definable product defect — claim-to-data impact is weak. If assigned a standalone block:
  - Compress narration to a single breathe-profile block maximum.
  - Anchor with the binary framing: "This works for your body or it doesn't — there's no adjustment path."
  - If word budget is tight, strip the block entirely and move the insight to the Verdict's "Skip If" criteria.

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

- When narration describes a causal relationship sourced from `summary_writer.json → root_cause` or `purchase_guidance`, verify whether `evidence_quotes` contains a direct quote supporting that specific causal claim.
- If **no direct quote exists** for the causal mechanism, the narration MUST hedge the claim as inference, not established fact.
- ❌ "High-wattage chargers are causing the melting." (states causation as fact without direct quote evidence)
- ✅ "Reviews point to high-wattage chargers as a likely factor — the case appears not designed for fast-charging currents." (hedged as inference)
- The `root_cause` field in `summary_writer.json` is an LLM-synthesized inference, NOT verified ground truth. Treat it accordingly.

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
- **Exit Transition Rule**: Blocks must end with resonance, not preview:
  - ❌ "And the case is the subject of the next data point." (telegraphing)
  - ❌ "Which brings us to..." / "That leads to..." / "The next pattern reveals..."
  - ✅ End with the current block's implication: "For buyers using these outdoors, that's not a variance. That's a different device."
  - ✅ End with an open question: "The question is whether the design can survive the stress it was built to carry."
  - The NEXT block's opening creates the bridge — the current block should not do the next block's job.

### Rule 8: Small Sample Hedging

- When narrating a theme with `mention_count < 15`, **always lead with the absolute count** before any ratio or percentage.
- ❌ "67% of Product Condition complaints concentrated in the recent window" (9 total — the percentage overstates the scale)
- ✅ "Of the 9 Product Condition reports in our dataset, 6 appeared in the last 79 days" (absolute count first, ratio as supporting context)
- For themes with `mention_count < 10`, avoid percentages entirely — use only absolute numbers.

### Rule 9: Chart-Backed Data — Visual Owns Counts, Narration Owns Shape

When a block's visual layer is rendering a distribution chart or multi-value table, the narration MUST NOT enumerate every value. The visual already shows precise counts — reading them aloud creates mechanical pacing and a listener arithmetic trap.

**Narration owns three things only:**

1. **Shape** — the overall pattern in plain language: "polarized", "heavily front-loaded", "J-curve with a long tail"
2. **Significance** — what this pattern means compared to a baseline: "that 1-star share is double the category average"
3. **One outlier** — the single most surprising count (spoken for emotional impact, not completeness)

**Exception**: The single most extreme outlier count CAN be spoken if it delivers emotional impact — but only ONE, not all five.

- ❌ `"2,866 five-stars. 427 fours. 256 threes. 128 twos. And 598 ones."` (mechanical enumeration — visual already shows this)
- ✅ `"The distribution is polarized. The top end is commanding — nearly 3,000 five-star ratings. But that one-star tail at 14%? Double what you'd expect."` (shape + one key outlier + significance)

**Applies to**: Rating Deep Dive Block 1 and Block 2, and any theme block whose visual_blueprint includes a chart or quantitative breakdown.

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

## OUTPUT FORMAT (JSON)

Return ONLY valid JSON. The top-level root object MUST include these global fields to prevent data loss in downstream phases:

1. `"product"`: copied from `summary_writer.json → product_data.product_name`
2. `"excluded_themes"`: passed through exactly as received from Architect's `scene_outline.json`
3. `"teaser_payoff_map"`: passed through exactly as received from Architect's `scene_outline.json`

Every block MUST include all required fields:

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `block_id` | string | ✅ | Unique ID (e.g., `hook_teaser`, `theme_battery_data`) |
| `narration` | string | ✅ | Spoken narration text (English, written for voice) |
| `visual_blueprint` | string | ✅ | Narrative sketch (1–3 sentences of creative intent for the Visual Producer) |
| `pacing_profile` | string | ✅ | Copied from Architect's `scene_outline.json → block_pacing`. One of: `breathe`, `standard`, `dense` |
| `evidence_quotes` | EvidenceQuote[] | ✅ | Array of 0–5 structured review quotes (see Quote Selection Guidelines below). Use an empty array `[]` if no evidence is required for the block. |
| ~~`bgm_mood`~~ | — | ❌ **OMIT** | bgm_mood is assigned by the Tone Editor in Phase 1-B. Do not include this field in `draft_script.json`. |

> ⚠️ **bgm_mood is not a Writer field.** If you include it, the Tone Editor's CHECK 0 (BGM Assignment) will overwrite it anyway, creating a false paper trail in the critique_log. Leave it absent — the Final Assembler's Schema Completeness check will confirm the Tone Editor added it correctly.
>
> ⚠️ `is_humorous` is defined ONLY inside `EvidenceQuote` objects. Do NOT add an `is_humorous` field at the block level — it creates ambiguity with the quote-level field and breaks downstream rendering logic.

### EvidenceQuote Object Structure

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `review_id` | string | ✅ | Unique Amazon review identifier. Copy exactly from `summary_writer.json → themes[].evidence_quotes[].review_id`. Required for traceability and "Different People" verification. |
| `highlight_phrase` | string | ✅ | The most impactful core phrase from the quote. **MUST be a substring found within the original quote (`summary_writer.json → evidence_quotes[].text`)**. This specific text will be displayed on the review quote card. |
| `star_rating` | number | ✅ | The star rating for this quote, copied exactly from `summary_writer.json`. |
| `is_humorous` | boolean | ✅ | Set to `true` if the quote is humorous/satirical (triggers card tilt + "Fan Favorite" badge). Copy from `summary_writer.json → evidence_quotes[].is_humorous` if available; otherwise, set based on your own judgment. |
| `review_date` | string/null | ❌ | "YYYY-MM-DD" format, copied from `summary_writer.json`. |
| `has_media` | boolean | ❌ | Whether the buyer attached photos/videos, copied from `summary_writer.json`. |

> **Note**: `verified_purchase` has been removed from the schema. All reviews in the pipeline are verified purchases — the field was universally `true` and added no information.

### evidence_quotes Core Rules

1. **Theme Breakdown Blocks Require Evidence** — At least one quote is mandatory per breakdown block. Unsubstantiated claims are prohibited.
2. **Maximum 5 Quotes Per Block** (practical ceiling: 3 in most blocks) — Excessive quotes cause cognitive overload for the viewer.
3. **`highlight_phrase` is Mandatory** — Extract the "smoking gun" phrase accurately from the `summary_writer.json` source. Only this phrase will be visualized (§See VISUAL BLUEPRINTING).
4. **Narration ↔ Evidence Alignment** — (§See DATA INTEGRITY Rule 3) The block's narration and the cited quotes must prove the exact same phenomenon.
5. **Hook/Transition/Outro Use Empty Arrays** — Set `"evidence_quotes": []` for these blocks. (Even if you hardcode a quote into the `narration` text for these blocks, it MUST strictly belong to the assigned theme in the Architect's notes).
6. **Structural Spoiler Ban** — Do NOT drag a quote from a later assigned theme into an earlier block just because it is highly dramatic or has a high `helpful_count`. Quotes must stay within their Architect-assigned scene.

### Quote Selection Guidelines (Role-Based)

Each quote in `summary_writer.json` carries a `selection_reason` tag assigned by the data bridge. Use these roles to determine **placement and purpose** within the block:

| `selection_reason` | Role | How to Use |
| --- | --- | --- |
| `"anchor"` | Community-validated core evidence (highest helpful count) | Lead with this quote — it establishes credibility. Best for data/stats blocks. |
| `"contrast"` | Opposite sentiment to anchor, vivid detail | Use to create tension or show the other side. Essential for mixed-theme blocks (pros & cons). |
| `"hook"` | Naturally humorous or ironic | Place as a punchline or memorable closer. If present, use it — it's pre-validated as genuinely funny. |
| `"supplementary"` | Additional user context (different environment/failure mode) | Use only if the block needs depth beyond anchor + contrast. Often best in evidence-heavy blocks. |

### Quote Quantity by Block Role

| Block Role | Purpose | Recommended Selection |
| --- | --- | --- |
| **Context Block** (Data/Stats) | A representative example to humanize the numbers. | **anchor only** (1 quote) |
| **Evidence Block** (Proving Patterns) | Multiple quotes establish a recurring pattern. One is an anecdote; 2–3 is a pattern. | **anchor + contrast** (+ hook if available) |
| **Mixed Theme Block** (Pros & Cons) | Both perspectives needed to avoid data bias/distortion. | **anchor + contrast** (mandatory — they are guaranteed to have opposite sentiment) |

> **Note**: Not all quotes from `summary_writer.json` need to be used. The Writer selects from the available pool based on block needs. A theme with 5 available quotes may only use 2-3 across its blocks.

**Four Principles of Pattern Proof** (When selecting quotes for evidence blocks):

- **Merged Theme Distribution** — If the Architect assigned multiple themes to this scene (`assigned_themes` has 2+ items), you MUST select quotes evenly across those sub-themes. Do not pull all evidence from just one sub-theme.
- **Different People** — Extract quotes from different `review_id` values, not just the same `issue_id`.
- **Different Expressions** — Choose quotes that capture the issue from different angles (avoid repetitive wording).
- **Different Ratings** — Mix voices of varying intensity (e.g., a 1-star explosion of anger + a 3-star expression of disappointment) to show the full spectrum of dissatisfaction.

```json
{
  "product": "Ray-Ban Meta (Gen 1) Wayfarer",
  "excluded_themes": [
    {
      "theme_name": "Packaging",
      "mention_count": 12,
      "exclusion_reason": "Low volume, not trending"
    }
  ],
  "teaser_payoff_map": {
    "hook_curiosity_loop": {
      "teaser": "79-day spike pattern",
      "resolved_in": "theme_product_condition_trending",
      "distance_scenes": 2
    }
  },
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
              "review_id": "R3SBWNTNP7D0D3",
              "highlight_phrase": "battery leaves a lot to be desired",
              "star_rating": 4,
              "is_humorous": false,
              "review_date": "2024-09-17"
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
