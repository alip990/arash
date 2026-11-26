# Out-of-time validation

The latest month with an issue or observed payment date was March 2019. The maturity rule retained 36-month issues through March 2016 and 60-month issues through March 2014. Among 2015 terminal loans, the default rate fell from 20.18% before the filter to 14.88% after it. The model fit used 227,957 loans issued through 2013. Validation used the two disjoint 2014 halves (87,754 and 87,755 loans), and the test set used 282,787 eligible 2015 loans. The model excluded `issue_year` and fit numeric imputation on the training window. The four class-weight model configurations were fixed in advance and compared on an internal slice of the training window by PR-AUC before refitting the winner. Calibration and GA fitting used val-A and val-B, respectively.

The calibrated test winner was XGBoost. AUC changed from 0.7177 to 0.6699 (-0.0479). PR-AUC changed from 0.3775 to 0.2448, and Brier score changed from 0.1433 to 0.1211. Test default prevalence was 14.88% (19.87% in the random split).

| Strategy | Term-aware expected profit | Approval | Observed defaults among approved | ROI |
| --- | ---: | ---: | ---: | ---: |
| S1 | $452.02M | 100.00% | 14.88% | 12.48% |
| S2 | $350.59M | 84.55% | 12.44% | 11.38% |
| S3 | $452.02M | 100.00% | 14.88% | 12.49% |
| S4 | $521.74M | 100.00% | 14.88% | 14.41% |
| S5 | $630.95M | 100.00% | 14.88% | 17.43% |

The random-split strategy table used 100,000 test loans. The test book for this experiment contained 282,787. Refer to ROI and approval for comparisons across test sizes.

| Hypothesis | This run, gain and paired 95% CI | Random-split conclusion | This run |
| --- | --- | --- | --- |
| H1 (S3-S2) | $+101.43M [$+100.30M, $+102.51M] | positive | positive |
| H2 (S4-S3) | $+69.72M [$+69.36M, $+70.10M] | positive | positive |
| H3 (S5-S4) | $+109.21M [$+108.62M, $+109.75M] | positive | positive |

See the [strategy table](oot_strategy_table.csv) and [paired bootstrap results](oot_hypotheses.csv) for counterfactual realized profit estimates.
