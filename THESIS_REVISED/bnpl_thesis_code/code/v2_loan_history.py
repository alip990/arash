"""Attach month and observed cash fields to the original LendingClub cohort."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import prep_lc

COLS = [
    "issue_d",
    "last_pymnt_d",
    "loan_status",
    "application_type",
    "annual_inc",
    "dti",
    "int_rate",
    "loan_amnt",
    "funded_amnt",
    "total_pymnt",
    "total_rec_int",
    "emp_length",
    "revol_util",
    "open_acc",
    "earliest_cr_line",
]


def month_number(text):
    dates = pd.to_datetime(text, format="%b-%Y", errors="coerce")
    return dates.dt.year * 12 + dates.dt.month


def enrich(raw, processed):
    history = []
    cutoff = 0
    for chunk in pd.read_csv(raw, usecols=COLS, chunksize=200_000, low_memory=False):
        issue = month_number(chunk.issue_d)
        payment = month_number(chunk.last_pymnt_d)
        observed = max(issue.max(), payment.max())
        if pd.notna(observed):
            cutoff = max(cutoff, int(observed))
        valid = (
            chunk.loan_status.isin(["Fully Paid", "Charged Off"])
            & chunk.application_type.eq("Individual")
            & chunk.annual_inc.between(0, 1e7, inclusive="right")
            & chunk.dti.between(0, 100)
            & chunk[["int_rate", "loan_amnt", "total_pymnt"]].notna().all(axis=1)
        )
        frame = chunk.loc[
            valid,
            ["loan_amnt", "funded_amnt", "total_pymnt", "int_rate", "annual_inc", "total_rec_int"],
        ].copy()
        frame["default"] = chunk.loc[valid, "loan_status"].eq("Charged Off").astype(int)
        frame["issue_month"] = issue[valid].astype(int)
        frame["months_on_book"] = payment[valid] - issue[valid]
        frame["missing_emp_years"] = chunk.loc[valid, "emp_length"].map(prep_lc.EMP_MAP).isna()
        frame["missing_revol_util"] = chunk.loc[valid, "revol_util"].isna()
        frame["missing_open_acc"] = chunk.loc[valid, "open_acc"].isna()
        frame["missing_cred_hist_years"] = month_number(chunk.loc[valid, "earliest_cr_line"]).isna()
        history.append(frame)
    history = pd.concat(history, ignore_index=True)
    keys = ["loan_amnt", "funded_amnt", "total_pymnt", "int_rate", "annual_inc", "default"]
    if not np.array_equal(history[keys].to_numpy(), processed[keys].to_numpy(), equal_nan=True):
        raise ValueError("The raw loan history does not align with the legacy parquet.")
    for column in history.columns.difference(keys):
        processed[column] = history[column]
    processed["data_cutoff_month"] = cutoff
    year, month = divmod(cutoff - 1, 12)
    print(
        f"Aligned {len(processed):,} terminal loans. Latest observed month {year}-{month + 1:02d}."
    )
    return processed


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    enrich(prep_lc.RAW, prep_lc.load_processed()).to_parquet(args.output, index=False)
