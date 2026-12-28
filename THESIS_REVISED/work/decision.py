"""Single-application credit decision service (guideline B6).

Build, test and benchmark, from THESIS_REVISED:   python3 work/decision.py
Inference:                                       from decision import decide

NOT THE HISTORICAL POLICY. The thesis backtest centres the price band on each
loan's historical contract rate. That rate does not exist when an application
arrives, so here the grade's median fit-sample rate is both the pricing anchor
and the band centre, and the result is then clipped to [6%, 30%]. Requested
loan_amnt also stands in for funded_amnt. Backtest profit, approval and pricing
results therefore do not carry over to decisions made by this module.

Input: one engineered 36-month application holding exactly the fields in NUM and
CAT. Term is fixed, so term_m, issue_year and int_rate are rejected as unexpected.
Fields in NULLABLE may be None and then receive the fit median, as in training.
Anything else that is invalid raises InvalidApplication and yields no decision.

Inference depends on stage2_lc.dyn_rate. Its source hash is stored and checked.
A subprocess test blocks models.py and parquet reads. Training verifies the CDF
convention against pctl_map on validation loans and checks the assumed input
limits. Rejection above 1% on validation stops the build.

The artifact is a joblib (pickle) file: load only a copy you built yourself.
It holds no loan rows, only the model, aggregates, and separate unique values and
counts for the loan amount and income marginals.
"""
import functools
import hashlib
import json
import math
import numbers
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
RESULTS = ROOT / "results"
CODE = ROOT / "bnpl_thesis_code" / "code"
ARTIFACT = WORK / "artifacts" / "s6.joblib"
EXAMPLE = WORK / "example.json"
LATENCY = RESULTS / "latency.json"

RATE_MIN, RATE_MAX = 0.06, 0.30
DYN_RATE_CONSTANT = 0.03  # fifth argument of dyn_rate in the thesis code
PROBABILITY_ATOL = 1e-9
MAX_REJECTED_SHARE = 0.01
POLICY_NOTE = (
    "Not the historical policy: the band is centred on the grade median rate, "
    "not on a historical contract rate."
)

# field: (minimum, maximum, must be a whole number); order matches transform()
NUM = {
    "loan_amnt": (500, 40000, False),
    "annual_inc": (1, 1e7, False),
    "emp_years": (0, 10, False),
    "dti": (0, 100, False),
    "fico": (300, 850, False),
    "delinq_2yrs": (0, 100, True),
    "open_acc": (0, 200, True),
    "pub_rec": (0, 100, True),
    "revol_util": (0, 200, False),
    "cred_hist_years": (0, 80, False),
}
CAT = ("grade", "home_ownership", "verification_status", "purpose")
NULLABLE = frozenset(("emp_years", "revol_util", "open_acc", "cred_hist_years"))
FIELDS = frozenset(NUM) | frozenset(CAT)


class InvalidApplication(ValueError):
    """The application cannot be scored; no decision has been made."""


def _require(condition, message):
    if not condition:
        raise RuntimeError(message)


# --------------------------------------------------------------------------
# Inference
# --------------------------------------------------------------------------
def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _import_stage2():
    if str(CODE) not in sys.path:
        sys.path.insert(0, str(CODE))
    import stage2_lc

    return stage2_lc


@functools.lru_cache(maxsize=1)
def _load():
    """Load the trusted artifact and pricing function once per process."""
    bundle = joblib.load(ARTIFACT)
    stage2 = _import_stage2()
    if _sha256(stage2.__file__) != bundle["stage2_sha256"]:
        raise RuntimeError("stage2_lc.py changed since the build; rebuild s6.joblib")
    return bundle, stage2.dyn_rate


def _encode(bundle, application):
    """Validate one application; return its model row and the imputed fields."""
    if not isinstance(application, dict):
        raise InvalidApplication("application must be a dict")
    if set(application) != FIELDS:
        missing = sorted(FIELDS - set(application))
        extra = sorted(map(str, set(application) - FIELDS))
        raise InvalidApplication(f"missing fields {missing}; unexpected fields {extra}")

    row, imputed = [], []
    for name, (low, high, whole) in NUM.items():
        value = application[name]
        if value is None and name in NULLABLE:
            row.append(bundle["medians"][name])
            imputed.append(name)
            continue
        if isinstance(value, (bool, np.bool_)) or not isinstance(value, numbers.Real):
            raise InvalidApplication(f"{name} must be a number")
        try:
            value = float(value)
        except (OverflowError, ValueError) as error:
            raise InvalidApplication(f"{name} is not representable") from error
        if not math.isfinite(value) or not low <= value <= high:
            raise InvalidApplication(f"{name} must be finite and in [{low}, {high}]")
        if whole and not value.is_integer():
            raise InvalidApplication(f"{name} must be a whole number")
        row.append(value)

    for name in CAT:
        value = application[name]
        categories = bundle["categories"][name]
        if not isinstance(value, str) or value not in categories:
            raise InvalidApplication(f"unknown category for {name}: {value!r}")
        row.extend(1.0 if value == category else 0.0 for category in categories)
    if application["grade"] not in bundle["grades"]:
        raise InvalidApplication("grade has no pricing lookup")
    return np.array([row], dtype=float), imputed


def _probability(bundle, matrix):
    """Calibrated default probability, single-threaded."""
    raw = bundle["model"].predict_proba(matrix, thread_count=1)[:, 1]
    # np.interp holds the end values outside the range, like out_of_bounds='clip'.
    return np.interp(raw, bundle["iso_x"], bundle["iso_y"])


def _percentile(table, x):
    """Empirical CDF from unique values and cumulative counts."""
    values, cumulative = table["values"], table["cumulative"]
    right = cumulative[np.searchsorted(values, x, side="right")]
    left = cumulative[np.searchsorted(values, x, side="left")]
    count = {"right": right, "left": left, "mid": (left + right) / 2}
    return count[table["convention"]] / cumulative[-1]


def _rate(dyn_rate, theta, probability, amount_pct, income_pct, anchor):
    """Annual rate with the grade median as both reference and band centre."""
    k, c, h, w, _ = theta
    value = w * amount_pct + (1 - w) * income_pct
    rate = dyn_rate(probability, value, anchor, anchor, DYN_RATE_CONSTANT, k, c, h)
    return np.clip(np.asarray(rate, dtype=float), RATE_MIN, RATE_MAX)


def _scheduled_return(rate):
    """Undiscounted 36-month annuity interest per unit of principal."""
    return 3 * rate / (-np.expm1(-36 * np.log1p(rate / 12))) - 1


def decide(application: dict) -> dict:
    """Decide one application; raise InvalidApplication if it is not valid."""
    bundle, dyn_rate = _load()
    matrix, imputed = _encode(bundle, application)
    grade = bundle["grades"][application["grade"]]
    theta = bundle["theta"]
    amount = float(application["loan_amnt"])

    probability = _probability(bundle, matrix)
    amount_pct = _percentile(bundle["amount_cdf"], np.array([amount]))
    income_pct = _percentile(
        bundle["income_cdf"], np.array([float(application["annual_inc"])])
    )
    rate = _rate(
        dyn_rate, theta, probability, amount_pct, income_pct,
        np.array([grade["anchor"]]),
    )
    p, r = float(probability[0]), float(rate.reshape(-1)[0])
    expected = amount * (
        (1 - p) * grade["factor"] * float(_scheduled_return(r)) - p * grade["loss"]
    )
    if not all(map(math.isfinite, (p, r, expected))) or not 0 <= p <= 1:
        raise RuntimeError("non-finite or out-of-range result; no decision made")

    reasons = []
    if expected <= 0:
        reasons.append("expected_value_not_positive")
    if p > theta[4]:
        reasons.append("probability_above_cutoff")
    approved = not reasons
    return {
        "decision": "approve" if approved else "decline",
        "approved": approved,
        "reasons": reasons,
        "probability_default": p,
        "offered_rate": r if approved else None,
        "candidate_rate": r,
        "grade_anchor_rate": grade["anchor"],
        "expected_value": expected,
        "amount_percentile": float(amount_pct[0]),
        "income_percentile": float(income_pct[0]),
        "imputed_fields": imputed,
        "term_months": 36,
        "policy_note": POLICY_NOTE,
    }


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------
def _write_json(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(content, indent=2, allow_nan=False) + "\n")
    os.replace(temporary, path)


def _versions():
    import catboost
    import pandas
    import sklearn

    return {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "pandas": pandas.__version__,
        "scikit_learn": sklearn.__version__,
        "catboost": catboost.__version__,
        "joblib": joblib.__version__,
    }


def _cdf_table(train_values, check_values, pctl_map, label):
    """Aggregate a marginal and find the convention that reproduces pctl_map."""
    values, counts = np.unique(train_values.to_numpy(dtype=float), return_counts=True)
    _require(np.isfinite(values).all(), f"{label} has non-finite fit values")
    table = {
        "values": values,
        "counts": counts,
        "cumulative": np.r_[0, np.cumsum(counts)],
    }
    target = np.asarray(pctl_map(train_values)(check_values), dtype=float)
    x = check_values.to_numpy(dtype=float)
    for convention in ("right", "left", "mid"):
        table["convention"] = convention
        if np.allclose(_percentile(table, x), target, rtol=0, atol=1e-12):
            return table
    raise RuntimeError(
        f"no CDF convention reproduces stage2_lc.pctl_map for {label}; "
        "add its definition to _percentile"
    )


def _grade_lookups(train):
    """Median rate, realised interest factor and loss severity for each grade."""
    frame = train[["grade", "default", "funded_amnt"]].copy()
    frame["grade"] = frame["grade"].astype(str)
    frame["rate"] = train["int_rate"] / 100
    frame["cash"] = train["total_pymnt"] - train["funded_amnt"]
    frame["sched"] = frame["funded_amnt"] * _scheduled_return(frame["rate"])
    good = frame[frame["default"] == 0].groupby("grade")
    bad = frame[frame["default"] == 1].groupby("grade")
    anchor = frame.groupby("grade")["rate"].median()
    factor = good["cash"].sum() / good["sched"].sum()
    loss = -bad["cash"].sum() / bad["funded_amnt"].sum()
    grades = {
        grade: {
            "anchor": float(anchor[grade]),
            "factor": float(factor.get(grade, np.nan)),
            "loss": float(loss.get(grade, np.nan)),
        }
        for grade in anchor.index
    }
    _require(
        all(math.isfinite(x) for item in grades.values() for x in item.values()),
        "a grade lacks a finite anchor, factor or loss",
    )
    return grades


def _applications(frame):
    """Convert engineered rows to request dicts, in memory only."""
    records = frame[[*NUM, *CAT]].to_dict("records")
    for record in records:
        for name in NUM:
            if record[name] != record[name]:
                record[name] = None
    return records


def _make_example(train, medians):
    """Combine rounded marginal medians and modes; this is not a real loan."""
    example = {}
    for name, (_, _, whole) in NUM.items():
        value = medians[name]
        if name in ("loan_amnt", "annual_inc"):
            example[name] = int(round(value, -2))
        else:
            example[name] = int(round(value)) if whole else round(value, 1)
    for name in CAT:
        example[name] = str(train[name].value_counts().idxmax())
    return example


def build():
    """Refit the winner, verify it on all validation loans, save the artifact."""
    _require(Path.cwd().resolve() == ROOT, f"run from {ROOT}")
    import pandas as pd
    from sklearn.isotonic import IsotonicRegression

    if str(WORK) not in sys.path:
        sys.path.insert(0, str(WORK))
    import models  # build-time only; loads the parquet cache

    stage2 = _import_stage2()
    d = models.d
    _require(
        [x for x in models.p.NUM_COLS if x != "issue_year"] == list(NUM)
        and [x for x in models.p.CAT_COLS if x != "term_m"] == list(CAT),
        "feature lists differ from prep_lc",
    )
    summary = pd.read_csv(RESULTS / "main_models.csv")
    winner = set(summary.loc[summary["tag"] == "chosen", "model"])
    _require(winner == {"Cat"}, f"main winner is {winner}, expected Cat")

    theta = [float(x) for x in json.loads((RESULTS / "selected.json").read_text())["theta"]]
    _require(
        len(theta) == 5 and all(map(math.isfinite, theta)) and 0 <= theta[3] <= 1,
        "theta must be five finite values with w in [0, 1]",
    )
    fit, cal, val = (np.load(WORK / f"main{part}.npy") for part in ("fit", "cal", "val"))
    saved = np.load(WORK / "mainchosenval.npy")
    _require(len(saved) == len(val), "saved probabilities do not match the val split")
    train, valid = d.iloc[fit], d.iloc[val]

    # Every cheap check runs before the model is trained.
    medians = {k: float(x) for k, x in train[list(NUM)].median().items()}
    _require(all(map(math.isfinite, medians.values())), "non-finite fit median")
    categories = {name: sorted(train[name].unique()) for name in CAT}
    _require(
        all(isinstance(x, str) for items in categories.values() for x in items),
        "fit categories must all be strings",
    )
    bundle = {
        "theta": theta,
        "medians": medians,
        "categories": categories,
        "grades": _grade_lookups(train),
        "amount_cdf": _cdf_table(
            train["loan_amnt"], valid["loan_amnt"], stage2.pctl_map, "loan_amnt"
        ),
        "income_cdf": _cdf_table(
            train["annual_inc"], valid["annual_inc"], stage2.pctl_map, "annual_inc"
        ),
        "stage2_sha256": _sha256(stage2.__file__),
        "versions": _versions(),
        "policy_note": POLICY_NOTE,
    }

    X, C, V = models.transform(fit, [cal, val])
    applications = _applications(valid)
    accepted, rows = [], []
    for position, application in enumerate(applications):
        try:
            row, _ = _encode(bundle, application)
        except InvalidApplication:
            continue
        accepted.append(position)
        rows.append(row[0])
    rejected_share = 1 - len(accepted) / len(applications)
    _require(
        rejected_share <= MAX_REJECTED_SHARE,
        f"validation rules reject {rejected_share:.2%} of val loans; review NUM limits",
    )
    _require(
        np.array_equal(np.array(rows), np.asarray(V[accepted], dtype=float)),
        "request encoding differs from models.transform",
    )

    # A request is priced alone, so dyn_rate must not depend on its batch.
    anchor = valid["grade"].astype(str).map(
        {grade: item["anchor"] for grade, item in bundle["grades"].items()}
    ).to_numpy(dtype=float)
    amount_pct = _percentile(bundle["amount_cdf"], valid["loan_amnt"].to_numpy(dtype=float))
    income_pct = _percentile(bundle["income_cdf"], valid["annual_inc"].to_numpy(dtype=float))
    batch_rate = _rate(stage2.dyn_rate, theta, saved, amount_pct, income_pct, anchor)
    subset = accepted[:500]
    single_rate = [
        float(
            _rate(
                stage2.dyn_rate, theta, saved[i:i + 1], amount_pct[i:i + 1],
                income_pct[i:i + 1], anchor[i:i + 1],
            ).reshape(-1)[0]
        )
        for i in subset
    ]
    _require(
        np.allclose(single_rate, batch_rate[subset], rtol=0, atol=1e-12),
        "dyn_rate depends on the batch and cannot price single requests",
    )

    print("Lookup and encoding checks passed; fitting CatBoost", flush=True)
    y = train["default"].values
    model = models.machines(y)["Cat"].fit(X, y)
    iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0001, y_max=0.9999).fit(
        model.predict_proba(C)[:, 1], d["default"].iloc[cal]
    )
    bundle.update(
        model=model,
        iso_x=np.asarray(iso.X_thresholds_, dtype=float),
        iso_y=np.asarray(iso.y_thresholds_, dtype=float),
    )

    # Verify the reloaded candidate before it replaces any existing artifact.
    ARTIFACT.parent.mkdir(parents=True, exist_ok=True)
    temporary = ARTIFACT.with_name("s6.tmp.joblib")
    joblib.dump(bundle, temporary, compress=3)
    difference = float(np.max(np.abs(_probability(joblib.load(temporary), V) - saved)))
    _require(
        difference <= PROBABILITY_ATOL,
        f"max probability difference {difference:.3g} exceeds {PROBABILITY_ATOL}; "
        f"artifact not published (candidate left at {temporary})",
    )
    os.replace(temporary, ARTIFACT)
    _load.cache_clear()

    for i, expected_rate in zip(subset, single_rate):
        response = decide(applications[i])
        _require(
            abs(response["probability_default"] - saved[i]) <= PROBABILITY_ATOL
            and abs(response["candidate_rate"] - expected_rate) <= 1e-7,
            "decide() disagrees with the batch calculation",
        )

    _write_json(EXAMPLE, _make_example(train, medians))
    return {
        "validation_loans": len(val),
        "max_abs_probability_difference": difference,
        "tolerance": PROBABILITY_ATOL,
        "share_rejected_by_input_rules": rejected_share,
        "loans_checked_through_decide": len(subset),
        "max_abs_rate_minus_grade_anchor": float(np.max(np.abs(batch_rate - anchor))),
        "cdf_conventions": {
            "loan_amnt": bundle["amount_cdf"]["convention"],
            "annual_inc": bundle["income_cdf"]["convention"],
        },
    }


# --------------------------------------------------------------------------
# Tests and latency
# --------------------------------------------------------------------------
ISOLATED = """
import json, sys
sys.modules['models'] = None
import pandas as pd
def blocked(*args, **kwargs):
    raise RuntimeError('parquet read during inference')
pd.read_parquet = blocked
try:
    import pyarrow.parquet as pq
    pq.read_table = blocked
except ImportError:
    pass
sys.path.insert(0, sys.argv[1])
import decision
with open(sys.argv[2]) as handle:
    application = json.load(handle)
print('RESPONSE=' + json.dumps(decision.decide(application)))
"""


def run_tests(example):
    """Run acceptance, rejection and isolation tests; raise on any failure."""
    passed = []
    before = dict(example)
    response = decide(example)
    theta = _load()[0]["theta"]
    _require(example == before, "decide() changed its input")
    _require(decide(example) == response, "decide() is not deterministic")
    json.dumps(response, allow_nan=False)
    _require(RATE_MIN <= response["candidate_rate"] <= RATE_MAX, "rate outside limits")
    _require(
        response["approved"]
        == (
            response["expected_value"] > 0
            and response["probability_default"] <= theta[4]
        ),
        "approval rule violated",
    )
    passed.append("synthetic_example")

    nulls = decide({**example, **dict.fromkeys(NULLABLE)})
    _require(set(nulls["imputed_fields"]) == NULLABLE, "imputation not reported")
    passed.append("nullable_fields_imputed")

    invalid = {
        "not_a_dict": [example],
        "none": None,
        "empty": {},
        "missing_field": {k: v for k, v in example.items() if k != "fico"},
        "unexpected_field": {**example, "note": "x"},
        "contract_rate_supplied": {**example, "int_rate": 12.0},
        "term_supplied": {**example, "term_m": "36"},
        "issue_year_supplied": {**example, "issue_year": 2015},
        "null_required_number": {**example, "annual_inc": None},
        "null_category": {**example, "grade": None},
        "nan": {**example, "dti": float("nan")},
        "infinity": {**example, "annual_inc": float("inf")},
        "huge_integer": {**example, "annual_inc": 10**400},
        "boolean_number": {**example, "pub_rec": True},
        "numeric_string": {**example, "loan_amnt": "10000"},
        "negative_amount": {**example, "loan_amnt": -1000},
        "zero_income": {**example, "annual_inc": 0},
        "fico_too_high": {**example, "fico": 900},
        "fractional_count": {**example, "open_acc": 3.5},
        "list_value": {**example, "purpose": ["car"]},
    }
    for name in CAT:
        invalid["unknown_" + name] = {**example, name: "__unknown__"}
    for name, application in invalid.items():
        try:
            decide(application)
        except InvalidApplication:
            passed.append("rejects_" + name)
        else:
            raise RuntimeError(f"invalid application accepted: {name}")

    process = subprocess.run(
        [sys.executable, "-c", ISOLATED, str(WORK), str(EXAMPLE)],
        cwd=ROOT, capture_output=True, text=True,
    )
    _require(process.returncode == 0, "isolated inference failed:\n" + process.stderr)
    lines = [x for x in process.stdout.splitlines() if x.startswith("RESPONSE=")]
    _require(
        len(lines) == 1 and json.loads(lines[0][len("RESPONSE="):]) == response,
        "isolated inference returned a different response",
    )
    passed.append("inference_without_models_or_parquet")
    return passed, response


def _hardware():
    cpu = platform.processor() or platform.machine()
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.lower().startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    return {
        "cpu": cpu,
        "logical_cpus": os.cpu_count(),
        "architecture": platform.machine(),
        "system": f"{platform.system()} {platform.release()}",
    }


def benchmark(example, requests=1000, warmup=50):
    """Time warm, sequential, in-process calls to decide()."""
    for _ in range(warmup):
        decide(example)
    elapsed = np.empty(requests)
    for i in range(requests):
        start = time.perf_counter_ns()
        decide(example)
        elapsed[i] = (time.perf_counter_ns() - start) / 1e6
    return {
        "requests": requests,
        "warmup_requests": warmup,
        "median_ms": float(np.median(elapsed)),
        "p95_ms": float(np.percentile(elapsed, 95)),
        "prediction_thread_count": 1,
        "scope": "repeated synthetic example; includes validation, excludes "
                 "artifact loading, JSON parsing and network",
    }


def main():
    verification = build()
    example = json.loads(EXAMPLE.read_text())
    passed, response = run_tests(example)
    report = {
        "latency": benchmark(example),
        "hardware": _hardware(),
        "versions": _versions(),
        "verification": verification,
        "tests_passed": passed,
        "example_application": example,
        "example_response": response,
        "policy_note": POLICY_NOTE,
    }
    _write_json(LATENCY, report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
