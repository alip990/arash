"""Stage 2: dynamic profit-rate function + expected-profit approval + GA optimization.

Reads the Stage-1 benchmark results, retrains the winning PD model on the model-fit
split, calibrates it (isotonic, on the GA-validation split), then:
  S1 approve-all @ contract rate            S2 grade rule A-C @ contract rate
  S3 model + contract (fixed) rate          S4 model + dynamic rate (closed form)
  S5 model + dynamic rate (GA-optimized on validation, evaluated once on test)
All strategies are evaluated on TRUE test outcomes: paid -> +r*A, default -> -LGD*A.
Also: calibration analysis, SHAP, equal-PD illustrative example, sensitivity grid,
GA convergence curve, Persian-labeled figures, sample output CSV.
"""

import ast, json, os, warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import roc_auc_score, average_precision_score, f1_score, brier_score_loss
from sklearn.calibration import calibration_curve
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import matplotlib.pyplot as plt

import prep
from fa_utils import fa, savefig, RESULTS

RNG = prep.RNG
LGD = 0.60
RATE_MIN, RATE_MAX = 0.06, 0.30
K_RISK, RISK_CAP, K_VALUE = 0.15, 0.10, 0.035
W_AMT = 0.70
GA_SEED = 42

# ----------------------------------------------------------------------------- Stage 1


def build_winner(d):
    """Retrain the winning (model, imbalance) combo from the benchmark table."""
    bench = pd.read_csv(os.path.join(RESULTS, "stage1_benchmark.csv"))
    single = bench[~bench.model.str.startswith("Voting")]
    win = single.sort_values(["val_PR_AUC", "val_AUC"], ascending=False).iloc[
        0
    ]  # select by validation PR-AUC
    params = {k.replace("clf__", ""): v for k, v in ast.literal_eval(win.best_params).items()}
    print(f"[stage2] winner: {win.model} [{win.imbalance}] {params}")

    Xf, yf = d["X_fit"], d["y_fit"]
    spw = float((yf == 0).sum() / (yf == 1).sum())
    scaled = win.model in ("LogisticRegression", "KNN")
    scaler = StandardScaler().fit(Xf) if scaled else None

    def tx(X):
        return scaler.transform(X) if scaler is not None else X

    if win.model == "XGBoost":
        from xgboost import XGBClassifier

        base = XGBClassifier(
            random_state=RNG,
            eval_metric="logloss",
            subsample=0.9,
            base_score=0.5,
            colsample_bytree=0.9,
            n_jobs=-1,
            verbosity=0,
            **params,
        )
        if win.imbalance == "weights":
            base.set_params(scale_pos_weight=spw)
    elif win.model == "CatBoost":
        from catboost import CatBoostClassifier

        base = CatBoostClassifier(random_seed=RNG, verbose=0, l2_leaf_reg=5, **params)
        if win.imbalance == "weights":
            base.set_params(scale_pos_weight=spw)
    elif win.model == "RandomForest":
        from sklearn.ensemble import RandomForestClassifier

        base = RandomForestClassifier(random_state=RNG, n_jobs=-1, **params)
        if win.imbalance == "weights":
            base.set_params(class_weight="balanced")
    elif win.model == "LogisticRegression":
        from sklearn.linear_model import LogisticRegression

        base = LogisticRegression(
            penalty="elasticnet", solver="saga", max_iter=4000, random_state=RNG, **params
        )
        if win.imbalance == "weights":
            base.set_params(class_weight="balanced")
    else:
        raise SystemExit(f"unsupported winner {win.model}")

    if win.imbalance == "smote":
        from imblearn.over_sampling import SMOTE

        Xr, yr = SMOTE(random_state=RNG).fit_resample(tx(Xf), yf)
        base.fit(Xr, yr)
    else:
        base.fit(tx(Xf), yf)

    return base, tx, win


def calibrate(model, tx, d, iva, ivb):
    """S1: isotonic fitted on val-A only; calibrated PDs returned for val-B + test."""
    pa_raw = model.predict_proba(tx(d["X"].iloc[iva].values))[:, 1]
    pb_raw = model.predict_proba(tx(d["X"].iloc[ivb].values))[:, 1]
    pt_raw = model.predict_proba(tx(d["X_te"]))[:, 1]
    iso = IsotonicRegression(out_of_bounds="clip", y_min=1e-4, y_max=1 - 1e-4)
    iso.fit(pa_raw, d["y"][iva])
    pv, pt = iso.predict(pb_raw), iso.predict(pt_raw)
    rep = {
        "brier_raw_test": brier_score_loss(d["y_te"], pt_raw),
        "brier_cal_test": brier_score_loss(d["y_te"], pt),
        "auc_test": roc_auc_score(d["y_te"], pt),
        "pr_auc_test": average_precision_score(d["y_te"], pt),
        "f1_test": f1_score(d["y_te"], (pt >= 0.5).astype(int)),
    }
    print(
        f"[stage2] calibration: Brier test {rep['brier_raw_test']:.4f} -> "
        f"{rep['brier_cal_test']:.4f}; AUC(test, calibrated) {rep['auc_test']:.4f}"
    )

    # reliability diagram (Persian labels)
    fig, ax = plt.subplots(figsize=(6, 5))
    for probs, lbl, mk in ((pt_raw, "قبل از کالیبراسیون", "o"), (pt, "پس از کالیبراسیون", "s")):
        frac, mean = calibration_curve(d["y_te"], probs, n_bins=10, strategy="quantile")
        ax.plot(mean, frac, mk + "-", label=fa(lbl))
    ax.plot([0, 1], [0, 1], "k--", lw=1, label=fa("کالیبراسیون کامل"))
    ax.set_xlabel(fa("احتمال نکول پیش‌بینی‌شده"))
    ax.set_ylabel(fa("نرخ نکول مشاهده‌شده"))
    ax.set_title(fa("نمودار اتکاپذیری مدل ریسک (مجموعه آزمون)"))
    ax.legend()
    savefig(fig, "fig_calibration_rob.png")
    return pv, pt, rep


def shap_figure(model, tx, d, win):
    try:
        import shap

        Xs = pd.DataFrame(tx(d["X_te"][:1500]), columns=d["feature_names"])
        expl = shap.TreeExplainer(model)
        sv = expl.shap_values(Xs)
        if isinstance(sv, list):
            sv = sv[1]
        plt.figure()
        shap.summary_plot(sv, Xs, plot_type="bar", show=False, max_display=10)
        figf = plt.gcf()
        figf.axes[0].set_xlabel("mean(|SHAP value|)")
        figf.suptitle(fa("اهمیت متغیرها در مدل ریسک اعتباری (SHAP)"), fontsize=12)
        plt.tight_layout()
        savefig(figf, "fig_shap_rob.png", dpi=130)
        imp = pd.DataFrame(
            {"feature": d["feature_names"], "mean_abs_shap": np.abs(sv).mean(axis=0)}
        ).sort_values("mean_abs_shap", ascending=False)
        imp.to_csv(os.path.join(RESULTS, "shap_importance_rob.csv"), index=False)
        return imp.head(8).to_dict("records")
    except Exception as e:  # SHAP works only for tree winners; LR/KNN fall back
        print(f"[stage2] SHAP skipped: {e}")
        return []


# --------------------------------------------------------------------- Stage 2 pricing


def pctl_map(train_values):
    s = np.sort(np.asarray(train_values, dtype=float))

    def f(x):
        return np.searchsorted(s, np.asarray(x, dtype=float), side="right") / len(s)

    return f


def value_score(amt, inc, amt_map, inc_map, w_amt=W_AMT):
    return w_amt * amt_map(amt) + (1 - w_amt) * inc_map(inc)


BAND = 0.03  # new rate stays within +/-300bp of the contract rate


def dyn_rate(pd_, v, grade_base, cr, band=BAND, k_risk=K_RISK, cap=RISK_CAP, k_val=K_VALUE):
    r = grade_base + np.minimum(k_risk * pd_, cap) - k_val * v
    r = np.clip(r, cr - band, cr + band)
    return np.clip(r, RATE_MIN, RATE_MAX)


def realized_profit(approved, rates, y, amt, lgd=LGD):
    per = np.where(y == 0, rates * amt, -lgd * amt)
    return per * approved


def strategy_stats(name, approved, rates, y, amt, lgd=LGD):
    n = int(approved.sum())
    prof = realized_profit(approved, rates, y, amt, lgd).sum()
    dr = float(y[approved.astype(bool)].mean()) if n else 0.0
    vol = float(amt[approved.astype(bool)].sum()) if n else 0.0
    roi = prof / vol if vol else 0.0
    row = {
        "strategy": name,
        "approval_rate": n / len(y),
        "n_approved": n,
        "book_default_rate": dr,
        "total_profit": float(prof),
        "ROI": roi,
    }
    print(
        f"[stage2] {name:38s} appr={row['approval_rate']:6.1%} "
        f"def={dr:5.1%} profit={prof:+13,.0f} ROI={roi:+.2%}"
    )
    return row


# ------------------------------------------------------------------------------- GA


def run_ga(pd_val, y_val, amt_val, inc_val, grade_base_val, cr_val, amt_map, inc_map):
    """Real-coded GA over theta=(K_RISK, RISK_CAP, K_VALUE, w_amt, tau) on val-B."""
    from deap import base, creator, tools
    import random

    random.seed(GA_SEED)
    np.random.seed(GA_SEED)

    BOUNDS = [(0.02, 0.60), (0.02, 0.20), (0.0, 0.10), (0.3, 1.0), (0.05, 0.95)]
    scale_pen = np.abs(amt_val).sum() * RATE_MAX  # penalty scale

    def evaluate(ind):
        k_risk, cap, k_val, w_amt, tau = ind
        v = value_score(amt_val, inc_val, amt_map, inc_map, w_amt)
        r = dyn_rate(pd_val, v, grade_base_val, cr_val, BAND, k_risk, cap, k_val)
        epos = (1 - pd_val) * r * amt_val - pd_val * LGD * amt_val
        approved = ((epos > 0) & (pd_val <= tau)).astype(int)
        prof = realized_profit(approved, r, y_val, amt_val).sum()
        appr = approved.mean()
        pen = 0.10 * scale_pen * max(0.0, 0.05 - appr)  # discourage approve-nobody
        return (prof - pen,)

    if not hasattr(creator, "FitMax"):
        creator.create("FitMax", base.Fitness, weights=(1.0,))
        creator.create("Ind", list, fitness=creator.FitMax)

    tb = base.Toolbox()
    tb.register("attr", lambda lo, hi: random.uniform(lo, hi))
    tb.register("individual", lambda: creator.Ind([tb.attr(lo, hi) for lo, hi in BOUNDS]))
    tb.register("population", tools.initRepeat, list, tb.individual)
    tb.register("evaluate", evaluate)
    tb.register("mate", tools.cxBlend, alpha=0.5)
    tb.register(
        "mutate", tools.mutGaussian, mu=0, sigma=[0.1 * (hi - lo) for lo, hi in BOUNDS], indpb=0.25
    )
    tb.register("select", tools.selTournament, tournsize=3)

    def clip_ind(ind):
        for j, (lo, hi) in enumerate(BOUNDS):
            ind[j] = min(max(ind[j], lo), hi)

    POP, NGEN, CXPB, MUTPB = 60, 40, 0.7, 0.25
    pop = tb.population(n=POP)
    hof = tools.HallOfFame(1)
    for ind in pop:
        ind.fitness.values = tb.evaluate(ind)
    hof.update(pop)
    curve = [hof[0].fitness.values[0]]
    for gen in range(NGEN):
        off = [creator.Ind(ind[:]) for ind in tb.select(pop, POP)]
        for i in range(0, POP - 1, 2):
            if np.random.rand() < CXPB:
                tb.mate(off[i], off[i + 1])
        for ind in off:
            if np.random.rand() < MUTPB:
                tb.mutate(ind)
            clip_ind(ind)
            del ind.fitness.values
        for ind in off:
            if not ind.fitness.valid:
                ind.fitness.values = tb.evaluate(ind)
        off[0] = creator.Ind(hof[0][:])  # elitism
        off[0].fitness.values = tb.evaluate(off[0])
        pop = off
        hof.update(pop)
        curve.append(hof[0].fitness.values[0])
    theta = list(hof[0])
    print(
        f"[GA] best theta = K_RISK={theta[0]:.3f} CAP={theta[1]:.3f} "
        f"K_VALUE={theta[2]:.4f} w_amt={theta[3]:.2f} tau={theta[4]:.3f} "
        f"| val fitness={curve[-1]:,.0f}"
    )
    return theta, curve


# ------------------------------------------------------------------------------ main


def main():
    d = prep.splits(prep.load_clean())
    df = d["df"]
    model, tx, win = build_winner(d)
    ival = d["idx_val"]
    iva, ivb = train_test_split(ival, test_size=0.5, stratify=d["y"][ival], random_state=RNG)
    pd_val, pd_te, calib = calibrate(model, tx, d, iva, ivb)
    shap_top = shap_figure(model, tx, d, win)

    itr, ite = d["idx_tr"], d["idx_te"]
    amt, inc = df.loan_amnt.values, df.person_income.values
    y = d["y"]
    contract_rate = df.loan_int_rate.values / 100.0
    grade = df.loan_grade.values

    # market anchors + value maps from TRAIN only
    gmed = df.iloc[itr].groupby("loan_grade")["loan_int_rate"].median() / 100.0
    gbase = np.array([gmed[g] for g in grade])
    amt_map, inc_map = pctl_map(amt[itr]), pctl_map(inc[itr])

    contract_all = contract_rate
    v_te = value_score(amt[ite], inc[ite], amt_map, inc_map)
    r_dyn_te = dyn_rate(pd_te, v_te, gbase[ite], contract_all[ite])

    # ------- strategies on TRUE test outcomes
    yt, amt_t, cr_t = y[ite], amt[ite], contract_rate[ite]
    rows = []
    rows.append(
        strategy_stats("S1 approve-all (contract rate)", np.ones(len(ite), int), cr_t, yt, amt_t)
    )
    rows.append(
        strategy_stats(
            "S2 grade rule A-C (contract rate)",
            np.isin(grade[ite], ["A", "B", "C"]).astype(int),
            cr_t,
            yt,
            amt_t,
        )
    )
    ep_fix = (1 - pd_te) * cr_t * amt_t - pd_te * LGD * amt_t
    rows.append(
        strategy_stats("S3 model + contract rate", (ep_fix > 0).astype(int), cr_t, yt, amt_t)
    )
    ep_dyn = (1 - pd_te) * r_dyn_te * amt_t - pd_te * LGD * amt_t
    rows.append(
        strategy_stats(
            "S4 model + dynamic rate (closed form)", (ep_dyn > 0).astype(int), r_dyn_te, yt, amt_t
        )
    )

    theta, curve = run_ga(
        pd_val, y[ivb], amt[ivb], inc[ivb], gbase[ivb], contract_all[ivb], amt_map, inc_map
    )
    k_risk, cap, k_val, w_amt, tau = theta
    v_te_ga = value_score(amt_t, inc[ite], amt_map, inc_map, w_amt)
    r_ga_te = dyn_rate(pd_te, v_te_ga, gbase[ite], cr_t, BAND, k_risk, cap, k_val)
    ep_ga = (1 - pd_te) * r_ga_te * amt_t - pd_te * LGD * amt_t
    appr_ga = ((ep_ga > 0) & (pd_te <= tau)).astype(int)
    rows.append(
        strategy_stats("S5 model + dynamic rate (GA-optimized)", appr_ga, r_ga_te, yt, amt_t)
    )

    strat = pd.DataFrame(rows)
    strat.to_csv(os.path.join(RESULTS, "strategy_comparison_rob.csv"), index=False)

    # ------- equal-PD illustrative example (the "$1M buyer" story, dataset scale)
    ex = pd.DataFrame(
        {
            "pd": pd_te,
            "v": v_te,
            "amt": amt_t,
            "inc": inc[ite],
            "rate_dyn": r_dyn_te,
            "grade": grade[ite],
        }
    )
    band = ex[(ex.pd > 0.10) & (ex.pd < 0.30)].copy()
    band["pd_r"] = band.pd.round(2)
    pairs = []
    for pdv, g in band.groupby("pd_r"):
        if len(g) >= 2 and g.v.max() - g.v.min() > 0.5:
            pairs.append((pdv, g.loc[g.v.idxmax()], g.loc[g.v.idxmin()]))
    example = {}
    if pairs:
        pdv, hi, lo = pairs[len(pairs) // 2]
        example = {
            "pd_band": float(pdv),
            "high_value": {
                k: float(hi[k]) if k != "grade" else hi[k]
                for k in ("pd", "v", "amt", "inc", "rate_dyn", "grade")
            },
            "low_value": {
                k: float(lo[k]) if k != "grade" else lo[k]
                for k in ("pd", "v", "amt", "inc", "rate_dyn", "grade")
            },
        }
        print(
            f"[example] PD≈{pdv}: high-value(A={hi.amt:,.0f}, I={hi.inc:,.0f}) "
            f"-> {hi.rate_dyn:.1%} | low-value(A={lo.amt:,.0f}, I={lo.inc:,.0f}) "
            f"-> {lo.rate_dyn:.1%}"
        )

    # ------- sensitivity grid: LGD x K_VALUE on the closed-form strategy S4
    lgds = [0.4, 0.5, 0.6, 0.7, 0.8]
    kvals = [0.0, 0.02, 0.035, 0.05, 0.07]
    sens = np.zeros((len(lgds), len(kvals)))
    sens_appr = np.zeros_like(sens)
    for i, lg in enumerate(lgds):
        for j, kv in enumerate(kvals):
            r_ = dyn_rate(pd_te, v_te, gbase[ite], cr_t, BAND, K_RISK, RISK_CAP, kv)
            ep_ = (1 - pd_te) * r_ * amt_t - pd_te * lg * amt_t
            ap_ = (ep_ > 0).astype(int)
            sens[i, j] = realized_profit(ap_, r_, yt, amt_t, lg).sum()
            sens_appr[i, j] = ap_.mean()
    pd.DataFrame(sens, index=lgds, columns=kvals).to_csv(
        os.path.join(RESULTS, "sensitivity_profit_rob.csv")
    )

    # ------- sample output for the advisor
    pd.DataFrame(
        {
            "amount": amt_t,
            "income": inc[ite],
            "grade": grade[ite],
            "PD": pd_te.round(3),
            "value_score": v_te.round(3),
            "dynamic_rate_pct": (r_dyn_te * 100).round(2),
            "ga_rate_pct": (r_ga_te * 100).round(2),
            "approved_S4": (ep_dyn > 0).astype(int),
            "approved_S5": appr_ga,
            "actual_default": yt,
        }
    ).head(20).to_csv(os.path.join(RESULTS, "sample_output_rob.csv"), index=False)

    # =================================================================== figures
    # strategy comparison bars
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    names = ["S1", "S2", "S3", "S4", "S5"]
    axes[0].bar(
        names,
        strat.total_profit / 1e6,
        color=["#b23b3b", "#c98a3d", "#3d7dc9", "#2f9e5f", "#7a3dc9"],
    )
    axes[0].axhline(0, color="k", lw=0.8)
    axes[0].set_title(fa("سود تحقق‌یافته کل (میلیون دلار)"))
    axes[0].set_ylabel(fa("میلیون دلار"))
    ax2 = axes[1]
    ax2.bar(
        np.arange(5) - 0.2,
        strat.approval_rate * 100,
        width=0.4,
        label=fa("نرخ پذیرش"),
        color="#3d7dc9",
    )
    ax2.bar(
        np.arange(5) + 0.2,
        strat.book_default_rate * 100,
        width=0.4,
        label=fa("نرخ نکول پرتفوی"),
        color="#b23b3b",
    )
    ax2.set_xticks(range(5))
    ax2.set_xticklabels(names)
    ax2.set_ylabel(fa("درصد"))
    ax2.legend()
    ax2.set_title(fa("نرخ پذیرش و نکول به تفکیک راهبرد"))
    savefig(fig, "fig_strategy_rob.png")

    # rate vs PD (colored by value) and rate vs value
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    sc = axes[0].scatter(pd_te, r_dyn_te * 100, c=v_te, s=4, cmap="viridis", alpha=0.5)
    axes[0].set_xlabel(fa("احتمال نکول (PD)"))
    axes[0].set_ylabel(fa("نرخ سود پویا (%)"))
    axes[0].set_title(fa("نرخ پویا در برابر ریسک — رنگ: ارزش مشتری"))
    plt.colorbar(sc, ax=axes[0], label=fa("ارزش مشتری"))
    lowr = pd_te < 0.10
    axes[1].scatter(v_te[lowr], r_dyn_te[lowr] * 100, s=4, alpha=0.5, color="#2f9e5f")
    axes[1].set_xlabel(fa("امتیاز ارزش مشتری"))
    axes[1].set_ylabel(fa("نرخ سود پویا (%)"))
    axes[1].set_title(fa("در ریسک پایین: مشتری ارزشمندتر، نرخ کمتر"))
    savefig(fig, "fig_rate_scatter_rob.png")

    # GA convergence
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.plot(curve, lw=2, color="#7a3dc9")
    ax.set_xlabel(fa("نسل"))
    ax.set_ylabel(fa("بهترین برازندگی (سود اعتبارسنجی)"))
    ax.set_title(fa("همگرایی الگوریتم ژنتیک"))
    savefig(fig, "fig_ga_convergence_rob.png")

    # sensitivity heatmap
    fig, ax = plt.subplots(figsize=(7.5, 5))
    im = ax.imshow(sens / 1e6, cmap="RdYlGn", aspect="auto")
    ax.set_xticks(range(len(kvals)))
    ax.set_xticklabels(kvals)
    ax.set_yticks(range(len(lgds)))
    ax.set_yticklabels(lgds)
    ax.set_xlabel(fa("ضریب تخفیف ارزش K_VALUE"))
    ax.set_ylabel(fa("زیان در نکول LGD"))
    ax.set_title(fa("تحلیل حساسیت: سود کل راهبرد S4 (میلیون دلار)"))
    for i in range(len(lgds)):
        for j in range(len(kvals)):
            ax.text(j, i, f"{sens[i, j]/1e6:.1f}", ha="center", va="center", fontsize=9)
    plt.colorbar(im, ax=ax)
    savefig(fig, "fig_sensitivity_rob.png")

    # ------- persist everything
    out = {
        "winner": {"model": win.model, "imbalance": win.imbalance, "params": win.best_params},
        "calibration": calib,
        "shap_top": shap_top,
        "ga_theta": {
            "K_RISK": theta[0],
            "RISK_CAP": theta[1],
            "K_VALUE": theta[2],
            "w_amt": theta[3],
            "tau": theta[4],
        },
        "ga_curve": curve,
        "strategies": rows,
        "example": example,
        "sensitivity": {
            "lgds": lgds,
            "kvals": kvals,
            "profit": sens.tolist(),
            "approval": sens_appr.tolist(),
        },
        "constants": {
            "LGD": LGD,
            "RATE_MIN": RATE_MIN,
            "RATE_MAX": RATE_MAX,
            "K_RISK": K_RISK,
            "RISK_CAP": RISK_CAP,
            "K_VALUE": K_VALUE,
            "W_AMT": W_AMT,
        },
    }
    with open(os.path.join(RESULTS, "stage2_results_rob.json"), "w") as f:
        json.dump(out, f, indent=1, default=float)
    print("[stage2] saved results/stage2_results_rob.json")


if __name__ == "__main__":
    main()
