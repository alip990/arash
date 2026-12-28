# Revised thesis

Open [the Word thesis](Revised_Master_Thesis.docx) or [the rendered PDF](Revised_Master_Thesis.pdf). The [implementation report](01_Implementation_Report.md) explains the experiments and the [action list](03_Student_Action_Required.md) identifies outstanding review items.

The Git copy includes the new analysis, supporting Python sources and aggregate results. Standalone images, duplicate archives, private source records, input datasets, model arrays and local office caches are excluded. The documents retain their embedded figures.

For a fresh checkout, place the processed parquet and original LendingClub CSV under `bnpl_thesis_code/data/`. The processed file and fonts are also present in the repository under `../thesis/data/` and `../thesis/fonts/`. For matching figures, copy the fonts to `bnpl_thesis_code/fonts/` and `original/fonts/`. Consult [the verification list](05_Research_Verification.md) for data sources. Run `bash work/run.sh` here to regenerate the analyses and figures. The Word rebuild and structural checks additionally require the local source `original/thesis_v3.docx`. The input manifest includes other local records that are deliberately excluded from Git.

## Proposal-aligned revision

Read the [alignment checklist](06_Proposal_Alignment_Guideline.md#11-checklist-after-implementation), [analysis specification](07_Proposal_Implementation_Plan.md), [responses](02_Review_Response_Matrix.md#proposal-alignment-supplement) and [progress update](Progress_Report_Update.pdf). The original report remains untouched. The two early scripts matrix.py and respond.py now write temporary historical drafts only.

- The full rerun also needs credit_risk_dataset.csv under bnpl_thesis_code/data, the two LendingClub files and the packages in requirements-rerun.txt. Run commands from THESIS_REVISED. Do not fetch raw data from unverified links. Do not commit the data, proposal or model.
- Run `python3 work/test_alignment.py` on aggregate results without training. The complete pipeline `bash work/run.sh` includes the supplementary analysis and regenerates the calibrated model in work/artifacts/s6.joblib. Trust only a locally built artifact. The prototype needs the shipped stage2_lc module, the fitted artifact and matching library versions.
- For a local example after fitting, run `python3 -c 'from work.decision import decide; import json; print(decide(json.load(open("work/example.json"))))'`. This synthetic case is for 36-month proxy loans. The permitted fields and validation rules are in work/decision.py. The grade anchor changes the policy relative to historical repricing.
- Run `bash work/refresh.sh` with the original Word file, generated figures, fonts, LibreOffice, python3-uno and Poppler. Then run `python3 work/qa.py`. The timing table reflects the local benchmark and will change on a rerun. Generate the supplementary report with `python3 work/progress.py` and export it using LibreOffice. The project requires separate approval before institutional submission.
