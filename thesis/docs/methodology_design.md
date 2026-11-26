# Methodology Design — Two-Stage Dynamic Profit-Rate Framework for BNPL

**Thesis:** Optimization of credit portfolio and profit rate in the BNPL model using machine learning algorithms
**Status:** v2 — incorporates the adversarial-review action plan (docs/methodology_review_plan.md)

## 0a. Data & data-usage protocol (finalized after Phase-2 verdict)

**Primary dataset:** LendingClub accepted loans 2007–2018 (HuggingFace mirror, CC0;
~2.26M loans). Terminal outcomes only: Fully Paid (0) vs Charged Off (1), individual
applications; ~1.3M loans after filters. Stratified 400k sample for the pipeline,
100k for the model benchmark. Origination-time features only; **int_rate, sub_grade
and installment are excluded from PD features** (endogenous to the rate decision — M2);
grade is kept as a bureau-style rating with an explicit justification. Realized cash
flow (total_pymnt) is used to (a) estimate **LGD empirically** from charged-off
recoveries on the training split and (b) reality-check observed-rate strategies.
**Robustness dataset:** credit_risk_dataset.csv (32,581 consumer installment loans) —
full replication of the protocol.

**Unified data-usage protocol (M1/S1):**
- fit (60%): model training + hyperparameter CV (scoring = average precision — S2)
- val (15%): model selection (val PR-AUC); split 50/50 into val-A (isotonic
  calibration fit) and val-B (GA fitness) so calibration and optimization never share
  data (S1)
- test (25%): touched exactly once, for the final frozen-champion metrics and the
  S1–S5 strategy table with bootstrap CIs (M4)

**Counterfactual pricing band (M3):** all counterfactual rates are constrained to
±300bp around the loan's observed contract rate; take-up and PD are assumed
unaffected within this band (stated assumption). Band sensitivity: 200/300/400bp,
GA re-optimized per band. Because PD is not price-elastic in this data, unconstrained
profit maximization would drive all rates to the ceiling; the band makes the
counterfactual honest and the claim is framed as *band-constrained re-pricing
evaluated on historical outcomes*, an upper bound in the rate-increase direction.

---

## 0. Notation

| Symbol | Meaning |
|---|---|
| `A_i` | purchase/loan amount of applicant *i* |
| `I_i` | annual income of applicant *i* |
| `PD_i` | predicted probability of default (Stage 1 output), `∈ (0,1)` |
| `v_i` | customer value score, `∈ [0,1]` |
| `r_i` | assigned annual profit rate (decision variable of Stage 2) |
| `LGD` | loss given default, baseline assumption 0.60 |
| `y_i` | true outcome: 1 = default, 0 = fully paid |
| `π_i` | profit contribution of applicant *i* |

## 1. Stage 1 — Probability of Default (PD) model

### 1.1 Candidate models (benchmark experiment)

Seven classifiers are compared under an identical preprocessing pipeline, extending the
six-model benchmark protocol of the reference BSc study (Baghi, 2025 — used as related
work/benchmark only):

1. Logistic Regression (ElasticNet, saga) — interpretable baseline
2. Decision Tree
3. K-Nearest Neighbors
4. Random Forest
5. CatBoost
6. XGBoost
7. Soft-voting ensemble of the top-3 by validation F1

**Preprocessing:** outlier removal (domain rules), median imputation for numeric NaN,
grade-median imputation for rate, one-hot encoding (drop_first) for categoricals,
stratified 75/25 train/test split with fixed seed (42). Scaling (StandardScaler) applied
only for scale-sensitive models (LR, KNN).

**Class imbalance:** two strategies compared — (a) SMOTE oversampling on the training fold
only (benchmark parity with the reference study), (b) cost-sensitive weighting
(`scale_pos_weight = N_neg/N_pos` for boosted trees, `class_weight='balanced'` otherwise).
The winner is chosen on validation PR-AUC, not accuracy.

**Hyperparameters:** randomized/grid search with stratified 5-fold CV on the training set
only, scoring = F1 (parity with reference protocol); final comparison additionally reports
AUC, PR-AUC, precision, recall.

### 1.2 Calibration (critical for pricing)

A PD used inside a pricing formula must be *calibrated*, not merely discriminative.
The winning model's probabilities are assessed with a reliability diagram and the Brier
score; if miscalibrated, isotonic regression (fitted on a validation split) is applied.
This step distinguishes the thesis from accuracy-only credit-scoring studies.

### 1.3 Explainability

SHAP (TreeExplainer) global importance and summary plots for the winning model; required
for supervisory acceptability of ML scoring and used to sanity-check economic direction of
top features.

## 2. Stage 2 — Dynamic profit-rate function

### 2.1 Customer value score

```
v_i = w_a · pctl_rank(A_i) + w_i · pctl_rank(I_i),   w_a + w_i = 1,  baseline (0.70, 0.30)
```

Percentile ranks are computed on the training distribution and applied to test applicants
(no leakage). `v` is a single-transaction proxy for customer value; with real BNPL data it
would be replaced by CLV (frequency, tenure, realized margin) — stated limitation.

### 2.2 Rate function (the dynamic-scoring core)

```
r_i = clip( b(g_i) + ρ(PD_i) − δ(v_i),  r_min, r_max )

b(g)    = market anchor: median observed rate of applicant's credit grade g (training set)
ρ(PD)   = risk premium  = min(K_RISK · PD, RISK_CAP)          (increasing, capped)
δ(v)    = value discount = K_VALUE · v                         (linear in value)
[r_min, r_max] = [6%, 30%]
```

Baseline calibration: `K_RISK = 0.15`, `RISK_CAP = 0.10`, `K_VALUE = 0.035`.

**Required monotonicity properties (thesis claim):**
- `∂r/∂v = −K_VALUE < 0` — a $1M-scale purchaser (high `v`) receives a *lower* rate than a
  small purchaser at equal risk;
- `∂r/∂PD = K_RISK > 0` (below the cap) — riskier applicants pay more.

### 2.3 Approval rule (expected profit)

Single-period expected profit of an approved applicant:

```
E[π_i] = (1 − PD_i) · r_i · A_i − PD_i · LGD · A_i
```

Approve iff `E[π_i] > 0`, equivalently iff `r_i > r*(PD_i) = PD_i · LGD / (1 − PD_i)`
(break-even rate). Note the interaction: the value discount can push `r_i` below `r*` for
risky-but-valuable applicants — the framework *prices value, it does not ignore risk*.

### 2.4 Portfolio-level optimization (genetic algorithm)

The closed-form rule fixes `(K_RISK, RISK_CAP, K_VALUE, w_a)` a priori. The GA treats them
as decision variables and searches the parameter vector

```
θ = (K_RISK, RISK_CAP, K_VALUE, w_a, τ)          τ = PD approval cap (hard cutoff)
bounds: K_RISK ∈ [0.02, 0.60], RISK_CAP ∈ [0.02, 0.20], K_VALUE ∈ [0, 0.10],
        w_a ∈ [0.3, 1.0], τ ∈ [0.05, 0.95]
```

**Fitness:** total *realized* profit on a validation subset of the training data
(true outcomes; test set untouched until final evaluation), with a soft penalty if the
approval rate falls below 5% (prevents degenerate approve-nobody solutions):

```
fitness(θ) = Σ_{i approved(θ)} π_i(θ)  −  λ · max(0, 0.05 − approval_rate) · Σ|π|
π_i = r_i·A_i  if y_i=0 ;  −LGD·A_i  if y_i=1
```

**GA configuration (DEAP):** real-coded individuals, population 60, 40 generations,
tournament selection (k=3), blend crossover (α=0.5, p=0.7), Gaussian mutation
(σ = 10% of range, p=0.25), elitism (hall of fame 1), seed fixed. Convergence curve reported.

### 2.5 Strategy comparison (all evaluated on TRUE test outcomes)

| # | Strategy | Approval | Rate |
|---|---|---|---|
| S1 | Approve all | 100% | observed contract rate |
| S2 | Traditional grade rule | grades A–C | observed contract rate |
| S3 | Model + fixed rate | E[π]>0 at observed rate | observed contract rate |
| S4 | Model + dynamic rate (closed form) | E[π]>0 at dynamic rate | `r(PD, v)` baseline calibration |
| S5 | Model + dynamic rate (GA-optimized) | E[π]>0 + PD≤τ | `r(PD, v; θ*)` |

**Realized evaluation:** paid → `+r_i·A_i`; default → `−LGD·A_i` (LGD estimated
empirically from charged-off recoveries). For observed-rate strategies S1–S3 the actual
nominal profit `total_pymnt − funded_amnt` is additionally reported as a reality check.
**Metrics:** approval rate, book default rate (default rate among approved), total profit, ROI
(= profit / approved volume). Stage-1 metrics: AUC, PR-AUC, F1, Brier.

**Statistical inference (M4):** stationary bootstrap over test loans (B = 1000):
95% percentile CIs for each strategy's total profit and for the pairwise differences
S5−S4, S4−S3, S3−S2, S5−S3. Hypotheses: H1 — model-based approval beats rule-based
approval on realized profit (S3>S2); H2 — dynamic value-and-risk pricing beats fixed
contract-rate pricing (S4>S3); H3 — GA portfolio optimization adds profit over the
closed-form calibration (S5>S4). Each Hi is accepted only if the corresponding
bootstrap CI excludes zero.

**Ablations & optimizer baseline (S5):** S4+τ (closed form plus the GA's PD cutoff),
S5 without τ, and a random-search baseline with the GA's exact evaluation budget
(60×41 = 2,460 evaluations). GA multi-seed dispersion (5 seeds) reported.
**Funding-cost sensitivity (S4-ext):** `E[π] = (1−PD)(r−c)·A·D − PD·LGD·A` with
funding cost c ∈ {0, 2%, 4%} and duration factor D = 0.55; S3-vs-S4 ranking reported
per c.

### 2.6 Illustrative case (the "$1M buyer" requirement)

Two test applicants with (near-)equal PD but opposite value scores are traced through the
rate function end-to-end, showing the high-value applicant receiving a strictly lower rate.

### 2.7 Sensitivity analysis

Grid over `LGD ∈ {0.4, 0.5, 0.6, 0.7, 0.8}` and `K_VALUE ∈ {0, 0.02, 0.035, 0.05, 0.07}`:
report total profit and approval of S4/S5 to show conclusions are not an artifact of one
calibration.

## 3. Threats to validity / stated limitations

1. **No price elasticity:** PD is assumed invariant to the offered rate (no
   adverse-selection feedback loop). Defensible for moderate rate ranges; flagged for
   future work with A/B or demand-model data.
2. **Single-period profit:** no NPV/installment timing; LGD is exposure-invariant.
3. **Value proxy:** single-transaction amount+income percentile, not realized CLV.
4. **Dataset representativeness:** consumer installment loans as BNPL proxy (finalized
   after dataset verdict).

## 4. Reproducibility

Fixed seeds (42) everywhere; all code in `thesis/code/`; environment: Python 3.10,
scikit-learn, XGBoost, CatBoost, SHAP, DEAP, imbalanced-learn; all artifacts regenerable
end-to-end by `run_all.sh`.
