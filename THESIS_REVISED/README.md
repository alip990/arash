# Revised thesis

Open [the Word thesis](Revised_Master_Thesis.docx) or [the rendered PDF](Revised_Master_Thesis.pdf). The [implementation report](01_Implementation_Report.md) explains the experiments and the [action list](03_Student_Action_Required.md) identifies outstanding review items.

The Git copy includes the new analysis, supporting Python sources and aggregate results. Standalone images, duplicate archives, private source records, input datasets, model arrays and local office caches are excluded. The documents retain their embedded figures.

For a fresh checkout, place the processed parquet and original LendingClub CSV under `bnpl_thesis_code/data/`. The processed file and fonts are also present in the repository under `../thesis/data/` and `../thesis/fonts/`. For matching figures, copy the fonts to `bnpl_thesis_code/fonts/` and `original/fonts/`. Consult [the verification list](05_Research_Verification.md) for data sources. Run `bash work/run.sh` here to regenerate the analyses and figures. The Word rebuild and structural checks additionally require the local source `original/thesis_v3.docx`. The input manifest includes other local records that are deliberately excluded from Git.
