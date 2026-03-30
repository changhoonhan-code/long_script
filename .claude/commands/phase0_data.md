---
description: ReviewLens Phase 0 - Data Absorption
---

# Phase 0: Data Absorption

This workflow processes raw data from `one_product/` using analysis tools to generate structured data in the `datas/` directory.

## Prerequisite Check

Verify the existence of the following files/directories:

- `one_product/cleaned_reviews.csv`
- `one_product/product.json`
- `one_product/movies/`
- `one_product/photos/`

> [!WARNING]
> If any of the above are missing, output a **warning message** to the user specifying which files are missing and **confirm whether to proceed**.

## Execution Procedure

1. ABSA Review Analysis:

```bash
python tools/absa.py --input-dir one_product/ --output-dir datas/
```

1. Media Metadata Indexing:

```bash
python tools/media_indexer.py --input-dir one_product/ --output-dir datas/
```

1. Data Integration Bridge:

```bash
python tools/data_bridge.py --input-dir one_product/ --output-dir datas/
```

## Showrunner Actions

- **Directly read and synthesize** `datas/summary_architect.json`, `datas/summary_writer.json`, `datas/summary_data_validator.json`, `datas/summary_tone_editor.json`, `datas/summary_visual_producer.json`, `datas/summary_broll.json`, `datas/summary_final_assembler.json`, `datas/summary_head_writer.json`.
- Extract key pros/cons percentages and critical user reviews (Evidence).
- Plan the visual **Hook** and the overall narrative structure.

## Completion Criteria

- `datas/mapped_data.json` successfully saved.
- `datas/summary.json` successfully saved.
- `datas/theme_analysis.json` successfully saved.
