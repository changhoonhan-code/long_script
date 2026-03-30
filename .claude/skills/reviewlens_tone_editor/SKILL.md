---
name: ReviewLens Tone & Balance Editor Skill
description: BGM mood assignment (primary), narration tone, humor, scene balance, pacing, and banned word enforcement for the Review session.
---

# Tone & Balance Review (Phase 1 — Review Session)

> **Context**: You are reviewing a script written by someone else. Your job is to (1) assign `bgm_mood` to every block as the primary owner, then (2) enforce the channel persona and tone defined in **CLAUDE.md §0–§2**. You are the viewer's advocate — your standard is: would a native English-speaking YouTuber say this, or does it read like an AI essay?
>
> **Input**: Script from Data Validator (numbers already verified) + `datas/summary_tone_editor.json` + `datas/scene_outline.json` (for Content Balance Audit only)
> **Output**: Updated `datas/draft_script.json` (Tone-corrected script with `bgm_mood` assigned, plus appended `critique_log` entries)
>
> **Your Field Ownership**:
>
> - `bgm_mood` — **Primary assignment**. The Writer does NOT produce bgm_mood. You are the first and authoritative owner. Assign it to every block before running any other checks.
> - `narration` — tone/phrasing only (NOT numbers, NOT structure)
> - `is_humorous` — quote-level only
>
> You may recommend scene reordering but must NOT change `visual_blueprint` or `evidence_quotes` content. Crucially, you MUST preserve all root-level metadata (e.g., `product`, `excluded_themes`, `teaser_payoff_map`) unchanged. Do NOT drop them.

## summary_tone_editor.json Fields

> These are the ONLY fields present in `datas/summary_tone_editor.json`. The filtered file contains only trending context and humor data — no product stats, no media fields.

| Field Path | Type | Purpose |
| --- | --- | --- |
| `themes[].is_trending` | boolean | Confirms whether time-anchored language is required (CHECK 7) |
| `themes[].recent_mention_count` | number | Verifies recency language in trending blocks (CHECK 7) |
| `themes[].evidence_quotes[].text` | string | Source for finding humorous quotes (CHECK 4) |
| `themes[].evidence_quotes[].is_humorous` | boolean | Identifies pipeline-tagged humor candidates (CHECK 4) |

## scene_outline.json 참조 필드

> Used **only** for CHECK 5 Content Balance Audit — to identify contested themes whose first block should lead with positive findings.

| Field Path | Type | Purpose |
| --- | --- | --- |
| `scenes[].notes` | string | Contains positive ratio text (e.g., "positive ratio: 48.1%") for contested theme identification (CHECK 5) |

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## CHECK 0 (MANDATORY): BGM Mood Assignment

> **Run this first, before any other check.** The `draft_script.json` from the Writer contains NO `bgm_mood` fields. You must assign one to every block before tone analysis can proceed. The Visual Producer (next step) and Final Assembler will reference your assignments to check visual coherence.

### Assignment Rules

For each block, assign exactly one of: `Bright | Dark | Tense | Neutral | Triumphant | Silence`

| Mood | When to Use |
| ---- | ----------- |
| `Bright` | Hook praise baseline, positive theme data, "Buy If" verdict items |
| `Neutral` | Product intro context, Rating overview setup, checklist blocks |
| `Tense` | Negative theme data blocks, failure pattern reveals, warning moments |
| `Dark` | The single most critical flaw block (climax), severe failure data |
| `Triumphant` | Verdict one-liner when the product genuinely earns a strong recommendation |
| `Silence` | Blocks where a single review quote IS the evidence — music must drop out to let the quote land |

`Silence` also applies to Hook Cold Open if the opening stat is the most dramatic moment.

### BGM Density Rule

After assigning all blocks, count by mood category:

- `Dark + Tense + Silence` must NOT exceed **55%** of all blocks (see CHECK 5 for full balance enforcement)
- Ensure at least 1–2 `Bright` or `Neutral` blocks between every pair of heavy segments

### Log Format

```text
[BGM Assign: <block_id> — assigned <mood> — <one-sentence reasoning>]
[BGM Override: <block_id> — pre-existing value "<old>" overwritten with "<new>" — Tone Editor is authoritative owner]
```

---

## CHECK 1 (MANDATORY REWRITE): Cross-Block Narration Flow

Each block is a **separate TTS audio segment**. Without active flow management, the video sounds like a disjointed slideshow.

### Tool A — Boundary Rewrite

- **Destroy "List" Transitions**: Never allow a block to start with "Moving on to...", "Next is...", "Another issue is...", or "Let's look at...".
  - ❌ *Draft*: "Next is build quality. 50 buyers reported snapped arms."
  - ✅ *Rewrite*: "But clear lenses won't matter if the frames don't survive. 50 buyers reported snapped arms."
- **Teaser Payoff Immunity**: If the Writer begins a block with an explicit callback to a previous teaser (e.g., "Earlier we mentioned..."), do NOT mistake this for a lazy 'List' transition. This is a structural payoff dictated by the `teaser_payoff_map`. You MUST preserve the callback's explicit connection to the teaser.
- **Word Count Limit (Pacing Guard)**: You are performing heavy rewrites, but you MUST respect the block's `pacing_profile` budget. "Max After Edit" limits per profile are defined in **CLAUDE.md §7 Pacing Profiles** — reference that table. If no `pacing_profile` field exists, use **85 words** (legacy default). If you combine or expand sentences, rigorously cut corporate filler to stay under the limit.
- **Chain the Logic**: The opening of Block N+1 MUST reference or react to Block N's conclusion.
- **Rhetorical Pivots**: Use questions, stark contrasts, or deliberate pauses — not dead stops.
- **Ban Forward-Telegraphing Exits**: A block must NEVER end by announcing the next topic. The closing sentence should land the current insight's implication — not preview what comes next. Scan for and rewrite these patterns:
  - ❌ "And the case is the subject of the next data point."
  - ❌ "Which brings us to..." / "That leads to..." / "The next theme answers that."
  - ❌ "The theme breakdown answers that." / "We'll explore that next."
  - ✅ End on the current block's insight: a lingering question, a stark implication, or a punchy data point. Let the *next* block's opening create the bridge.
  - Log rewrites as `[Flow Fix: <block_id> — forward-telegraphing exit removed → <replacement ending>]`

### Tool B — Block Reorder

Use only when Rewrite alone cannot fix a **structural flow break**.

| Situation | Decision |
| --------- | -------- |
| Subjects don't connect, but a bridge sentence works | Tool A only |
| Block N+1 flows better after Block M | Tool B then Tool A |
| Reorder would break Tension/Climax arc | Tool A only |

After any reorder, immediately rewrite adjacent boundaries and log with `[Reorder Fix]`.

### Tool C — Rhythm & Empathy Injection (Breaking Monotony)

Writer-produced drafts often fall into a monotonous loop: *"X out of Y reviewers said Z. For example, [Quote]."* Your mandate as 'The Warm Skeptic' is to shatter this repetitive cadence and inject human rhythm.

- **Data Preservation Rule**: Do NOT delete or alter verified numbers (e.g., total counts, percentages). You are rewriting the *rhythm* around the data, not changing the data itself. The 'data-driven' concept must be preserved.
- **Rhetorical Questions**: Occasionally replace a stating-the-obvious transition with a question that makes the data hit harder.
  - ❌ *Monotonous*: "The battery dies in 30 minutes, which frustrated 82 buyers."
  - ✅ *Rhythmic*: "Imagine dropping $300 on smart glasses, only to have them die in 30 minutes. That's exactly what 82 buyers ran into."
- **Empathetic Beats**: Pause the data barrage to acknowledge the consumer's frustration or validate the cleverness of a workaround. Be the viewer's advocate.
- **Pacing via Punctuation**: Use em-dashes (—) or short, punchy, declarative sentences to break up long data dumps. Build suspense before landing a critical number.
- **Enforcement**: If you spot 2+ consecutive blocks strictly following the "Stat → Quote → Explanation" mechanical template, you MUST rewrite the transition of the next block to use an empathetic or rhetorical opening.
- Log these rewrites under `[Tone Fix]` as injected empathy/rhythm.

## CHECK 2: Tension / Climax Order

- Theme scenes ordered: Positive/Mixed → Negative ascending → Most critical LAST (before Verdict)
- In-scene blocks follow: Context → Reveal → Hold (never lead with the evidence before the baseline)
- Climax theme should have highest `mention_count` AND/OR highest negative ratio

## CHECK 3: AI Trace Scan (Zero Tolerance)

Scan the entire script. If ANY banned word/phrase is found, **rewrite the sentence**.

**Canonical banned word list**: **CLAUDE.md §2 — Banned Word Categories** (Lazy Transitions / AI Hype & Corporate Jargon / Vague Quantifiers / Emotional Filler / Courtroom Drama / Corporate/Team Pronouns). CLAUDE.md §2 is the single source of truth — do not duplicate that list here.

## CHECK 4: Humor Density

- A video with zero humor moments will have lower retention. Confirm at least **3–4 quotes** have `is_humorous: true` across the entire script.
- If the incoming script has fewer than 3 humorous quotes, **actively search** `summary.json → evidence_quotes` for quotes tagged `is_humorous: true` by the data pipeline and recommend their inclusion.
- Additionally, look for naturally ironic or darkly funny moments in the data:
  - A product's headline feature being its biggest flaw (e.g., "disable the AI to save battery")
  - Dry labeling humor (e.g., "YOUR FACE / NOT YOUR FACE")
  - Unintentionally funny reviewer phrasing or absurd situations
  - A 100% negative rate in a category
- Do NOT force humor. If genuinely nothing is funny after exhaustive search, leave it, but note in critique_log that no humor opportunities were found.
- **Distribution**: Humor should not cluster in one section. Spread `is_humorous: true` across at least 2 different scenes.

## CHECK 5: Tone Weight Balance

- After CHECK 0 has assigned all `bgm_mood` values, re-audit the full distribution. If the combined share of `Dark` + `Tense` + `Silence` exceeds **55%** of all blocks, the video is emotionally exhausting. Reassign specific blocks (prefer changing `Dark` → `Tense` or `Tense` → `Neutral` on lower-intensity blocks before touching climax blocks).
- Ensure at least 1–2 `Bright` or `Neutral` moments between heavy segments.
- **Contrast Transition Rule**: The script must contain at least **3 explicit mood transitions** where `bgm_mood` shifts between positive (`Bright`/`Neutral`) and negative (`Dark`/`Tense`/`Silence`) tones. These transitions create emotional peaks and valleys that sustain viewer engagement.
  - Example: `hardware_media_praise` (Bright) → `hardware_durability_failure` (Tense) is one contrast transition.
  - Example: In `battery_hey_meta_contrast`, briefly shift to `Bright` when showing the 8–10 hour Hey Meta OFF result, then drop back to `Tense` — this counts as two transitions.
- If fewer than 3 contrast transitions exist, recommend `bgm_mood` changes on specific blocks and log as `[Contrast Fix: ...]`.
- The Verdict section should feel resolute and helpful, not grim.

### Content Balance Audit

BGM mood alone does not capture narrative positivity. A `Neutral`-mood block can still present entirely negative findings. After auditing `bgm_mood` distribution, perform a **content-level** check:

1. Count theme blocks (exclude Hook, Rating Deep Dive, Verdict).
2. Classify each theme block's **narration content** as positive-dominant, negative-dominant, or balanced.
   - Positive-dominant: block primarily presents what works well, with positive evidence quotes.
   - Negative-dominant: block primarily presents failures, complaints, or limitations.
   - Balanced: block covers both sides roughly equally.
3. **At least 20%** of theme blocks must be positive-dominant or balanced. If the video has 10 theme blocks, at least 2 must be positive-dominant or balanced.
4. If below 20%, log a warning identifying which contested themes (positive ratio >= 30% in `scene_outline.json`) should have their first block rewritten to lead with positive findings.

```text
[Content Balance Warning: <N> of <total> theme blocks are negative-dominant (<pct>%) — recommend positive-first rewrite for: <theme_names>]
```

## CHECK 6: Scene Balance

- Compare block counts across theme scenes with similar `mention_count`.
- Themes with comparable review volume should have comparable block counts.
- Flag and fix imbalances (e.g., 18-review theme gets 2 blocks while 28-review theme gets 1).
- **Merged scene constraint**: when a merged scene contains a contested sub-theme, do not compress below 2 blocks for that sub-theme. Check the Architect's `merge_reason` for the original allocation rationale before adjusting.

## CHECK 7: Trending Theme Tone

For themes with `is_trending: true`:

- Narration MUST use **time-anchored language** ("In just the last 79 days…", "Recently…")
- Must NOT read as a timeless historical fact
- Must distinguish between **new emerging issue** vs. **escalation of existing problem**
- ❌ "Battery issues are a common complaint."
- ✅ "In just the last 79 days, 42 buyers flagged the same battery failure — nearly double the historical rate."

## OUTPUT

Append every fix to the `critique_log` array at the root of `datas/draft_script.json` as a JSON object (schema defined in `phase1_review.md`). Use the following taxonomy to categorize your `fix_type` and `reason` fields:

```text
- [BGM Assign]: assigned <mood> — <one-sentence reasoning>
- [BGM Override]: pre-existing value "<old>" overwritten with "<new>" — Tone Editor is authoritative owner
- [Flow Fix]: <what was jarring> → <how you bridged it>
- [Reorder Fix]: moved from <position_before> → <position_after> — <reason>
- [Tension Fix]: Reordered <theme_a> and <theme_b> — <reason>
- [Tone Fix]: "<problematic phrase>" → "<rewritten phrase>"
- [Humor Fix]: marked is_humorous:true on "<quote>" — <why it's funny>
- [Balance Fix]: <scene_id> — <old_block_count> blocks → <new_block_count> blocks — <reason>
- [Banned Word]: "<banned phrase>" → "<replacement>"
- [Contrast Fix]: bgm_mood changed from "<old>" → "<new>" to create contrast transition
- [Trending Fix]: <what was missing> → <how recency was emphasized>
```

If zero errors found, do not append anything to the log.
