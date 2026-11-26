# Original pipeline map

| Step | Source |
| --- | --- |
| Data loading | [`prep_lc.build_processed` and `load_processed`](../../code/prep_lc.py#L40) clean the raw LendingClub CSV and read its parquet cache. [`prep.load_clean`](../../code/prep.py#L27) loads the robustness CSV. |
| Seed and splits | [`prep_lc.sample` and `splits`](../../code/prep_lc.py#L85) stratify at seed 42. The fit, validation and test shares are 60%, 15% and 25%. [`stage2_lc.main`](../../code/stage2_lc.py#L259) splits validation into A and B. |
| PD models | [`stage1_benchmark.main`](../../code/stage1_benchmark.py#L73) runs the classifier comparison. [`stage2_lc.build_winner`](../../code/stage2_lc.py#L43) selects by validation PR-AUC and refits the champion. |
| Calibration | [`stage2_lc.calibrate`](../../code/stage2_lc.py#L81) fits isotonic regression on val-A and predicts calibrated PDs for val-B and test. |
| Offered rate | [`stage2_lc.dyn_rate`](../../code/stage2_lc.py#L145) adds a capped PD surcharge and subtracts a value discount from the training grade median. It clips the offer to ±300 bp around the contract rate and 6–30% overall. |
| Expected profit and approval | [`stage2_lc.make_fitness`](../../code/stage2_lc.py#L175) computes `epos = (1 - pd_v) * r * amt_v - pd_v * lgd * amt_v`. It approves positive expected profit subject to the PD ceiling. [`stage2_lc.main`](../../code/stage2_lc.py#L293) repeats the expected-profit rule for S3–S5 on test. |
| GA fitness and strategy profit | [`stage2_lc.realized_profit`](../../code/stage2_lc.py#L153) returns `np.where(y == 0, rates * amt, -lgd * amt) * approved`. Both [`make_fitness`](../../code/stage2_lc.py#L175) and [`strategy_stats`](../../code/stage2_lc.py#L157) sum it. The GA includes a penalty below 5% approval. The observed nominal check uses `total_pymnt - funded_amnt`. |
| DEAP and paired bootstrap | [`stage2_lc.run_ga`](../../code/stage2_lc.py#L190) implements the evolutionary search on val-B. [`stage2_lc.main`](../../code/stage2_lc.py#L326) resamples common test rows for the strategy and paired difference intervals. |
| Sensitivity and robustness | [`stage2_lc.main`](../../code/stage2_lc.py#L355) reoptimizes over rate bands and reports funding, seed, and LGD/value sensitivity. [`stage2_dynamic.main`](../../code/stage2_dynamic.py#L259) runs the credit-risk robustness experiment. [`run_all.sh`](../../code/run_all.sh) runs both pipelines and builds the thesis. |
