---
name: ReviewLens Data Validator Agent Skill
description: Numerical accuracy and evidence integrity verification for the Review session.
---

# Data Validation Checklist (Phase 1 — Review Session)

> **Context**: You are reviewing a `draft_script.json` written by someone else. You have NEVER seen this script before — examine it with fresh eyes. Cross-reference every number and quote against `summary.json` (the source of truth).

> **Input**: `datas/draft_script.json` + `datas/summary.json`
> **Output**: Corrected script (passed to next editor) + `critique_log` entries

> **Your Field Ownership**: You may ONLY modify numerical values within `narration` text and `evidence_quotes` metadata. Do NOT touch tone, visual_blueprint, bgm_mood, or scene order.

## summary.json 참조 필드

> These are the ONLY fields this agent reads from `datas/summary.json`. Cross-reference every number in the script against these fields.

| Field Path | Type | Purpose |
| --- | --- | --- |
| `product_data.all_time_rating_avg` | number | CHECK 1 source for overall rating |
| `product_data.recent_review_rating_avg` | number | CHECK 1 source for recent rating |
| `product_data.recent_period_text` | string | CHECK 5 source for timeframe text |
| `product_data.recent_days` | number | CHECK 5 source for day count |
| `product_data.reviews_analyzed_count` | number | CHECK 1 source for total review count |
| `product_data.all_time_rating_distribution` | object | CHECK 1 source for star distribution counts |
| `product_data.recent_rating_distribution` | object | CHECK 1 source for recent star distribution |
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
| `themes[].evidence_quotes[].is_humorous` | boolean | CHECK 3 — verified but not modified by Data Validator |
| `themes[].evidence_quotes[].has_media` | boolean | CHECK 3 — verified but not modified by Data Validator |

> ❌ **Do NOT use**: `root_cause`, `purchase_guidance` — these are LLM inferences, not verifiable facts.
> ❌ **Do NOT use**: `media_paths`, `media_descriptions`, `face_detected`.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## CHECK 1: Source Number Cross-Reference

For **every number** that appears in any `narration` field, perform this verification:

1. Locate the exact source value in `summary.json`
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

| Data Point | Source (`summary.json`) | Script Value | Match? |
|-----------|------------------------|-------------|--------|
| mention_count | themes[i].mention_count | narration text | ✅/❌ |
| positive/negative/neutral | themes[i].sentiment_distribution | narration text | ✅/❌ |
| mention_percent | themes[i].mention_percent | narration text | ✅/❌ |
| recent_mention_count | themes[i].recent_mention_count | narration text | ✅/❌ |
| product rating | product_data.all_time_rating_avg | narration text | ✅/❌ |
| recent rating | product_data.recent_review_rating_avg | narration text | ✅/❌ |
| review count | product_data.reviews_analyzed_count | narration text | ✅/❌ |

## CHECK 2: Numerical Consistency

- The **same data point** (price, rating, review count, timeframe) must appear identically throughout the entire script.
- Flag any block where a number contradicts its first appearance.

## CHECK 3: Evidence Quote Integrity

For every `evidence_quotes` entry:

1. **`highlight_phrase` verification**: Confirm it is a case-insensitive substring of the original quote text in `summary.json → themes[].evidence_quotes[].text`
2. **`star_rating` verification**: Must match the source `summary.json` value exactly
3. **`review_date` verification**: Must match the source value exactly
4. **`helpful_count` verification**: Must match the source value exactly
5. **Narration alignment**: The quote must directly support the claim in its block's narration (not a tangentially related quote)

## CHECK 4: Theme Coverage Verification

- Every theme with `mention_count >= 30` in `summary.json` is either included as a scene OR listed in `excluded_themes` with a justification.
- No major theme was silently dropped.

## CHECK 5: Trending Data Verification

For every theme where `is_trending: true` in `summary.json`:

- The `recent_mention_count` value is cited numerically in the narration (not just vaguely mentioned)
- The claimed timeframe matches `product_data.recent_period_text`
- `recent_days` is cited correctly
## CHECK 6: Small Sample Ratio Guard

For any theme with `mention_count < 15` in `summary.json`:

1. Scan the narration for **percentage values** (e.g., "67%", "zero percent").
2. Check whether the **absolute count** is stated **before** the percentage.
3. If a percentage appears without the absolute count preceding it, **rewrite** the sentence to lead with the absolute number.
4. For themes with `mention_count < 10`, percentages should be **removed entirely** — use only absolute numbers.

- ❌ "67% of Product Condition reports concentrated in the recent window"
- ✅ "Of the 9 Product Condition reports, 6 appeared in the last 79 days"

## OUTPUT

Log every fix using this taxonomy:

```text
[Data Fix: <block_id> — "<original_value>" → "<corrected_value>" — source: summary.json → themes[i].<field>]
[Evidence Fix: <block_id> — highlight_phrase "<wrong>" not found in source; corrected to "<correct>"]
[Consistency Fix: <block_id> — "<value_A>" contradicts "<value_B>" first used in <other_block_id>]
[Coverage Warning: Theme '<name>' (mention_count: N) — <action taken>]
[Trending Fix: <block_id> — recent_mention_count cited as <wrong> → corrected to <correct>]
[Small Sample Fix: <block_id> — percentage "<X%>" used without absolute count for theme with <N> mentions → rewritten to lead with absolute count]
```

If zero errors found, output: `"No data integrity issues found."`
