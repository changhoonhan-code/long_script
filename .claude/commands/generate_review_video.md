---
description: Automated Planning and Production for ReviewLens Product Reviews (Showrunner Workflow)
---
# ReviewLens: Showrunner Pipeline

This workflow is the single entry point for a Showrunner (LLM Agent) to curate the production data pipeline—from raw review data in `one_product/` to a fully prepared media package ready for external rendering—using Python CLI tools in `tools/` as modular assistants.

> **Core Principle**: You are the **Single Intelligence (Showrunner)** tasked with writing the script, self-critiquing, directing vocal performances, and mapping all media assets. This pipeline ends at **Phase 3**, producing a complete media package that is handed off to an external Remotion rendering project.

### Strict Showrunner Rules

- **Maintain Context**: Never forget a shocking statistic found in Phase 0 when drafting Director's Notes in Phase 2.
- **Be an Active Director**: You are not a simple API router. If the results of `broll_mapper.py` are unsatisfactory, use a `browser_subagent` to search for more compelling evidence.
- **Continuous Workflow**: Automatically proceed to the next phase — **except at the mandatory session break after Phase 1-A** (see below).

---

## Execution

### Step 1 — Run phases 0 and 1-A in this session

Run in order:

| Phase | Command | Completion Marker |
| --- | --- | --- |
| 0 — Data Absorption | `/phase0_data` | `datas/summary.json` |
| 1-A — Script Writing | `/phase1_write` | `datas/draft_script.json` |

### Step 2 — MANDATORY SESSION BREAK

After Phase 1-A completes, **stop immediately** and output this message to the user:

```text
Phase 1-A complete. draft_script.json has been saved.

⚠️  START A NEW CONVERSATION and run /phase1_review
     Running the review in this same session causes confirmation bias
     and defeats the purpose of the 4-agent relay + Head Writer polish.
```

**Do NOT proceed to Phase 1-B in this session under any circumstances.**

### Step 3 — Resume in a new session (phases 1-B through 3)

After the user starts a fresh conversation and runs `/phase1_review`, the pipeline continues automatically:

| Phase | Command | Completion Marker |
| --- | --- | --- |
| 1-B — Script Review | `/phase1_review` | `datas/script_output.json` |
| 2 — Narration | `/phase2_narration` | `datas/narration_audio/manifest.json` |
| 3 — B-roll | `/phase3_broll` | `datas/script_with_media.json` (no empty slots) |

---

## Resumption Guide

If work is interrupted, check markers in order and resume from the phase after the last found marker:

| Phase | Completion Marker | Rollback |
| --- | --- | --- |
| 0 | `datas/summary.json` | Delete `datas/theme_analysis.json`, `datas/mapped_data.json`, `datas/summary.json` |
| 1 | `datas/script_output.json` | Delete `datas/scene_outline.json`, `datas/draft_script.json`, `datas/script_output.json` |
| 2 | `datas/narration_audio/manifest.json` | Delete `datas/narration_audio/`, `tmp/` |
| 3 | `datas/script_with_media.json` (no empty slots) | Delete `datas/script_with_media.json`, `datas/generated_media/` |
