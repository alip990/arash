"""Data loading, cleaning and splitting for the second (robustness) dataset.

Dataset: data/credit_risk_dataset.csv (public "Credit Risk Dataset", 32,581 consumer loans).
Splits: 60% model-fit / 15% validation / 25% test (all stratified, seed 42).

Design choices:
  - loan_int_rate is NOT used as a PD feature, because the rate is what Stage 2 sets.
    It is kept in the data frame as the observed contract rate for evaluation.
  - Missing values are imputed with statistics from the model-fit split only and then
    applied to validation and test, so no information leaks from the test data.
"""

import numpy as np
import os
import pandas as pd
from sklearn.model_selection import train_test_split

RNG = 42
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(BASE, "data", "credit_risk_dataset.csv")

CAT_COLS = ["person_home_ownership", "loan_intent", "loan_grade", "cb_person_default_on_file"]
NUM_COLS = [
    "person_age",
    "person_income",
    "person_emp_length",
    "loan_amnt",
    "loan_percent_income",
    "cb_person_cred_hist_length",
]  # loan_int_rate deliberately excluded
TARGET = "loan_status"


def load_clean() -> pd.DataFrame:
    """Remove impossible rows (age > 100, employment > 60 years). Imputation happens in splits()."""
    df = pd.read_csv(CSV)
    n0 = len(df)
    df = df[(df.person_age <= 100) & (df.person_emp_length.fillna(0) <= 60)].copy()
    df = df.reset_index(drop=True)
    print(
        f"[prep] loaded {n0} rows -> {len(df)} after cleaning "
        f"(default rate {df[TARGET].mean():.3f})"
    )
    return df


def encode(df: pd.DataFrame) -> pd.DataFrame:
    return pd.get_dummies(df[CAT_COLS + NUM_COLS], columns=CAT_COLS, drop_first=True)


def splits(df: pd.DataFrame):
    """Split first, then impute with fit-split statistics (no leakage)."""
    y = df[TARGET].values
    idx = np.arange(len(df))
    idx_tr, idx_te = train_test_split(idx, test_size=0.25, stratify=y, random_state=RNG)
    idx_fit, idx_val = train_test_split(
        idx_tr, test_size=0.20, stratify=y[idx_tr], random_state=RNG
    )

    fit_rows = df.iloc[idx_fit]
    emp_med = fit_rows.person_emp_length.median()
    df["person_emp_length"] = df["person_emp_length"].fillna(emp_med)
    grade_rate_med = fit_rows.groupby("loan_grade")["loan_int_rate"].median()
    df["loan_int_rate"] = df["loan_int_rate"].fillna(df["loan_grade"].map(grade_rate_med))

    X = encode(df).astype(float)
    out = {
        "df": df,
        "X": X,
        "y": y,
        "feature_names": list(X.columns),
        "idx_fit": idx_fit,
        "idx_val": idx_val,
        "idx_tr": idx_tr,
        "idx_te": idx_te,
        "impute": {"emp_med": float(emp_med), "grade_rate_med": grade_rate_med.to_dict()},
    }
    for k in ("fit", "val", "tr", "te"):
        ii = out[f"idx_{k}"]
        out[f"X_{k}"], out[f"y_{k}"] = X.iloc[ii].values, y[ii]
    print(f"[prep] splits: fit={len(idx_fit)} val={len(idx_val)} test={len(idx_te)}")
    return out


if __name__ == "__main__":
    d = splits(load_clean())
    print(d["X"].shape, d["feature_names"])
