# Historical 65-item draft only. Keep the reviewed master files intact.
from matrix import rows
from collections import Counter
from pathlib import Path
import re
notes="""C1|F|3.3, 3.12.1, 4.13|Kept original estimates exploratory. Original indices excluded before drawing 400,000 mature loans. Benchmark restricted to fitting IDs. Assertions guard all splits and fold-specific preprocessing.
C2|P|3.8, 3.12.1, 4.7, 4.13|Recalculated the original net-loss-only case and fitted grade-specific net recovery and payment ratios. Reported validation, test and vintage residuals. Dated collections remain unavailable.
C3|F|3.7–8, 4.9–10, 5.2|Removed the bound, reproduced contractual receipts and separated repricing from historical selection. Effects on demand remain unidentified.
C4|F|4.8, 4.13.2, Tables 4-13–14|Compared the same approvals at the ceiling and +100 bp, as well as random search, original and shuffled discounts. S5 trails the ceiling by USD 2.51m on the same book.
C5|F|1.6, 3.2, 3.12, 5.5|Restricted inference to terminal originations and added a mature single-term sample. No claims about rejected applicants.
C6|P|3.12.1, 4.12.1, 4.13.3|Added 2007–10 fit, 2011 calibration and tuning, 2015 test with 36-month term. Original and supplementary comparisons are retrospective. As-of records unavailable.
C7|P|3.11, 4.12.3, 5.4|Added assumptions on fees and collections. Varied PD and interest collected after default. Without short-term labels these remain sensitivities.
C8|P|2.6, 3.7, 4.13.2–3|Tested constant and shuffled proxies. Compared income gaps conditional on PD, grade and size with analytic uncertainty. No repeated customer histories.
C9|F|3.11.1, 4.10, 4.13, 5.3|Separated new terms from acceptance composition. Evaluated fixed parameters across all cells and reported worst gap and loss relative to cell-specific tuning.
C10|F|1.5–6, 3.10, 4.13|Specified the primary contrast before supplementary analysis. Reported paired intervals, month clusters and fixed-test sensitivity. These remain conditional analyses.
B1a|F|Title, 1.1–6|Specified population, objective and portfolio restrictions, separated the predictive and financial questions, qualified local implications.
B1b|P|Both abstracts, 1.2–6|Replaced headline results with the mature-cohort analysis and retained the original USD 42.50m result in Chapter 4. Confirm the revised title before filing.
B2a|F|2.5–10|Distinguished portfolio dependence, threshold, pricing, merchant effects and long-run relationship value.
B2b|P|2.3, 2.6, 2.9|Added Stein and compared mechanisms with [42] and [45]. Narrowed priority claims. An original search log cannot be reconstructed.
B3a|P|3.2–12|Documented selection overlap, timing, net cash states, demand assumptions and historical rate dependence. No evidence of actual alternative offers.
B3b|P|3.8–12|Specified annuity at zero, interest, discounting, PD cap, approval rule, penalty and data safeguards. Institutional review status needs confirmation.
B4a|F|4.4–13|Separated expected from outcome payoffs on common loans. Added signed SHAP, alternative anchors, fixed-policy scenarios, mature cohort and simple benchmarks.
B4b|F|Figures 4-4–7, Tables 4-5, 4-12–14|Redrew three figures, identified original search curve, supplied funding, returns and matched-book comparisons. Complete numerical alternatives in results/main_policies.csv.
B5a|F|5.2–4 and Table 5-1|Removed unmeasured operational claims. Compared two calibrated learners under S4, restricted conclusions to stated comparisons.
B5b|F|5.2, 5.4–6|Replaced equivalence language with uncertainty. Added prerequisites, monitoring, affordability checks and stopping criteria.
D1|F|Abstracts, 1.1, 2.2|Specified products, added provider terms [5], avoided universal price claim.
D2|F|3.2, 4.2|Aligned minimum to 5.31% using parquet.
D3|F|3.4, 4.3, 4.13|Separated benchmark and policy tests and defined average precision. Explained single-family selection despite close scores.
D4|F|3.5, 4.4, Table 4-12|Reported ties, before/after discrimination and prevalence baseline. Compared calibrated contenders.
D5|F|3.7, 4.6|Added controlled 12.8% versus 10.7% arithmetic example and clipping qualifications.
D6|F|3.8.3, 4.11.1|Corrected last-payment proxy. Described partial discounting precisely and removed funding-cost equivalence.
D7|F|3.6, 4.5, Figure 4-4|Recomputed signed raw contributions and feature correlations. No causal inference or guarantee of valid explanations.
D8|F|4.7|Computed PD-weighted and outcome-based amounts under both formulas. Kept each matching S3 cash amount.
D9|F|4.8–9|Labelled the weight inactive. Reconstructed the paired early H1 interval at USD 14.49–18.53m.
D10|F|4.9, Table 4-13|Added 4.31% versus 3.10% and full per-dollar supplementary returns.
D11|F|4.12.3, 4.13.3|Added two-by-two grade feature and anchor test. Clarified S1 approves everyone.
D12|F|4.12.4–5|Corrected optimization/evaluation sequence and restricted frontier claims. Removed unsupported claim of artificial records and documented the mirror.
D13|F|Appendix A and replication files|Corrected paths, timing, seeds and scripts. Pinned the rerun separately from unrecorded original versions.
D14|F|[16], [48]–[50]|Used final journal issue, cited both data sources and referenced the proposal without a fabricated award date.
D15|P|Front matter and English abstract|Removed unused dedication and acknowledgement instructions, fixed isolated date and revised language. Personal fields and official forms remain.
G1|F|1, 3.12, work/models.py|Recorded the comparison before re-estimation, described the cohort sequence and automated separation.
G2|P|3.12, 4.7, 4.13|Disclosed residual errors by year and grade. Net receipts are used once. Exact dated reconciliation requires transaction histories.
G3|F|4.13 and Tables 4-12–14|Refitted six fixed learners, voting comparison, calibrated finalists and policy. Preserved historical tables rather than relabelling them.
G4|F|4.10, 4.13|Compared fixed and retuned responses, simple controls and matched outcomes.
G5|P|3.12, 4.12–13, 5.4|Tested short-horizon assumptions and reported conditional gaps. Local underwriting and actual BNPL outcomes remain outside the file.
G6|P|Throughout, Appendix A|Updated navigation, references, title and results. Official forms and native Word pagination require confirmation.
V1|F|3.3, 3.12.1, 4.13|Rebuilt outer holdout and distinguished exploratory primary measure selection in the original run.
V2|F|3.8, 4.7, 4.9|Added like-for-like cash comparison and isolated duplicated interest and residual bias.
V3|F|Abstracts, 4.9–10, 5.2|Added USD 1,881 contractual difference, fixed-rule grid and separate random search evidence for both runs.
V4|F|4.12.1, 4.12.3, 4.13|Added risk and partial-collection stress tests and separated time, term and recovery limitations.
V5|P|Front matter, Appendix A, [50]|Retained unsigned placeholders, used the proposal and rerun versions, rendered refreshed indexes. Confirm official fields.
N6|F|Word file and PDF|Retained native equations, headers, live contents fields, source footnotes, five chapters and appendices.
N7|P|Front matter, Appendix A, 4.12.5|Separated known and unknown metadata. Secondary data cannot supply cash histories.
N8|F|Abstracts, Chapters 1–5|Revised language and adjusted captions, bidirectional intervals, legends and table grouping.
N9|F|1.5, 4.13, 5.2, Table 5-1|Carried unfavorable comparisons into conclusions instead of choosing the most favorable model or sample."""
answers=[
('1.2, 3.3','Model approval is conditional on a prior reference rate. A new lender lacks this historical contract and needs a validated anchor.'),
('3.2, 5.5','Contractual comparisons concern retained historical loans only. Outcomes for declined offers remain unknown.'),
('3.3, 3.12.1','Exclude both historical draws, split first and select within fitting only. Any selected learner or rule can change.'),
('3.4, 4.4, 4.13','Average precision evaluates ranking. Compare calibrated losses, calibration close to break-even and the resulting retained loans.'),
('3.8, 4.7','100 funded less 60 collected is 40 lost. Crediting 10 interest twice would give 30. Net all receipts once.'),
('4.7','The outcome payoff retains scheduled interest and a biased default state even with known labels. PD calibration cannot repair either.'),
('4.7–9','The selected sets change from 67,707 to 99,600. Hold the evaluation rate and observed cash fixed across masks.'),
('3.7–8, 4.10','An incremental bound would require restrictions on both response functions. A discount attracting profitable customers can reverse the argument.'),
('4.13.2','Compare the same loans, valuation and price limits. The ceiling undermines a personalization premium but lies outside the five-parameter family.'),
('3.7, 4.8, 4.13','With a zero coefficient, changing the weight leaves the rate unchanged. Repeat-margin data would test long-run value.'),
('2.3, 3.11, 5.3','Distinguish offer take-up and default conditional on take-up. Identification requires offer histories and credible price variation.'),
('4.12–13','Only outcomes actually known then qualify. The 2011 cutoff allows maturity but late collections still prevent an exact as-of exercise.'),
('4.12.3','The short PD is unknown. Halving it lowers the fee threshold from 7.41% to 3.71% in the zero-rate example.'),
('4.13.3, 5.4','Anchors and principal composition can change observed gaps even when the discount is zero. Investigate residual disparity before deployment.'),
('5.7','The valuation and approval mask can change the ranking, and price-level gains alone do not establish value from personalization.')]
a={x[0]:x[1:] for x in [s.split('|') for s in notes.splitlines()]}
for i,(l,x) in enumerate(answers,1):a['E'+str(i)]=('F',l,x)
status={'F':'Fully implemented','P':'Partially implemented','D':'Requires additional data','S':'Requires student decision','N':'Not implemented (with justification)'}
assert set(a)==set(x[0] for x in rows)
out=['# Review response matrix','', 'The available consolidated report is mapped by chapter (B), ranked issues (C), detailed corrections (D), defense questions (E) and priorities (G). A and F are overall judgments addressed by C and G. V denotes REVIEW-v3 sections and N denotes the revision notes and cross-document instructions. E records an answer supported by the thesis, without implying that a defense has taken place. Locations are revised section numbers, with chapter first.','', '| Review ID | Professor’s comment | Action taken | Location in revised thesis | Status |','|---|---|---|---|---|']
p=Path('work/initial_plan.tmp')
s=p.read_text()
for i,c,l,lev,act in rows:
 k,where,ex=a[i]
 out.append('| '+' | '.join([i,c,ex,where,status[k]])+' |')
 s=re.sub(r'(?m)^(\| '+i+r' \|.*? \| )[^|]+ \|$',lambda m:m[1]+status[k]+' |',s)
p.write_text(s)
Path('work/initial_matrix.tmp').write_text('\n'.join(out)+'\n')
print(Counter(x[0] for x in a.values()))
