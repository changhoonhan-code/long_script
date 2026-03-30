---
description: "Phase 1-B Step 5 — Head Writer agent. Holistic script polish on script_output.json. Can run standalone or as part of /phase1_review."
---

# Phase 1-B Step 5: Head Writer — Holistic Script Polish

> **Relay Position**: Step 5 of 5 (final) in the review relay. Runs after Final Assembler. This is the last creative pass before Phase 2 narration.

## Prerequisites

1. Verify `datas/script_output.json` exists. If missing → "Final Assembler (Step 4) has not run. Run `/phase1_review_4_assemble` first."
2. Verify `datas/summary_head_writer.json` exists. If missing → run `python tools/filter_summary.py --profile head_writer` (requires `datas/summary.json` from Phase 0).

## Execution

1. Read `reviewlens_head_writer/SKILL.md` and absorb all rules.
2. Read `datas/script_output.json` (clean output from Final Assembler).
3. Read `datas/summary_head_writer.json` for number verification reference.
4. Run all 6 CHECKs in order (Voice Consistency → Dead Weight → Killer Lines → Cross-Script Echoes → Cognitive Journey → Word Count).
5. Save the polished script back to `datas/script_output.json`.
   - **May modify**: `narration` (creative polish only — voice, rhythm, killer lines, dead weight removal, echoes)
   - **Must NOT touch**: numbers in narration, `evidence_quotes`, `visual_blueprint`, `visual_complexity`, `bgm_mood`, scene structure, root-level metadata
6. Print the Head Writer summary to conversation.

## Completion

1. Print the Head Writer summary (total changes by CHECK category, Killer Lines added, Echoes woven, unmodified blocks count).
2. Inform the user: **"Head Writer complete. Phase 1-B finished. Next: `/phase2_narration`"**
