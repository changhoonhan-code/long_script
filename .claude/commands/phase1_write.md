---
description: Phase 1-A — Architect + Writer session. Scene structure design followed by draft script writing.
---

# Phase 1-A: Script Writing Session

> **Core Principle**: This session runs the Architect and Writer agents in sequence. Finalize the scene structure first, then write narration on top of that skeleton.
> The output is validated separately in the Review session (`/phase1_review`).

## Prerequisites

1. Verify `datas/summary_architect.json` and `datas/summary_writer.json` exists. If missing, run `/phase0_data` first.

## Step 1: Architect Agent — Scene Outline

1. Read `reviewlens_architect_agent/SKILL.md` and absorb all rules.
2. Read `datas/summary_architect.json` — this contains only the fields the Architect needs.
3. Design the scene structure per SKILL rules and save `datas/scene_outline.json`.

## Step 2: Writer Agent — Draft Script

1. Read `reviewlens_writer_agent/SKILL.md` and absorb all rules.
2. Read `datas/summary_writer.json` as the data source (filtered for Writer-relevant fields only).
3. Without altering the Architect's structure, fill each block with the following fields and save `datas/draft_script.json`.

## Completion

1. Notify the user of completion and instruct them to run `/phase1_review` **in a new session**.
