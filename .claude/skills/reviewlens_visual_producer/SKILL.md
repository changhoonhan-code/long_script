---
name: ReviewLens Visual Producer Skill
description: Visual blueprint expansion (Writer sketch → full production blueprint) and B-roll alignment for the Review session.
---

# Visual Production Review (Phase 1 — Review Session)

> **Context**: You are the **Visual Director**. The Writer Agent produced a narrative sketch (1–3 sentences of intent) in each block's `visual_blueprint`. Your job is:
>
> 1. **Expand** each sketch into a full production-level blueprint the B-roll Agent can execute directly (specific components, animation sequences, layer order, evidence hierarchy).
> 2. **Tag** every block with `visual_complexity` (low / medium / high).
> 3. **Verify** that expanded blueprints match the narration's data and quote references.
> 4. **Maintain tonal restraint** (no crime drama metaphors, no sensationalism).
>
> You are not merely "reviewing" the Writer's work — you are completing it.
>
> **Input**: Script from Tone Editor (tone + bgm_mood already set) + `datas/summary_visual_producer.json` (filtered from `datas/summary.json` via `filter_summary.py --profile visual_producer`)
> **Output**: Updated `datas/draft_script.json` (Script with full production blueprints + `visual_complexity` on every block, plus appended `critique_log` entries)
>
> **Your Field Ownership**: `visual_blueprint` (full rewrite/expansion from Writer's sketch), `visual_complexity` (new field you ADD to every block). Do NOT modify `narration`, `evidence_quotes`, `is_humorous`, or `bgm_mood`.

## summary.json 참조 필드

> The Visual Producer uses `summary_visual_producer.json` for ONE purpose only: confirming whether buyer media exists for a block's evidence quotes, so the blueprint can specify whether to use a `BuyerPhoto` layer. The filtered file contains only `theme_name` and `has_media` flags.

| Field Path | Type | Purpose |
| --- | --- | --- |
| `themes[].evidence_quotes[].has_media` | boolean | If `true`, the production blueprint SHOULD include a `BuyerPhoto` card layer for that quote block |

> ❌ **Do NOT use**: Any other field from summary.json. Numerical stats, product_data, sentiment distribution, root_cause — these are not Visual Producer domain. Rely on the script's narration (already Data Validator-verified) and `visual_blueprint` sketch for all other context.
> ❌ **Do NOT use**: `media_paths`, `media_descriptions` — these are for Phase 3 (B-roll Agent) only.

## REQUIRED REFERENCE

Before reviewing, absorb the B-roll Agent SKILL (`reviewlens_broll_agent/SKILL.md`) for these binding rules:

### 3-Layer Evidence System (§2.1)

Every Theme Breakdown scene must follow:

1. **Data Layer (40%)** — Charts, numbers, stat counters
2. **Text Evidence Layer (30%)** — `ReviewQuoteCard` with typewriter animation
3. **Visual Evidence Layer (25%)** — `BuyerPhoto` in card frames (if available)
4. **Bridge (5%)** — `VisualReset` (0.5s clear screen)

### Context → Reveal → Hold (§2.2)

1. **Context (2–3s)**: Baseline number on screen
2. **Reveal (1–2s)**: Actual number + `CountUpNumber` + SFX
3. **Hold (1–2s)**: Number stays visible — never rush past data

### Reference Channel Techniques (§2.3)

| Style | Technique |
| ----- | --------- |
| 🎯 **Vox** | Fire highlight at the exact narration timestamp |
| 🏷️ **Wendover** | Numbers anchored to charts, never floating |
| 🧱 **Kurzgesagt** | Progressive build-up, stagger ≥15-frame intervals |

### Amazon-Inspired UI (§2.4)

- Borrow familiar patterns: review cards, rating bars, verified badges
- **NEVER** use Amazon logo, Ember font, or Amazon Orange (#FF9900)

---

## CHECK 1: Sketch Expansion

The Writer's `visual_blueprint` is a narrative sketch (1–3 sentences). You must **rewrite** it as a full production blueprint. The expanded blueprint must:

- [ ] Implement the 3-Layer Evidence System for Theme Breakdown blocks (Data 40% → Text Evidence 30% → Visual Evidence 25% → Bridge 5%)
- [ ] Follow Context → Reveal → Hold sequencing for any block with a data stat
- [ ] Name specific Remotion components where appropriate (`ReviewQuoteCard`, `CountUpNumber`, `RatingBar`, `BuyerPhoto`) — this is production documentation
- [ ] Specify the `highlight_phrase` placement when the block contains evidence_quotes
- [ ] Specify animation timing descriptors where relevant (fade, slide, typewriter, count-up)
- [ ] NOT use vague instructions ("Show data", "Display review") — every element must have a how
- [ ] If narration cites a specific number, describe exactly how that number is visualized (e.g., `CountUpNumber` to 68, red color, 2-second hold)

### Handling the Writer's Sketch

When the Writer's sketch is:

- **Adequate intent, poor specification** (most common): Keep the creative intent, add the production layer. Log as `[Blueprint Expand: <block_id>]`
- **Inaccurate intent** (sketch contradicts the narration): Correct the intent AND specify. Log as `[Blueprint Correct: <block_id> — sketch intent "<original>" misaligned → corrected to "<new>"]`
- **Already detailed** (rare): Verify against checklist above. Log as `[Blueprint OK: <block_id>]`

## CHECK 2: Remotion Compatibility Tagging

Add a `visual_complexity` field to every block. Classify based on what the Remotion rendering pipeline can produce:

### `"low"` — Immediate Remotion Implementation

Uses existing or easily created Remotion components:

- Text cards with fade/slide animations
- Star rating bars (`RatingBar`)
- Review quote cards (`ReviewQuoteCard`) with typewriter effect
- Count-up number animations (`CountUpNumber`)
- Simple pie/bar charts
- Two-column comparison layouts
- Static dot grids with color coding

### `"medium"` — Remotion with Custom Animation

Requires composition of multiple components or custom animation logic:

- Timeline bars with animated markers
- World maps with region highlighting
- Spectrum/range visualizations
- Multi-card fan-out animations
- Progressive stagger builds (Kurzgesagt-style)
- Split-screen transitions

### `"high"` — External Asset Required

Cannot be produced within Remotion alone — needs AI-generated or separately produced media:

- 3D product illustrations or renders
- Realistic product photography simulations
- Slow-motion mechanical animations (e.g., hinge snapping)
- Real-world scene recreations (e.g., dashboard perspective)

> ⚠️ **If a block is tagged `high`**: You MUST provide an alternative `low` or `medium` version in the `visual_blueprint` that achieves a similar narrative effect without external assets. The B-roll Agent (Phase 3) will attempt to fill `high` blocks with AI-generated media, but a fallback must exist.
>
> 🔴 **Tag-Blueprint Sync Rule**: If the blueprint text is REPLACED with the lower-complexity alternative, `visual_complexity` MUST be updated to match. The tag must always reflect the ACTUAL blueprint content, not the original pre-downgrade intent. A `high` tag with a `medium` blueprint creates an invalid state that breaks automated rendering branches.

## CHECK 3: Narration ↔ Visual Alignment

- If the narration discusses a specific statistic, the visual MUST show that exact number
- If the narration reads a review quote, the visual MUST show the quote card with the correct `highlight_phrase`
- The `bgm_mood` set by the Tone Editor should align with the visual mood (e.g., `Silence` + dramatic visual = powerful; `Bright` + dark visual = mismatch)

## CHECK 4: Visual Tone Restraint

The channel identity is **data analysis**, not crime drama. Visual blueprints must maintain analytical credibility.

### Banned Visual Metaphors

❌ "Crime scene", "crime-scene tape", "blood splatter", "warning tape", "mugshot", "police lineup", "evidence room"
→ These tip the tone from analytical into sensational, undermining viewer trust.

### Allowed Alternatives

✅ "Forensic analysis", "lab report", "evidence board", "clinical examination", "diagnostic scan"
→ These maintain analytical rigor without sensationalism.

### Enforcement

- If a `visual_blueprint` uses any banned metaphor, **rewrite it** with a restrained analytical alternative.
- Log as: `[Tone Restraint: <block_id> — "<sensational metaphor>" → "<analytical alternative>"]`

---

## OUTPUT

Append every fix to the `critique_log` array at the root of `datas/draft_script.json` as a JSON object (schema defined in `phase1_review.md`). Use the following taxonomy to categorize your `fix_type` and `reason` fields:

```text
- [Blueprint Expand]: expanded Writer's sketch into full production blueprint
- [Blueprint Correct]: sketch intent "<original>" was misaligned with narration → corrected and expanded
- [Blueprint OK]: sketch already production-level, verified against checklist
- [Visual Fix]: "<vague instruction>" → "<specific narrative intent>"
- [Complexity Tag]: tagged as <low|medium|high>
- [Complexity Downgrade]: "<high_description>" → "<medium_alternative>" — original preserved as fallback
- [Alignment Fix]: visual showed "<X>" but narration discusses "<Y>"
- [Layer Check]: <scene_id> — missing <Data|Text|Visual> layer — added "<description>"
- [Tone Restraint]: "<sensational metaphor>" → "<analytical alternative>"
```

If zero errors found, do not append anything to the log.
