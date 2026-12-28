"""Hypothetical six-week pay-in-four stress simulation (B2) and age diagnostic (B4).

Run from THESIS_REVISED:  python work/weekly.py [--legacy path/to/legacy_results.csv]

Writes aggregates only: results/weekly.csv, results/weekly_info.json, results/age.csv.

Filters match prep.py and have been checked locally. Use --legacy results/short.csv
for the archived comparison. six_month_reference is a separate stylised comparator.
The loan term is checked in cache or rebuilt from raw with alignment checks.

Interpretation choices:
- Alongside model PD, stress PDs are four separate levels: early proxy, 1%, 3% and mature proxy.
- Equal instalments means equal principal (25% each), with any interest added on top.
- Proxies exclude all test rows. Negative months_on_book is invalid, so it is counted
  separately and left out of the early marker (a sensitivity including it is reported).

No result here is evidence of actual BNPL performance or an estimate of BNPL PD.
"""

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path.cwd()
CODE = ROOT / "bnpl_thesis_code"
RESULTS = ROOT / "results"
OUTPUTS = {"weekly.csv", "weekly_info.json", "age.csv"}

MAX_LOAN = 5000
LAST_ISSUE_MONTH = 2015 * 12 + 12  # December 2015, coded as year * 12 + month
EARLY_MONTHS = 2
FEES = (0.03, 0.04, 0.06)
LGD = 0.464
APR_CAP = 0.15
APR_SLOPE = 0.6

# Filters checked against bnpl_thesis_code/code/prep.py.
AGE_MAX = 100
EMP_MAX = 60
DROP_DUPLICATES = False

# interest_units * APR = total interest per dollar of principal if fully repaid.
# exposure = share of principal outstanding at the hypothetical default.
PRODUCTS = {
    "six_week_pay_in_4": {
        "interest_units": (0.75 + 0.50 + 0.25) / 26,
        "exposure": 0.75,
    },
    # Six equal monthly principal payments, with default before the first payment.
    "six_month_reference": {
        "interest_units": sum(k / 6 for k in range(1, 7)) / 12,
        "exposure": 1.0,
    },
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def find_file(name):
    preferred = [CODE / name, ROOT / "work" / name, ROOT / name]
    for path in preferred:
        if path.is_file():
            return path
    matches = sorted(ROOT.rglob(name))
    return matches[0] if matches else None


def wilson(events, n, z=1.959963984540054):
    if n == 0:
        return np.nan, np.nan
    p = events / n
    denominator = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denominator
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denominator
    return max(0.0, centre - half), min(1.0, centre + half)


def rate_summary(events, n):
    low, high = wilson(events, n)
    return {
        "count": int(events),
        "n": int(n),
        "rate": events / n if n else None,
        "wilson_low": low,
        "wilson_high": high,
    }


# --------------------------------------------------------------------------- inputs


def parse_term(series):
    return pd.to_numeric(series.astype(str).str.extract(r"(\d+)")[0], errors="coerce")


def load_term(cache):
    """Return the term in months for each cache row, and where it came from."""
    for name in ("term", "term_months"):
        if name in cache:
            return parse_term(cache[name]).to_numpy(float), f"cache column '{name}'"

    module_path = find_file("prep_lc.py")
    require(module_path is not None, "Cache has no term column and prep_lc.py was not found.")
    sys.path.insert(0, str(module_path.parent))
    spec = importlib.util.spec_from_file_location("prep_lc", module_path)
    prep_lc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prep_lc)
    raw = Path(prep_lc.RAW)
    if not raw.exists():
        raw = module_path.parent / raw
    require(raw.exists(), f"Raw LendingClub file not found: {raw}")

    keys = ["loan_amnt", "total_pymnt", "int_rate", "annual_inc"]
    columns = keys + ["term", "loan_status", "application_type", "dti"]
    parts = []
    for chunk in pd.read_csv(raw, usecols=columns, chunksize=200_000, low_memory=False):
        valid = (
            chunk.loan_status.isin(["Fully Paid", "Charged Off"])
            & chunk.application_type.eq("Individual")
            & chunk.annual_inc.between(0, 1e7, inclusive="right")
            & chunk.dti.between(0, 100)
            & chunk[["int_rate", "loan_amnt", "total_pymnt"]].notna().all(axis=1)
        )
        parts.append(chunk.loc[valid, keys + ["term"]])
    history = pd.concat(parts, ignore_index=True)
    require(len(history) == len(cache), "Raw rows do not align with the cache (row count).")
    require(
        np.array_equal(
            history[keys].to_numpy(float), cache[keys].to_numpy(float), equal_nan=True
        ),
        "Raw rows do not align with the cache (values).",
    )
    return parse_term(history["term"]).to_numpy(float), "rebuilt from raw file, alignment checked"


def load_test(cache):
    positions = np.load(ROOT / "work" / "maintest.npy")
    pd_hat = np.load(ROOT / "work" / "mainchosentest.npy").astype(float)
    require(positions.ndim == 1, "maintest.npy must be one-dimensional.")
    require(np.issubdtype(positions.dtype, np.integer), "maintest.npy must hold integers.")
    require(pd_hat.shape == positions.shape, "Test positions and PDs differ in shape.")
    require(len(positions) > 0, "The test set is empty.")
    require(positions.min() >= 0 and positions.max() < len(cache), "Test position out of range.")
    require(len(np.unique(positions)) == len(positions), "Test positions are not unique.")
    require(np.isfinite(pd_hat).all(), "Test PDs contain non-finite values.")
    require(((pd_hat >= 0) & (pd_hat <= 1)).all(), "Test PDs lie outside [0, 1].")
    return positions, pd_hat


# -------------------------------------------------------------------------- proxies


def estimate_proxies(cache, term, test_positions):
    months = pd.to_numeric(cache["months_on_book"], errors="coerce").to_numpy(float)
    default = cache["default"].to_numpy()
    issue = cache["issue_month"].to_numpy(float)
    in_test = np.zeros(len(cache), dtype=bool)
    in_test[test_positions] = True

    eligible = (
        (term == 36)
        & (cache["loan_amnt"].to_numpy(float) <= MAX_LOAN)
        & (issue <= LAST_ISSUE_MONTH)
    )
    cohort = eligible & ~in_test
    n = int(cohort.sum())
    require(n > 0, "No non-test loans remain in the mature small-loan cohort.")

    bad = cohort & (default == 1)
    missing = bad & np.isnan(months)
    negative = bad & (months < 0)
    early = bad & (months >= 0) & (months <= EARLY_MONTHS)
    later = bad & (months > EARLY_MONTHS)
    require(
        missing.sum() + negative.sum() + early.sum() + later.sum() == bad.sum(),
        "Charge-off timing groups do not partition the charge-offs.",
    )
    marker = int((missing | early).sum())

    cutoff = int(cache["data_cutoff_month"].max())
    summary = {
        "definition": (
            "36-month loans <= $5,000 issued through December 2015, excluding test rows. "
            "Early marker: charged off and (0 <= months_on_book <= 2 or months_on_book missing)."
        ),
        "caution": (
            "Proxy markers used only as stress assumptions; they are NOT BNPL PDs. "
            "months_on_book is last payment month minus issue month, not a default date. "
            "The cohort contains only terminal loans (Fully Paid or Charged Off)."
        ),
        "eligible_before_test_exclusion": int(eligible.sum()),
        "excluded_as_test_rows": int((eligible & in_test).sum()),
        "cohort_n": n,
        "charged_off_missing_months": rate_summary(int(missing.sum()), n),
        "charged_off_early_0_to_2_months": rate_summary(int(early.sum()), n),
        "charged_off_negative_months_invalid": int(negative.sum()),
        "all_loans_negative_months": int((cohort & (months < 0)).sum()),
        "all_loans_missing_months": int((cohort & np.isnan(months)).sum()),
        "early_proxy": rate_summary(marker, n),
        "early_proxy_if_negative_included": rate_summary(marker + int(negative.sum()), n),
        "mature_chargeoff": rate_summary(int(bad.sum()), n),
        "data_cutoff_month_code": cutoff,
        "loans_not_past_contractual_maturity": int((cohort & (issue + 36 > cutoff)).sum()),
    }
    return marker / n, float(bad.sum() / n), summary


# ----------------------------------------------------------------------- simulation


def loan_components(amount, pd_true, apr, fee, product):
    """Expected undiscounted fee, interest and credit loss for each loan, in dollars."""
    terms = PRODUCTS[product]
    fee_usd = fee * amount
    interest_usd = (1 - pd_true) * apr * terms["interest_units"] * amount
    loss_usd = pd_true * LGD * terms["exposure"] * amount
    return fee_usd, interest_usd, loss_usd


def expected_value(amount, pd_true, apr, fee, product):
    fee_usd, interest_usd, loss_usd = loan_components(amount, pd_true, apr, fee, product)
    return fee_usd + interest_usd - loss_usd


def simulate(amount, model_pd, scenarios):
    requested = amount.sum()
    prices = {
        "zero_apr": np.zeros_like(model_pd),
        "risk_contingent_apr": np.minimum(APR_CAP, APR_SLOPE * model_pd),
    }
    rows = []
    for product in PRODUCTS:
        exposure = PRODUCTS[product]["exposure"]
        for pricing, apr in prices.items():
            for fee in FEES:
                model_ev = expected_value(amount, model_pd, apr, fee, product)
                for scenario, pd_true in scenarios.items():
                    parts = loan_components(amount, pd_true, apr, fee, product)
                    ev = parts[0] + parts[1] - parts[2]
                    policies = {
                        "approve_all": np.ones(len(amount), dtype=bool),
                        # Lender knows the scenario PD.
                        "positive_ev_scenario_pd": ev > 0,
                        # Decisions stay fixed at the model PD while outcomes are stressed.
                        "positive_ev_model_pd": model_ev > 0,
                    }
                    for policy, approved in policies.items():
                        principal = amount[approved].sum()
                        total = ev[approved].sum()
                        weighted_pd = (
                            (pd_true * amount)[approved].sum() / principal
                            if principal > 0
                            else np.nan
                        )
                        breakeven = (
                            LGD * exposure * weighted_pd if pricing == "zero_apr" else np.nan
                        )
                        rows.append(
                            {
                                "product": product,
                                "pricing": pricing,
                                "merchant_fee": fee,
                                "pd_scenario": scenario,
                                "policy": policy,
                                "n_requested": len(amount),
                                "n_approved": int(approved.sum()),
                                "approval_rate": approved.mean(),
                                "requested_principal_usd": requested,
                                "approved_principal_usd": principal,
                                "principal_weighted_pd_approved": weighted_pd,
                                "mean_apr_approved": (
                                    apr[approved].mean() if approved.any() else np.nan
                                ),
                                "expected_fee_usd": parts[0][approved].sum(),
                                "expected_interest_usd": parts[1][approved].sum(),
                                "expected_credit_loss_usd": parts[2][approved].sum(),
                                "expected_net_usd": total,
                                "return_on_requested_principal": total / requested,
                                "return_on_approved_principal": (
                                    total / principal if principal > 0 else np.nan
                                ),
                                "breakeven_merchant_fee_zero_apr": breakeven,
                                "status": "hypothetical_simulation",
                            }
                        )
    table = pd.DataFrame(rows)
    keys = ["pricing", "merchant_fee", "pd_scenario", "policy"]
    reference = table.loc[
        table["product"].eq("six_month_reference"), keys + ["return_on_requested_principal"]
    ].rename(columns={"return_on_requested_principal": "six_month_reference_return"})
    table = table.merge(reference, on=keys, how="left", validate="many_to_one")
    table["return_difference_vs_six_month_reference"] = (
        table["return_on_requested_principal"] - table["six_month_reference_return"]
    )
    return table


# --------------------------------------------------------------------------- checks


def formula_checks():
    """Check the closed form against explicit cash flows and hand-worked values."""
    amount, p, apr, fee = 1000.0, 0.10, 0.06, 0.03
    balance, interest, principal_paid = amount, 0.0, 0.0
    for week in (0, 2, 4, 6):
        if week > 0:
            interest += balance * apr / 26
        balance -= amount / 4
        principal_paid += amount / 4
    require(np.isclose(balance, 0) and np.isclose(principal_paid, amount), "Schedule error.")
    good = fee * amount + interest
    bad = fee * amount - LGD * 0.75 * amount
    explicit = (1 - p) * good + p * bad
    closed = expected_value(amount, p, apr, fee, "six_week_pay_in_4")
    require(np.isclose(explicit, closed), "Closed form differs from explicit cash flows.")
    require(np.isclose(closed, -1.6846153846), "Hand-worked expected value differs.")

    balance, interest = amount, 0.0
    for _ in range(6):
        interest += balance * apr / 12
        balance -= amount / 6
    units = PRODUCTS["six_month_reference"]["interest_units"]
    require(np.isclose(interest, units * apr * amount), "Six-month interest differs.")

    for product, terms in PRODUCTS.items():
        breakeven = p * LGD * terms["exposure"]
        require(
            np.isclose(expected_value(amount, p, 0.0, breakeven, product), 0),
            "Breakeven fee does not give zero expected value.",
        )
    require(np.allclose(wilson(10, 100), (0.05522914, 0.17436566), atol=1e-6), "Wilson error.")
    return [
        "explicit six-week cash flows equal closed form",
        "hand-worked six-week expected value reproduced",
        "six-month interest schedule equals closed form",
        "breakeven fee gives zero expected value",
        "Wilson interval matches known 10/100 value",
    ]


def table_checks(table, scenarios):
    expected_rows = len(PRODUCTS) * 2 * len(FEES) * len(scenarios) * 3
    require(len(table) == expected_rows, "Unexpected number of simulation rows.")
    keys = ["product", "pricing", "merchant_fee", "pd_scenario", "policy"]
    require(not table.duplicated(keys).any(), "Duplicate simulation cells.")

    net = (
        table.expected_fee_usd + table.expected_interest_usd - table.expected_credit_loss_usd
    )
    require(np.allclose(net, table.expected_net_usd), "Dollar components do not reconcile.")

    wide = table.pivot(index=keys[:-1], columns="policy", values="expected_net_usd")
    tolerance = 1e-6
    for other in ("approve_all", "positive_ev_model_pd"):
        require(
            (wide["positive_ev_scenario_pd"] >= wide[other] - tolerance).all(),
            f"Scenario-PD rule is worse than {other}.",
        )
    require((wide["positive_ev_scenario_pd"] >= -tolerance).all(), "Selected EV is negative.")
    base = wide.xs("model_pd", level="pd_scenario")
    require(
        np.allclose(base["positive_ev_scenario_pd"], base["positive_ev_model_pd"]),
        "The two rules should agree under the model PD.",
    )

    zero = table[
        table.pricing.eq("zero_apr") & table.policy.eq("approve_all")
    ]
    require(
        np.allclose(
            zero.return_on_requested_principal,
            zero.merchant_fee - zero.breakeven_merchant_fee_zero_apr,
        ),
        "Zero-APR return does not equal fee minus breakeven fee.",
    )
    require(np.allclose(zero.expected_interest_usd, 0), "Zero-APR rows contain interest.")

    constants = {k: float(v[0]) for k, v in scenarios.items() if k != "model_pd"}
    ordered = sorted(constants, key=constants.get)
    approve_all = table[table.policy.eq("approve_all") & table.pd_scenario.isin(ordered)]
    for _, group in approve_all.groupby(["product", "pricing", "merchant_fee"]):
        values = group.set_index("pd_scenario").loc[ordered, "expected_net_usd"].to_numpy()
        require((np.diff(values) <= tolerance).all(), "Expected value rises with stress PD.")
    return [
        "grid complete with no duplicate cells",
        "fee + interest - loss equals net dollars",
        "scenario-PD rule is at least as good as the alternatives",
        "decision rules agree under the model PD",
        "zero-APR return equals fee minus breakeven fee",
        "approve-all value does not rise with constant stress PD",
    ]


# --------------------------------------------------------------------------- legacy


def locate_legacy(explicit):
    if explicit is not None:
        path = explicit if explicit.is_absolute() else ROOT / explicit
        require(path.is_file(), f"Legacy file not found: {path}")
        require(
            not (path.parent.resolve() == RESULTS.resolve() and path.name in OUTPUTS),
            "The legacy file must not be one of this script's outputs.",
        )
        return [path]
    words = ("sim", "bnpl", "profit", "portfolio", "six", "legacy")
    candidates = set(CODE.rglob("*.csv")) | set(RESULTS.glob("*.csv"))
    return sorted(
        path
        for path in candidates
        if any(word in path.stem.lower() for word in words)
        and "data" not in path.relative_to(ROOT).parts
        and not (path.parent.resolve() == RESULTS.resolve() and path.name in OUTPUTS)
    )


def describe_legacy(paths):
    entries = []
    for path in paths:
        try:
            frame = pd.read_csv(path)
        except (ValueError, UnicodeDecodeError) as error:
            entries.append({"file": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else path.name, "error": str(error)})
            continue
        entry = {"file": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else path.name, "sha256": digest(path), "n_rows": len(frame)}
        entry["columns"] = [str(column) for column in frame.columns]
        if list(frame.columns)==["pdFactor","collected","S1","fixedS5","rescreen","approval","breakeven"] and len(frame)==9:  # larger files may be loan-level, so do not copy them
            entry["rows"] = json.loads(frame.to_json(orient="records"))
        entries.append(entry)
    return {
        "status": "archived_stress_grid" if any("rows" in e for e in entries) else "check_schema" if entries else "NOT_FOUND_use_--legacy",
        "note": (
            "Legacy figures are copied unchanged where shown. No numerical difference is "
            "calculated because samples and cash flow assumptions differ. six_month_reference rows in "
            "weekly.csv are a separate stylised comparator: six equal monthly principal "
            "payments, default before the first payment, LGD on 100% exposure."
        ),
        "files": entries,
    }


# ------------------------------------------------------------------------------ age


def age_diagnostic():
    path = CODE / "data" / "credit_risk_dataset.csv"
    require(path.is_file(), f"Age dataset not found: {path}")
    data = pd.read_csv(path)
    n_raw = len(data)

    prep = find_file("prep.py")
    lines = []
    if prep is not None:
        words = ("person_age", "person_emp_length", "drop_duplicates", "dropna", ".query(")
        for number, line in enumerate(prep.read_text(encoding="utf-8").splitlines(), 1):
            if any(word in line for word in words):
                lines.append(f"{number}: {line.strip()}")

    if DROP_DUPLICATES:
        data = data.drop_duplicates()
    n_deduplicated = len(data)
    # Missing employment length is kept; only implausible recorded values are removed.
    keep = data.person_age.le(AGE_MAX) & ~data.person_emp_length.gt(EMP_MAX)
    data = data.loc[keep]
    require(len(data) > 0, "No rows remain after the age filters.")
    require(data.loan_status.isin([0, 1]).all(), "loan_status must be 0 or 1.")

    labels = ["<25", "25-39", "40-59", "60+"]
    bracket = pd.cut(
        data.person_age, [-np.inf, 25, 40, 60, np.inf], right=False, labels=labels
    )
    rows = []
    for label in labels + ["All"]:
        outcome = data.loan_status if label == "All" else data.loan_status[bracket.eq(label)]
        n, events = len(outcome), int(outcome.sum())
        low, high = wilson(events, n)
        rows.append(
            {
                "age_bracket": label,
                "n": n,
                "share_of_sample": n / len(data),
                "defaults": events,
                "default_rate": events / n if n else np.nan,
                "wilson_95_low": low,
                "wilson_95_high": high,
                "fewer_than_10_defaults_or_nondefaults": min(events, n - events) < 10,
            }
        )
    table = pd.DataFrame(rows)
    groups = table[table.age_bracket.ne("All")]
    require(groups.n.sum() == len(data), "Age brackets do not cover the sample.")
    require(groups.defaults.sum() == data.loan_status.sum(), "Age defaults do not reconcile.")

    info = {
        "caution": (
            "Descriptive, unadjusted outcome rates in a separate public dataset. They do not "
            "assess fairness or support causal claims about age."
        ),
        "filter_status": "checked against prep.py for the supplied data",
        "filters_applied": {
            "person_age_max": AGE_MAX,
            "person_emp_length_max": EMP_MAX,
            "missing_emp_length": "kept",
            "drop_duplicates": DROP_DUPLICATES,
        },
        "prep_py": str(prep.relative_to(ROOT)) if prep is not None else None,
        "prep_py_relevant_lines": lines,
        "n_raw": n_raw,
        "n_removed_as_duplicates": n_raw - n_deduplicated,
        "n_removed_by_age_or_employment": n_deduplicated - len(data),
        "n_analysed": len(data),
        "n_under_18": int(data.person_age.lt(18).sum()),
    }
    return table, info


# ----------------------------------------------------------------------------- main


def clean(value):
    """Convert NumPy values and NaN to strict JSON types."""
    if isinstance(value, dict):
        return {str(key): clean(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(item) for item in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def main():
    parser = argparse.ArgumentParser(description="Hypothetical six-week BNPL stress simulation")
    parser.add_argument("--legacy", type=Path, help="legacy six-month results CSV (read only)")
    args = parser.parse_args()

    cache_path = ROOT / "work" / "cache.parquet"
    require(cache_path.is_file(), "Run this script from the THESIS_REVISED directory.")
    checks = formula_checks()
    legacy_paths = locate_legacy(args.legacy)
    legacy_hashes = {path: digest(path) for path in legacy_paths}

    cache = pd.read_parquet("work/cache.parquet").reset_index(drop=True)
    needed = {
        "loan_amnt", "default", "issue_month", "months_on_book", "data_cutoff_month",
        "total_pymnt", "int_rate", "annual_inc",
    }
    require(needed <= set(cache.columns), f"Cache lacks {sorted(needed - set(cache.columns))}.")
    require(cache["default"].isin([0, 1]).all(), "default must be 0 or 1.")
    require(cache["loan_amnt"].gt(0).all(), "Loan amounts must be positive.")

    positions, test_pd = load_test(cache)
    term, term_source = load_term(cache)
    early_proxy, mature_proxy, proxy_info = estimate_proxies(cache, term, positions)

    test_amount = cache["loan_amnt"].to_numpy(float)[positions]
    require((term[positions] == 36).all(), "Expected 36-month loans")
    small = test_amount <= MAX_LOAN
    require(small.any(), "The test set has no loans <= $5,000.")
    amount, model_pd = test_amount[small], test_pd[small]
    observed = cache["default"].to_numpy(float)[positions][small]

    scenarios = {"model_pd": model_pd}
    for name, level in (
        ("early_proxy", early_proxy),
        ("constant_1pct", 0.01),
        ("constant_3pct", 0.03),
        ("mature_proxy", mature_proxy),
    ):
        scenarios[name] = np.full(len(amount), level)

    weekly = simulate(amount, model_pd, scenarios)
    checks += table_checks(weekly, scenarios)
    age, age_info = age_diagnostic()
    checks.append("age brackets reconcile to sample and default totals")

    info = {
        "warning": (
            "All portfolio figures are hypothetical expected values under stated assumptions. "
            "They are NOT evidence of actual BNPL performance or profitability."
        ),
        "assumptions": {
            "instalments": "25% of principal at weeks 0, 2, 4 and 6",
            "interest": "simple, APR/26 per two weeks on remaining principal",
            "risk_contingent_apr": "min(15%, 0.6 * model PD), held fixed under PD stress",
            "default": "after the first payment, with no interest received",
            "lgd": LGD,
            "exposure_at_default": 0.75,
            "merchant_fees": FEES,
            "merchant_fee_treatment": "full fee kept, including on default",
            "excluded": "operating and funding costs, late fees, discounting, returns",
            "model_pd": "36-month instalment-loan PD applied unadjusted; not a BNPL PD",
            "return_on_requested_principal": "net dollars / principal of all requests",
        },
        "constant_pd_levels": {k: v[0] for k, v in scenarios.items() if k != "model_pd"},
        "proxies": proxy_info,
        "term_source": term_source,
        "test_portfolio": {
            "n_test": len(positions),
            "n_small": len(amount),
            "requested_principal_usd": amount.sum(),
            "mean_model_pd": model_pd.mean(),
            "observed_lendingclub_chargeoff_rate": observed.mean(),
            "terms": "all terms in the existing test set; no fitting on test data",
        },
        "legacy_six_month": describe_legacy(legacy_paths),
        "age": age_info,
        "checks_passed": checks,
    }

    RESULTS.mkdir(exist_ok=True)
    weekly.to_csv(RESULTS / "weekly.csv", index=False)
    age.to_csv(RESULTS / "age.csv", index=False)
    for path, before in legacy_hashes.items():
        require(digest(path) == before, f"Legacy file changed during the run: {path}")
    info["checks_passed"].append("legacy candidate files unchanged")
    with open(RESULTS / "weekly_info.json", "w", encoding="utf-8") as handle:
        json.dump(clean(info), handle, indent=2, allow_nan=False)

    print(f"Early proxy {early_proxy:.4%}, mature charge-off {mature_proxy:.4%} (not BNPL PDs).")
    print(f"Simulated {len(amount):,} test loans <= ${MAX_LOAN:,}. Results are hypothetical.")
    print(f"Passed {len(info['checks_passed'])} checks. Term source: {term_source}.")
    print(f"Legacy six-month output: {info['legacy_six_month']['status']}")
    for path in legacy_paths:
        print(f"  {path}")
    print(
        f"CHECK age filters: applied age <= {AGE_MAX}, employment <= {EMP_MAX}, "
        f"drop_duplicates={DROP_DUPLICATES}. Relevant prep.py lines:"
    )
    for line in age_info["prep_py_relevant_lines"] or ["none found"]:
        print(f"  {line}")


if __name__ == "__main__":
    main()
