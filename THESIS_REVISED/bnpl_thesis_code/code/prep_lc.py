"""LendingClub accepted loans 2007-2018 (primary dataset) — processing and splits.

Terminal outcomes only: Fully Paid (0) vs Charged Off (1). Origination-time features
only; int_rate/sub_grade/installment are EXCLUDED from PD features so the estimated PD
is invariant to the (counterfactual) rate set in Stage 2 — the contract rate is kept
separately as the market anchor and for observed-rate strategies. Realized cash flow
(total_pymnt) is kept to (a) estimate LGD empirically from charged-off recoveries and
(b) reality-check observed-rate strategies with actual nominal profit.

Outputs data/lc_processed.parquet once; then serves stratified samples:
  benchmark sample 100k (model comparison), main sample 400k (final pipeline).
Splits: 60/15/25 fit/val/test, seed 42 — same protocol as the robustness dataset.
"""

import os
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

RNG = 42
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "data", "accepted_2007_to_2018Q4.csv")
PROC = os.path.join(BASE, "data", "lc_processed.parquet")

USECOLS = [
    "loan_amnt",
    "funded_amnt",
    "term",
    "int_rate",
    "grade",
    "sub_grade",
    "emp_length",
    "home_ownership",
    "annual_inc",
    "verification_status",
    "issue_d",
    "loan_status",
    "purpose",
    "dti",
    "fico_range_low",
    "fico_range_high",
    "delinq_2yrs",
    "open_acc",
    "pub_rec",
    "revol_util",
    "earliest_cr_line",
    "total_pymnt",
    "application_type",
]

CAT_COLS = ["grade", "home_ownership", "verification_status", "purpose", "term_m"]
NUM_COLS = [
    "loan_amnt",
    "annual_inc",
    "emp_years",
    "dti",
    "fico",
    "delinq_2yrs",
    "open_acc",
    "pub_rec",
    "revol_util",
    "cred_hist_years",
    "issue_year",
]
TARGET = "default"

EMP_MAP = {
    "< 1 year": 0.5,
    "1 year": 1,
    "2 years": 2,
    "3 years": 3,
    "4 years": 4,
    "5 years": 5,
    "6 years": 6,
    "7 years": 7,
    "8 years": 8,
    "9 years": 9,
    "10+ years": 10,
}


def build_processed():
    if os.path.exists(PROC):
        return
    print("[prep_lc] building processed parquet (chunked read of 1.67GB csv)...")
    chunks = []
    for ch in pd.read_csv(RAW, usecols=USECOLS, chunksize=200_000, low_memory=False):
        ch = ch[ch.loan_status.isin(["Fully Paid", "Charged Off"])]
        chunks.append(ch)
    df = pd.concat(chunks, ignore_index=True)
    print(f"[prep_lc] terminal loans: {len(df):,}")

    df["default"] = (df.loan_status == "Charged Off").astype(int)
    df["term_m"] = df.term.str.strip().str.slice(0, 2)  # '36'/'60'
    df["emp_years"] = df.emp_length.map(EMP_MAP)
    df["fico"] = (df.fico_range_low + df.fico_range_high) / 2
    df["issue_year"] = pd.to_datetime(df.issue_d, format="%b-%Y").dt.year
    ecl = pd.to_datetime(df.earliest_cr_line, format="%b-%Y", errors="coerce").dt.year
    df["cred_hist_years"] = (df.issue_year - ecl).clip(lower=0)

    # quality filters: individual applications, plausible income and DTI, no missing key fields
    df = df[(df.application_type == "Individual")]
    df = df[df.annual_inc.notna() & (df.annual_inc > 0) & (df.annual_inc <= 1e7)]
    df = df[df.dti.notna() & (df.dti >= 0) & (df.dti <= 100)]
    df = df[df.int_rate.notna() & df.loan_amnt.notna() & df.total_pymnt.notna()]
    for c, fill in (
        ("emp_years", None),
        ("revol_util", None),
        ("delinq_2yrs", 0),
        ("open_acc", None),
        ("pub_rec", 0),
        ("cred_hist_years", None),
    ):
        df[c] = df[c].fillna(df[c].median() if fill is None else fill)

    keep = NUM_COLS + [
        "grade",
        "sub_grade",
        "home_ownership",
        "verification_status",
        "purpose",
        "term_m",
        "int_rate",
        "funded_amnt",
        "total_pymnt",
        "default",
    ]
    df = df[keep].reset_index(drop=True)
    df.to_parquet(PROC, index=False)
    print(f"[prep_lc] saved {PROC}: {len(df):,} rows, default rate {df.default.mean():.3f}")


def load_processed() -> pd.DataFrame:
    build_processed()
    df = pd.read_parquet(PROC)
    print(f"[prep_lc] loaded {len(df):,} terminal loans " f"(default rate {df.default.mean():.3f})")
    return df


def sample(df: pd.DataFrame, n: int) -> pd.DataFrame:
    if n >= len(df):
        return df.reset_index(drop=True)
    out, _ = train_test_split(df, train_size=n, stratify=df[TARGET], random_state=RNG)
    return out.reset_index(drop=True)


def encode(df: pd.DataFrame) -> pd.DataFrame:
    return pd.get_dummies(df[CAT_COLS + NUM_COLS], columns=CAT_COLS, drop_first=True)


def splits(df: pd.DataFrame):
    X = encode(df).astype(float)
    y = df[TARGET].values
    idx = np.arange(len(df))
    idx_tr, idx_te = train_test_split(idx, test_size=0.25, stratify=y, random_state=RNG)
    idx_fit, idx_val = train_test_split(
        idx_tr, test_size=0.20, stratify=y[idx_tr], random_state=RNG
    )
    out = {
        "df": df,
        "X": X,
        "y": y,
        "feature_names": list(X.columns),
        "idx_fit": idx_fit,
        "idx_val": idx_val,
        "idx_tr": idx_tr,
        "idx_te": idx_te,
    }
    for k in ("fit", "val", "tr", "te"):
        ii = out[f"idx_{k}"]
        out[f"X_{k}"], out[f"y_{k}"] = X.iloc[ii].values, y[ii]
    print(f"[prep_lc] splits: fit={len(idx_fit):,} val={len(idx_val):,} " f"test={len(idx_te):,}")
    return out


# interface parity with prep.py for stage1_benchmark.py (benchmark uses 100k sample)
def load_clean() -> pd.DataFrame:
    return sample(load_processed(), 100_000)


def empirical_lgd(df: pd.DataFrame, idx) -> float:
    """LGD = mean loss ratio on charged-off training loans (net of recoveries)."""
    co = df.iloc[idx]
    co = co[co.default == 1]
    lgd = float((1 - co.total_pymnt / co.funded_amnt).clip(0, 1).mean())
    return lgd


if __name__ == "__main__":
    df = load_processed()
    print(df.default.mean(), len(df))
    print(df.groupby("grade").default.mean())
