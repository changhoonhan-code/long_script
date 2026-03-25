---
description: Phase 1-A — Architect + Writer session. Scene structure design followed by draft script writing.
---

# Phase 1-A: Script Writing Session

> **Core Principle**: This session runs the Architect and Writer agents in sequence. Finalize the scene structure first, then write narration on top of that skeleton.
> The output is validated separately in the Review session (`/phase1_review`).

## Prerequisites

// turbo

1. Verify `datas/summary.json` exists. If missing, run `/phase0_data` first.

## Step 1: Architect Agent — Scene Outline

2. Read `reviewlens_architect_agent/SKILL.md` and absorb all rules.
3. Read `datas/summary.json` — reference only the fields listed in the SKILL's **summary.json reference fields** section.
4. Design the scene structure per SKILL rules and save `datas/scene_outline.json`.
   - Theme selection, merging, and exclusion decisions
   - Scene ordering (Positive → Negative ascending → Climax)
   - Teaser → Payoff distance check (must resolve within 3 scenes)
   - Write the `excluded_themes` array with justifications

## Step 2: Writer Agent — Draft Script

5. Read `reviewlens_writer_agent/SKILL.md` and absorb all rules.
6. Without altering the Architect's structure, fill each block with the following fields and save `datas/draft_script.json`.
   - `narration`, `evidence_quotes` — the Writer's primary responsibility
   - `visual_blueprint` — **narrative sketch only** (1–3 sentences of creative intent). No production specs, no Remotion component names. The Visual Producer expands this in Phase 1-B.
   - ❌ **`bgm_mood` must NOT be included** — the Tone Editor is the primary owner and assigns it in Phase 1-B.
   - Follow the scene order, block count, and theme assignments set by the Architect exactly.
   - Adhere to all Data Integrity Rules.
   - Adhere to all Evidence Quotes Core Rules.

## Completion

7. Notify the user of completion and instruct them to run `/phase1_review` **in a new session**.
