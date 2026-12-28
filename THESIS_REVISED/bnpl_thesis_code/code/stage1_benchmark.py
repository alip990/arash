"""Stage 1 benchmark: seven classifiers x two imbalance strategies for PD modeling.

Protocol:
  - hyperparameter search with stratified 5-fold CV on the model-fit split
    (scoring = average precision, which rewards good probability ranking);
  - model SELECTION on the validation split (validation PR-AUC);
  - the test split is used only to report the frozen models' final metrics;
  - scalers and SMOTE live inside the CV pipelines, so no leakage across folds.
F1, precision and recall are also reported for comparison with earlier studies.

Works on either dataset:  PREP_MODULE=prep (default) | prep_lc
Results -> results/stage1_benchmark[_lc].csv / .json
"""

import json, os, time, warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

from sklearn.model_selection import GridSearchCV, RandomizedSearchCV
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    brier_score_loss,
    confusion_matrix,
)
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline as SkPipeline
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import RandomForestClassifier
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
from xgboost import XGBClassifier
from catboost import CatBoostClassifier

import importlib
import os as _os

prep = importlib.import_module(_os.environ.get("PREP_MODULE", "prep"))
from fa_utils import RESULTS

RNG = prep.RNG
BIG = prep.__name__ != "prep"  # LendingClub: larger data, tighter search budget
OUT_PREFIX = "stage1_benchmark_lc" if BIG else "stage1_benchmark"
SCORING = "average_precision"

# search spaces: full grids on the (small) robustness set; reduced budget on the
# 100k LendingClub benchmark sample — protocol (CV folds, scoring, selection) identical
LR_GRID = (
    {"clf__C": [0.1, 1], "clf__l1_ratio": [0.5]}
    if BIG
    else {"clf__C": [0.01, 0.1, 1, 10], "clf__l1_ratio": [0.1, 0.5, 0.9]}
)
LR_MAXITER = 1500 if BIG else 4000
KNN_GRID = (
    {
        "clf__n_neighbors": [9, 15],
        "clf__weights": ["uniform", "distance"],
        "clf__metric": ["euclidean"],
    }
    if BIG
    else {
        "clf__n_neighbors": [5, 9, 15],
        "clf__weights": ["uniform", "distance"],
        "clf__metric": ["euclidean", "manhattan"],
    }
)
RF_NITER = 6 if BIG else 10
XGB_GRID = (
    {"clf__n_estimators": [350], "clf__max_depth": [4, 6], "clf__learning_rate": [0.05, 0.1]}
    if BIG
    else {
        "clf__n_estimators": [250, 350],
        "clf__max_depth": [4, 5, 6],
        "clf__learning_rate": [0.05, 0.07, 0.1],
    }
)


def metrics(y_true, prob, prefix=""):
    pred = (prob >= 0.5).astype(int)
    m = {
        prefix + "AUC": roc_auc_score(y_true, prob),
        prefix + "PR_AUC": average_precision_score(y_true, prob),
        prefix + "F1": f1_score(y_true, pred),
        prefix + "Precision": precision_score(y_true, pred, zero_division=0),
        prefix + "Recall": recall_score(y_true, pred),
        prefix + "Brier": brier_score_loss(y_true, prob),
    }
    if not prefix:
        tn, fp, fn, tp = confusion_matrix(y_true, pred).ravel()
        m.update({"TN": int(tn), "FP": int(fp), "FN": int(fn), "TP": int(tp)})
    return m


def main():
    d = prep.splits(prep.load_clean())
    Xf, yf = d["X_fit"], d["y_fit"]
    Xv, yv = d["X_val"], d["y_val"]
    Xt, yt = d["X_te"], d["y_te"]
    spw = float((yf == 0).sum() / (yf == 1).sum())
    print(f"[bench] scale_pos_weight = {spw:.2f}  scoring = {SCORING}")

    rows, fitted = [], {}

    def run(name, searcher, imb):
        t0 = time.time()
        searcher.fit(Xf, yf)
        best = searcher.best_estimator_
        prob_val = best.predict_proba(Xv)[:, 1]
        prob_te = best.predict_proba(Xt)[:, 1]
        m = metrics(yt, prob_te)
        m.update(metrics(yv, prob_val, "val_"))
        m.update(
            {
                "model": name,
                "imbalance": imb,
                "best_params": str(searcher.best_params_),
                "cv_score": searcher.best_score_,
                "fit_min": (time.time() - t0) / 60,
            }
        )
        rows.append(m)
        fitted[(name, imb)] = (best, prob_val, prob_te)
        print(
            f"[bench] {name:22s} [{imb:7s}] valPR={m['val_PR_AUC']:.4f} "
            f"AUC={m['AUC']:.4f} PR-AUC={m['PR_AUC']:.4f} F1={m['F1']:.4f} "
            f"({m['fit_min']:.1f} min)"
        )

    # ---------- Logistic Regression (scaler inside pipeline) ----------
    run(
        "LogisticRegression",
        GridSearchCV(
            ImbPipeline(
                [
                    ("scaler", StandardScaler()),
                    ("smote", SMOTE(random_state=RNG)),
                    (
                        "clf",
                        LogisticRegression(
                            penalty="elasticnet",
                            solver="saga",
                            max_iter=LR_MAXITER,
                            random_state=RNG,
                        ),
                    ),
                ]
            ),
            LR_GRID,
            cv=5,
            scoring=SCORING,
            n_jobs=-1,
        ),
        "smote",
    )
    run(
        "LogisticRegression",
        GridSearchCV(
            SkPipeline(
                [
                    ("scaler", StandardScaler()),
                    (
                        "clf",
                        LogisticRegression(
                            penalty="elasticnet",
                            solver="saga",
                            max_iter=LR_MAXITER,
                            random_state=RNG,
                            class_weight="balanced",
                        ),
                    ),
                ]
            ),
            LR_GRID,
            cv=5,
            scoring=SCORING,
            n_jobs=-1,
        ),
        "weights",
    )

    # ---------- Decision Tree ----------
    dt_grid = {
        "clf__max_depth": [5, 7, 9, None],
        "clf__min_samples_leaf": [1, 2, 4],
        "clf__criterion": ["gini", "entropy"],
    }
    run(
        "DecisionTree",
        GridSearchCV(
            ImbPipeline(
                [
                    ("smote", SMOTE(random_state=RNG)),
                    ("clf", DecisionTreeClassifier(random_state=RNG)),
                ]
            ),
            dt_grid,
            cv=5,
            scoring=SCORING,
            n_jobs=-1,
        ),
        "smote",
    )
    run(
        "DecisionTree",
        GridSearchCV(
            DecisionTreeClassifier(random_state=RNG, class_weight="balanced"),
            {k.replace("clf__", ""): v for k, v in dt_grid.items()},
            cv=5,
            scoring=SCORING,
            n_jobs=-1,
        ),
        "weights",
    )

    # ---------- KNN (scaler inside pipeline; SMOTE only) ----------
    run(
        "KNN",
        GridSearchCV(
            ImbPipeline(
                [
                    ("scaler", StandardScaler()),
                    ("smote", SMOTE(random_state=RNG)),
                    ("clf", KNeighborsClassifier()),
                ]
            ),
            KNN_GRID,
            cv=5,
            scoring=SCORING,
            n_jobs=-1,
        ),
        "smote",
    )

    # ---------- Random Forest ----------
    rf_space = {
        "clf__n_estimators": [200, 300],
        "clf__max_depth": [10, 20, None],
        "clf__min_samples_leaf": [1, 2, 4],
        "clf__max_features": ["sqrt", "log2"],
    }
    run(
        "RandomForest",
        RandomizedSearchCV(
            ImbPipeline(
                [
                    ("smote", SMOTE(random_state=RNG)),
                    ("clf", RandomForestClassifier(random_state=RNG, n_jobs=2)),
                ]
            ),
            rf_space,
            n_iter=RF_NITER,
            cv=5,
            scoring=SCORING,
            n_jobs=4,
            random_state=RNG,
        ),
        "smote",
    )
    run(
        "RandomForest",
        RandomizedSearchCV(
            RandomForestClassifier(random_state=RNG, n_jobs=2, class_weight="balanced"),
            {k.replace("clf__", ""): v for k, v in rf_space.items()},
            n_iter=RF_NITER,
            cv=5,
            scoring=SCORING,
            n_jobs=4,
            random_state=RNG,
        ),
        "weights",
    )

    # ---------- CatBoost ----------
    cb_grid = {"clf__depth": [4, 6], "clf__learning_rate": [0.03, 0.1], "clf__iterations": [300]}
    run(
        "CatBoost",
        GridSearchCV(
            ImbPipeline(
                [
                    ("smote", SMOTE(random_state=RNG)),
                    ("clf", CatBoostClassifier(random_seed=RNG, verbose=0, l2_leaf_reg=5)),
                ]
            ),
            cb_grid,
            cv=5,
            scoring=SCORING,
            n_jobs=4,
        ),
        "smote",
    )
    run(
        "CatBoost",
        GridSearchCV(
            CatBoostClassifier(random_seed=RNG, verbose=0, l2_leaf_reg=5, scale_pos_weight=spw),
            {k.replace("clf__", ""): v for k, v in cb_grid.items()},
            cv=5,
            scoring=SCORING,
            n_jobs=4,
        ),
        "weights",
    )

    # ---------- XGBoost ----------
    xgb_grid = XGB_GRID
    run(
        "XGBoost",
        GridSearchCV(
            ImbPipeline(
                [
                    ("smote", SMOTE(random_state=RNG)),
                    (
                        "clf",
                        XGBClassifier(
                            random_state=RNG,
                            eval_metric="logloss",
                            subsample=0.9,
                            colsample_bytree=0.9,
                            n_jobs=2,
                            verbosity=0,
                        ),
                    ),
                ]
            ),
            xgb_grid,
            cv=5,
            scoring=SCORING,
            n_jobs=4,
        ),
        "smote",
    )
    run(
        "XGBoost",
        GridSearchCV(
            XGBClassifier(
                random_state=RNG,
                eval_metric="logloss",
                subsample=0.9,
                colsample_bytree=0.9,
                scale_pos_weight=spw,
                n_jobs=2,
                verbosity=0,
            ),
            {k.replace("clf__", ""): v for k, v in xgb_grid.items()},
            cv=5,
            scoring=SCORING,
            n_jobs=4,
        ),
        "weights",
    )

    # ---------- Soft voting of the top-3 distinct models by VALIDATION PR-AUC ----------
    dfr = pd.DataFrame(rows)
    top = dfr.sort_values("val_PR_AUC", ascending=False).drop_duplicates("model").head(3)
    pv = np.mean([fitted[(r["model"], r["imbalance"])][1] for _, r in top.iterrows()], axis=0)
    pt = np.mean([fitted[(r["model"], r["imbalance"])][2] for _, r in top.iterrows()], axis=0)
    m = metrics(yt, pt)
    m.update(metrics(yv, pv, "val_"))
    m.update(
        {
            "model": "VotingTop3(" + "+".join(top.model) + ")",
            "imbalance": "mixed",
            "best_params": "soft vote of best variants (selected on val)",
            "cv_score": np.nan,
            "fit_min": 0.0,
        }
    )
    rows.append(m)
    print(
        f"[bench] {'VotingTop3':22s} valPR={m['val_PR_AUC']:.4f} "
        f"AUC={m['AUC']:.4f} PR-AUC={m['PR_AUC']:.4f} F1={m['F1']:.4f}"
    )

    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(RESULTS, OUT_PREFIX + ".csv"), index=False)
    with open(os.path.join(RESULTS, OUT_PREFIX + ".json"), "w") as f:
        json.dump(rows, f, indent=1, default=float)
    print(f"\n[bench] saved results/{OUT_PREFIX}.csv")
    print(
        out[["model", "imbalance", "val_PR_AUC", "AUC", "PR_AUC", "F1", "Brier"]]
        .sort_values("val_PR_AUC", ascending=False)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
