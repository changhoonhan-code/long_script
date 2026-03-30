---
description: "Phase 1-B Step 2 — Tone & Balance Editor agent. BGM assignment + tone/humor/balance. Can run standalone or as part of /phase1_review."
---

# Phase 1-B Step 2: Tone & Balance Editor — BGM Assignment + Tone / Humor / Balance

> **Relay Position**: Step 2 of 5 in the review relay. Runs after Data Validator.
>
> **Output rules**: The `critique_log` array must be appended to the root of `datas/draft_script.json`. It is printed to conversation only at completion, and MUST NEVER be embedded in the final `script_output.json`.

## Prerequisites

1. Verify `datas/draft_script.json` exists. If missing → instruct the user to run `/phase1_write` first.
2. Verify `datas/summary_tone_editor.json` exists. If missing → run `python tools/filter_summary.py --profile tone_editor` (requires `datas/summary.json` from Phase 0).
3. **Step 1 completion check**: Read `datas/draft_script.json` and verify a root-level `critique_log` array exists (key must be present). If the key does not exist at all → warn: "Data Validator (Step 1) has not run. Run `/phase1_review_1_data` first."
   - An empty `critique_log: []` is valid — it means Data Validator found zero errors.

## Critique Log Schema

Each fix appends an entry to the `critique_log` array at the root level of `datas/draft_script.json`:

```jsonc
{
  "editor": "Tone Editor",             // Always "Tone Editor" for this step
  "block_id": "hook_cold_open",        // target block_id, or "All blocks" for global fixes
  "fix_type": "BGM Assign",            // free-text category (see SKILL.md log taxonomy)
  "original": "...",                   // before text/value
  "corrected": "...",                  // after text/value
  "reason": "..."                      // why the change was made
}
```

## Execution

1. Read `reviewlens_tone_editor/SKILL.md` and absorb all rules.
2. Read `datas/summary_tone_editor.json` for trending/humor context (filtered for Tone Editor fields).
3. Take over the script from Data Validator and run in this order:
   - **Run CHECK 0 first (BGM Assignment)**: The incoming script has no `bgm_mood` fields — the Writer intentionally omitted them. Assign `bgm_mood` to every block before any other work. This is a primary first-time assignment, not a revision.
   - Then run CHECK 1–7 (flow, tension, banned words, humor, balance, trending tone).
4. Append fixes to the `critique_log` array. Save the updated script back to `datas/draft_script.json`.
   - **May modify**: `bgm_mood` (primary assignment — no prior value exists), narration (tone/phrasing only — not numbers), `is_humorous`
   - **Must NOT touch**: `visual_blueprint`, `evidence_quotes` content (highlight_phrase, star_rating, review_id, review_date, has_media) — exception: `is_humorous` may be modified at quote level. Scene order (if reordering is needed, log justification)

## Completion

1. Print a summary of Tone Editor fixes to conversation (count by fix_type).
2. Inform the user: **"Tone Editor complete. Next: `/phase1_review_3_visual`"**
