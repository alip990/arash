"""Stage 2 on LendingClub (PRIMARY dataset): dynamic rate + GA portfolio optimization.

Steps:
  1. The PD model is chosen by validation PR-AUC; the test split is used once at the end.
  2. Isotonic calibration is fitted on validation half A; the GA is evaluated on half B.
  3. New rates stay within +/-300bp of each loan's observed contract rate (take-up is
     assumed unchanged inside this band). Bands of 200/300/400bp are also tested,
     with the GA re-optimized for each band.
  4. Bootstrap (B=1000) 95% confidence intervals for each strategy's profit and for
     the paired differences behind hypotheses H1-H3.
  5. Sensitivity checks: funding cost c in {0, 2%, 4%}; ablations of the PD ceiling tau;
     a random-search baseline with the GA's budget; GA runs with 5 different seeds.
Also: empirical LGD from charged-off recoveries; actual nominal profit reality check
for observed-rate strategies; 400k stratified sample (fit 240k/val 60k/test 100k).
"""

import ast, json, os, warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import roc_auc_score, average_precision_score, f1_score, brier_score_loss
from sklearn.calibration import calibration_curve
from sklearn.model_selection import train_test_split
import matplotlib.pyplot as plt

import prep_lc
from fa_utils import fa, savefig, RESULTS

RNG = prep_lc.RNG
RATE_MIN, RATE_MAX = 0.06, 0.30
K_RISK, RISK_CAP, K_VALUE = 0.15, 0.10, 0.035
W_AMT = 0.70
BAND = 0.03  # new rate stays within +/-300bp of the contract rate
SAMPLE_N = 400_000
GA_POP, GA_NGEN = 60, 40
GA_BUDGET = GA_POP * (GA_NGEN + 1)
BOUNDS = [(0.02, 0.60), (0.02, 0.20), (0.0, 0.10), (0.3, 1.0), (0.05, 0.95)]

# ----------------------------------------------------------------- Stage-1 champion


def build_winner(d):
    bench = pd.read_csv(os.path.join(RESULTS, "stage1_benchmark_lc.csv"))
    single = bench[~bench.model.str.startswith("Voting")]
    win = single.sort_values(["val_PR_AUC", "val_AUC"], ascending=False).iloc[
        0
    ]  # select by validation PR-AUC
    params = {k.replace("clf__", ""): v for k, v in ast.literal_eval(win.best_params).items()}
    print(f"[stage2-lc] winner (by val PR-AUC): {win.model} [{win.imbalance}] {params}")
    Xf, yf = d["X_fit"], d["y_fit"]
    spw = float((yf == 0).sum() / (yf == 1).sum())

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
    else:
        raise SystemExit(f"unsupported winner {win.model}")

    if win.imbalance == "smote":
        from imblearn.over_sampling import SMOTE

        Xr, yr = SMOTE(random_state=RNG).fit_resample(Xf, yf)
        base.fit(Xr, yr)
    else:
        base.fit(Xf, yf)
    return base, win


def calibrate(model, d, iva, ivb):
    """S1: isotonic fitted on val-A only; returns calibrated PDs for val-B and test."""
    Xa, ya = d["X"].iloc[iva].values, d["y"][iva]
    Xb = d["X"].iloc[ivb].values
    pa_raw = model.predict_proba(Xa)[:, 1]
    pb_raw = model.predict_proba(Xb)[:, 1]
    pt_raw = model.predict_proba(d["X_te"])[:, 1]
    iso = IsotonicRegression(out_of_bounds="clip", y_min=1e-4, y_max=1 - 1e-4)
    iso.fit(pa_raw, ya)
    pb, pt = iso.predict(pb_raw), iso.predict(pt_raw)
    rep = {
        "brier_raw_test": brier_score_loss(d["y_te"], pt_raw),
        "brier_cal_test": brier_score_loss(d["y_te"], pt),
        "auc_test": roc_auc_score(d["y_te"], pt),
        "pr_auc_test": average_precision_score(d["y_te"], pt),
        "f1_test": f1_score(d["y_te"], (pt >= 0.5).astype(int)),
    }
    print(
        f"[stage2-lc] Brier test {rep['brier_raw_test']:.4f} -> {rep['brier_cal_test']:.4f}; "
        f"AUC {rep['auc_test']:.4f}"
    )
    fig, ax = plt.subplots(figsize=(6, 5))
    for probs, lbl, mk in ((pt_raw, "قبل از کالیبراسیون", "o"), (pt, "پس از کالیبراسیون", "s")):
        frac, mean = calibration_curve(d["y_te"], probs, n_bins=10, strategy="quantile")
        ax.plot(mean, frac, mk + "-", label=fa(lbl))
    ax.plot([0, 1], [0, 1], "k--", lw=1, label=fa("کالیبراسیون کامل"))
    ax.set_xlabel(fa("احتمال نکول پیش‌بینی‌شده"))
    ax.set_ylabel(fa("نرخ نکول مشاهده‌شده"))
    ax.set_title(fa("نمودار اتکاپذیری مدل ریسک (لندینگ‌کلاب)"))
    ax.legend()
    savefig(fig, "fig_calibration.png")
    return pb, pt, rep


def shap_figure(model, d):
    try:
        import shap

        Xs = pd.DataFrame(d["X_te"][:2000], columns=d["feature_names"])
        sv = shap.TreeExplainer(model).shap_values(Xs)
        if isinstance(sv, list):
            sv = sv[1]
        plt.figure()
        shap.summary_plot(sv, Xs, plot_type="bar", show=False, max_display=10)
        figf = plt.gcf()
        figf.suptitle(fa("اهمیت متغیرها در مدل ریسک اعتباری (SHAP)"), fontsize=12)
        plt.tight_layout()
        savefig(figf, "fig_shap.png", dpi=130)
        imp = pd.DataFrame(
            {"feature": d["feature_names"], "mean_abs_shap": np.abs(sv).mean(axis=0)}
        ).sort_values("mean_abs_shap", ascending=False)
        imp.to_csv(os.path.join(RESULTS, "shap_importance.csv"), index=False)
        return imp.head(10).to_dict("records")
    except Exception as e:
        print(f"[stage2-lc] SHAP skipped: {e}")
        return []


# ----------------------------------------------------------------------- pricing core


def pctl_map(train_values):
    s = np.sort(np.asarray(train_values, dtype=float))

    def f(x):
        return np.searchsorted(s, np.asarray(x, dtype=float), side="right") / len(s)

    return f


def value_score(amt, inc, amt_map, inc_map, w_amt=W_AMT):
    return w_amt * amt_map(amt) + (1 - w_amt) * inc_map(inc)


def dyn_rate(pd_, v, grade_base, cr, band=BAND, k_risk=K_RISK, cap=RISK_CAP, k_val=K_VALUE):
    """Offered rate, kept within +/-BAND of the observed contract rate."""
    r = grade_base + np.minimum(k_risk * pd_, cap) - k_val * v
    r = np.clip(r, cr - band, cr + band)
    return np.clip(r, RATE_MIN, RATE_MAX)


def realized_profit(approved, rates, y, amt, lgd):
    return np.where(y == 0, rates * amt, -lgd * amt) * approved


def strategy_stats(name, approved, rates, y, amt, lgd, actual=None):
    n = int(approved.sum())
    per = realized_profit(approved, rates, y, amt, lgd)
    prof = per.sum()
    dr = float(y[approved.astype(bool)].mean()) if n else 0.0
    vol = float(amt[approved.astype(bool)].sum()) if n else 0.0
    row = {
        "strategy": name,
        "approval_rate": n / len(y),
        "n_approved": n,
        "book_default_rate": dr,
        "total_profit": float(prof),
        "ROI": prof / vol if vol else 0.0,
    }
    if actual is not None:
        row["actual_nominal_profit"] = float((actual * approved).sum())
    print(
        f"[stage2-lc] {name:44s} appr={row['approval_rate']:6.1%} def={dr:5.1%} "
        f"profit={prof:+15,.0f} ROI={row['ROI']:+.2%}"
    )
    return row, per


# --------------------------------------------------------------------- optimizers


def make_fitness(pd_v, y_v, amt_v, inc_v, gb_v, cr_v, amt_map, inc_map, lgd, band=BAND):
    scale_pen = np.abs(amt_v).sum() * RATE_MAX

    def evaluate(th):
        k_risk, cap, k_val, w_amt, tau = th
        v = value_score(amt_v, inc_v, amt_map, inc_map, w_amt)
        r = dyn_rate(pd_v, v, gb_v, cr_v, band, k_risk, cap, k_val)
        epos = (1 - pd_v) * r * amt_v - pd_v * lgd * amt_v
        approved = ((epos > 0) & (pd_v <= tau)).astype(int)
        prof = realized_profit(approved, r, y_v, amt_v, lgd).sum()
        pen = 0.10 * scale_pen * max(0.0, 0.05 - approved.mean())
        return prof - pen

    return evaluate


def run_ga(evaluate, seed=42):
    from deap import base, creator, tools
    import random

    random.seed(seed)
    rs = np.random.RandomState(seed)
    if not hasattr(creator, "FitMax"):
        creator.create("FitMax", base.Fitness, weights=(1.0,))
        creator.create("Ind", list, fitness=creator.FitMax)
    tb = base.Toolbox()
    tb.register("individual", lambda: creator.Ind([random.uniform(lo, hi) for lo, hi in BOUNDS]))
    tb.register("population", tools.initRepeat, list, tb.individual)
    tb.register("mate", tools.cxBlend, alpha=0.5)
    tb.register(
        "mutate", tools.mutGaussian, mu=0, sigma=[0.1 * (hi - lo) for lo, hi in BOUNDS], indpb=0.25
    )
    tb.register("select", tools.selTournament, tournsize=3)

    def clip_ind(ind):
        for j, (lo, hi) in enumerate(BOUNDS):
            ind[j] = min(max(ind[j], lo), hi)

    pop = tb.population(n=GA_POP)
    hof = tools.HallOfFame(1)
    for ind in pop:
        ind.fitness.values = (evaluate(ind),)
    hof.update(pop)
    curve = [hof[0].fitness.values[0]]
    for gen in range(GA_NGEN):
        off = [creator.Ind(ind[:]) for ind in tb.select(pop, GA_POP)]
        for i in range(0, GA_POP - 1, 2):
            if rs.rand() < 0.7:
                tb.mate(off[i], off[i + 1])
        for ind in off:
            if rs.rand() < 0.25:
                tb.mutate(ind)
            clip_ind(ind)
        for ind in off:
            ind.fitness.values = (evaluate(ind),)
        off[0] = creator.Ind(hof[0][:])
        off[0].fitness.values = (evaluate(off[0]),)
        pop = off
        hof.update(pop)
        curve.append(hof[0].fitness.values[0])
    return list(hof[0]), curve


def run_random_search(evaluate, budget=GA_BUDGET, seed=123):
    rs = np.random.RandomState(seed)
    best, best_fit = None, -np.inf
    for _ in range(budget):
        th = [rs.uniform(lo, hi) for lo, hi in BOUNDS]
        f = evaluate(th)
        if f > best_fit:
            best, best_fit = th, f
    return best, best_fit


def bounds_flags(theta):
    flags = {}
    names = ["K_RISK", "RISK_CAP", "K_VALUE", "w_amt", "tau"]
    for name, val, (lo, hi) in zip(names, theta, BOUNDS):
        tol = 0.01 * (hi - lo)
        flags[name] = "at_lower" if val - lo < tol else "at_upper" if hi - val < tol else "interior"
    return flags


# ------------------------------------------------------------------------------ main


def main():
    df = prep_lc.sample(prep_lc.load_processed(), SAMPLE_N)
    d = prep_lc.splits(df)
    model, win = build_winner(d)

    # S1: split validation 50/50 into calibration (A) and GA (B) halves
    ival = d["idx_val"]
    iva, ivb = train_test_split(ival, test_size=0.5, stratify=d["y"][ival], random_state=RNG)
    pd_valB, pd_te, calib = calibrate(model, d, iva, ivb)
    shap_top = shap_figure(model, d)

    itr, ite = d["idx_tr"], d["idx_te"]
    amt = df.loan_amnt.values.astype(float)
    inc = df.annual_inc.values.astype(float)
    y = d["y"]
    contract_rate = df.int_rate.values / 100.0
    grade = df.grade.values
    actual_profit = (df.total_pymnt - df.funded_amnt).values.astype(float)

    LGD = prep_lc.empirical_lgd(df, itr)
    print(f"[stage2-lc] empirical LGD (train charged-off): {LGD:.3f}")

    gmed = df.iloc[itr].groupby("grade")["int_rate"].median() / 100.0
    gbase = np.array([gmed[g] for g in grade])
    amt_map, inc_map = pctl_map(amt[itr]), pctl_map(inc[itr])

    yt, amt_t, cr_t, act_t = y[ite], amt[ite], contract_rate[ite], actual_profit[ite]
    v_te = value_score(amt_t, inc[ite], amt_map, inc_map)
    r_dyn_te = dyn_rate(pd_te, v_te, gbase[ite], cr_t)

    # ---------------- strategies on TRUE test outcomes
    rows, pervecs = [], {}

    def add(name, approved, rates, actual=None):
        row, per = strategy_stats(name, approved, rates, yt, amt_t, LGD, actual)
        rows.append(row)
        pervecs[name.split(" ")[0]] = per

    add("S1 approve-all (contract rate)", np.ones(len(ite), int), cr_t, act_t)
    add(
        "S2 grade rule A-C (contract rate)",
        np.isin(grade[ite], ["A", "B", "C"]).astype(int),
        cr_t,
        act_t,
    )
    ep_fix = (1 - pd_te) * cr_t * amt_t - pd_te * LGD * amt_t
    add("S3 model + contract rate", (ep_fix > 0).astype(int), cr_t, act_t)
    ep_dyn = (1 - pd_te) * r_dyn_te * amt_t - pd_te * LGD * amt_t
    add("S4 model + dynamic rate (closed form)", (ep_dyn > 0).astype(int), r_dyn_te)

    # ---------------- GA on validation half B (rate band applied inside the fitness)
    fit_fn = make_fitness(
        pd_valB, y[ivb], amt[ivb], inc[ivb], gbase[ivb], contract_rate[ivb], amt_map, inc_map, LGD
    )
    theta, curve = run_ga(fit_fn, seed=42)
    flags = bounds_flags(theta)
    print(f"[GA] theta*: {['%.4f' % t for t in theta]} bounds: {flags}")
    k_risk, cap, k_val, w_amt, tau = theta
    v_ga = value_score(amt_t, inc[ite], amt_map, inc_map, w_amt)
    r_ga = dyn_rate(pd_te, v_ga, gbase[ite], cr_t, BAND, k_risk, cap, k_val)
    ep_ga = (1 - pd_te) * r_ga * amt_t - pd_te * LGD * amt_t
    appr_ga = ((ep_ga > 0) & (pd_te <= tau)).astype(int)
    add("S5 model + dynamic rate (GA-optimized)", appr_ga, r_ga)

    # ---------------- S5 ablations + random-search baseline
    add(
        "S4b closed form + GA tau (ablation)", ((ep_dyn > 0) & (pd_te <= tau)).astype(int), r_dyn_te
    )
    add("S5b GA rate without tau (ablation)", (ep_ga > 0).astype(int), r_ga)
    th_rs, fit_rs = run_random_search(fit_fn)
    k2, c2, kv2, wa2, tau2 = th_rs
    v_rs = value_score(amt_t, inc[ite], amt_map, inc_map, wa2)
    r_rs = dyn_rate(pd_te, v_rs, gbase[ite], cr_t, BAND, k2, c2, kv2)
    ep_rs = (1 - pd_te) * r_rs * amt_t - pd_te * LGD * amt_t
    add(
        "S5c random-search baseline (same budget)",
        ((ep_rs > 0) & (pd_te <= tau2)).astype(int),
        r_rs,
    )

    strat = pd.DataFrame(rows)

    # ---------------- bootstrap CIs (B=1000) on totals and pairwise differences
    B, n = 1000, len(yt)
    rs = np.random.RandomState(7)
    keys = ["S1", "S2", "S3", "S4", "S5"]
    boot = {k: np.empty(B) for k in keys}
    mat = np.column_stack([pervecs[k] for k in keys])
    for b in range(B):
        ii = rs.randint(0, n, n)
        s = mat[ii].sum(axis=0)
        for j, k in enumerate(keys):
            boot[k][b] = s[j]
    ci = {}
    for k in keys:
        ci[k] = [float(np.percentile(boot[k], 2.5)), float(np.percentile(boot[k], 97.5))]
    diffs = {}
    for a, bqs in (("S5", "S4"), ("S4", "S3"), ("S3", "S2"), ("S5", "S3")):
        dv = boot[a] - boot[bqs]
        diffs[f"{a}-{bqs}"] = {
            "lo": float(np.percentile(dv, 2.5)),
            "hi": float(np.percentile(dv, 97.5)),
            "significant": bool(np.percentile(dv, 2.5) > 0 or np.percentile(dv, 97.5) < 0),
        }
    strat["profit_ci_lo"] = [ci.get(s.split(" ")[0], [np.nan, np.nan])[0] for s in strat.strategy]
    strat["profit_ci_hi"] = [ci.get(s.split(" ")[0], [np.nan, np.nan])[1] for s in strat.strategy]
    strat.to_csv(os.path.join(RESULTS, "strategy_comparison.csv"), index=False)
    print("[boot] pairwise diffs:", json.dumps(diffs))

    # ---------------- rate-band sensitivity: GA re-optimized for each band
    band_rows = []
    for band in (0.02, 0.03, 0.04):
        fit_b = make_fitness(
            pd_valB,
            y[ivb],
            amt[ivb],
            inc[ivb],
            gbase[ivb],
            contract_rate[ivb],
            amt_map,
            inc_map,
            LGD,
            band,
        )
        th_b, _ = run_ga(fit_b, seed=42)
        kb, cb, kvb, wab, taub = th_b
        v_b = value_score(amt_t, inc[ite], amt_map, inc_map, wab)
        r_b = dyn_rate(pd_te, v_b, gbase[ite], cr_t, band, kb, cb, kvb)
        ep_b = (1 - pd_te) * r_b * amt_t - pd_te * LGD * amt_t
        ap_b = ((ep_b > 0) & (pd_te <= taub)).astype(int)
        prof_b = realized_profit(ap_b, r_b, yt, amt_t, LGD).sum()
        band_rows.append(
            {
                "band_bp": int(band * 10000),
                "profit": float(prof_b),
                "approval": float(ap_b.mean()),
                "theta": [round(float(x), 4) for x in th_b],
            }
        )
        print(f"[band] {band:.0%}: profit={prof_b:+,.0f} appr={ap_b.mean():.1%}")

    # ---------------- funding-cost sensitivity (S4 extension)
    D = 0.55
    fund_rows = []
    for c in (0.0, 0.02, 0.04):
        ep_c = (1 - pd_te) * (r_dyn_te - c) * amt_t * D - pd_te * LGD * amt_t
        ap_c = (ep_c > 0).astype(int)
        per_c = np.where(yt == 0, (r_dyn_te - c) * amt_t * D, -LGD * amt_t) * ap_c
        ep3_c = (1 - pd_te) * (cr_t - c) * amt_t * D - pd_te * LGD * amt_t
        ap3_c = (ep3_c > 0).astype(int)
        per3_c = np.where(yt == 0, (cr_t - c) * amt_t * D, -LGD * amt_t) * ap3_c
        fund_rows.append(
            {
                "funding_cost": c,
                "S4_profit": float(per_c.sum()),
                "S3_profit": float(per3_c.sum()),
                "S4_minus_S3": float(per_c.sum() - per3_c.sum()),
            }
        )
    print("[funding] ", json.dumps(fund_rows))

    # ---------------- GA stability across 5 random seeds
    seed_rows = []
    for sd in (42, 43, 44, 45, 46):
        th_s, cv_s = run_ga(fit_fn, seed=sd)
        seed_rows.append(
            {
                "seed": sd,
                "theta": [round(float(x), 4) for x in th_s],
                "val_fitness": float(cv_s[-1]),
            }
        )
    th_mat = np.array([r["theta"] for r in seed_rows])
    theta_disp = {
        "mean": th_mat.mean(axis=0).round(4).tolist(),
        "std": th_mat.std(axis=0).round(4).tolist(),
    }
    print("[multiseed]", json.dumps(theta_disp))

    # ---------------- equal-PD illustrative example
    ex = pd.DataFrame(
        {
            "pd": pd_te,
            "v": v_te,
            "amt": amt_t,
            "inc": inc[ite],
            "rate_dyn": r_dyn_te,
            "cr": cr_t,
            "grade": grade[ite],
        }
    )
    band_df = ex[(ex.pd > 0.08) & (ex.pd < 0.35)].copy()
    band_df["pd_r"] = band_df.pd.round(2)

    # prefer pairs whose dynamic rates are NOT pinned at the band edges, so the
    # value-discount mechanism (not the band) drives the difference shown
    def unclipped(row):
        return (
            abs(row.rate_dyn - (row.cr - BAND)) > 1e-6
            and abs(row.rate_dyn - (row.cr + BAND)) > 1e-6
        )

    example, best_gap = {}, 0.0
    for pdv, g in band_df.groupby("pd_r"):
        if len(g) >= 2 and g.v.max() - g.v.min() > 0.6:
            gu = g[g.apply(unclipped, axis=1)]
            if len(gu) >= 2 and gu.v.max() - gu.v.min() > 0.6:
                g = gu
            hi, lo = g.loc[g.v.idxmax()], g.loc[g.v.idxmin()]
            gap = lo.rate_dyn - hi.rate_dyn
            if gap > best_gap:
                best_gap = gap
                example = {
                    "pd_band": float(pdv),
                    "high_value": {
                        k: (float(hi[k]) if k != "grade" else hi[k])
                        for k in ("pd", "v", "amt", "inc", "rate_dyn", "cr", "grade")
                    },
                    "low_value": {
                        k: (float(lo[k]) if k != "grade" else lo[k])
                        for k in ("pd", "v", "amt", "inc", "rate_dyn", "cr", "grade")
                    },
                }
    if example:
        hv, lv = example["high_value"], example["low_value"]
        print(
            f"[example] PD≈{example['pd_band']}: high-value(A={hv['amt']:,.0f}) -> "
            f"{hv['rate_dyn']:.1%} | low-value(A={lv['amt']:,.0f}) -> {lv['rate_dyn']:.1%}"
        )

    # ---------------- LGD x K_VALUE sensitivity
    lgds = [round(LGD + dlt, 2) for dlt in (-0.2, -0.1, 0.0, 0.1, 0.2)]
    kvals = [0.0, 0.02, 0.035, 0.05, 0.07]
    sens = np.zeros((len(lgds), len(kvals)))
    for i, lg in enumerate(lgds):
        for j, kv in enumerate(kvals):
            r_ = dyn_rate(pd_te, v_te, gbase[ite], cr_t, BAND, K_RISK, RISK_CAP, kv)
            ep_ = (1 - pd_te) * r_ * amt_t - pd_te * lg * amt_t
            ap_ = (ep_ > 0).astype(int)
            sens[i, j] = realized_profit(ap_, r_, yt, amt_t, lg).sum()
    pd.DataFrame(sens, index=lgds, columns=kvals).to_csv(
        os.path.join(RESULTS, "sensitivity_profit.csv")
    )

    # ---------------- sample output for the advisor
    pd.DataFrame(
        {
            "amount": amt_t,
            "income": inc[ite],
            "grade": grade[ite],
            "contract_rate_pct": (cr_t * 100).round(2),
            "PD": pd_te.round(3),
            "value_score": v_te.round(3),
            "dynamic_rate_pct": (r_dyn_te * 100).round(2),
            "ga_rate_pct": (r_ga * 100).round(2),
            "approved_S4": (ep_dyn > 0).astype(int),
            "approved_S5": appr_ga,
            "actual_default": yt,
        }
    ).head(20).to_csv(os.path.join(RESULTS, "sample_output.csv"), index=False)

    # =============================================================== figures
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    names = ["S1", "S2", "S3", "S4", "S5"]
    s5 = strat[strat.strategy.str.split(" ").str[0].isin(names)].iloc[:5]
    axes[0].bar(
        names, s5.total_profit / 1e6, color=["#b23b3b", "#c98a3d", "#3d7dc9", "#2f9e5f", "#7a3dc9"]
    )
    axes[0].errorbar(
        names,
        s5.total_profit / 1e6,
        yerr=[(s5.total_profit - s5.profit_ci_lo) / 1e6, (s5.profit_ci_hi - s5.total_profit) / 1e6],
        fmt="none",
        ecolor="k",
        capsize=4,
        lw=1,
    )
    axes[0].axhline(0, color="k", lw=0.8)
    axes[0].set_title(fa("سود تحقق‌یافته کل با فاصله اطمینان ۹۵٪ (میلیون دلار)"))
    axes[0].set_ylabel(fa("میلیون دلار"))
    axes[1].bar(
        np.arange(5) - 0.2,
        s5.approval_rate * 100,
        width=0.4,
        label=fa("نرخ پذیرش"),
        color="#3d7dc9",
    )
    axes[1].bar(
        np.arange(5) + 0.2,
        s5.book_default_rate * 100,
        width=0.4,
        label=fa("نرخ نکول پرتفوی"),
        color="#b23b3b",
    )
    axes[1].set_xticks(range(5))
    axes[1].set_xticklabels(names)
    axes[1].set_ylabel(fa("درصد"))
    axes[1].legend()
    axes[1].set_title(fa("نرخ پذیرش و نکول به تفکیک راهبرد"))
    savefig(fig, "fig_strategy.png")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    sub = np.random.RandomState(0).choice(len(pd_te), 20000, replace=False)
    sc = axes[0].scatter(
        pd_te[sub], r_dyn_te[sub] * 100, c=v_te[sub], s=4, cmap="viridis", alpha=0.5
    )
    axes[0].set_xlabel(fa("احتمال نکول (PD)"))
    axes[0].set_ylabel(fa("نرخ سود پویا (%)"))
    axes[0].set_title(fa("نرخ پویا در برابر ریسک — رنگ: ارزش مشتری"))
    plt.colorbar(sc, ax=axes[0], label=fa("ارزش مشتری"))
    lowr = sub[pd_te[sub] < 0.08]
    axes[1].scatter(
        v_te[lowr], (r_dyn_te[lowr] - cr_t[lowr]) * 100, s=4, alpha=0.4, color="#2f9e5f"
    )
    axes[1].axhline(0, color="k", lw=0.8)
    axes[1].set_xlabel(fa("امتیاز ارزش مشتری"))
    axes[1].set_ylabel(fa("انحراف نرخ پویا از نرخ قراردادی (واحد درصد)"))
    axes[1].set_title(fa("در ریسک پایین: مشتری ارزشمندتر، تخفیف بیشتر"))
    savefig(fig, "fig_rate_scatter.png")

    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.plot(curve, lw=2, color="#7a3dc9")
    ax.set_xlabel(fa("نسل"))
    ax.set_ylabel(fa("بهترین برازندگی (سود اعتبارسنجی)"))
    ax.set_title(fa("همگرایی الگوریتم ژنتیک"))
    savefig(fig, "fig_ga_convergence.png")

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
            ax.text(j, i, f"{sens[i, j]/1e6:.0f}", ha="center", va="center", fontsize=9)
    plt.colorbar(im, ax=ax)
    savefig(fig, "fig_sensitivity.png")

    # ---------------- persist
    out = {
        "dataset": "LendingClub accepted 2007-2018 (terminal outcomes)",
        "sample_n": int(len(df)),
        "empirical_LGD": LGD,
        "band": BAND,
        "winner": {
            "model": win.model,
            "imbalance": win.imbalance,
            "params": win.best_params,
            "val_PR_AUC": float(win.val_PR_AUC),
            "test_AUC": float(win.AUC),
        },
        "calibration": calib,
        "shap_top": shap_top,
        "ga_theta": {
            "K_RISK": theta[0],
            "RISK_CAP": theta[1],
            "K_VALUE": theta[2],
            "w_amt": theta[3],
            "tau": theta[4],
        },
        "ga_bounds_flags": flags,
        "ga_curve": curve,
        "random_search": {"theta": [float(x) for x in th_rs], "val_fitness": float(fit_rs)},
        "strategies": strat.to_dict("records"),
        "bootstrap_diffs": diffs,
        "band_sensitivity": band_rows,
        "funding_cost_sensitivity": fund_rows,
        "ga_multiseed": {"runs": seed_rows, "dispersion": theta_disp},
        "example": example,
        "sensitivity": {"lgds": lgds, "kvals": kvals, "profit": sens.tolist()},
        "constants": {
            "RATE_MIN": RATE_MIN,
            "RATE_MAX": RATE_MAX,
            "K_RISK": K_RISK,
            "RISK_CAP": RISK_CAP,
            "K_VALUE": K_VALUE,
            "W_AMT": W_AMT,
            "BAND": BAND,
            "GA_POP": GA_POP,
            "GA_NGEN": GA_NGEN,
        },
    }
    with open(os.path.join(RESULTS, "stage2_results.json"), "w") as f:
        json.dump(out, f, indent=1, default=float)
    print("[stage2-lc] saved results/stage2_results.json")


if __name__ == "__main__":
    main()
