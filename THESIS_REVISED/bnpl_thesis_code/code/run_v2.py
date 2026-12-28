"""Second-version analysis: term-aware and cash profit, extra validity checks (seed 42).

Builds on the first-version pipeline in stage2_lc.py and adds:
  - three profit measures: single-period, term-aware (36/60-month schedule) and cash;
  - a simulation of customer response to the offered rate (behavior grid);
  - out-of-time validation (train on earlier vintages, test on 2015);
  - a run without the credit-grade variable;
  - a BNPL-like scenario (small principal, six instalments, merchant fee);
  - fairness tables and an NSGA-II Pareto search.
All outputs go to results/v2/.
"""

import argparse
from dataclasses import dataclass, replace
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import train_test_split

import prep_lc
import stage2_lc as v1  # first-version pipeline (rate function, GA, model choice)
from v2_loan_history import enrich
from v2_profit import interest_pv, price_outcomes, takeup_pd

SEED = 42
OUT = Path(prep_lc.BASE) / "results/v2"
STANDARD = tuple(v1.BOUNDS)
WIDE = ((0.02, 2.0), (0.02, 0.30), *STANDARD[2:])
CLOSED = (v1.K_RISK, v1.RISK_CAP, v1.K_VALUE, v1.W_AMT, 1.0)
THETA_NAMES = ("K_RISK", "CAP", "K_VALUE", "w_a", "tau")
PAIRS = [("H1", "S3", "S2"), ("H2", "S4", "S3"), ("H3", "S5", "S4"), ("S5-S3", "S5", "S3")]


@dataclass(frozen=True)
class Cohort:
    amount: np.ndarray
    income: np.ndarray
    default: np.ndarray
    pd: np.ndarray
    contract: np.ndarray
    anchor: np.ndarray
    grade: np.ndarray
    term: np.ndarray
    mob: np.ndarray
    percentile_amount: np.ndarray
    percentile_income: np.ndarray
    actual_nominal: np.ndarray
    observed_interest: np.ndarray

    def subset(self, mask):
        return Cohort(**{name: value[mask] for name, value in vars(self).items()})


@dataclass(frozen=True)
class Scenario:
    lgd: float
    mode: str
    discount: float = 0
    beta: float | None = None
    gamma: float = 0
    merchant_fee: float | None = None


def policy(book, config, strategy, theta=CLOSED):
    amount, contract, pd_ = book.amount, book.contract, book.pd
    rate = contract
    if config.merchant_fee is not None:
        rate = np.zeros_like(contract)
    if strategy in ("S4", "S5"):
        k_risk, cap, k_value, weight, _ = theta
        value = weight * book.percentile_amount + (1 - weight) * book.percentile_income
        if config.merchant_fee is None:
            rate = v1.dyn_rate(pd_, value, book.anchor, contract, v1.BAND, k_risk, cap, k_value)
        else:
            rate = np.clip(np.minimum(k_risk * pd_, cap) - k_value * value, 0, 0.15)
    takeup = np.ones_like(pd_)
    if config.beta is not None:
        takeup, pd_ = takeup_pd(pd_, rate, contract, config.beta, config.gamma)

    if config.merchant_fee is None:
        paid, defaulted = price_outcomes(
            amount, rate, book.term, book.mob, config.lgd, config.discount, config.mode
        )
        expected = (1 - pd_) * paid + pd_ * defaulted
    else:
        paid = config.merchant_fee * amount + interest_pv(amount, rate, 6, 6)
        defaulted = paid - config.lgd * amount
        expected = paid - pd_ * config.lgd * amount

    approved = (expected > 0) & (pd_ <= theta[-1])
    if strategy == "S1":
        approved = np.ones_like(book.default, dtype=bool)
    elif strategy == "S2":
        approved = np.isin(book.grade, ["A", "B", "C"])

    realized = np.where(book.default, defaulted, paid) * approved
    return approved, rate, expected * approved * takeup, realized, takeup, pd_


def objective(result, config):
    if config.mode == "single" and config.beta is None and config.merchant_fee is None:
        return result[3]
    return result[2]


def optimize(book, config, bounds=STANDARD):
    def evaluate(theta):
        result = policy(book, config, "S5", theta)
        penalty = 0.10 * book.amount.sum() * v1.RATE_MAX * max(0, 0.05 - result[0].mean())
        return objective(result, config).sum() - penalty

    previous = v1.BOUNDS
    try:
        v1.BOUNDS = bounds
        theta, curve = v1.run_ga(evaluate, seed=SEED)
        flags = v1.bounds_flags(theta)
    finally:
        v1.BOUNDS = previous
    print(f"GA score={curve[-1]:,.0f}, theta={theta}, bounds={flags}", flush=True)
    return theta, curve, dict(zip(THETA_NAMES, flags.values()))


def bootstrap(vectors, count=1000):
    matrix = np.column_stack(vectors)
    rng = np.random.RandomState(7)
    resampled = np.empty((count, len(vectors)))
    for draw in range(count):
        resampled[draw] = matrix[rng.randint(len(matrix), size=len(matrix))].sum(axis=0)
    return resampled


def interval(values):
    return np.percentile(values, [2.5, 97.5], axis=0)


def counterfactual(book, rate, approved):
    nominal_contract = interest_pv(book.amount, book.contract, book.term, book.term)
    nominal_new = interest_pv(book.amount, rate, book.term, book.term)
    ratio = np.divide(
        nominal_new, nominal_contract, out=np.ones_like(nominal_new), where=nominal_contract > 0
    )
    cash_interest = np.where(book.default, book.observed_interest, book.actual_nominal.clip(0))
    return (book.actual_nominal + cash_interest * (ratio - 1)) * approved


def strategy_table(book, config, theta, strategies=("S1", "S2", "S3", "S4", "S5"), ci=True):
    rows, vectors, counter, policies = [], [], [], {}
    for strategy in strategies:
        result = policy(book, config, strategy, theta if strategy == "S5" else CLOSED)
        approved, rate, expected, realized, takeup, pd_ = result
        chosen = objective(result, config)
        volume = np.sum(book.amount * approved * takeup)
        accepted = takeup * approved
        row = dict(
            strategy=strategy,
            n_approved=int(approved.sum()),
            approval_rate=approved.mean(),
            accepted_share=accepted.mean(),
            book_default_rate=book.default[approved].mean() if approved.any() else np.nan,
            expected_default_rate=np.average(pd_, weights=accepted) if accepted.any() else np.nan,
            mean_offered_rate=rate[approved].mean() if approved.any() else np.nan,
            total_profit=chosen.sum(),
            expected_profit=expected.sum(),
            formula_realized_profit=realized.sum(),
            ROI=chosen.sum() / volume if volume else np.nan,
        )
        if config.merchant_fee is None and config.beta is None:
            actual = counterfactual(book, rate, approved)
            row["actual_nominal_profit_at_contract"] = (book.actual_nominal * approved).sum()
            row["counterfactual_realized_profit"] = actual.sum()
            counter.append(actual)
        rows.append(row)
        vectors.append(chosen)
        policies[strategy] = result
    table = pd.DataFrame(rows)
    hypotheses = []
    if ci:
        samples = bootstrap(vectors + counter)
        table["profit_ci_lo"], table["profit_ci_hi"] = interval(samples[:, : len(rows)])
        if counter:
            table["counterfactual_ci_lo"], table["counterfactual_ci_hi"] = interval(
                samples[:, len(rows) :]
            )
        for hypothesis, a, b in PAIRS:
            if a not in strategies or b not in strategies:
                continue
            ia, ib = strategies.index(a), strategies.index(b)
            lo, hi = interval(samples[:, ia] - samples[:, ib])
            hypotheses.append(
                dict(
                    hypothesis=hypothesis,
                    comparison=f"{a}-{b}",
                    profit_difference=vectors[ia].sum() - vectors[ib].sum(),
                    profit_ci_lo=lo,
                    profit_ci_hi=hi,
                    conclusion="positive" if lo > 0 else "negative" if hi < 0 else "inconclusive",
                    approval_difference=rows[ia]["approval_rate"] - rows[ib]["approval_rate"],
                )
            )
            if counter:
                clo, chi = interval(samples[:, len(rows) + ia] - samples[:, len(rows) + ib])
                hypotheses[-1].update(
                    counterfactual_difference=counter[ia].sum() - counter[ib].sum(),
                    counterfactual_ci_lo=clo,
                    counterfactual_ci_hi=chi,
                )
    return table, pd.DataFrame(hypotheses), policies


def split_data(df, name):
    if name == "oot":
        fit = np.flatnonzero(df.issue_year.to_numpy() <= 2013)
        val = np.flatnonzero(df.issue_year.to_numpy() == 2014)
        test = np.flatnonzero(df.issue_year.to_numpy() == 2015)
        cats = prep_lc.CAT_COLS
        nums = [col for col in prep_lc.NUM_COLS if col != "issue_year"]
        # Restore raw missingness for numeric fields median-imputed in the first-version parquet.
        feature_df = df.copy()
        for col in ("emp_years", "revol_util", "open_acc", "cred_hist_years"):
            feature_df.loc[df[f"missing_{col}"], col] = np.nan
            feature_df[col] = feature_df[col].fillna(feature_df.iloc[fit][col].median())
        encoded = pd.get_dummies(feature_df[cats + nums], columns=cats, drop_first=True).astype(
            float
        )
        data = dict(
            X=encoded,
            y=df.default.to_numpy(),
            idx_fit=fit,
            idx_val=val,
            idx_te=test,
            X_fit=encoded.iloc[fit].to_numpy(),
            y_fit=df.default.to_numpy()[fit],
            X_te=encoded.iloc[test].to_numpy(),
            y_te=df.default.to_numpy()[test],
        )
    else:
        data = prep_lc.splits(df)
        if name == "nograde":
            columns = [col for col in data["X"] if not col.startswith("grade_")]
            data["X"] = data["X"][columns]
            for split in ("fit", "val", "tr", "te"):
                data[f"X_{split}"] = data["X"].iloc[data[f"idx_{split}"]].to_numpy()
    val_a, val_b = train_test_split(
        data["idx_val"], test_size=0.5, stratify=data["y"][data["idx_val"]], random_state=SEED
    )
    print(
        f"{name} fit={len(data['idx_fit']):,} val-A={len(val_a):,} "
        f"val-B={len(val_b):,} test={len(data['idx_te']):,}",
        flush=True,
    )
    return data, val_a, val_b


def model_scores(y, probabilities):
    return dict(
        AUC=roc_auc_score(y, probabilities),
        PR_AUC=average_precision_score(y, probabilities),
        Brier=brier_score_loss(y, probabilities),
    )


def candidates(name):
    import ast
    from catboost import CatBoostClassifier
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from xgboost import XGBClassifier

    estimators = dict(
        LogisticRegression=lambda kw, ratio: make_pipeline(
            StandardScaler(),
            LogisticRegression(
                **kw,
                class_weight="balanced",
                solver="saga",
                penalty="elasticnet",
                max_iter=1500,
                random_state=SEED,
            ),
        ),
        RandomForest=lambda kw, ratio: RandomForestClassifier(
            **kw, class_weight="balanced", n_jobs=4, random_state=SEED
        ),
        CatBoost=lambda kw, ratio: CatBoostClassifier(
            **kw,
            scale_pos_weight=ratio,
            l2_leaf_reg=5,
            verbose=False,
            random_seed=SEED,
            thread_count=4,
            allow_writing_files=False,
        ),
        XGBoost=lambda kw, ratio: XGBClassifier(
            **kw,
            scale_pos_weight=ratio,
            random_state=SEED,
            n_jobs=4,
            subsample=0.9,
            colsample_bytree=0.9,
            base_score=0.5,
            eval_metric="logloss",
            verbosity=0,
        ),
    )
    if name == "oot":
        # Fixed configurations from the first-version search spaces, without using results
        # from the later loan vintages to pick OOT hyperparameters.
        fixed = {
            "LogisticRegression": dict(C=1, l1_ratio=0.0),
            "RandomForest": dict(
                n_estimators=200, max_depth=10, min_samples_leaf=4, max_features="sqrt"
            ),
            "CatBoost": dict(iterations=300, depth=4, learning_rate=0.1),
            "XGBoost": dict(n_estimators=350, max_depth=4, learning_rate=0.1),
        }
        for model_name, params in fixed.items():
            yield model_name, estimators[model_name], params
        return
    source = pd.read_csv(Path(prep_lc.BASE) / "results/stage1_benchmark_lc.csv")
    for row in source.loc[source.imbalance.eq("weights")].itertuples():
        if row.model in estimators:
            params = {
                key.removeprefix("clf__"): value
                for key, value in ast.literal_eval(row.best_params).items()
            }
            yield row.model, estimators[row.model], params


def train(data, val_a, val_b, name):
    X, y, fit, te = data["X"], data["y"], data["idx_fit"], data["idx_te"]
    rows = []
    if name == "random":
        model, winner = v1.build_winner(data)
        winner_name = winner.model
    else:
        select_fit, select_val = train_test_split(
            fit, test_size=0.20, stratify=y[fit], random_state=SEED
        )
        ratio = lambda idx: (y[idx] == 0).sum() / (y[idx] == 1).sum()
        best = -np.inf
        for model_name, factory, params in candidates(name):
            print(f"{name} benchmark {model_name}", flush=True)
            estimator = factory(params, ratio(select_fit)).fit(
                X.iloc[select_fit].to_numpy(), y[select_fit]
            )
            metrics = model_scores(
                y[select_val], estimator.predict_proba(X.iloc[select_val].to_numpy())[:, 1]
            )
            final = factory(params, ratio(fit)).fit(data["X_fit"], data["y_fit"])
            raw_test = final.predict_proba(data["X_te"])[:, 1]
            rows.append(
                dict(
                    model=model_name,
                    **{f"validation_{k}": v for k, v in metrics.items()},
                    **{f"test_{k}": v for k, v in model_scores(y[te], raw_test).items()},
                )
            )
            if metrics["PR_AUC"] > best:
                model, winner_name, best = final, model_name, metrics["PR_AUC"]
        pd.DataFrame(rows).sort_values("validation_PR_AUC", ascending=False).to_csv(
            OUT / f"{name}_model_benchmark.csv", index=False
        )

    def predict(idx):
        return model.predict_proba(X.iloc[idx].to_numpy())[:, 1]

    calibrator = IsotonicRegression(out_of_bounds="clip", y_min=1e-4, y_max=1 - 1e-4)
    calibrator.fit(predict(val_a), y[val_a])
    raw = predict(te)
    pd_te = calibrator.predict(raw)
    pd_b = calibrator.predict(predict(val_b))
    metrics = model_scores(y[te], pd_te)
    metrics.update(
        model=winner_name,
        test_n=len(te),
        test_default_rate=y[te].mean(),
        **{f"raw_{k}": v for k, v in model_scores(y[te], raw).items()},
    )
    print(f"{name} calibrated test {metrics}", flush=True)
    pd.DataFrame([metrics]).to_csv(OUT / f"{name}_calibration.csv", index=False)
    return pd_b, pd_te


def cohorts(df, data, val_b, pd_b, pd_te, name, profit_mode):
    training_split = "idx_tr" if name == "random" and profit_mode == "single" else "idx_fit"
    fit, te = data[training_split], data["idx_te"]
    training = df.iloc[fit]
    amount_map = v1.pctl_map(training.loan_amnt)
    income_map = v1.pctl_map(training.annual_inc)
    contract = df.int_rate / 100
    group = df.grade
    if name == "nograde":
        group = pd.cut(df.fico, [-np.inf, 680, 720, 760, np.inf], right=False)
    anchor = contract.iloc[fit].groupby(group.iloc[fit], observed=True).median()
    anchors = group.map(anchor).astype(float).fillna(contract.iloc[fit].median()).to_numpy()
    default_training = training.loc[training.default.eq(1), "months_on_book"]
    median_month = default_training[default_training.gt(0)].median()
    lgd = prep_lc.empirical_lgd(df, fit)
    print(f"{name} training-only LGD={lgd:.6f}, median default months={median_month}", flush=True)

    def build(idx, pd_):
        rows = df.iloc[idx]
        amount, income = rows.loan_amnt.to_numpy(), rows.annual_inc.to_numpy()
        term = rows.term_m.to_numpy(dtype=float)
        mob = (
            np.minimum(term, round(median_month))
            if np.isfinite(median_month)
            else np.maximum(1, np.rint(0.4 * term))
        )
        observed = (rows.total_pymnt - rows.funded_amnt).to_numpy()
        return Cohort(
            amount,
            income,
            rows.default.to_numpy(),
            pd_,
            contract.iloc[idx].to_numpy(),
            anchors[idx],
            rows.grade.to_numpy(),
            term,
            mob,
            amount_map(amount),
            income_map(income),
            observed,
            rows.total_rec_int.fillna(0).clip(lower=0).to_numpy(),
        )

    return build(val_b, pd_b), build(te, pd_te), lgd, median_month


def write_result(prefix, table, tests):
    table.to_csv(OUT / f"{prefix}strategy_table.csv", index=False)
    tests.to_csv(OUT / f"{prefix}hypotheses.csv", index=False)
    print(
        table[["strategy", "total_profit", "approval_rate", "book_default_rate", "ROI"]].to_string(
            index=False
        ),
        flush=True,
    )


def plot_heatmap(grid):
    import matplotlib.pyplot as plt

    values = grid.pivot(index="beta", columns="gamma", values="gain") / 1e6
    fig, ax = plt.subplots(figsize=(6, 4))
    image = ax.imshow(values, cmap="RdBu", aspect="auto")
    ax.set(
        xticks=range(len(values.columns)),
        xticklabels=values.columns,
        xlabel="PD response (gamma)",
        yticks=range(len(values.index)),
        yticklabels=values.index,
        ylabel="Take-up response (beta)",
        title="S5 minus S3 expected profit ($ millions)",
    )
    for i, row in enumerate(values.to_numpy()):
        for j, value in enumerate(row):
            ax.text(
                j,
                i,
                f"{value:+.2f}",
                ha="center",
                va="center",
                bbox=dict(facecolor="white", alpha=0.8, edgecolor="none"),
            )
    fig.colorbar(image, ax=ax, label="$ millions")
    fig.savefig(OUT / "fig_behavior_grid.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


def behavior_grid(val, test, config, modes):
    rows = []
    for name, beta, gamma, bounds in modes:
        scenario = replace(config, beta=beta, gamma=gamma)
        theta, curve, flags = optimize(val, scenario, bounds)
        table, _, _ = strategy_table(test, scenario, theta, ("S3", "S4", "S5"), ci=False)
        for row in table.to_dict("records"):
            rows.append(
                dict(
                    scenario=name,
                    beta=beta,
                    gamma=gamma,
                    val_fitness=curve[-1],
                    **row,
                    **dict(zip(THETA_NAMES, theta)),
                    **{f"{key}_bound": flag for key, flag in flags.items()},
                )
            )
    return pd.DataFrame(rows)


def write_bnpl_cohorts(df, data, val_a, val_b):
    splits = {
        "random_sample": np.arange(len(df)),
        "fit": data["idx_fit"],
        "val-A": val_a,
        "val-B": val_b,
        "test": data["idx_te"],
    }
    records = []
    for name, idx in splits.items():
        frame = df.iloc[idx]
        eligible = frame.loc[frame.loan_amnt <= 5000, "default"]
        records.append(dict(split=name, eligible_n=len(eligible), default_rate=eligible.mean()))
    pd.DataFrame(records).to_csv(OUT / "bnpl_like_cohort.csv", index=False)


def bnpl(val, test, config):
    val, test = val.subset(val.amount <= 5000), test.subset(test.amount <= 5000)
    print(
        f"BNPL val-B {len(val.amount):,}; test {len(test.amount):,}, "
        f"default rate={test.default.mean():.4%}",
        flush=True,
    )
    tables, hypotheses, thetas = [], [], []
    for fee in (0.03, 0.04, 0.06):
        scenario = replace(config, merchant_fee=fee)
        theta, curve, flags = optimize(val, scenario)
        table, tests, _ = strategy_table(test, scenario, theta, ("S1", "S3", "S4", "S5"))
        tables.append(
            table.assign(
                merchant_fee=fee, cohort_n=len(test.amount), cohort_default=test.default.mean()
            )
        )
        hypotheses.append(tests.assign(merchant_fee=fee))
        thetas.append(
            dict(
                merchant_fee=fee,
                val_fitness=curve[-1],
                **dict(zip(THETA_NAMES, theta)),
                **{f"{key}_bound": flag for key, flag in flags.items()},
            )
        )
    write_result("bnpl_like_", pd.concat(tables), pd.concat(hypotheses))
    pd.DataFrame(thetas).to_csv(OUT / "bnpl_like_ga.csv", index=False)


def fairness(book, policies):
    import matplotlib.pyplot as plt

    rows, gaps = [], []
    for strategy in ("S4", "S5"):
        approved, rate, _, _, _, _ = policies[strategy]
        frame = pd.DataFrame(
            dict(
                approved=approved,
                rate=rate,
                pd=book.pd,
                default=book.default,
                income=book.income,
                amount=book.amount,
            )
        )
        frame["default_approved"] = frame.default.where(frame.approved)
        for group in ("income", "amount"):
            frame[f"{group}_quintile"] = pd.qcut(frame[group], 5, labels=False) + 1
            for q, sub in frame.groupby(f"{group}_quintile"):
                rows.append(
                    dict(
                        strategy=strategy,
                        group=group,
                        quintile=q,
                        n=len(sub),
                        group_min=sub[group].min(),
                        group_max=sub[group].max(),
                        mean_offered_rate=sub.rate.mean(),
                        approval_rate=sub.approved.mean(),
                        mean_pd=sub.pd.mean(),
                        realized_default_rate=sub.default_approved.mean(),
                    )
                )

        # Keep equal calibrated scores together, including isotonic plateaus at bin edges.
        frame["pd_bin"] = pd.qcut(frame.pd, 10, labels=False, duplicates="drop") + 1
        cells = []
        for idx, sub in frame.groupby("pd_bin"):
            low = sub[sub.income_quintile == 1]
            high = sub[sub.income_quintile == 5]
            cells.append(
                dict(
                    strategy=strategy,
                    pd_bin=idx,
                    pd_min=sub.pd.min(),
                    pd_max=sub.pd.max(),
                    n_low=len(low),
                    n_high=len(high),
                    low_mean_pd=low.pd.mean(),
                    high_mean_pd=high.pd.mean(),
                    low_rate=low.rate.mean(),
                    high_rate=high.rate.mean(),
                    high_minus_low=high.rate.mean() - low.rate.mean(),
                )
            )
        gaps.extend(cells)
        gaps.append(
            dict(
                strategy=strategy,
                pd_bin="equal-weight average",
                high_minus_low=pd.DataFrame(cells).high_minus_low.mean(),
            )
        )

    table = pd.DataFrame(rows)
    table.to_csv(OUT / "fairness_by_group.csv", index=False)
    pd.DataFrame(gaps).to_csv(OUT / "fairness_equal_pd.csv", index=False)
    fig, axes = plt.subplots(1, 2, figsize=(9, 4), sharey=True)
    for column, ax in zip(("income", "amount"), axes):
        sub = (
            table[table.group == column].pivot(
                index="quintile", columns="strategy", values="mean_offered_rate"
            )
            * 100
        )
        sub.plot.bar(ax=ax, rot=0, color=["#315784", "#ab5936"])
        ax.set(xlabel=f"{column.capitalize()} quintile", ylabel="Mean offered rate (%)")
    fig.savefig(OUT / "fig_fairness_by_group.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


def pareto(val, test, config, main_table):
    import random
    from deap import algorithms, base, creator, tools

    random.seed(SEED)
    creator.create("ProfitAccessFitness", base.Fitness, weights=(1.0, 1.0))
    creator.create("ProfitAccessPolicy", list, fitness=creator.ProfitAccessFitness)
    toolbox = base.Toolbox()
    lower, upper = map(list, zip(*STANDARD))

    def individual():
        return creator.ProfitAccessPolicy(random.uniform(lo, hi) for lo, hi in STANDARD)

    def evaluate(target, theta):
        result = policy(target, config, "S5", theta)
        return objective(result, config).sum(), result[0].mean()

    toolbox.register("population", tools.initRepeat, list, individual)
    toolbox.register("evaluate", lambda policy_theta: evaluate(val, policy_theta))
    toolbox.register("mate", tools.cxSimulatedBinaryBounded, eta=20, low=lower, up=upper)
    toolbox.register("mutate", tools.mutPolynomialBounded, eta=20, low=lower, up=upper, indpb=0.2)
    toolbox.register("select", tools.selNSGA2)
    archive = tools.ParetoFront()
    population = toolbox.population(n=100)
    algorithms.eaMuPlusLambda(
        population,
        toolbox,
        mu=100,
        lambda_=100,
        cxpb=0.7,
        mutpb=0.25,
        ngen=60,
        halloffame=archive,
        verbose=False,
    )
    rows = []
    distinct = set()
    for solution in archive:
        val_profit, val_approval = solution.fitness.values
        test_profit, test_approval = evaluate(test, solution)
        if (test_profit, test_approval) in distinct:
            continue
        distinct.add((test_profit, test_approval))
        rows.append(
            dict(
                val_profit=val_profit,
                val_approval=val_approval,
                test_profit=test_profit,
                test_approval=test_approval,
                **dict(zip(THETA_NAMES, solution)),
            )
        )
    table = pd.DataFrame(rows).sort_values("test_approval")
    table.to_csv(OUT / "pareto.csv", index=False)
    plot_pareto(table, main_table)
    print(f"Pareto frontier has {len(table)} distinct test outcomes.", flush=True)


def plot_pareto(front, strategies):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.scatter(
        front.test_approval * 100,
        front.test_profit / 1e6,
        s=145,
        facecolors="none",
        edgecolors="#315784",
        linewidths=1.6,
        zorder=5,
        label="Validation Pareto policies",
    )
    for row in strategies.itertuples():
        if row.strategy in ("S3", "S4", "S5"):
            ax.scatter(
                row.approval_rate * 100, row.total_profit / 1e6, label=row.strategy, marker="D"
            )
    ax.set(xlabel="Test approval (%)", ylabel="Test profit ($ millions)", title="Profit and access")
    ax.legend()
    fig.savefig(OUT / "fig_pareto.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


def vintage_filter(df):
    cutoff = int(df.data_cutoff_month.iloc[0])
    year, month0 = divmod(cutoff - 1, 12)
    print(
        f"Months observed through {year}-{month0 + 1:02d}; "
        "maturity requires issue month plus term to reach that date.",
        flush=True,
    )
    mature = df.issue_month + df.term_m.astype(int) <= cutoff
    before = df.groupby("issue_year").default.agg(["size", "mean"])
    after = df[mature].groupby("issue_year").default.agg(["size", "mean"])
    table = before.join(after, lsuffix="_before", rsuffix="_after")
    table["size_after"] = table.size_after.fillna(0).astype(int)
    table["data_cutoff"] = f"{year}-{month0 + 1:02d}"
    table.to_csv(OUT / "oot_vintage_defaults.csv")
    return df[mature].reset_index(drop=True)


def random_analyses(val, test, config, tasks, behavior):
    theta, curve, flags = optimize(val, config)
    table, hypotheses, policies = strategy_table(test, config, theta)
    write_result("", table, hypotheses)
    ga = dict(
        seed=SEED,
        theta=dict(zip(THETA_NAMES, theta)),
        bounds=flags,
        val_fitness=curve[-1],
        convergence=curve,
        profit_mode=config.mode,
    )
    (OUT / "ga_best.json").write_text(json.dumps(ga, indent=2) + "\n")
    check = table.iloc[:3][
        [
            "strategy",
            "total_profit",
            "expected_profit",
            "formula_realized_profit",
            "actual_nominal_profit_at_contract",
        ]
    ].copy()
    check["expected_to_actual_ratio"] = (
        check.expected_profit / check.actual_nominal_profit_at_contract
    )
    check["outcome_formula_to_actual_ratio"] = (
        check.formula_realized_profit / check.actual_nominal_profit_at_contract
    )
    original = pd.read_csv(Path(prep_lc.BASE) / "results/strategy_comparison.csv").iloc[:3]
    check["legacy_formula_realized_profit"] = original.total_profit.to_numpy()
    check["legacy_actual_nominal_profit"] = original.actual_nominal_profit.to_numpy()
    check["legacy_formula_to_actual_ratio"] = (
        check.legacy_formula_realized_profit / check.legacy_actual_nominal_profit
    )
    check.to_csv(OUT / "profit_validation.csv", index=False)
    sensitivities = [table.assign(discount=0)]
    for discount in (0.02, 0.04):
        scenario = replace(config, discount=discount)
        th, _, _ = optimize(val, scenario)
        t, _, _ = strategy_table(test, scenario, th, ci=False)
        sensitivities.append(t.assign(discount=discount))
    pd.concat(sensitivities).to_csv(OUT / "funding_sensitivity.csv", index=False)

    if behavior in ("all", "elastic"):
        grid = behavior_grid(
            val,
            test,
            config,
            [("elastic", b, g, STANDARD) for b in (0, 10, 25, 50) for g in (0, 5, 10)],
        )
        grid.to_csv(OUT / "behavior_grid.csv", index=False)
        wide = grid.pivot(
            index=["beta", "gamma"], columns="strategy", values="total_profit"
        ).reset_index()
        wide["gain"] = wide.S5 - wide.S3
        wide.to_csv(OUT / "behavior_gain.csv", index=False)
        plot_heatmap(wide)

    if behavior in ("all", "none"):
        wide = behavior_grid(
            val,
            test,
            config,
            [("none_standard", None, 0, STANDARD), ("none_widened", None, 0, WIDE)],
        )
        wide.to_csv(OUT / "behavior_widened_bounds.csv", index=False)
    if "fairness" in tasks:
        fairness(test, policies)
    if "bnpl" in tasks:
        bnpl(val, test, config)
    if "pareto" in tasks:
        pareto(val, test, config, table)


def main():
    global OUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profit-mode", choices=("single", "amortized"), default="amortized")
    parser.add_argument("--behavior", choices=("none", "elastic", "all"), default="all")
    parser.add_argument(
        "--tasks",
        nargs="+",
        choices=("main", "oot", "nograde", "bnpl", "fairness", "pareto"),
        default=["main", "oot", "nograde", "bnpl", "fairness", "pareto"],
    )
    parser.add_argument("--history-cache", type=Path)
    parser.add_argument("--output-dir", type=Path, default=OUT)
    args = parser.parse_args()
    OUT = args.output_dir
    OUT.mkdir(parents=True, exist_ok=True)
    if args.history_cache and args.history_cache.exists():
        full = pd.read_parquet(args.history_cache)
    else:
        full = enrich(prep_lc.RAW, prep_lc.load_processed())
        if args.history_cache:
            full.to_parquet(args.history_cache, index=False)

    random_tasks = {"main", "bnpl", "fairness", "pareto"}.intersection(args.tasks)
    for name in ("random", "oot", "nograde"):
        if (name == "random" and not random_tasks) or (name != "random" and name not in args.tasks):
            continue
        if name == "oot":
            df = vintage_filter(full)
            # Use every eligible loan in 2007–2015 without sampling across vintages.
            df = df[df.issue_year <= 2015].reset_index(drop=True)
        else:
            df = prep_lc.sample(full, v1.SAMPLE_N)
        data, val_a, val_b = split_data(df, name)
        pd_b, pd_te = train(data, val_a, val_b, name)
        val, test, lgd, mob = cohorts(df, data, val_b, pd_b, pd_te, name, args.profit_mode)
        config = Scenario(lgd, args.profit_mode)
        (OUT / f"{name}_cash_assumptions.json").write_text(
            json.dumps(
                dict(
                    lgd=lgd,
                    default_month=float(mob) if np.isfinite(mob) else None,
                    fallback_term_fraction=0.4 if not np.isfinite(mob) else None,
                ),
                indent=2,
            )
            + "\n"
        )
        if name == "random":
            if "bnpl" in args.tasks:
                write_bnpl_cohorts(df, data, val_a, val_b)
            random_analyses(val, test, config, args.tasks, args.behavior)
        else:
            theta, curve, flags = optimize(val, config)
            table, tests, _ = strategy_table(test, config, theta)
            write_result(f"{name}_", table, tests)
            (OUT / f"{name}_ga.json").write_text(
                json.dumps(
                    dict(theta=dict(zip(THETA_NAMES, theta)), flags=flags, val_fitness=curve[-1]),
                    indent=2,
                )
                + "\n"
            )


if __name__ == "__main__":
    main()
