---
description: ReviewLens Phase 0 - Data Absorption
---

# Phase 0: Data Absorption

This workflow processes raw data from `one_product/` using analysis tools to generate structured data in the `datas/` directory.

## Prerequisite Check

Verify the existence of the following files/directories:
- `one_product/cleaned_reviews.csv`
- `one_product/product.json`
- `one_product/movies/` or `one_product/photos/`

> [!WARNING]
> If any of the above are missing, output a **warning message** to the user specifying which files are missing and **confirm whether to proceed**.

## Execution Procedure
// turbo-all

1. ABSA Review Analysis:
```bash
python tools/absa.py --input-dir one_product/ --output-dir datas/
```

2. Media Metadata Indexing:
```bash
python tools/media_indexer.py --input-dir one_product/ --output-dir datas/
```

3. Data Integration Bridge:
```bash
python tools/data_bridge.py --input-dir one_product/ --output-dir datas/
```

## Showrunner Actions
- **Directly read and synthesize** `datas/mapped_data.json` and `datas/theme_analysis.json`.
- Extract key pros/cons percentages and critical user reviews (Evidence).
- Plan the visual **Hook** and the overall narrative structure.

## Completion Criteria
- `datas/mapped_data.json` successfully saved.
- `datas/summary.json` successfully saved.
