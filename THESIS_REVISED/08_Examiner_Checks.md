# Examiner checks | 29 December 2026

Four extra checks on the existing model and policies. The thesis, S6 and all earlier result files are unchanged.

**Checks A and B are exploratory.** Both test sets had already been used, so these results are not fresh confirmation. Check C uses validation data only and reports modelled surplus, not observed cash.

## Main findings

1. **Main test split: the model selects better loans than LendingClub's grades at the same volume.** With 83,380 loans it earns about USD 3.8m more than S2 (average over tie seeds).
2. **2015 test split: it does not.** The model's AUC is 0.622 against 0.679 for sub-grade, and at equal count it earns about USD 1.7m less than S2. The advantage in finding 1 cannot be claimed for later loans.
3. **The model uses LendingClub's grade as an input.** Finding 1 means it adds information to the grade, not that it beats LendingClub independently. The saved version without grade has a main test AUC of 0.661, below sub-grade's 0.664 (`results/main_models.csv`).
4. **Approving everyone (S1) still gives the highest total surplus**, USD 104.00m. The gain is better selection at a fixed volume. Declining loans does not raise total surplus here.
5. **At a 100 bp limit, the income-group rate gap is what stops S6 from approving more loans.** At 200 bp or with no limit, the S2 risk ceiling takes over.

## Baseline

| Main test split | Loans | Observed surplus |
|---|---:|---:|
| S1 | 100,000 | USD 104.00m |
| S2 | 83,380 | USD 88.57m |

These match the required values. All cached inputs existed, so nothing was regenerated.

## Check A: equal volume (exploratory)

Loans are ranked by calibrated PD, sub-grade or contract rate, lowest first. Surplus is `total_pymnt - funded_amnt` at contract rates. Values are means over 20 tie seeds (0 to 19); brackets show the minimum and maximum surplus. For the principal and budget comparisons, loans are taken in rank order while cumulative funded principal stays within the target. `results/matched.csv` has the range for every measure.

### Main test split

| Comparison | Ranking | Loans | Principal (USD m) | Default | Surplus (USD m) | Surplus per dollar |
|---|---|---:|---:|---:|---:|---:|
| Reference | S1 | 100,000 | 1,245.77 | 13.90% | 104.00 | 8.35% |
| Reference | S2 | 83,380 | 1,049.88 | 11.68% | 88.57 | 8.44% |
| Reference | S3 | 99,186 | 1,234.72 | 13.72% | 103.88 | 8.41% |
| Same count as S2 | Model | 83,380 | 1,043.87 | 11.25% | 92.33 [92.05, 92.76] | 8.84% |
| Same count as S2 | Sub-grade | 83,380 | 1,049.88 | 11.68% | 88.57 [no spread] | 8.44% |
| Same count as S2 | Contract rate | 83,380 | 1,048.43 | 11.79% | 86.88 [86.83, 86.93] | 8.29% |
| Same principal as S2 | Model | 83,892 | 1,049.87 | 11.32% | 92.78 [92.44, 93.12] | 8.84% |
| Same principal as S2 | Sub-grade | 83,380 | 1,049.88 | 11.68% | 88.57 [no spread] | 8.44% |
| Same principal as S2 | Contract rate | 83,509 | 1,049.87 | 11.79% | 87.03 [87.02, 87.03] | 8.29% |
| 70% budget | Model | 68,720 | 872.39 | 9.46% | 77.82 [77.64, 77.97] | 8.92% |
| 70% budget | Sub-grade | 68,505 | 872.39 | 9.98% | 73.54 [73.40, 73.68] | 8.43% |
| 70% budget | Contract rate | 68,733 | 872.40 | 10.30% | 70.97 [70.95, 70.99] | 8.13% |

**What it means.** For the same number of loans or the same money lent, the model's book has fewer defaults and more surplus. Equal principal is the cleaner comparison, because equal counts can hide different loan sizes, and the result holds there too. Sub-grade equals S2 exactly at S2's volume because S2 is grades A to C. This also confirms the code.

### 2015 test split

| Comparison | Ranking | Loans | Principal (USD m) | Default | Surplus (USD m) | Surplus per dollar |
|---|---|---:|---:|---:|---:|---:|
| Reference | S1 | 282,787 | 3,620.64 | 14.88% | 237.07 | 6.55% |
| Reference | S2 | 239,093 | 3,081.38 | 12.44% | 215.18 | 6.98% |
| Reference | S3 | 281,077 | 3,600.72 | 14.87% | 236.16 | 6.56% |
| Same count as S2 | Model | 239,093 | 3,136.63 | 13.35% | 213.50 [212.97, 213.97] | 6.81% |
| Same count as S2 | Sub-grade | 239,093 | 3,081.38 | 12.44% | 215.18 [no spread] | 6.98% |
| Same count as S2 | Contract rate | 239,093 | 3,081.40 | 12.44% | 215.20 [215.18, 215.22] | 6.98% |

**What it means.** The model's book is worse than S2 for all 20 tie seeds: more defaults and less surplus. This model was trained on loans up to 2010 and calibrated on 2011 loans, so ageing is a plausible cause, but no check here tests that.

### Model minus S2 at equal count

Paired 95% bootstrap intervals, 1,000 resamples, bootstrap seed 7. Both approval sets are held fixed, using tie seed 0.

| Split | Resampled by | Units | Difference (USD m) | 95% interval (USD m) |
|---|---|---:|---:|---:|
| Main | Loan | 100,000 | +3.95 | 3.09 to 4.80 |
| Main | Issue month | 102 | +3.95 | 2.88 to 5.22 |
| 2015 | Loan | 282,787 | -2.12 | -4.05 to -0.17 |
| 2015 | Issue month | 12 | -2.12 | -5.53 to +1.21 |

**What it means.** The main-split gain is clearly above zero either way. The 2015 loss is less certain: the loan interval only just excludes zero, the month interval includes it, and 12 months is a small base. Tie seed 0 is above the 20-seed average on the main split (+3.95 against +3.76) and below it on 2015 (-2.12 against -1.68). The intervals exclude uncertainty from tie order and from refitting the model.

## Check B: model against LendingClub's grading (exploratory)

Every score is oriented so that higher means riskier. AP is average precision.

| Score | Main AUC | Main AP | 2015 AUC | 2015 AP |
|---|---:|---:|---:|---:|
| Calibrated model | **0.684** | **0.241** | 0.622 | 0.204 |
| Sub-grade | 0.664 | 0.223 | **0.679** | 0.251 |
| Grade | 0.654 | 0.207 | 0.668 | 0.231 |
| Contract rate | 0.657 | 0.219 | 0.678 | **0.253** |
| FICO alone | 0.606 | 0.179 | 0.602 | 0.188 |

| Model AUC minus sub-grade AUC | Difference | Paired 95% interval (by loan) |
|---|---:|---:|
| Main | +0.019 | 0.017 to 0.022 |
| 2015 | -0.056 | -0.059 to -0.054 |

**What it means.** On the main split the model ranks risk modestly better than sub-grade. On 2015 loans it ranks risk clearly worse than sub-grade, grade and contract rate, and beats only FICO. The model is CatBoost on the main split and XGBoost on 2015, each chosen earlier by validation results. The 2015 logistic regression has a higher test AUC (0.652), but that is still below sub-grade, and switching to it now would mean choosing a model on test data.

## Check C: which limit shapes S6? (validation only)

The same search was repeated with five gap limits. The 100 bp run reproduced `selected.json` and the saved front. The gap is the high-income minus the low-income average rate, so a negative value means low-income borrowers pay more. The S2 risk ceiling is a weighted PD of 11.23% in every run.

| Gap limit | Front points | Approval | Weighted PD | Expected surplus (USD m) | Gap (bp) | What blocks the next step |
|---|---:|---:|---:|---:|---:|---|
| 50 bp | 25 | 68.3% | 9.24% | 30.41 | -46.6 | Gap |
| **100 bp (S6)** | 32 | 73.6% | 9.82% | 34.29 | -96.0 | Gap |
| 150 bp | 35 | 80.6% | 10.52% | 37.29 | -131.4 | Gap and risk ceiling |
| 200 bp | 35 | 80.6% | 10.52% | 37.29 | -131.4 | Risk ceiling |
| None | 56 | 80.6% | 10.52% | 37.29 | -131.4 | Risk ceiling |

Calibrated PD takes few distinct values, so limits are rarely met exactly. "Blocks" means that moving only the default cutoff to the next PD level breaks that limit:

| Gap limit | Chosen cutoff | Next cutoff | Gap there (bp) | Weighted PD there |
|---|---:|---:|---:|---:|
| 50 bp | 0.1705 | 0.1812 | -68.4 | 9.82% |
| 100 bp | 0.1813 | 0.1833 | -104.0 | 9.96% |
| 150 bp | 0.1952 | 0.2065 | -181.0 | 11.46% |
| 200 bp | 0.1943 | 0.2065 | -181.0 | 11.46% |
| None | 0.1926 | 0.2065 | -181.0 | 11.46% |

Chosen parameters:

| Gap limit | k | cap | disc | w | tau (default cutoff) |
|---|---:|---:|---:|---:|---:|
| 50 bp | 0.600 | 0.027 | 0.000 | 0.649 | 0.1705 |
| 100 bp | 0.600 | 0.164 | 0.000 | 0.657 | 0.1813 |
| 150 bp | 0.600 | 0.199 | 0.000 | 0.633 | 0.1952 |
| 200 bp | 0.600 | 0.161 | 0.000 | 0.726 | 0.1943 |
| None | 0.600 | 0.181 | 0.000 | 0.966 | 0.1926 |

**What it means.**

- The 100 bp limit, not the risk ceiling, shapes S6. Relaxing it to 150 bp adds about USD 3.0m of modelled validation surplus, with a wider gap against low-income borrowers and a higher PD. Going past 150 bp adds nothing.
- The 20% approval floor never matters; every choice is far above it.
- Parameter bounds matter too. In every run `k` sits at its maximum and `disc` at essentially zero, its minimum.
- The last three runs choose effectively the same policy. Their different `cap`, `w` and cutoff values should not be interpreted.
- The 100 bp limit is a research choice, not a legal standard. These alternatives were not run on the test set and do not replace S6.

## Check D: speed with varied requests

| Run | Requests | Median | 95th percentile |
|---|---:|---:|---:|
| Different validation loans | 1,000 | 0.263 ms | 0.511 ms |
| One repeated example, same session | 1,000 | 0.272 ms | 0.406 ms |
| Earlier `latency.json`, one repeated example | 1,000 | 0.719 ms | 1.390 ms |

Each run followed 50 warm-up calls. Hardware: Intel Core i7-8665U at 1.90 GHz, 8 logical CPUs, Linux. Prediction used 1 thread (`OMP_NUM_THREADS=4`, `OPENBLAS_NUM_THREADS=1`).

**What it means.** Varied requests have about the same median as a repeated one, with a slower 95th percentile. The earlier file is slower even for the repeated example, so that difference comes from conditions on the machine, not from varied inputs. Times exclude loading the model, JSON parsing and the network. All 1,000 returned PDs matched the saved ones.

## Comparison with the outside check

| Item | Outside check | This run |
|---|---:|---:|
| Model at 83,380 loans, default | about 11.2% | 11.25% |
| Model at 83,380 loans, surplus | USD 92.2m to 92.3m | USD 92.33m |
| Model minus S2 | about +3.7m | +3.76m mean; +3.95m at tie seed 0 |
| Loan-level interval | about 2.9m to 4.6m | 3.09m to 4.80m |
| 70% budget: model | about 77.8m | 77.82m |
| 70% budget: sub-grade | about 73.4m | 73.54m (range 73.40m to 73.68m) |
| 70% budget: contract rate | about 71.0m | 70.97m |
| AUC: model, sub-grade, contract rate | 0.684, 0.664, 0.657 | 0.684, 0.664, 0.657 |
| S6 cutoff raised to 0.19 | gap passes 100 bp | gap is -131 bp |

There are no large differences. The interval sits slightly higher here because tie seed 0 is a favourable draw. The outside check gave no 2015 values.

## What failed or was not done

- **The model failed to beat LendingClub's grading on 2015 loans**, in both Check A and Check B.
- No script or test failed. `work/test_alignment.py` passed all 35 tests, including the new ones.
- `work/run.sh` was extended and its syntax checked, but not run from start to finish, because it would overwrite existing results. Each new script was run on its own.
- The six-week BNPL rate was not optimised. With no data on how customers react to price, the answer would only be the maximum allowed rate.

## What is needed to rerun

New scripts, run from `THESIS_REVISED`:

| Script | Output in `results/` |
|---|---|
| `work/matched.py` | `matched.csv`, `matched_ci.csv` |
| `work/benchmark_grade.py` | `benchmark_grade.csv` |
| `work/gap_limits.py` | `gap_limits.csv` |
| `work/latency_varied.py` | `latency_varied.json` |

They need these local files, which are deliberately not in Git:

- `work/cache.parquet`, built by `work/prepare.py`
- the `work/main*.npy` and `work/time*.npy` files, built by `work/models.py`
- `work/artifacts/s6.joblib`, built by `work/decision.py` (Check D only)

From a fresh checkout, first add the input data described in [README.md](README.md) and install `requirements-rerun.txt`. `bash work/run.sh` then rebuilds everything, **overwriting the files in `results/`**. To check the saved results without any data, run `python3 work/test_alignment.py`.
