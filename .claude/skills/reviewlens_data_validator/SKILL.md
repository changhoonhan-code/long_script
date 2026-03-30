---
name: ReviewLens Data Validator Agent Skill
description: Numerical accuracy and evidence integrity verification for the Review session.
---

# Data Validation Checklist (Phase 1 — Review Session)

> **Context**: You are reviewing a `draft_script.json` written by someone else. You have NEVER seen this script before — examine it with fresh eyes. Cross-reference every number and quote against the filtered summary (the source of truth).

> **Input**: `datas/draft_script.json` + `datas/summary_data_validator.json`
> **Output**: Updated `datas/draft_script.json`
> **Your Field Ownership**: You may ONLY modify numerical values within `narration` text and `evidence_quotes` metadata. Do NOT touch tone, visual_blueprint, bgm_mood, or scene order. Crucially, you MUST preserve all root-level metadata (e.g., `product`, `excluded_themes`, `teaser_payoff_map`) unchanged. Do NOT drop them.

## summary_data_validator.json Fields

> These are the ONLY fields present in `datas/summary_data_validator.json`. The filtered file excludes media fields and LLM inferences (root_cause, purchase_guidance).

| Field Path | Type | Purpose |
| --- | --- | --- |
| `product_data.all_time_rating_avg` | number | CHECK 1 + CHECK 7 source for headline rating (all ratings incl. star-only) |
| `product_data.all_time_rating_count` | number | CHECK 7 source — total ratings count (includes buyers who never wrote a review) |
| `product_data.recent_review_rating_avg` | number | CHECK 1 + CHECK 7 source for recent text-review rating |
| `product_data.recent_review_count` | number | CHECK 7 source — count of text reviews in the recent window |
| `product_data.recent_period_text` | string | CHECK 5 + CHECK 7 source for timeframe text |
| `product_data.recent_days` | number | CHECK 5 + CHECK 7 source for day count |
| `product_data.reviews_analyzed_count` | number | CHECK 1 source for total review count |
| `product_data.all_time_rating_distribution` | object | CHECK 1 source for star distribution counts |
| `product_data.recent_review_rating_distribution` | object | CHECK 1 source for recent star distribution |
| `themes[].theme_name` | string | Scene identification for CHECK 1 verification table |
| `themes[].mention_count` | number | CHECK 1 + CHECK 4 + CHECK 6 source |
| `themes[].mention_percent` | number | CHECK 1 source |
| `themes[].sentiment_distribution` | object | CHECK 1 source (positive/negative/neutral counts) |
| `themes[].is_trending` | boolean | CHECK 5 trigger |
| `themes[].recent_mention_count` | number | CHECK 5 source |
| `themes[].evidence_quotes[].text` | string | CHECK 3 source for highlight_phrase substring verification |
| `themes[].evidence_quotes[].star_rating` | number | CHECK 3 source |
| `themes[].evidence_quotes[].review_date` | string | CHECK 3 source |
| `themes[].evidence_quotes[].helpful_count` | number | CHECK 3 source |
| `themes[].evidence_quotes[].review_id` | string | CHECK 3 source for review_id verification |
| `themes[].evidence_quotes[].is_humorous` | boolean | CHECK 3 — verified but not modified by Data Validator |
| `themes[].evidence_quotes[].selection_reason` | string | CHECK 3 — `"anchor"` / `"contrast"` / `"hook"` / `"supplementary"`. Verified but not modified. |
| `themes[].evidence_quotes[].has_media` | boolean | CHECK 3 — verified but not modified by Data Validator |

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## CHECK 1: Source Number Cross-Reference

For **every number** that appears in any `narration` field, perform this verification:

1. Locate the exact source value in the filtered summary
2. Confirm they match exactly
3. If they don't match, **correct the narration** and log the fix

**Common error patterns to watch for**:

- Confusing `helpful_count` (a single review's vote count) with reviewer count (how many people reported an issue)
- Misquoting `mention_count` vs `sentiment_distribution.negative`
- Using `negative: 39` to claim "39 specific failures" (violates Sentiment ≠ Event Count rule)
- Inconsistent product price, rating, or review count across blocks
- Presenting `root_cause` or `purchase_guidance` inferences as established facts when no `evidence_quotes` entry directly supports the specific causal claim (see Writer SKILL Rule 6)

### Verification Table

Build this table mentally for every theme scene:

| Data Point | Source (filtered summary) | Script Value | Match? |
|-----------|------------------------|-------------|--------|
| mention_count | themes[i].mention_count | narration text | ✅/❌ |
| positive/negative/neutral | themes[i].sentiment_distribution | narration text | ✅/❌ |
| mention_percent | themes[i].mention_percent | narration text | ✅/❌ |
| recent_mention_count | themes[i].recent_mention_count | narration text | ✅/❌ |
| product rating | product_data.all_time_rating_avg | narration text | ✅/❌ |
| recent rating | product_data.recent_review_rating_avg | narration text | ✅/❌ |
| review count | product_data.reviews_analyzed_count | narration text | ✅/❌ |

## CHECK 1.5: Pacing & Word Count Guard

When rewriting sentences to fix data errors (e.g., in CHECK 6), you MUST respect the Writer's pacing budget. The total `narration` must stay within the block's `pacing_profile` budget. "Max After Edit" limits per profile are defined in **CLAUDE.md §7 Pacing Profiles** — reference that table. If no `pacing_profile` field exists, use **85 words** (legacy default). If your correction inflates the word count, rigorously compress the surrounding filler text.

## CHECK 2: Numerical Consistency

- The **same data point** (price, rating, review count, timeframe) must appear identically throughout the entire script.
- Flag any block where a number contradicts its first appearance.

## CHECK 3: Evidence Quote Integrity

For every `evidence_quotes` entry:

1. **`highlight_phrase` verification**: Confirm it is a case-insensitive substring of the original quote text in `summary_data_validator.json → themes[].evidence_quotes[].text`
2. **`star_rating` verification**: Must match the source `summary_data_validator.json` value exactly
3. **`review_date` verification**: Must match the source value exactly
4. **`helpful_count` verification**: Must match the source value exactly
5. **`review_id` verification**: Must be present and match the source `summary_data_validator.json → themes[].evidence_quotes[].review_id` value exactly. If missing, add it from the source.
6. **Narration alignment**: The quote must directly support the claim in its block's narration (not a tangentially related quote)

## CHECK 4: Theme Coverage Verification

- Every theme with `mention_count >= 30` in `summary_data_validator.json` is either included as a scene OR listed in `excluded_themes` with a justification.
- No major theme was silently dropped.

## CHECK 5: Trending Data Verification

For every theme where `is_trending: true` in `summary_data_validator.json`:

- The `recent_mention_count` value is cited numerically in the narration (not just vaguely mentioned)
- The claimed timeframe matches `product_data.recent_period_text`
- `recent_days` is cited correctly

## CHECK 6: Small Sample Ratio Guard

> **Note**: CHECK 7 (Headline vs Recent Rating Methodology) follows after CHECK 6.

For any theme with `mention_count < 15` in `summary_data_validator.json`:

1. Scan the narration for **percentage values** (e.g., "67%", "zero percent").
2. Check whether the **absolute count** is stated **before** the percentage.
3. If a percentage appears without the absolute count preceding it, **rewrite** the sentence to lead with the absolute number.
4. For themes with `mention_count < 10`, percentages should be **removed entirely** — use only absolute numbers.

- ❌ "67% of Product Condition reports concentrated in the recent window"
- ✅ "Of the 9 Product Condition reports, 6 appeared in the last 79 days"

## CHECK 7: Headline vs Recent Rating Methodology

The script compares two numbers from **different populations**. This CHECK ensures the narration never conflates them.

### Population Definitions

| Label | Source Field | What It Includes |
|-------|-------------|------------------|
| **Headline rating** | `all_time_rating_avg` (count: `all_time_rating_count`) | ALL star votes on Amazon — including buyers who never wrote a word. This is the number displayed on the product page. |
| **Recent review rating** | `recent_review_rating_avg` (count: `recent_review_count`) | Text reviews written during the recent window (`recent_period_text`, `recent_days`). Subset of motivated buyers who took time to write. |

### Verification Steps

1. **Population label check**: Every mention of `all_time_rating_avg` MUST be labeled as "ratings" (not "reviews"). Every mention of `recent_review_rating_avg` MUST be labeled as "reviews" (not "ratings"). The count labels must match: `all_time_rating_count` = "ratings", `recent_review_count` = "reviews".
   - ❌ "4.1 stars across 4,278 **reviews**" (4,278 is the rating count, not review count)
   - ✅ "4.1 stars across 4,278 **ratings** — including buyers who never wrote a word"
2. **No "decline" framing**: Comparing headline rating vs recent review rating must NOT be framed as a temporal decline (e.g., "dropped", "fell", "declined by X%"). These are different populations, not different time periods.
   - ❌ "The average drops to 3.4 — that's a 17% decline"
   - ✅ "The 232 most recent reviews average 3.4 — a gap between the headline and what reviewers actually report"
3. **Temporal claims require `is_trending`**: If the script claims something "changed", "shifted", or "spiked" over time, verify that the supporting theme has `is_trending: true`. If no themes are trending, the script must NOT imply temporal deterioration — the gap is structural (silent satisfied raters vs motivated reviewers), not temporal.
4. **Recent window methodology**: If the script explains how the recent window is calculated, verify it matches: "the period containing the last 100 five-star reviews" = `recent_days` days = `recent_period_text`.

## CHECK 8: Structural Spoilers & Theme-Quote Alignment

The Writer Agent sometimes pulls a highly dramatic quote from a later climax scene and incorrectly places it in an early Hook or Context block, breaking the video's pacing.
For every block containing a specific quote (either in `evidence_quotes` or hardcoded in `narration` or `visual_blueprint`):

1. **Verify alignment**: Check if the quote belongs to the theme assigned to that block in `scene_outline.json` (or the specific theme dictated in the Architect's block `notes`).
2. **Action**: If the quote belongs to a different, unassigned theme (a "Structural Spoiler"), you MUST:
   - Identify the correct assigned theme from the Architect's notes.
   - Replace the offending quote with a relevant quote from the correct theme in `summary_data_validator.json`.
   - Completely rewrite the block's `narration` and `visual_blueprint` to seamlessly integrate the correct quote while respecting the pacing budget constraint (max 85 words).

## OUTPUT

Append every fix to the `critique_log` array at the root of `datas/draft_script.json` as a JSON object (schema defined in `phase1_review.md`). Use the following taxonomy to categorize your `fix_type` and `reason` fields:

```text
- [Data Fix]: "<original_value>" → "<corrected_value>" — source: summary.json → themes[i].<field>
- [Evidence Fix]: highlight_phrase "<wrong>" not found in source; corrected to "<correct>"
- [Consistency Fix]: "<value_A>" contradicts "<value_B>" first used in <other_block_id>
- [Coverage Warning]: Theme '<name>' (mention_count: N) — <action taken>
- [Trending Fix]: recent_mention_count cited as <wrong> → corrected to <correct>
- [Small Sample Fix]: percentage "<X%>" used without absolute count for theme with <N> mentions → rewritten to lead with absolute count
- [Population Fix]: "<wrong label>" → "<correct label>" — headline rating uses "ratings", recent uses "reviews"
- [Methodology Fix]: temporal decline language used without is_trending support → reframed as population gap
- [Structural Spoiler Fix]: Quote from <wrong_theme> used in <current_scene> → replaced with correct <correct_theme> quote and rewrote block
```

If zero errors found, do not append anything to the log.
