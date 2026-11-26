# Methodology Action Plan — Merged Adversarial Findings

**Dedupe note.** The 15 raw findings collapse to 12 distinct issues. Three findings on test-set model selection (econometrics, ml-rigor, committee) are merged into M1; three on `loan_int_rate` as a PD feature into M2; three on validation-split double duty (calibration + GA fitness) into S1; three on missing uncertainty quantification into M4 (inference) + S6 (multi-seed robustness).

**Unified data-usage protocol (adopt this once — it resolves M1 and S1 consistently):**
- **fit (60%)**: training, hyperparameter CV, cross-fitted isotonic calibration.
- **val (15%)**: model/ensemble selection + GA fitness (a declared "development set").
- **test (25%)**: touched exactly once, for the final S1–S5 table and frozen-champion metrics.
Put this as a split diagram in the methodology chapter.

---

## MUST-FIX

### M1. Model selection is done on the test set, which is then reused for final evaluation (econometrics, ml-rigor, committee)
The design doc says selection is on validation PR-AUC; the code selects on test. **Exact changes:**
1. `/home/alireza/codes/arash/thesis/code/stage1_benchmark.py`: in `main()`, add `Xv, yv = d["X_val"], d["y_val"]` and `Xv_s = scaler.transform(Xv)`. In `run()` (line 63), also compute `prob_val = best.predict_proba(X_val)[:,1]` and write `val_AUC`, `val_PR_AUC`, `val_F1` columns alongside test metrics.
2. Build the VotingTop3 (lines 167–169) from the top-3 by `val_PR_AUC`, not test `PR_AUC`.
3. `/home/alireza/codes/arash/thesis/code/stage2_dynamic.py` `build_winner()` line 40: sort by `["val_PR_AUC", "val_AUC"]`.
4. In the thesis, present Stage-1 comparison tables as validation-based; report test metrics only for the frozen champion. Fix the doc's "top-3 by validation F1" wording (code uses PR-AUC) and state explicitly that only single models (not the voting ensemble) proceed to Stage 2 — `build_winner()` line 39 already excludes it.
5. Re-run the pipeline and confirm the winner/ordering (likely unchanged — say so if true).

### M2. `loan_int_rate` is a PD-model feature: endogenous, unavailable at decision time, contradicts the re-pricing logic (econometrics, ml-rigor, committee)
**Exact changes:**
1. `/home/alireza/codes/arash/thesis/code/prep.py` lines 18–19: delete `"loan_int_rate"` from `NUM_COLS`. Keep the column in `df` — it is still legitimately used as the observed rate for S1–S3 evaluation and as the source of the grade-median anchor `b(g)` (stage2_dynamic.py line 268).
2. Keep `loan_grade` as a feature, with one defending paragraph: it is a bureau-style rating available pre-pricing (an explicit, documented judgment call).
3. Retrain the full benchmark (rides with the M1 rerun) and report the AUC/PR-AUC delta from dropping the rate — a small drop with a deployable model is a stronger position than a higher, dismantlable AUC.
4. Add a short price-endogeneity paragraph to methodology sec 3.

### M3. GA objective has a built-in corner solution under 100% take-up; "GA-optimized pricing" is currently a raise-all-rates machine (econometrics)
With zero elasticity, fitness is strictly increasing in every approved rate, so the GA drives `K_RISK`/`RISK_CAP` to their upper bounds and `K_VALUE` to 0. **Exact changes (pragmatic route, not a full demand model):**
1. Constrain counterfactual rates to a band around the observed contract rate: extend `dyn_rate()` (stage2_dynamic.py line 157) with optional args `cr, band=0.03` and apply `r = np.clip(r, cr - band, cr + band)` before the `[RATE_MIN, RATE_MAX]` clip. Apply identically in `run_ga.evaluate()` (pass `contract_rate[ival]` into `run_ga`) and in the S4/S5 test computations (lines 273, 293). State the assumption: take-up is unaffected within ±300bp of the market rate for that borrower.
2. Report whether each theta* component sits on its search bound (compare `theta` to `BOUNDS`, line 188; print and store a flag in `stage2_results.json`). If bounds bind, say so.
3. Rerun with band ∈ {200, 300, 400}bp as a sensitivity row.
4. Reframe the S5 claim in the thesis: "band-constrained counterfactual re-pricing evaluated on historical outcomes", not "optimal pricing"; note the adverse-selection direction of bias (results are an upper bound for rate increases).

### M4. Headline profit comparison has zero statistical inference and the methodology chapter lacks hypotheses (committee, ml-rigor, econometrics)
**Exact changes:**
1. Add a `bootstrap_ci()` helper to stage2_dynamic.py: resample test indices (n=1000), recompute per-strategy total profit and ROI plus pairwise differences S5−S4, S4−S3, S3−S2; write 95% percentile CIs into `strategy_comparison.csv`. Declare statistical ties where a difference CI covers 0. (~30 lines; profit is heavy-tailed, so this is the single most defense-critical addition.)
2. Add to the methodology chapter: explicit RQs, H0/H1 statements mapped one-to-one to the bootstrap tests (e.g., H1: dynamic pricing yields higher portfolio profit than fixed-rate approval), and the standard design-classification paragraph (applied, quantitative, ex-post-facto on historical data) expected by an Iranian MSc committee.

---

## SHOULD-FIX

**S1. Decouple isotonic calibration from GA fitness** (econometrics, ml-rigor, committee). In `calibrate()` (stage2_dynamic.py lines 88–99), the isotonic is fitted and scored on the same val split the GA then optimizes against. Cheapest fix: split `idx_val` 50/50 — fit isotonic on val-A, feed GA out-of-sample PDs from val-B. Cleaner: `CalibratedClassifierCV(method="isotonic", cv=5)` on the fit split, leaving val entirely clean. Either way, drop or relabel `brier_cal_val` (line 97) as in-sample.

**S2. Retune with a probability-quality metric.** Change `scoring="f1"` to `scoring="average_precision"` (or `"neg_log_loss"`) in all GridSearchCV/RandomizedSearchCV calls in stage1_benchmark.py; keep F1 as a *reported* metric for parity with the reference BSc benchmark. One-word change per search; rides with the mandatory M1/M2 rerun. Add one justifying paragraph.

**S3. Move imputation after the split.** prep.py lines 27–29 impute with full-dataset medians before `splits()`. Restructure: filter rows in `load_clean()`, split, then compute `person_emp_length` median and per-grade `loan_int_rate` medians on `idx_fit` only and apply to val/test. Confirm results unchanged to within noise and state that.

**S4. Add cost of funds and amortization to the sensitivity analysis.** Extend the grid (stage2_dynamic.py lines 323–336) with `c ∈ {0, 0.02, 0.04}` and a duration factor `D ≈ 0.55`: `ep = (1-pd)*(r-c)*A*D - pd*LGD*A`. Show the S3/S4/S5 ranking is robust; state the direction of each bias in the text.

**S5. S4-vs-S5 ablations and an optimizer baseline** (committee). S5 differs from S4 in three ways at once (tuned theta, extra tau cutoff at line 295, profit-directed optimization). Add: (a) S4+tau row and S5-without-tau row; (b) random search with the same 2,400-evaluation budget — if it matches the GA, present GA as one implementation of validation-based tuning; (c) extend the sensitivity grid to S5 (the doc already promises this); (d) one sentence justifying the S4 constants or labeling S4 an untuned illustration.

**S6. Multi-seed robustness appendix.** Rerun the pipeline over ~5 split seeds and the GA over ~5 seeds; report mean ± sd of headline metrics and theta* dispersion in an appendix. Keep seed-42 as the headline run.

**S7. Move StandardScaler inside the CV pipelines.** stage1_benchmark.py line 58: add `("scaler", StandardScaler())` as the first step of the LR/KNN pipelines instead of pre-scaling; delete the module-level scaler. Trivial; rides with the rerun.

**S8. Terminology and BNPL deployment section** (writing only). (a) If "dynamic" is in the approved title, add a definitional subsection: rate varies per applicant and theta is re-estimated per period; acknowledge it is not intertemporal dynamic pricing; otherwise rename to "personalized risk- and value-based pricing". (b) Add a deployment-mapping section: map r_i to admissible BNPL levers (merchant fee, service fee, limit, tenor), rerun S4/S5 once with `RATE_MAX` at the applicable regulatory cap (one-line change, report as a scenario), propose policy-rate anchoring for the b(g) cold-start, note Islamic-contract (murabaha margin) compatibility.

**S9. Give the value discount an honest label** (econometrics). Do not claim K_VALUE is profit-optimal — within the model it cannot be. Declare it an exogenous commercial/retention constraint and report its shadow price: the existing sensitivity grid already contains `K_VALUE=0` (column 0 of `sens`), so profit forgone per K_VALUE level is a table you already computed. Reconcile the "$1M buyer" example with whatever the GA actually chooses for K_VALUE (expected: ~0 — say so and interpret it).

---

## DEFEND-AS-IS

**D1. Risk premium slope below the actuarially fair loading; grade anchor partially double-counts risk** (minor). Defense: all strategies share the same b(g) anchor, so the distortion is common-mode and does not drive the S3–S5 comparison; the approval rule (E[pi]>0), not the premium, enforces break-even, so underpriced marginal risk is rejected rather than booked; the GA's K_RISK range (up to 0.60) can restore the fair slope where it matters. Optionally add one diagnostic plot of r_i vs r*(PD_i) showing how much of the approval boundary is set by pricing vs rejection.

**D2. Residual PD rate-invariance / no demand model within the ±300bp band (after M3).** Defense: the dataset contains no offer/decline data, so take-up elasticity is unidentifiable from it; the band keeps counterfactual rates within observed within-grade market dispersion; this is the standard limitation of profit-based scoring on accepted-loans data (reject-inference literature), and the direction of bias is stated explicitly.

**D3. Single-period profit model beyond the c/D sensitivity (no NPV, opex, prepayment).** Defense: standard simplification in the profit-scoring literature; S4 sensitivity (after S4-fix) shows the strategy ranking is robust to funding cost and duration; remaining biases are stated with direction.

**D4. Voting ensemble reported but not carried into Stage 2.** Defense: calibration, SHAP, and retraining require a single estimator; the ensemble is included for benchmark completeness only. (Requires the one-sentence doc alignment in M1 — then it is a design choice, not a discrepancy.)

**D5. US consumer installment-loan dataset as a BNPL proxy.** Defense: public, replicable, directly comparable to the reference BSc benchmark, with the BNPL lever mapping handled in the S8 deployment section. State openly that magnitudes are illustrative; the contribution is the pipeline and the comparative methodology, not the dollar figures.

---

**Suggested execution order:** M2 + S2 + S7 + S3 (all require the same retrain) → M1 → S1 → M3 + S5 → M4 → S4 + S9 → S6 → S8/writing. Total code effort is roughly two to three working days plus one overnight multi-seed run.

Files referenced: `/home/alireza/codes/arash/thesis/code/prep.py`, `/home/alireza/codes/arash/thesis/code/stage1_benchmark.py`, `/home/alireza/codes/arash/thesis/code/stage2_dynamic.py`, `/home/alireza/codes/arash/thesis/docs/methodology_design.md` (doc path assumed under docs/).