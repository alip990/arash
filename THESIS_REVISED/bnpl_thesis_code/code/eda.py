"""Exploratory data analysis: dataset statistics + Persian-labeled EDA figures."""

import json, os
import numpy as np
import matplotlib.pyplot as plt

import prep
from fa_utils import fa, savefig, RESULTS


def main():
    df = prep.load_clean()
    stats = {
        "rows": len(df),
        "default_rate": float(df.loan_status.mean()),
        "amount": {
            "min": float(df.loan_amnt.min()),
            "max": float(df.loan_amnt.max()),
            "mean": float(df.loan_amnt.mean()),
            "median": float(df.loan_amnt.median()),
        },
        "income": {
            "min": float(df.person_income.min()),
            "max": float(df.person_income.max()),
            "median": float(df.person_income.median()),
        },
        "rate": {
            "min": float(df.loan_int_rate.min()),
            "max": float(df.loan_int_rate.max()),
            "median": float(df.loan_int_rate.median()),
        },
        "default_by_grade": {
            g: float(v) for g, v in df.groupby("loan_grade").loan_status.mean().items()
        },
        "n_by_grade": {g: int(v) for g, v in df.loan_grade.value_counts().sort_index().items()},
        "missing_before_clean": "person_emp_length 895 NaN (median), loan_int_rate 3116 NaN (grade median)",
    }
    with open(os.path.join(RESULTS, "eda_stats_rob.json"), "w") as f:
        json.dump(stats, f, indent=1)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
    axes[0].hist(df.loan_amnt, bins=40, color="#3d7dc9", edgecolor="white")
    axes[0].set_xlabel(fa("مبلغ وام/خرید (دلار)"))
    axes[0].set_ylabel(fa("فراوانی"))
    axes[0].set_title(fa("توزیع مبلغ خرید"))
    dg = df.groupby("loan_grade").loan_status.mean() * 100
    axes[1].bar(dg.index, dg.values, color="#b23b3b")
    axes[1].set_xlabel(fa("رتبه اعتباری"))
    axes[1].set_ylabel(fa("نرخ نکول (%)"))
    axes[1].set_title(fa("نرخ نکول به تفکیک رتبه اعتباری"))
    savefig(fig, "fig_eda_rob.png")

    fig, ax = plt.subplots(figsize=(7, 4.4))
    for st, lbl, c in ((0, "بازپرداخت‌شده", "#2f9e5f"), (1, "نکول‌شده", "#b23b3b")):
        ax.hist(
            df[df.loan_status == st].loan_int_rate,
            bins=35,
            alpha=0.6,
            label=fa(lbl),
            color=c,
            density=True,
        )
    ax.set_xlabel(fa("نرخ سود قراردادی (%)"))
    ax.set_ylabel(fa("چگالی"))
    ax.set_title(fa("توزیع نرخ سود بر حسب وضعیت بازپرداخت"))
    ax.legend()
    savefig(fig, "fig_eda_rate_rob.png")
    print(json.dumps(stats, indent=1)[:600])


if __name__ == "__main__":
    main()
