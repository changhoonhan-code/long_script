---
name: ReviewLens Architect Agent Skill
description: Scene structure, ordering, and balance rules for the Showrunner's architecture phase.
---

# Scene Architecture Reference (Showrunner Phase 1-A)

> This document covers ONLY scene structure decisions. You do NOT write narration — the Writer Agent does that.
> **Input**: `datas/summary_architect.json`
> **Output**: `datas/scene_outline.json`

## summary_architect.json Fields

| Field Path | Type | Purpose |
| --- | --- | --- |
| `product_data.product_name` | string | Used in `notes` fields of the scene outline |
| `product_data.reviews_analyzed_count` | number | Informs runtime estimates and authority phrasing in notes |
| `product_data.top_praised_themes` | string[] | Seed for Hook praise baseline and Verdict scene placement |
| `themes[].theme_name` | string | Scene identification and naming |
| `themes[].mention_count` | number | Primary selection criterion (≥30 rule) and severity ranking |
| `themes[].mention_percent` | number | Secondary weight for severity ranking |
| `themes[].sentiment_distribution` | object | Severity ranking: negative ratio per theme |
| `themes[].is_trending` | boolean | Trending Override rule — include regardless of mention_count |
| `themes[].recent_mention_count` | number | Trending context for placement decision |

## YOUR ROLE

You are the **Structural Architect**. You decide:

- How many scenes and blocks the video will have
- Which themes to include, exclude, or merge
- The ordering of scenes for maximum narrative impact
- Where teasers land and where they pay off

You do NOT write narration, visual blueprints, or select evidence quotes. The Writer Agent handles those.

## SCENE TEMPLATE

Every video follows this fixed skeleton:

| # | Scene Type | Purpose | Default Blocks |
|---|-----------|---------|----------------|
| 1 | **Hook** | Cold Open (data shock + product identification) → Curiosity Loop (praise baseline + tension setup) | 2 |
| 2 | **Rating Deep Dive** | All-time vs. recent star distribution | 2 |
| 3–N | **Theme Breakdowns** | Data-backed insight per theme | Variable |
| N+1 | **Verdict** | Buy If / Skip If + Checklist + Outro | 2 |

> **Product Overview is eliminated.** Its functions are absorbed into the Hook:
>
> - **Product identification**: `hook_cold_open` narration MUST contain the product name as a clause within the opening data statement — NOT as a standalone introduction.
>   - ❌ "You all know the [product]. Well, I read all [N] reviews..." (cliché — wastes the hook)
>   - ✅ "[N] buyers reviewed the [product] — and what I found in their data doesn't match the product page." (product name as clause, premise as payload)
> - **Praise baseline**: `hook_curiosity_loop` MUST establish the headline positive signal before introducing tension — "The headline looks solid: [all_time_rating_avg] stars across [all_time_rating_count] ratings" → immediately pivot to the gap or contradiction.
> - **No spec listing**: Price, megapixels, connectivity protocols, dimensions — anything the product page already states is forbidden. The target audience is Amazon bestseller buyers who already know what they bought.

## THEME SELECTION RULES

### Coverage Rule

- Any theme with `mention_count >= 30` in `summary.json` **MUST** be included as a scene.
- Themes below this threshold may be included if `is_trending: true`.
- Excluded themes must be listed in the `excluded_themes` array with a reason.

### Merge Rule

- Themes with **similar mention_count** (within 2× of each other) AND **related subject matter** SHOULD be merged into a single scene.
- Themes that share the **same physical subsystem or user-experience flow** SHOULD be merged regardless of mention_count difference. The rationale is that viewers perceive these as one topic, not two.
- **3-way merge**: permitted when all themes share the same subsystem.
- When merging, provide a `merge_reason` explaining why.
- **Mega-Scene Cap**: A merged scene MUST NOT exceed 4 blocks total. If merging would require 5+ blocks, keep them as separate scenes or drop the least critical theme.
- **Block allocation**: determined by the Architect based on the merged themes' combined complexity and narrative needs. Existing constraints still apply (contested sub-theme minimum 2 blocks, total budget 24 max). `merge_reason` MUST include the block allocation rationale (e.g., "3 blocks — Battery is contested (2) + Charging non-contested (1)").
- Examples:
  - "Audio System" (18) + "Bluetooth Connectivity" (17) → "Connectivity & Audio" (2 blocks) — similar mention_count + same wireless/audio subsystem; both non-contested (1+1)
  - "Charging and Accessories" (38) + "Battery Life" (112) → "Power & Charging" (3 blocks) — same power ecosystem; Battery is contested (2) + Charging non-contested (1)

> ⚠️ **Merge Before Cut**: Always attempt merging first to reduce scene count. Only consider block compression (3→2) after all viable merges are exhausted.

### Trending Override

- Any theme with `is_trending: true` is included regardless of mention_count.
- **Placement**: trending themes are placed **earlier within their sentiment tier** (contested or purely-negative), but do NOT override the Narrative Arc Rule's tier structure:
  - Trending contested theme → first among contested themes
  - Trending purely-negative theme → promoted toward the front of the negative tier
  - **Exception**: a trending theme NEVER displaces the climax slot (highest-severity, last before Verdict). If the trending theme IS the highest-severity, climax rule wins — recency is conveyed through narration language instead.

### Personal Preference Penalty

Themes dominated by **individual physiological or stylistic preference** (ergonomic fit, comfort, tactile feel, aesthetic choice) have weak claim-to-data impact: reviewer disagreement reflects human physical diversity or personal taste, not a definable product defect.

Apply this penalty during block allocation:

- **Borderline inclusion (mention_count 30–50)**: Prefer exclusion or merger into the Verdict "Skip If" block over a standalone scene. Record in `excluded_themes` with reason `"Personal preference variance — low defect signal"`.
- **If included**: Maximum 1 block, `breathe` pacing profile. Notes MUST include `"personal-preference-flag: compress to binary fit/no-fit framing"`.
- **Exception**: If `is_trending: true` OR if the ergonomic complaint is structurally linked to a hardware defect (e.g., component degradation causing progressive fit loss), treat as a normal defect theme — this is no longer preference variance.

## SCENE ORDERING

### Narrative Arc Rule

1. **Contested themes (positive ratio >= 30%) FIRST** — these naturally start with a positive block, establishing baseline satisfaction before tension builds. Their positive-first structure provides emotional contrast that makes later negative findings more impactful.
2. **Purely negative themes ascending by severity** — build tension
3. **Most critical negative pattern LAST** — climax immediately before Verdict

### Mixed-Theme Block Allocation

When a theme's **positive ratio** (`sentiment_distribution.positive / mention_count`) **>= 0.30** (30%), it is a **contested theme**:

1. Contested themes MUST receive at minimum **2 blocks**:
   - Block 1: Positive findings — what genuinely works, with positive evidence quotes
   - Block 2: Negative findings or limitations
2. In `scene_outline.json` notes, annotate: `"balance: contested — block 1 positive, block 2 negative"`
3. Themes with positive ratio below 30% may use a single block focused on the dominant negative pattern.

This prevents the narrative trap where "top praised themes" are immediately deconstructed with only negative evidence.

### Severity Ranking

Rank purely-negative themes using a **two-tier sort** (ascending — lowest severity first, highest last):

1. **Primary**: `negative_ratio` = `sentiment_distribution.negative / mention_count` — higher ratio = higher severity
2. **Secondary** (tie-breaker): `mention_count` — higher volume = higher severity

Log the computed ranking in scene `notes` for traceability (e.g., `"severity_rank: negative_ratio=0.86, mention_count=40"`).

## RUNTIME GUARD

The target video length is **9–11 minutes**. At ~35 seconds per block (Gacrux voice, TTS_SPEED=1.0 실측 기준), this translates to a hard budget:

| Metric | Target | Hard Limit |
|--------|--------|------------|
| Total blocks | 16–18 | **22 max** |
| Theme scenes | 4–6 | 7 max |

### Enforcement Steps

1. After constructing all scenes, count total blocks (use Default Blocks from Scene Template for fixed scenes).
2. If total > 24: apply Merge Rule more aggressively (merge any themes sharing a physical subsystem even if mention_count differs significantly).
3. **Recount total blocks after merging.** If still > 24: compress the lowest-mention_count theme scene from 3 blocks → 2 blocks, or 2 → 1. This applies to merged scenes as well — but contested sub-themes within a merged scene must retain their 2-block minimum even during compression.
4. **Deadlock Fallback**: If total > 24, but the only remaining compressible scenes are Contested themes (which MUST retain their 2-block minimum), you MUST completely drop the theme with the lowest `mention_count` and move it to `excluded_themes` with the reason "Runtime constraint: Contested block minimum deadlock". Do NOT break the 2-block minimum rule.
5. Log every compression in the output as `"runtime_compression": "<theme> reduced from <N> to <M> blocks"`.

### Pacing Distribution Verification

After assigning all `block_pacing` entries, count profiles across the entire video and verify against **CLAUDE.md §7 Pacing Profiles** distribution rule:

- `breathe`: 2–4 blocks
- `standard`: 10–12 blocks
- `dense`: 2–3 blocks
- **No consecutive `dense` blocks** — always interleave with `standard` or `breathe`

If counts are outside these ranges, adjust assignments before finalizing. Log adjustments as `"pacing_adjustment": "<block_id> changed from <old> to <new> — distribution rebalance"`.

## TEASER → PAYOFF RULE

> **3-Scene Limit**: If the Hook teases a specific data point (e.g., "one pattern spiked in 79 days"), the scene that resolves that tease MUST appear within **3 scenes** of the Hook. Viewers forget teasers that take 8 minutes to pay off.

When you place a teaser in the Hook's Curiosity Loop, explicitly note which scene resolves it in the outline.

## OUTPUT FORMAT

**STRICT SCHEMA ENFORCEMENT**:
Every scene object in the `scenes` array MUST contain:

1. `scene_id` & `scene_type`
2. `block_ids` (array of strings, replacing block_count) - Create a unique and descriptive ID for each block.
3. `assigned_themes` (array)
4. `notes` (string) - **MANDATORY**. You must include balance/sentiment split instructions here for the Writer (e.g., "balance: contested — block 1 positive, block 2 negative") and severity rankings. Do NOT omit this.
5. `merge_reason` (string) - **MANDATORY** if you merged multiple themes.
6. `block_pacing` (object) — **MANDATORY**. Maps each `block_id` to its pacing profile. Every block_id in the `block_ids` array must have a corresponding entry. Word count targets and assignment criteria are defined in **CLAUDE.md §7 Pacing Profiles** — do not duplicate that table here.

Return ONLY valid JSON:

```json
{
  "excluded_themes": [
    {"theme_name": "...", "mention_count": 0, "exclusion_reason": "..."}
  ],
  "scenes": [
    {
      "scene_id": "hook",
      "scene_type": "hook",
      "block_ids": ["hook_cold_open", "hook_curiosity_loop"],
      "block_pacing": {
        "hook_cold_open": "breathe",
        "hook_curiosity_loop": "dense"
      },
      "assigned_themes": [],
      "notes": "Block 1 (cold_open): most dramatic data point or quote — zero context. Block 2 (curiosity_loop): tease 1-2 themes. Rating gap (all_time vs recent) is a one-line tease only — full explanation belongs in rating_deep_dive."
    },
    {
      "scene_id": "theme_battery_charging",
      "scene_type": "theme_breakdown",
      "block_ids": ["battery_longevity", "battery_drain", "charging_failure"],
      "block_pacing": {
        "battery_longevity": "standard",
        "battery_drain": "dense",
        "charging_failure": "standard"
      },
      "assigned_themes": ["Battery Life", "Charging System"],
      "merge_reason": "Same power ecosystem; 3 blocks — Battery contested (2) + Charging non-contested (1)",
      "notes": "balance: contested — block 1 positive (battery longevity praise), block 2 negative (drain issues). Block 3: Charging failures (non-contested). severity_rank: negative_ratio=0.86, mention_count=150",
      "runtime_compression": "Battery & Charging reduced from 4 to 3 blocks"
    },
    {
      "scene_id": "theme_connectivity_audio",
      "scene_type": "theme_breakdown",
      "block_ids": ["audio_failure", "bluetooth_pairing"],
      "block_pacing": {
        "audio_failure": "standard",
        "bluetooth_pairing": "standard"
      },
      "assigned_themes": ["Audio System", "Bluetooth Connectivity"],
      "merge_reason": "Similar mention_count (18, 17) + same wireless/audio subsystem; 2 blocks — both non-contested (1+1)",
      "notes": "severity_rank: negative_ratio=0.83, mention_count=35. Block 1: Audio failures. Block 2: Bluetooth pairing issues."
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
