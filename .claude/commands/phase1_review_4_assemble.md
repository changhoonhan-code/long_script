---
description: "Phase 1-B Step 4 — Final Assembler agent. Cross-consistency check + saves script_output.json. Can run standalone or as part of /phase1_review."
---

# Phase 1-B Step 4: Final Assembler — Cross-Consistency Check + Save

> **Relay Position**: Step 4 of 5 in the review relay. Runs after Visual Producer. Produces the clean `script_output.json`.
>
> **Output rules**: The `critique_log` is printed to conversation only at this step. It MUST NOT be embedded in `script_output.json`.

## Prerequisites

1. Verify `datas/draft_script.json` exists. If missing → instruct the user to run `/phase1_write` first.
2. Verify `datas/summary_final_assembler.json` exists. If missing → run `python tools/filter_summary.py --profile final_assembler` (requires `datas/summary.json` from Phase 0).
3. **Steps 1-3 completion check**: Read `datas/draft_script.json` and verify:
   a. A root-level `critique_log` array exists.
   b. `critique_log` contains at least one entry where `editor == "Tone Editor"` (Step 2 ran — BGM Assignment always produces entries).
   c. `critique_log` contains at least one entry where `editor == "Visual Producer"` (Step 3 ran — Blueprint Expand always produces entries).
   d. All blocks have a `bgm_mood` field (Tone Editor's primary assignment).
   e. All blocks have a `visual_complexity` field (Visual Producer's primary assignment).
   - If any check fails, warn with the specific missing step and instruct the user to run it first.

## Critique Log Schema

Each fix appends an entry to the `critique_log` array at the root level of `datas/draft_script.json`:

```jsonc
{
  "editor": "Assembler",               // Always "Assembler" for this step
  "block_id": "hook_cold_open",        // target block_id, or "All blocks" for global fixes
  "fix_type": "Assembler Fix",         // free-text category (see SKILL.md log taxonomy)
  "original": "...",                   // before text/value
  "corrected": "...",                  // after text/value
  "reason": "..."                      // why the change was made
}
```

## Execution

1. Read `reviewlens_final_assembler/SKILL.md` and absorb all rules.
2. Read `datas/summary_final_assembler.json` for cross-consistency verification (filtered for Assembler fields).
3. Merge all three editors' changes into one final script.
4. Cross-consistency checks (full checklist defined in SKILL.md):
   - Verify numbers in Tone Editor's rephrased narration still match Data Validator's verified values.
   - Verify Visual Producer's blueprints don't emotionally conflict with Tone Editor's bgm_mood assignments.
   - Review full `critique_log` for contradictory edits (editor A fixed something that editor B reverted).
5. If issues found, fix and tag as `[Assembler Fix]` in critique_log.
6. Save to `datas/script_output.json` — include only `product` and `scenes` fields. Do NOT embed `critique_log` or `phase_completion` metadata.

## Completion

1. Print the full `critique_log` summary from Steps 1-4, grouped by editor with fix counts.
2. Inform the user: **"Final Assembler complete. `script_output.json` saved. Next: `/phase1_review_5_headwriter`"**
