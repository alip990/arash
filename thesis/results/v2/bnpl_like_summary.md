# BNPL-like scenario

The random cohort included 54,768 eligible loans with a 15.69% default rate. The [cohort table](bnpl_like_cohort.csv) gives counts and default rates for all four splits. The test cohort contained 13,531 LendingClub loans of $5,000 or less, with a 15.35% observed default rate. There were 4,207 eligible loans in val-B. The scenarios retain the LendingClub PDs and labels and assume six installments, an upfront merchant fee and a consumer rate between 0% and 15%. S1 and S3 use a 0% consumer rate. S5 was refit separately for each merchant-fee level.

| Merchant fee | Strategy | Expected profit | Paired-bootstrap 95% CI | Approval | Book default rate |
| ---: | --- | ---: | ---: | ---: | ---: |
| 3% | S1 | $-2,169,302 | $-2,211,373 to $-2,130,532 | 100.00% | 15.35% |
| 3% | S3 | $73,294 | $69,310 to $77,113 | 17.49% | 4.95% |
| 3% | S4 | $76,810 | $72,890 to $80,735 | 17.49% | 4.95% |
| 3% | S5 | $166,166 | $160,254 to $171,487 | 32.38% | 6.69% |
| 4% | S1 | $-1,677,511 | $-1,717,954 to $-1,639,721 | 100.00% | 15.35% |
| 4% | S3 | $161,921 | $154,825 to $168,295 | 23.68% | 5.68% |
| 4% | S4 | $170,363 | $163,265 to $176,965 | 23.74% | 5.70% |
| 4% | S5 | $349,591 | $340,069 to $358,472 | 46.12% | 8.08% |
| 6% | S1 | $-693,929 | $-732,268 to $-657,054 | 100.00% | 15.35% |
| 6% | S3 | $466,017 | $452,231 to $478,894 | 46.12% | 8.08% |
| 6% | S4 | $508,702 | $494,693 to $521,795 | 46.12% | 8.08% |
| 6% | S5 | $926,310 | $910,417 to $942,691 | 78.79% | 11.96% |

At the 4% fee, S5 approved 46.12% and earned an expected $349,591, versus 23.68% and $161,921 for S3. The main term-aware LendingClub run had approval above 99% under either policy. The shorter-term fee-based scenario makes approval sensitive to both merchant fee and the consumer-rate policy.

The outcome-based profit column applies the same fee, six-month interest schedule and LGD to observed labels. The original loans and defaults come from LendingClub, so the scenario measures policy behavior under the stated assumptions. It has no observed six-month BNPL cohort.

[Full table](bnpl_like_strategy_table.csv) · [Paired differences](bnpl_like_hypotheses.csv) · [Policy parameters](bnpl_like_ga.csv)
