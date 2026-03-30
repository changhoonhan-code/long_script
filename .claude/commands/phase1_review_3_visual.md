---
description: "Phase 1-B Step 3 — Visual Producer agent. Blueprint expansion + complexity tagging. Can run standalone or as part of /phase1_review."
---

# Phase 1-B Step 3: Visual Producer — Blueprint Expansion + Complexity Tagging

> **Relay Position**: Step 3 of 5 in the review relay. Runs after Tone Editor.
>
> **Output rules**: The `critique_log` array must be appended to the root of `datas/draft_script.json`. It is printed to conversation only at completion, and MUST NEVER be embedded in the final `script_output.json`.

## Prerequisites

1. Verify `datas/draft_script.json` exists. If missing → instruct the user to run `/phase1_write` first.
2. Verify `datas/summary_visual_producer.json` exists. If missing → run `python tools/filter_summary.py --profile visual_producer` (requires `datas/summary.json` from Phase 0).
3. **Step 2 completion check**: Read `datas/draft_script.json` and verify `critique_log` contains at least one entry where `editor == "Tone Editor"`. The Tone Editor always produces BGM Assignment entries (CHECK 0 is mandatory for every block), so a missing Tone Editor entry means Step 2 did not run. Warn: "Tone Editor (Step 2) has not run. Run `/phase1_review_2_tone` first."
4. **bgm_mood presence check**: Verify at least one block in `draft_script.json` has a `bgm_mood` field. If none have it, Step 2 did not complete its primary task.

## Critique Log Schema

Each fix appends an entry to the `critique_log` array at the root level of `datas/draft_script.json`:

```jsonc
{
  "editor": "Visual Producer",         // Always "Visual Producer" for this step
  "block_id": "hook_cold_open",        // target block_id, or "All blocks" for global fixes
  "fix_type": "Blueprint Expand",      // free-text category (see SKILL.md log taxonomy)
  "original": "...",                   // before text/value
  "corrected": "...",                  // after text/value
  "reason": "..."                      // why the change was made
}
```

## Execution

1. Read `reviewlens_visual_producer/SKILL.md` and absorb all rules.
2. Read `datas/summary_visual_producer.json` for `has_media` flags (filtered for Visual Producer fields).
3. Reference `reviewlens_broll_agent/SKILL.md` §2 (Brand DNA & Visual Philosophy).
4. **Expand** each block's `visual_blueprint` from the Writer's narrative sketch into a full production blueprint. The Writer provides 1–3 sentences of intent; you must produce component-level specifications.
5. Add `visual_complexity` field (low / medium / high) to every block.
6. For any `high` block, include a `low` or `medium` alternative directly in the `visual_blueprint` text (e.g., `"FALLBACK (medium): ..."`)
7. Append fixes to the `critique_log` array. Save the updated script back to `datas/draft_script.json`.
   - **May modify**: `visual_blueprint` (full expansion expected — this is not minor revision), `visual_complexity`
   - **Must NOT touch**: `narration`, `evidence_quotes`, `is_humorous`, `bgm_mood`

## Completion

1. Print a summary of Visual Producer fixes to conversation (count by fix_type).
2. Inform the user: **"Visual Producer complete. Next: `/phase1_review_4_assemble`"**
