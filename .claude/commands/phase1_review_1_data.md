---
description: "Phase 1-B Step 1 — Data Validator agent. Numbers & quotes verification. Can run standalone or as part of /phase1_review."
---

# Phase 1-B Step 1: Data Validator — Number & Quote Verification

> **Relay Position**: Step 1 of 5 in the review relay. This is the first agent to touch the draft script.
>
> **Output rules**: The `critique_log` array must be appended to the root of `datas/draft_script.json`. It is printed to conversation only at completion, and MUST NEVER be embedded in the final `script_output.json`.

## Prerequisites

1. Verify `datas/draft_script.json` exists. If missing → instruct the user to run `/phase1_write` first.
2. Verify `datas/summary_data_validator.json` exists. If missing → run `python tools/filter_summary.py --profile data_validator` (requires `datas/summary.json` from Phase 0).
3. If `datas/draft_script.json` does not have a root-level `critique_log` array, **initialize one**: add `"critique_log": []` to the root of the JSON object.

## Critique Log Schema

Each fix appends an entry to the `critique_log` array at the root level of `datas/draft_script.json`:

```jsonc
{
  "editor": "Data Validator",          // Always "Data Validator" for this step
  "block_id": "hook_cold_open",        // target block_id, or "All blocks" for global fixes
  "fix_type": "Numerical Correction",  // free-text category (see SKILL.md log taxonomy)
  "original": "...",                   // before text/value
  "corrected": "...",                  // after text/value
  "reason": "..."                      // why the change was made
}
```

## Execution

1. Read `reviewlens_data_validator/SKILL.md` and absorb all rules.
2. Read `datas/summary_data_validator.json` — this is the source of truth, filtered for Data Validator fields.
3. Cross-reference every number in `datas/draft_script.json` narration against the filtered summary 1:1.
4. Fix errors and append `critique_log` entries to the document's root array. Save the updated script back to `datas/draft_script.json`.
   - **May modify**: numbers within narration, evidence_quotes metadata (star_rating, review_date, review_id, highlight_phrase)
   - **Must NOT touch**: tone, visual_blueprint, bgm_mood, scene order

## Completion

1. Print a summary of Data Validator fixes to conversation (count by fix_type).
2. Inform the user: **"Data Validator complete. Next: `/phase1_review_2_tone`"**
