"""EDA for the LendingClub primary dataset: statistics + Persian-labeled figures."""

import json, os
import numpy as np
import matplotlib.pyplot as plt

import prep_lc
from fa_utils import fa, savefig, RESULTS


def main():
    df = prep_lc.load_processed()
    stats = {
        "rows_terminal": int(len(df)),
        "default_rate": float(df.default.mean()),
        "amount": {
            "min": float(df.loan_amnt.min()),
            "max": float(df.loan_amnt.max()),
            "mean": float(df.loan_amnt.mean()),
            "median": float(df.loan_amnt.median()),
        },
        "income": {
            "min": float(df.annual_inc.min()),
            "max": float(df.annual_inc.max()),
            "median": float(df.annual_inc.median()),
        },
        "rate": {
            "min": float(df.int_rate.min()),
            "max": float(df.int_rate.max()),
            "median": float(df.int_rate.median()),
        },
        "years": {"min": int(df.issue_year.min()), "max": int(df.issue_year.max())},
        "default_by_grade": {g: float(v) for g, v in df.groupby("grade").default.mean().items()},
        "n_by_grade": {g: int(v) for g, v in df.grade.value_counts().sort_index().items()},
        "rate_by_grade": {g: float(v) for g, v in df.groupby("grade").int_rate.median().items()},
        "term_share_60m": float((df.term_m == "60").mean()),
        "realized_loss_ratio_chargedoff": float(
            (1 - df[df.default == 1].total_pymnt / df[df.default == 1].funded_amnt)
            .clip(0, 1)
            .mean()
        ),
    }
    with open(os.path.join(RESULTS, "eda_stats.json"), "w") as f:
        json.dump(stats, f, indent=1)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
    axes[0].hist(df.loan_amnt, bins=40, color="#3d7dc9", edgecolor="white")
    axes[0].set_xlabel(fa("مبلغ وام/خرید (دلار)"))
    axes[0].set_ylabel(fa("فراوانی"))
    axes[0].set_title(fa("توزیع مبلغ وام — لندینگ‌کلاب"))
    dg = df.groupby("grade").default.mean() * 100
    axes[1].bar(dg.index, dg.values, color="#b23b3b")
    axes[1].set_xlabel(fa("رتبه اعتباری"))
    axes[1].set_ylabel(fa("نرخ نکول (%)"))
    axes[1].set_title(fa("نرخ نکول به تفکیک رتبه اعتباری"))
    savefig(fig, "fig_eda.png")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
    for st, lbl, c in ((0, "بازپرداخت‌شده", "#2f9e5f"), (1, "نکول‌شده", "#b23b3b")):
        axes[0].hist(
            df[df.default == st].int_rate, bins=40, alpha=0.6, label=fa(lbl), color=c, density=True
        )
    axes[0].set_xlabel(fa("نرخ سود قراردادی (%)"))
    axes[0].set_ylabel(fa("چگالی"))
    axes[0].set_title(fa("توزیع نرخ سود بر حسب وضعیت بازپرداخت"))
    axes[0].legend()
    yearly = df.groupby("issue_year").agg(n=("default", "size"), dr=("default", "mean"))
    ax2 = axes[1]
    ax2.bar(yearly.index, yearly.n / 1000, color="#3d7dc9", alpha=0.7)
    ax2.set_xlabel(fa("سال اعطا"))
    ax2.set_ylabel(fa("تعداد وام (هزار)"))
    ax3 = ax2.twinx()
    ax3.plot(yearly.index, yearly.dr * 100, "o-", color="#b23b3b")
    ax3.set_ylabel(fa("نرخ نکول (%)"))
    ax2.set_title(fa("حجم اعطا و نرخ نکول بر حسب سال"))
    savefig(fig, "fig_eda_rate.png")
    print(json.dumps(stats, indent=1)[:800])


if __name__ == "__main__":
    main()
