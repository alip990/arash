# Implementation report | Revised Master’s thesis

**Decision for the student and supervisor** — Use the revised Word document for academic review and the PDF for page references. The title is the one in the accepted proposal, word for word, and must not be changed. The abstracts and §1.6 state that LendingClub is proxy data and BNPL is simulated. The unsigned forms and personal details remain open.

## Record of the work

The original v3 Word file and PDF are unchanged. The source copy, Baghi undergraduate proposal, reviewed reports and packaged supporting code are under `original/`. The executable copy is under `bnpl_thesis_code/`. The raw LendingClub CSV was copied from the local project. All new code, results and reports reside in this directory.

The requested six files, from `01_Executive_Evaluation.md` through `06_Final_Examiner_Report.md`, and the directory `THESIS_REVIEW` were absent. This response covers the consolidated independent examiner report, the five sections of REVIEW-v3, the revision notes and the student's implementation instructions. The earlier methodology planning memo in thesis/docs informed the supplementary checks. No responses are attributed to unseen reports.

The correction plan preceded edits and new outcome evaluation. Statuses were updated after implementation. This is a documented analysis specification, not a prospectively registered study. The database, previous results and failure modes were already known.

Claude Code with model `claude-opus-5-6` and medium effort was used for a second methodological reading. The consultations covered net losses, historical information timing, and interpretation of de-identified aggregate results. No thesis file, applicant rows or personal records were supplied to the model. The numerical results come from local computations. The student must independently understand and approve this work and comply with the university's disclosure requirements.

## Chapter-by-chapter implementation

| Part | Changes | Evidence and revised locations |
|---|---|---|
| Front matter | Restored the accepted proposal's Persian and English titles. Updated abstracts, declaration title and spine. Removed optional blank dedication and acknowledgement instructions. Kept provisional official pages unsigned. | PDF 1–7 and 97–100 |
| 1 | Separated the model comparison from H1. Defined fixed historical rates per loan, eligibility, the lender’s decision, conditional repricing and the primary supplementary comparison. Limited Iranian generalization. | Printed pp. 1–8 |
| 2 | Distinguished merchant and lender returns, relationship income, one-off exposure, customer demand, loan selection and portfolio dependence. Added a comparison to Stein and product evidence. Removed unsupported priority claims. | §§2.2–2.10 |
| 3 | Documented sample reuse, earlier imputation, model selection, default-state accounting, timing, zero-rate handling, discounting, price bounds, penalties and uncertainty. Added a separately identified design for mature loans. | §§3.2–3.13 |
| 4 | Retained the original experiments. Corrected the forecast/outcome distinction, rebuilt signed SHAP, reconciled actual and repriced amounts, varied BNPL risk and collections, tested fixed coefficients and implemented two new evaluations. | §§4.4–4.16, Tables 4-12–17, Figures 4-4, 4-5, 4-7, 4-10 |
| 5 | Replaced blanket claims with conditional answers for each hypothesis. Explained why volume, price, cohort and recovery matter. Added operational prerequisites and stop criteria. | §§5.2–5.7, Table 5-1 |
| Appendices and references | Corrected run commands and paths, separated historical from rerun versions and added sensitivity to seeds. Retained the glossary. Renumbered references in first-use order. | Printed pp. 70–79, results/citation_map.json |

## What was re-estimated

The historical run is retained because overwriting it would hide a material result. With the original sample, a model fitted from the saved winning configuration reproduced the Brier score and the original S1 cash total. With actual labels the early formula yields USD 1.81m and the term formula USD 212.47m. With predicted probabilities the corresponding values are USD 4.62m and USD 214.75m. Observed surplus is USD 43.19m. Removing separate pre-default interest alone leaves USD 163.45m expected. This explains the need for an additional analysis. The early S3 minus S2 **observed** contrast was USD 16.48m with a paired interval of 14.49 to 18.53m. The later approval mask gives −0.32m with an interval spanning zero.

The new random analysis retained only 36-month loans issued through 2015 and excluded the union of both earlier random draws, leaving 430,664 eligible rows. A 100,000-row outer test was reserved first. A 300,000-row development draw was split into 240,000 for fitting and 30,000 each for calibration and tuning. The comparison used an internal 80,000/20,000 split from fitting. The six fixed candidate families and their top-three vote were rerun. Selection followed validation average precision among individual models. The vote scored slightly higher and was retained as a comparator. This is a focused robustness experiment with fixed configurations. The complete historical hyperparameter and SMOTE search was not repeated.

The expectation uses grade-specific ratios estimated on fitting data. For repaid loans, divide aggregate observed surplus by aggregate scheduled interest. Multiply this ratio by the candidate loan's scheduled interest. For charged-off loans, divide aggregate net receipts after funded principal by aggregate principal. Multiply by candidate funded principal once. Combine the two outcomes with calibrated PD. This approximation explicitly avoids crediting interest twice. It leaves within-grade differences, collection expenses and timing unresolved. Approval is evaluated separately using observed historical cash and the original hypothetical interest transformation.

The time sensitivity exercise uses the same fixed term, all eligible 2007–10 loans for fitting, a 2011 split for calibration and tuning, and all eligible 2015 loans for testing. It is a different retrospective sample, partly overlapping the supplementary random analysis and previous work. The snapshot contains later information about recoveries. It cannot reconstruct a live 2015 book.

## Evidence that changes the conclusions

| Question | Corrective result | Interpretation |
|---|---|---|
| H1, S3 minus S2 | +USD 15.32m observed, loan interval 14.10 to 16.47m. Nominal returns 8.41% and 8.44%. | S3 funds USD 184.85m more. It earns slightly less per funded dollar and slightly less in total than keeping the entire historical test book. |
| H2, S4 minus S3 | −USD 1.79m simulated. Month interval −5.18 to +1.45m. | Selection adds USD 0.20m. Repricing subtracts USD 1.99m. On the S4 book the average change is +33.60 bp per loan but −11.22 bp when weighted by principal. |
| H3, S5 minus S4 | +USD 50.77m simulated. Same-book ceiling exceeds S5 by USD 2.51m. | An advantage over this untuned comparator does not identify a benefit from individualized pricing. The ceiling is a diagnostic control outside the tuned family. |
| Unknown response | Both fixed parameter sets beat S3 in 5 of 12 respective environments. The original individually retuned rules won in 12 of 12. | The grid gives no probability distribution for demand. Five wins cannot be interpreted as a success probability. |
| Calibration over time | In the mature random sample S1 expected USD 103.41m against 104.00m actual. For the later vintage USD 310.43m against 237.07m. | Aggregate agreement within a mixed cohort is insufficient evidence of transfer. |
| Stability | Five development partitions yielded H1, H2 and H3 means of +15.36, −1.76 and +50.72m. A second check varied only the GA seed. | Same outer test, same selected family. These are sensitivity checks, not five independent replications. |

## Audit trail and replication

From THESIS_REVISED, with the local input copies present and the dependencies in `requirements-rerun.txt` installed, use the commands below. The thesis source files are read-only inputs. Analyses replace generated files in work and results.

```bash
sha256sum -c work/input.sha256
bash work/run.sh
sha256sum -c work/before.sha256
bash work/refresh.sh
python3 work/qa.py
```

The renderer uses LibreOffice, system Python with UNO and Poppler. The two passes populate the native Word field caches from Writer's refreshed indexes. The original figures and archived scripts remain in the copied package. Avoid running its old full pipeline in place because it writes into the original result paths on which the checks depend. The smaller reading archive deliberately omits input data, model arrays and the student's source records. It is not a self-contained reproduction environment.

| Output | Source and method |
|---|---|
| Historical Tables 4-1–11 and original diagnostics | bnpl_thesis_code/results and results/v2 inside that package. work/legacy.py reconstructs common-book checks in results/legacy.txt. The earlier report’s external ceiling calculation is available in original/examiner_checks.py. |
| Main and time benchmark | work/prepare.py and work/models.py, results/*_benchmark.csv and *_models.csv. Configuration values reside in machines(). |
| Tables 4-13–14, residuals and group comparisons | work/policy.py, results/*_policies.csv, *_contrasts.csv, *_grade.csv, *_year.csv and *_fair.csv. Search parameters appear in work/policy.log. |
| Fixed response and shorter horizon | work/scenarios.py, results/frozen.csv and short.csv. The original interest transformation reproduces the saved S5 aggregate. |
| Loan selection versus pricing | work/bridge.py, results/bridge.txt, bridge.csv and net_grid.csv. The check independently reconstructs S4. |
| Sensitivity to seeds and plots | work/stability.py, results/stability.csv, work/graphics.py and results/signed.csv. Stability uses millions, policy exports use dollars. |
| Document creation | work/build.py with additional.py and finalize.py, work/render.py and work/refresh.sh. Pinned package versions describe the present environment only. |

## Earlier methodology memo

M1–M4 and S1–S3, S7 are covered by the separation, score choice, model pipelines, exclusion of direct rate predictors and inference checks. S4 is partly addressed by discount sensitivity. Real funding cost needs contract and funding records. S5 and S6 are addressed by the threshold comparisons, matched search budgets, fixed-family partition and GA stability tests. S8 and S9 are addressed through explicit product scope, an untuned baseline, discount controls and recognition that actual contract restrictions are unknown. No jurisdiction-specific rate ceiling or religious-contract ruling was assumed. The memo's D1–D5 defenses are treated as limitations and design choices. In particular, grade affects multiple stages, repricing is unobserved, nominal receipts omit costs, voting is a comparator, and LendingClub provides proxy data.

## Proposal alignment round | 29 December 2026

The original working version is preserved locally under original/pre_alignment. The separate eight-page Master’s proposal was inspected locally and excluded from the package. Its blank approval sections do not establish formal sign-off. The consolidated review still has 65 entries. Thirty additional checks appear as P1–P30 in 00 and 02.

| Location | Changes and evidence |
|---|---|
| Front matter and Chapter 1 | Kept both exact titles, added the named supervisor and provisional program, led both abstracts with BNPL, restored the three questions and objectives. Table 1-1 distinguishes implementation from proposal scope. H1–H3 now inform question 3. |
| Chapter 2 | Connected scoring benchmarks, calibration, technology and credit decisions. Cited four verified proposal works. Preserved attribution to the distinct undergraduate proposal. |
| Chapter 3 | Retained the original design. Added the MLP and a separately identified analysis selected on validation. Previous profit–approval optimization does not substitute for the new profit–risk search. Defined timing, price assumptions, the gap, risk and return denominators. |
| Chapter 4 | Added §§4.13.4–4.16, Figure 4-10 and Tables 4-15–17. Clarified that the original H1, H2 and H3 cash comparisons differ from formula columns. Historical prices, repricing and modeled response are separated. |
| Chapter 5 and Appendix C | Rebuilt Table 5-1, answered the three questions, added regulator guidance and operating instructions. No claim of superiority, real BNPL performance or market share. |
| Progress report | The dated [correction](Progress_Report_Update.pdf) updates results, all nine progress items and pending tasks. The original report is preserved. No update was sent externally. |

### What changed the interpretation

- Among 4,929 feasible parameter vectors at seed 2026, 32 distinct objective pairs were nondominated within the parameterized policy family. The S2 risk ceiling was slack. The chosen policy essentially discarded the value discount. The validation ceiling control was feasible and earned USD 35.07m versus USD 34.29m at the same weighted risk. Adding this control changes the frontier. The policy was kept fixed for the exploratory comparison.
- On 73,821 selected loans, contractual surplus was USD 83.28m versus USD 88.57m for S2. Repricing produced USD 119.55m under fixed behavior. The ceiling yielded USD 122.06m. S6 beat S3 in only 1/12 response scenarios on the main test and 3/12 in 2015. This is separate from the S5 comparison.
- The 2015 transfer reused 13,775 loans from main validation and exceeded the 100 bp gap limit. It is a stress test. Income groups are defined from validation and include ties. No threshold was retuned after observing the test.
- The early marker was 497/83,501 after excluding test observations. Its timing and the assumed 46.4% loss severity cannot identify a six-week BNPL default rate. For the zero-interest purchase with a 4% fee, break-even default was 11.49% before omitted costs.
- The local prototype uses the grade median as band center and substitutes requested principal for funded amount. Backtest surplus is not a forecast for the prototype.

### Reproduction and assistance

Run instructions are in [README](README.md). work/mlp.py produces results/mlp.csv. work/front.py and work/robustness.py produce front.csv, selected.json and front_stability.csv. work/evaluate_s6.py checks the five historical policy totals before writing s6_test.csv and s6_grid.csv. work/weekly.py produces weekly.csv, weekly_info.json and age.csv. work/decision.py writes latency.json, work/example.json and a local model. work/alignment.py inserts the text, tables and figure during the original build.

Claude Code (Opus 5.6, medium) drafted the weekly simulation, decision module, aggregate checks and operational guidance, and reviewed the optimization and selected manuscript passages. Codex integrated and corrected the drafts, ran the computations and tests, checked sources and rendered the documents. This record supports an accurate student disclosure. Neither automated reader supplies academic approval.
