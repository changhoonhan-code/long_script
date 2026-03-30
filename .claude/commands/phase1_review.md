---
description: "Phase 1-B — 5-agent review relay orchestrator (Data Validator + Tone Editor + Visual Producer + Final Assembler + Head Writer). Must run in a separate session from Phase 1-A."
---

# Phase 1-B: Script Review Session (Orchestrator)

> **Core Principle**: This command MUST run in a **separate conversation** from `/phase1_write`. Reviewing the draft without the writer's context prevents confirmation bias.
>
> Five specialist agents run sequentially, each modifying only its owned fields. The final assembler cross-checks all changes, then the Head Writer applies holistic polish.
>
> **Output rules**: The `critique_log` array must be appended to the root of `datas/draft_script.json` during steps 1-3. It is printed to conversation only at step 4, and MUST NEVER be embedded in the final `script_output.json`.

## Individual Step Commands

Each step can also be run independently for debugging, re-running a specific agent, or SKILL tuning:

| Step | Command | Agent |
| ---- | ------- | ----- |
| 1 | `/phase1_review_1_data` | Data Validator |
| 2 | `/phase1_review_2_tone` | Tone & Balance Editor |
| 3 | `/phase1_review_3_visual` | Visual Producer |
| 4 | `/phase1_review_4_assemble` | Final Assembler |
| 5 | `/phase1_review_5_headwriter` | Head Writer |

## Prerequisites

1. Verify both `datas/draft_script.json` and `datas/summary.json` exist. If missing, instruct the user to run `/phase1_write` first.

## Critique Log Schema

Each editor appends entries to the `critique_log` array located at the root level of the working `datas/draft_script.json` file using this structure:

```jsonc
{
  "editor": "Data Validator",          // Data Validator | Tone Editor | Visual Producer | Assembler
  "block_id": "hook_cold_open",        // target block_id, or "All blocks" for global fixes
  "fix_type": "Numerical Correction",  // free-text category (see each SKILL's log taxonomy)
  "original": "...",                    // before text/value
  "corrected": "...",                   // after text/value
  "reason": "..."                      // why the change was made
}
```

> This array lives **inside datas/draft_script.json** throughout steps 1-3. Each editor reads the file, appends their logs, and overwrites the file. At completion (Step 4), print a summary to conversation. Do NOT save it to the final `script_output.json`.

---

## Step 1: Data Validator — Number & Quote Verification (`/phase1_review_1_data`)

1. Read `reviewlens_data_validator/SKILL.md` and absorb all rules.
2. Read `datas/summary_data_validator.json` — (source of truth, filtered for Data Validator fields).
3. Cross-reference every number in `datas/draft_script.json` narration against the filtered summary 1:1.
4. Fix errors and append `critique_log` entries to the document's root array. Save the updated script back to `datas/draft_script.json`.
   - **May modify**: numbers within narration, evidence_quotes metadata (star_rating, review_date, review_id, highlight_phrase)
   - **Must NOT touch**: tone, visual_blueprint, bgm_mood, scene order

## Step 2: Tone & Balance Editor — BGM Assignment + Tone / Humor / Balance (`/phase1_review_2_tone`)

1. Read `reviewlens_tone_editor/SKILL.md` and absorb all rules.
2. Read `datas/summary_tone_editor.json` for trending/humor context (filtered for Tone Editor fields).
3. Take over the script from Data Validator and run in this order:
   - **Run CHECK 0 first (BGM Assignment)**: The incoming script has no `bgm_mood` fields — the Writer intentionally omitted them. Assign `bgm_mood` to every block before any other work. This is a primary first-time assignment, not a revision.
   - Then run CHECK 1–7 (flow, tension, banned words, humor, balance, trending tone).
4. Append fixes to the `critique_log` array. Save the updated script back to `datas/draft_script.json`.
   - **May modify**: `bgm_mood` (primary assignment — no prior value exists), narration (tone/phrasing only — not numbers), `is_humorous`
   - **Must NOT touch**: `visual_blueprint`, `evidence_quotes` content (highlight_phrase, star_rating, review_id, review_date, has_media) — exception: `is_humorous` may be modified at quote level. Scene order (if reordering is needed, log justification)

## Step 3: Visual Producer — Blueprint Expansion + Complexity Tagging (`/phase1_review_3_visual`)

1. Read `reviewlens_visual_producer/SKILL.md` and absorb all rules.
2. Read `datas/summary_visual_producer.json` for `has_media` flags (filtered for Visual Producer fields).
3. Reference `reviewlens_broll_agent/SKILL.md` §2 (Brand DNA & Visual Philosophy).
4. **Expand** each block's `visual_blueprint` from the Writer's narrative sketch into a full production blueprint. The Writer provides 1–3 sentences of intent; you must produce component-level specifications.
5. Add `visual_complexity` field (low / medium / high) to every block.
6. For any `high` block, include a `low` or `medium` alternative directly in the `visual_blueprint` text (e.g., `"FALLBACK (medium): ..."`)
7. Append fixes to the `critique_log` array. Save the updated script back to `datas/draft_script.json`.
   - **May modify**: `visual_blueprint` (full expansion expected — this is not minor revision), `visual_complexity`
   - **Must NOT touch**: `narration`, `evidence_quotes`, `is_humorous`, `bgm_mood`

## Step 4: Final Assembler — Cross-Consistency Check + Save (`/phase1_review_4_assemble`)

1. Read `reviewlens_final_assembler/SKILL.md` and absorb all rules.
2. Read `datas/summary_final_assembler.json` for cross-consistency verification (filtered for Assembler fields).
3. Merge all three editors' changes into one final script.
4. Cross-consistency checks (full checklist defined in SKILL.md):
   - Verify numbers in Tone Editor's rephrased narration still match Data Validator's verified values.
   - Verify Visual Producer's blueprints don't emotionally conflict with Tone Editor's bgm_mood assignments.
   - Review full `critique_log` for contradictory edits (editor A fixed something that editor B reverted).
5. If issues found, fix and tag as `[Assembler Fix]` in critique_log.
6. Save to `datas/script_output.json` — include only `product` and `scenes` fields. Do NOT embed `critique_log` or `phase_completion` metadata.
7. After saving `script_output.json`, proceed immediately to Step 5.

## Step 5: Head Writer — Holistic Script Polish (`/phase1_review_5_headwriter`)

1. Read `reviewlens_head_writer/SKILL.md` and absorb all rules.
2. Read `datas/script_output.json` (clean output from Final Assembler).
3. Read `datas/summary_head_writer.json` for number verification reference.
4. Run all 6 CHECKs in order (Voice Consistency → Dead Weight → Killer Lines → Cross-Script Echoes → Cognitive Journey → Word Count).
5. Save the polished script back to `datas/script_output.json`.
   - **May modify**: `narration` (creative polish only — voice, rhythm, killer lines, dead weight removal, echoes)
   - **Must NOT touch**: numbers in narration, `evidence_quotes`, `visual_blueprint`, `visual_complexity`, `bgm_mood`, scene structure, root-level metadata
6. Print the Head Writer summary to conversation.

## Completion

1. Print a `critique_log` summary from Steps 1-4 grouped by editor with fix counts.
2. Print the Head Writer summary from Step 5.
3. Inform the user the next step is `/phase2_narration`.
