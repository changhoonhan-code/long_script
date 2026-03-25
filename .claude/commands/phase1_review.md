---
description: Phase 1-B — 4-agent relay review (Data Validator + Tone Editor + Visual Producer + Final Assembler). Must run in a separate session from Phase 1-A.
---

# Phase 1-B: Script Review Session

> **Core Principle**: This command MUST run in a **separate conversation** from `/phase1_write`. Reviewing the draft without the writer's context prevents confirmation bias.
>
> Three specialist editors run sequentially, each modifying only its owned fields. A final assembler cross-checks all changes.
>
> **Output rules**: See CLAUDE.md § Output Rules. The `critique_log` is printed to conversation only — never embedded in `script_output.json`.

## Prerequisites

1. Verify both `datas/draft_script.json` and `datas/summary.json` exist. If missing, instruct the user to run `/phase1_write` first.

## Critique Log Schema

Each editor appends entries to an in-memory `critique_log` array using this structure:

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

> This array lives **in memory only** throughout the session. At completion (Step 4), print a summary to conversation. Do NOT save it to any file.

---

## Step 1: Data Validator — Number & Quote Verification

1. Read `reviewlens_data_validator/SKILL.md` and absorb all rules.
2. Read `datas/summary.json` — (source of truth) reference only the fields listed in the SKILL's **summary.json
3. Cross-reference every number in `datas/draft_script.json` narration against `summary.json` 1:1.
4. Fix errors and create `critique_log` entries. Hold corrected script in memory.
   - **May modify**: numbers within narration, evidence_quotes metadata (star_rating, review_date, verified_purchase, highlight_phrase)
   - **Must NOT touch**: tone, visual_blueprint, bgm_mood, scene order

## Step 2: Tone & Balance Editor — BGM Assignment + Tone / Humor / Balance

1. Read `reviewlens_tone_editor/SKILL.md` and absorb all rules.
2. Take over the script from Data Validator and run in this order:
   - **Run CHECK 0 first (BGM Assignment)**: The incoming script has no `bgm_mood` fields — the Writer intentionally omitted them. Assign `bgm_mood` to every block before any other work. This is a primary first-time assignment, not a revision.
   - Then run CHECK 1–7 (flow, tension, banned words, humor, balance, trending tone).
3. Append fixes to `critique_log`. Hold corrected script in memory.
   - **May modify**: `bgm_mood` (primary assignment — no prior value exists), narration (tone/phrasing only — not numbers), `is_humorous`
   - **Must NOT touch**: `visual_blueprint`, `evidence_quotes`, scene order (if reordering is needed, log justification)

## Step 3: Visual Producer — Blueprint Expansion + Complexity Tagging

1. Read `reviewlens_visual_producer/SKILL.md` and absorb all rules.
2. Reference `reviewlens_broll_agent/SKILL.md` §2 (Brand DNA & Visual Philosophy).
3. **Expand** each block's `visual_blueprint` from the Writer's narrative sketch into a full production blueprint. The Writer provides 1–3 sentences of intent; you must produce component-level specifications.
4. Add `visual_complexity` field (low / medium / high) to every block.
5. For any `high` block, include a `low` or `medium` alternative directly in the `visual_blueprint` text (e.g., `"FALLBACK (medium): ..."`)
6. Append fixes to `critique_log`.
   - **May modify**: `visual_blueprint` (full expansion expected — this is not minor revision), `visual_complexity`
   - **Must NOT touch**: `narration`, `evidence_quotes`, `is_humorous`, `bgm_mood`

## Step 4: Final Assembler — Cross-Consistency Check + Save

1. Read `reviewlens_final_assembler/SKILL.md` and absorb all rules.
2. Merge all three editors' changes into one final script.
3. Cross-consistency checks (full checklist defined in SKILL.md):
   - Verify numbers in Tone Editor's rephrased narration still match Data Validator's verified values.
   - Verify Visual Producer's blueprints don't emotionally conflict with Tone Editor's bgm_mood assignments.
   - Review full `critique_log` for contradictory edits (editor A fixed something that editor B reverted).
4. If issues found, fix and tag as `[Assembler Fix]` in critique_log.
5. Save to `datas/script_output.json` — include only `product` and `scenes` fields. Do NOT embed `critique_log` or `phase_completion` metadata.

## Completion

1. Print a `critique_log` summary to the conversation grouped by editor with fix counts. Do NOT save the log to disk. Inform the user the next step is `/phase2_narration`.
