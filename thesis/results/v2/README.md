# Thesis v2 results

The seed-42 legacy LendingClub strategy rerun reproduced all five saved profits, approval rates, default rates and ROIs exactly. The quoted whole-dollar profits also match. See the [code map](CODE_MAP.md), [baseline comparison](baseline_reproduction.csv) and [run log](run.log).

## Term-aware cash flow

The v2 calculation uses a 36- or 60-month level-payment schedule. It discounts interest at the annual scenario rate divided by 12 and discounts the LGD loss at the median default month. The random-fit median was 14 months and the training-only empirical net LGD was 46.43%. The LGD proxy uses total receipts and can already reflect interest collections. The formula also credits scheduled interest on repaid loans through contractual maturity. The dataset contains early repayments and other differences between a scheduled loan and a realized cash stream. The paired bootstrap resamples test rows 1,000 times with the model and policy held fixed.

The specified amortization model overshot observed nominal cash profit. On the same v2 approvals, estimated expected profit for S1–S3 was $214.75M, $128.40M and $214.89M, against observed nominal cash profit of $43.19M, $44.51M and $44.18M. S3 moved from 67.71% approval in the legacy run to 99.60% under the term-aware rule, which changes the portfolio behind its observed cash profit. The [validation table](profit_validation.csv) reports both generations' figures. These totals are sensitive to the treatment of early repayment and loss.

S5 generated $295.42M in modeled expected profit and $99.38M in counterfactual nominal realized profit. The expected-profit bootstrap supports H1, H2 and H3. The counterfactual nominal interval for H1 covers zero and the intervals for H2 and H3 are positive. S4 and S5 counterfactual cash estimates rescale observed interest by the ratio of scheduled nominal interest at the new and contract rates. They retain the remaining observed cash and the original outcomes.

[Strategy table](strategy_table.csv) · [Bootstrap hypotheses](hypotheses.csv) · [GA](ga_best.json) · [Funding-rate sensitivity](funding_sensitivity.csv)

## Demand response

S5's modeled advantage over S3 was positive in all 12 cells, from $0.31M at β=25, γ=0 to $43.89M at β=50, γ=10. Setting β=0 gives 50% take-up under the specified logistic curve. The behavior-off case has full take-up. The grid reports both policy approval and expected acceptance, plus the default rate implied by the scenario for accepting borrowers. The positive value coefficient appears at (10, 10) and every cell with β=25 or β=50. With behavior off and wider bounds, the optimized risk coefficient again reached its upper bound (2.0) and the value coefficient returned to zero. Bound flags use the legacy tolerance of 1% of each parameter's range.

[Behavior grid](behavior_grid.csv) · [Heatmap](fig_behavior_grid.png) · [Widened bounds](behavior_widened_bounds.csv)

## Validation and extensions

- [Out-of-time validation](oot_summary.md) uses a March 2019 observation cutoff and a 2015 test vintage. The calibrated AUC falls from 0.7177 to 0.6699.
- [Grade exclusion](nograde_summary.md) lowers calibrated AUC to 0.7021. H2 switches from a positive to a negative expected-profit difference, and H1 and H3 remain positive.
- [BNPL-like scenario](bnpl_like_summary.md) uses a principal cap of $5,000, six installments and merchant fees of 3%, 4% and 6%.
- [Fairness groups](fairness_by_group.csv) and [bar chart](fig_fairness_by_group.png) report offered rates, approvals and defaults. Averaging the top-minus-bottom income rate gap across the ten PD bins gives −31.3 bp for S4 and +105.5 bp for S5. [Bin-level results](fairness_equal_pd.csv) show the PD ranges and counts. These are descriptive comparisons within PD bins.
- [NSGA-II output](pareto.csv) and [plot](fig_pareto.png) show one distinct outcome on test. It coincides with S5 at 99.954% approval and $295.42M expected profit. Under these assumptions, the search found no profit–access trade-off among the nondominated policies.
- [Table 4-1](table_4_1_lendingclub_models.csv) reformats the saved 100,000-loan benchmark. The XGBoost class-weight row matches all four quoted figures to the requested precision. The source includes KNN with SMOTE and a mixed voting ensemble, giving 12 executed configurations.

## Reproduce

Keep the raw LendingClub CSV at `thesis/data/accepted_2007_to_2018Q4.csv`. The [dataset record](../../references/dataset_verification.json) contains the public source URL. Run from the repository root.

```bash
python3 thesis/code/run_v2.py
```

The default run writes new outputs to `thesis/results/v2`. Use `--output-dir` to choose a separate location, `--profit-mode single` for the original one-period profit definition, `--behavior none|elastic` to select behavioral analyses, and `--tasks` to run individual groups. The original `run_all.sh` writes to the legacy output paths.
