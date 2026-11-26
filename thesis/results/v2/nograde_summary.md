# Robustness without grade

The same 400,000-loan random sample and seed-42 split were used. All grade dummies were excluded from the PD model. The pricing anchor used training-median contract rates for the FICO bands below 680, 680–719, 720–759 and 760 or higher. The first band includes the small number of scores below 640. The GA retained the contract-rate clipping band, and S2 retained the original grade rule as a comparison. The class-weight models used their existing benchmark settings and were compared by validation PR-AUC within the fit split.

The calibrated test winner was XGBoost. AUC changed from 0.7177 to 0.7021 (-0.0156). PR-AUC changed from 0.3775 to 0.3637, and Brier score changed from 0.1433 to 0.1453. Test default prevalence was 19.87% (19.87% in the random split).

| Strategy | Term-aware expected profit | Approval | Observed defaults among approved | ROI |
| --- | ---: | ---: | ---: | ---: |
| S1 | $217.68M | 100.00% | 19.87% | 15.19% |
| S2 | $117.40M | 75.48% | 15.12% | 11.37% |
| S3 | $218.37M | 98.30% | 19.72% | 15.50% |
| S4 | $213.71M | 99.68% | 19.81% | 14.97% |
| S5 | $295.71M | 99.71% | 19.81% | 20.70% |

The random-split strategy table used 100,000 test loans. The test book for this experiment contained 100,000. Refer to ROI and approval for comparisons across test sizes.

| Hypothesis | This run, gain and paired 95% CI | Random-split conclusion | This run |
| --- | --- | --- | --- |
| H1 (S3-S2) | $+100.97M [$+99.43M, $+102.42M] | positive | positive |
| H2 (S4-S3) | $-4.66M [$-5.15M, $-4.16M] | positive | negative |
| H3 (S5-S4) | $+82.00M [$+81.28M, $+82.73M] | positive | positive |

See the [strategy table](nograde_strategy_table.csv) and [paired bootstrap results](nograde_hypotheses.csv) for counterfactual realized profit estimates.
