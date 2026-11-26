# English Summary — MSc Thesis
## Optimization of Credit Portfolio and Profit Rate in the BNPL Model Using Machine Learning Algorithms
**Student:** Arash Baher · **Date:** July 2026 · **Full Persian thesis:** `پایان‌نامه_نهایی.docx` (57 pages)

## What the thesis does
A two-stage framework for BNPL lenders that decides **whom to approve** and **what profit rate to charge each customer**, where the rate *increases with credit risk* and *decreases with customer value* — the "$1M buyer gets a discount" principle, formalized and tested on 1.32M real loans.

- **Stage 1 (credit risk):** seven ML classifiers benchmarked under an identical protocol (5-fold CV scored by average precision, selection on validation PR-AUC, test set touched once). Winner: **XGBoost with class weights** — test AUC 0.721 / PR-AUC 0.394 over a 19.9% base default rate (realistic, leakage-free LendingClub performance; origination-time features only, contract rate excluded as endogenous). Isotonic calibration improves the Brier score 0.213 → 0.143; SHAP confirms economically sensible drivers (60-month term ↑risk, FICO ↓, DTI ↑, income ↓).
- **Stage 2 (dynamic pricing):** `rate = clip(grade_base + min(K_RISK·PD, CAP) − K_VALUE·value, 6%, 30%)`, band-constrained to ±300bp around the observed contract rate to keep the counterfactual honest; approval iff expected profit > 0 with **empirical LGD = 0.463** estimated from charged-off recoveries; a genetic algorithm (DEAP, pop 60 × 40 generations) tunes `(K_RISK, CAP, K_VALUE, w_amt, τ)` on a dedicated validation split.

## Data
- **Primary:** LendingClub accepted loans 2007–2018 (CC0, verified download) — 1,319,508 terminal loans; benchmark on a stratified 100k sample, full pipeline on 400k (fit 240k / val 60k / test 100k).
- **Robustness:** credit_risk_dataset.csv (32,581 loans) — full protocol replicated.

## Headline results (test set, true outcomes, bootstrap B=1000)

| Strategy | Approval | Book default | Profit | ROI |
|---|---|---|---|---|
| S1 approve-all @ contract rate | 100% | 19.9% | +$1.8M | +0.13% |
| S2 grade rule A–C | 75.5% | 15.1% | +$18.9M | +1.83% |
| S3 model + contract rate | 67.7% | 13.6% | +$32.1M | +3.54% |
| S4 model + dynamic rate (closed form) | 74.7% | 14.4% | +$32.0M | +3.26% |
| **S5 model + dynamic rate (GA)** | **78.9%** | 14.9% | **+$56.6M** | **+5.28%** |

- **H1 (model > grade rule): accepted** — S3−S2 = +$13.2M, 95% CI excludes zero.
- **H2 (dynamic > fixed): profit tie, access gain** — S4−S3 CI covers zero, but S4 approves **+7pp more customers at unchanged profit**: value-inclusive pricing widens credit access for free.
- **H3 (GA optimization adds profit): accepted** — S5−S4 = **+$24.5M**, CI [23.7M, 25.3M].
- **Equal-risk case study:** at PD ≈ 0.29, the high-value applicant ($35,000 purchase, high income) is priced at **14.8%** vs **28.3%** for the low-value applicant ($2,000) — the thesis mechanism demonstrated in-sample.
- **Honest findings:** the GA drives the value discount to zero and the risk premium to its bound — under single-period profit maximization with inelastic take-up, pure risk pricing dominates; therefore the customer-value discount is a *strategic* (CLV/retention) instrument, priced deliberately, not a short-run profit maximizer. Random search with the same budget matches the GA (fair framing). Band sensitivity is monotone (2%/3%/4% → $48.4M/$56.6M/$64.3M), so results are an upper bound in the rate-increase direction. Robustness dataset replicates the qualitative ranking.

## Rigor features (added after a 3-lens adversarial methodology review)
Validation-based model selection (test touched once) · endogenous features excluded from PD · ±300bp counterfactual band · bootstrap CIs for all profit differences · calibration decoupled from optimization (val-A/val-B) · empirical LGD · ablations + random-search optimizer baseline · GA multi-seed stability · funding-cost & LGD×K_VALUE sensitivity · full replication on a second dataset.

## Repository map (`thesis/`)
- `code/` — full pipeline, reproducible via `run_all.sh` (seed 42)
- `docs/` — Persian thesis (docx + pdf preview), literature memo, methodology design + adversarial review, dataset comparison, defense prep
- `results/`, `figures/` — all tables/JSONs and 10+ Persian-labeled figures
- `references/` — 40 verified sources (APA) + dataset verification records

## Known limitations (stated in the thesis)
PD assumed rate-invariant within the band (no demand model); single-period profit (funding-cost sensitivity partially addresses); customer value proxied from one transaction (real CLV needs history); LendingClub is installment lending as a BNPL proxy; amounts capped at $40k so the "$1M buyer" is a mechanism-based extrapolation.
