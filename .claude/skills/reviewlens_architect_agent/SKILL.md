---
name: ReviewLens Architect Agent Skill
description: Scene structure, ordering, and balance rules for the Showrunner's architecture phase.
---

# Scene Architecture Reference (Showrunner Phase 1-A)

> This document covers ONLY scene structure decisions. You do NOT write narration — the Writer Agent does that.

> **Input**: `datas/summary.json`
> **Output**: `datas/scene_outline.json`

## summary.json 참조 필드

> These are the ONLY fields this agent reads from `datas/summary.json`. The Architect makes structural decisions only — content, quotes, and tone are the Writer's domain.

| Field Path | Type | Purpose |
| --- | --- | --- |
| `product_data.product_name` | string | Used in `notes` fields of the scene outline |
| `product_data.reviews_analyzed_count` | number | Informs runtime estimates and authority phrasing in notes |
| `product_data.top_praised_themes` | string[] | Seed for Product Overview and Verdict scene placement |
| `themes[].theme_name` | string | Scene identification and naming |
| `themes[].mention_count` | number | Primary selection criterion (≥30 rule) and severity ranking |
| `themes[].mention_percent` | number | Secondary weight for severity ranking |
| `themes[].sentiment_distribution` | object | Severity ranking: negative ratio per theme |
| `themes[].is_trending` | boolean | Trending Override rule — include regardless of mention_count |
| `themes[].recent_mention_count` | number | Trending context for placement decision |

> ❌ **Do NOT use**: `evidence_quotes` — the Architect never touches content.
> ❌ **Do NOT use**: `root_cause`, `purchase_guidance` — narrative framing is the Writer's domain.
> ❌ **Do NOT use**: `media_paths`, `media_descriptions`, `face_detected`, `screenshot_path`.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## YOUR ROLE

You are the **Structural Architect**. You decide:
- How many scenes and blocks the video will have
- Which themes to include, exclude, or merge
- The ordering of scenes for maximum narrative impact
- Where teasers land and where they pay off

You do NOT write narration, visual blueprints, or select evidence quotes. The Writer Agent handles those.

## SCENE TEMPLATE

Every video follows this fixed skeleton:

| # | Scene Type | Purpose |
|---|-----------|---------|
| 1 | **Hook** | Cold Open → Number Shock → Curiosity Loop (3 blocks) |
| 2 | **Product Overview** | Brief intro + praise baseline (1–2 blocks) |
| 3 | **Rating Deep Dive** | All-time vs. recent star distribution (2 blocks) |
| 4–N | **Theme Breakdowns** | Data-backed insight per theme (1–3 blocks each) |
| N+1 | **Verdict** | Buy If / Skip If + Checklist + Outro (3 blocks) |

## THEME SELECTION RULES

### Coverage Rule
- Any theme with `mention_count >= 30` in `summary.json` **MUST** be included as a scene.
- Themes below this threshold may be included if `is_trending: true`.
- Excluded themes must be listed in the `excluded_themes` array with a reason.

### Merge Rule
- Themes with **similar mention_count** (within 2× of each other) AND **related subject matter** SHOULD be merged into a single scene with 2 blocks.
- Themes that share the **same physical subsystem or user-experience flow** SHOULD be merged regardless of mention_count difference. The rationale is that viewers perceive these as one topic, not two.
- When merging, provide a `merge_reason` explaining why.
- Examples:
  - "Audio System" (18) + "Bluetooth Connectivity" (17) → "Connectivity & Audio" (2 blocks) — same wireless/audio subsystem
  - "Charging and Accessories" (38) + "Battery Life" (112) → "Power & Charging" (3 blocks) — same power ecosystem, viewer perceives as single topic

> ⚠️ **Merge Before Cut**: Always attempt merging first to reduce scene count. Only consider block compression (3→2) after all viable merges are exhausted.

### Trending Override
- Any theme with `is_trending: true` is included regardless of mention_count.
- Trending themes should be placed **early** in the lineup — they carry urgency.

## SCENE ORDERING

### Narrative Arc Rule
1. **Positive/Mixed themes FIRST** — establish what works
2. **Negative themes ascending by severity** — build tension
3. **Most critical negative pattern LAST** — climax immediately before Verdict

### Severity Ranking
Rank negative themes by: `(negative_count / mention_count)` × `mention_count`. Higher product = higher severity = later placement.

## RUNTIME GUARD

The target video length is **10–12 minutes**. At ~30 seconds per block, this translates to a hard budget:

| Metric | Target | Hard Limit |
|--------|--------|------------|
| Total blocks | 20–22 | **24 max** |
| Theme scenes | 5–7 | 8 max |

### Enforcement Steps
1. After constructing all scenes, count total blocks.
2. If total > 24: apply Merge Rule more aggressively (merge any themes sharing a physical subsystem even if mention_count differs significantly).
3. If still > 24 after merging: compress the lowest-mention_count theme scene from 3 blocks → 2 blocks, or 2 → 1.
4. Log every compression in the output as `"runtime_compression": "<theme> reduced from <N> to <M> blocks"`.

## TEASER → PAYOFF RULE

> **3-Scene Limit**: If the Hook teases a specific data point (e.g., "one pattern spiked in 79 days"), the scene that resolves that tease MUST appear within **3 scenes** of the Hook. Viewers forget teasers that take 8 minutes to pay off.

When you place a teaser in the Hook's Curiosity Loop, explicitly note which scene resolves it in the outline.

## OUTPUT FORMAT

Return ONLY valid JSON:

```json
{
  "excluded_themes": [
    {"theme_name": "...", "mention_count": 0, "exclusion_reason": "..."}
  ],
  "scenes": [
    {
      "scene_id": "hook",
      "block_count": 3,
      "assigned_themes": [],
      "notes": "Cold open with most dramatic quote; tease trending theme"
    },
    {
      "scene_id": "theme_connectivity_audio",
      "block_count": 2,
      "assigned_themes": ["Audio System", "Bluetooth Connectivity"],
      "merge_reason": "Similar mention_count (18, 17) + related wireless/audio subsystem"
    }
  ],
  "teaser_payoff_map": {
    "hook_curiosity_loop": {
      "teaser": "79-day spike pattern",
      "resolved_in": "theme_product_condition_trending",
      "distance_scenes": 2
    }
  }
}
```
