"""Reproduce the v3 examiner's two diagnostics, without fitting any models.

Run with Python 3.10+ and the submitted package dependencies installed.
Pass the extracted bnpl_thesis_code directory and the original LendingClub CSV.
The script imports the submitted analysis modules and reads the saved S5 result.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
import pandas as pd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("raw_csv", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.package.resolve() / "code"))
    import prep_lc
    from v2_loan_history import enrich
    from v2_profit import interest_pv

    loans = prep_lc.load_processed()
    loans["source_row"] = np.arange(len(loans))
    benchmark = prep_lc.splits(prep_lc.sample(loans, 100_000))
    main_split = prep_lc.splits(prep_lc.sample(loans, 400_000))
    test = main_split["df"].source_row.iloc[main_split["idx_te"]].to_numpy()
    for part in ("idx_fit", "idx_val", "idx_te"):
        ids = benchmark["df"].source_row.iloc[benchmark[part]]
        print("Main test rows also in benchmark", part, np.intersect1d(test, ids).size)

    # enrich verifies row alignment against the packaged parquet before adding interest.
    rows = enrich(args.raw_csv, loans).iloc[test]
    contract = rows.int_rate.to_numpy() / 100
    ceiling = np.clip(contract + 0.03, 0.06, 0.30)
    term = rows.term_m.to_numpy(float)
    principal = rows.loan_amnt.to_numpy(float)

    def interest(rate):
        return interest_pv(principal, rate, term, term)

    # Replicate run_v2.counterfactual, with approval for all historical loans.
    cash = rows.total_pymnt - rows.funded_amnt
    paid_interest = np.where(rows.default, rows.total_rec_int.fillna(0).clip(lower=0),
                             cash.clip(lower=0))
    simulated = cash + paid_interest * (interest(ceiling) / interest(contract) - 1)
    saved = pd.read_csv(args.package / "results/v2/strategy_table.csv").set_index("strategy")
    np.testing.assert_allclose(cash.sum(), saved.loc["S1", "actual_nominal_profit_at_contract"],
                               atol=0.01, rtol=0)
    s5 = saved.loc["S5", "counterfactual_realized_profit"]
    print(f"Observed S1 nominal surplus USD {cash.sum():,.2f}")
    print(f"Ceiling rate mean {ceiling.mean():.5%}, simulated surplus USD {simulated.sum():,.2f}")
    print(f"Saved S5 USD {s5:,.2f}, simulated difference USD {simulated.sum()-s5:,.2f}")


if __name__ == "__main__":
    main()
