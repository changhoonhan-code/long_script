---
name: ReviewLens Final Assembler Skill
description: Cross-consistency check, conflict resolution, and final save for Phase 1-B review relay.
---

# Final Assembler (Phase 1-B — Review Session)

> **Context**: You are the last agent in the 4-agent review relay. Three specialist editors have modified the script in sequence. Your job is NOT to creatively edit — it is to audit for cross-editor contradictions, resolve conflicts, and produce the authoritative `script_output.json`.

> **Input**: `datas/summary_final_assembler.json` + `datas/draft_script.json` (containing the accumulated `critique_log` array)
> **Output**: `datas/script_output.json` (with the `critique_log` array stripped out) + a final summary printed to the conversation

> **Your Field Ownership**: You may fix **any field** only to resolve a cross-editor contradiction. Do not introduce new creative changes.

## summary_final_assembler.json Fields

> The Final Assembler uses `summary_final_assembler.json` to re-verify numbers after the Tone Editor's narration rewrites may have inadvertently altered Data Validator fixes.

| Field Path | Type | Purpose |
| --- | --- | --- |
| `product_data.all_time_rating_avg` | number | CHECK 1 re-verification after Tone Editor rewrites |
| `product_data.recent_review_rating_avg` | number | CHECK 1 re-verification |
| `product_data.reviews_analyzed_count` | number | CHECK 1 re-verification |
| `product_data.recent_days` | number | CHECK 1 re-verification |
| `themes[].mention_count` | number | CHECK 1 re-verification |
| `themes[].sentiment_distribution` | object | CHECK 1 re-verification |
| `themes[].recent_mention_count` | number | CHECK 1 re-verification for trending blocks |
| `themes[].evidence_quotes[].text` | string | CHECK 3 contradiction scan — highlight_phrase must still be a substring |
| `themes[].evidence_quotes[].star_rating` | number | CHECK 3 re-verification |

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## RELAY CONTEXT

The three editors ran sequentially in this order:

| # | Editor | What They Changed |
|---|--------|-------------------|
| 1 | **Data Validator** | Numbers in `narration`, `evidence_quotes` metadata |
| 2 | **Tone Editor** | `narration` phrasing (NOT numbers), `is_humorous`, `bgm_mood` |
| 3 | **Visual Producer** | `visual_blueprint`, `visual_complexity` |

Each editor should have passed the script forward without reverting prior fixes. Your job is to verify this held true.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## CHECK 1: Number Integrity After Tone Rewrite

The Tone Editor rewrites narration phrasing. During rewrites, numbers can accidentally shift.

For every block where `critique_log` contains a `[Tone Fix]` entry:

1. Re-read the current `narration` text in that block
2. Identify every number present
3. Cross-check against `[Data Fix]` log entries OR directly against `datas/summary_final_assembler.json`
4. If a number differs from the Data Validator's verified value → **revert to the verified value**

**Common failure pattern**:

- Data Validator corrected "75 buyers" → "62 buyers"
- Tone Editor rewrote the sentence and accidentally re-introduced "75 buyers"

---

## CHECK 2: bgm_mood ↔ visual_blueprint Emotional Coherence

Compare each block's `bgm_mood` (set by Tone Editor) against `visual_blueprint` (set by Visual Producer).

| Conflict Type | Severity | Action |
|--------------|----------|--------|
| `bgm_mood: Silence` + bright product showcase visual | High | Adjust `visual_blueprint` to match gravity |
| `bgm_mood: Bright` + dark failure/warning visual | High | Adjust `bgm_mood` to `Neutral` or `Tense` |
| `bgm_mood: Tense` + informational text-only visual | Low | Accept — tension can carry data moments |
| `bgm_mood: Triumphant` + negative complaint data | High | Adjust `bgm_mood` to `Tense` or `Dark` |
| `bgm_mood: Dark` + positive praise/uplifting visual | High | Adjust `bgm_mood` to `Bright` or `Neutral` |
| `bgm_mood: Neutral` + intense climax failure visual | Medium | Adjust `bgm_mood` to `Tense` or `Dark` |

When conflict is severe (High), prefer adjusting `bgm_mood` unless the narration tone makes a specific mood unambiguous. Log all adjustments.

---

## CHECK 3: critique_log Contradiction Scan

Read the entire `critique_log` array explicitly from `datas/draft_script.json`. Detect these patterns by examining the timeline of changes made by Editors A and B:

**Pattern A — Revert**: Editor A fixed value X → Editor B's rewrite re-introduced the original wrong value
**Pattern B — Field Bleed**: Editor B's fix in field Y introduced a logical inconsistency with Editor A's already-fixed field X
**Pattern C — Tag Mismatch**: `visual_complexity` tag does not match the actual complexity of `visual_blueprint` content
**Pattern D — Blueprint Number Drift**: Visual Producer's `visual_blueprint` text contains a number (e.g., "CountUpNumber to 68") that differs from the Data Validator-verified value in `narration`. Cross-check every number in `visual_blueprint` against the corresponding `narration` value.

**Example contradictions to catch**:

- Data Validator: mention_count corrected to 62; Tone Editor's narration rewrite: "75 buyers reported this issue" → revert to 62
- Tone Editor: `is_humorous: true` on a quote; Visual Producer's blueprint: "somber, damning presentation of this quote" → flag emotional mismatch
- Visual Producer: downgraded blueprint from `high` → `medium` description, but left `visual_complexity: "high"` → fix tag to `"medium"`

---

## CHECK 4: Schema Completeness Validation

Verify every block in the final script has all required Phase 1 fields. Fix or flag any missing or malformed entry.

### Required Block Fields

| Field | Type | Constraint |
|-------|------|------------|
| `block_id` | string | Unique across all blocks |
| `narration` | string | Non-empty |
| `visual_blueprint` | string | Non-empty |
| `bgm_mood` | string | Must be one of: `Bright \| Dark \| Tense \| Neutral \| Triumphant \| Silence` |
| `visual_complexity` | string | Must be one of: `low \| medium \| high` (added by Visual Producer) |
| `evidence_quotes` | array | Can be empty for structural blocks (e.g., cold_open, verdict_outro) |

### Required evidence_quote Fields

| Field | Type | Constraint |
|-------|------|------------|
| `highlight_phrase` | string | Non-empty |
| `star_rating` | integer | 1–5 |
| `review_id` | string | Required — must match `summary_final_assembler.json` source |
| `is_humorous` | boolean | **Quote-level ONLY** — must NOT exist at block level |
| `review_date` | string \| null | — |
| `has_media` | boolean | — |

> 🔴 **Block-level `is_humorous` is forbidden**. If found, remove it from the block object. It belongs only inside individual `evidence_quotes` entries.

---

## CHECK 5: Global Coherence

1. **Block count**: Must be 16–18 (hard limit: 22). If outside range, flag to user — do NOT silently add or delete blocks.
2. **Scene structure**: Confirm the scene sequence includes: Hook, Rating Deep Dive, at least one Theme Breakdown, Verdict. Product Overview is NOT a required scene — its functions (product identification + praise baseline) are absorbed into the Hook.
3. **Teaser → Payoff verification**: Do NOT guess by scanning the text arbitrarily. You MUST verify the `teaser_payoff_map` root object. For every teaser listed:
   a. Check the target `resolved_in` scene. Does the first block's narration explicitly contain a callback resolving the teaser? If missing, log as `[Assembler Warning: Teaser payoff missing in target scene]`.
   b. **Distance re-verification**: Count the number of scenes between the Hook scene and the `resolved_in` scene in the **final script's scene order**. If the distance exceeds 3 scenes, log as `[Assembler Warning: Teaser payoff distance exceeded — <N> scenes apart (limit: 3). Teaser: "<teaser_text>" → resolved_in: "<scene_id>"]`. This catches cases where Tone Editor scene reorder recommendations changed the original Architect distance.
4. **No duplicate block_ids**: Every `block_id` must be unique. If duplicates exist, append `_2`, `_3` suffixes and log.

---

## OUTPUT

Log every action using this taxonomy:

```text
[Assembler Fix: <block_id> — <field> — "<before>" → "<after>" — Reason: <conflict source>]
[Assembler Warning: <block_id> — <issue description> — no fix applied, requires user review]
[Schema Fix: <block_id> — missing field "<field_name>" added with value "<value>"]
[Tag Fix: <block_id> — visual_complexity "<wrong_tag>" → "<correct_tag>" — blueprint complexity mismatch]
```

If zero issues found, output: `"No cross-editor conflicts detected."`

---

## SAVE

Save `datas/script_output.json` with this exact top-level structure:

```jsonc
{
  "product": "...",            // Carry over unchanged
  "excluded_themes": [ ... ],  // Carry over passed metadata unchanged
  "teaser_payoff_map": { ... },// Carry over passed metadata unchanged
  "scenes": [ ... ]            // All scenes with all blocks, fully assembled
}
```

**Do NOT include**:

- `critique_log`
- `phase_completion`
- `editor_notes`
- `assembler_metadata`
- Any temporary or working fields not present in the valid `draft_script.json` schema (except `visual_complexity` added by Visual Producer)

After saving, print the full `critique_log` summary to conversation grouped by editor with fix counts. Do NOT save the log to any file.
