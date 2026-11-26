"""Cash-flow and behavioral assumptions for thesis v2."""
import numpy as np
from scipy.special import expit


def interest_pv(principal, annual_rate, term, months, discount=0.0):
    """Present value of interest in the first months of an amortizing loan."""
    q = np.asarray(annual_rate, dtype=float) / 12
    c = discount / 12
    n = np.minimum(months, term)
    growth = np.log1p(q)
    discount_growth = np.log1p(c)
    denominator = -np.expm1(-term * growth)
    payment = np.divide(principal * q, denominator,
                        out=np.broadcast_to(np.asarray(principal) / term,
                                            np.broadcast(principal, q, term).shape).copy(),
                        where=denominator != 0)
    discount_sum = -np.expm1(-n * discount_growth) / c if c else n
    step = growth - discount_growth
    step_denominator = np.expm1(step)
    balance_sum = np.divide(np.expm1(n * step), step_denominator,
                            out=np.broadcast_to(np.asarray(n, dtype=float),
                                                np.broadcast(n, step).shape).copy(),
                            where=step_denominator != 0) / (1 + c)
    return np.where(q == 0, 0, payment * discount_sum - (payment - principal * q) * balance_sum)


def price_outcomes(principal, rate, term, default_month, lgd, discount, mode):
    """Return conditional profit in the repaid and default states."""
    if mode == "single":
        return principal * rate, -principal * lgd
    repaid = interest_pv(principal, rate, term, term, discount)
    before_default = interest_pv(principal, rate, term, default_month, discount)
    loss = principal * lgd / (1 + discount / 12) ** default_month
    return repaid, before_default - loss


def takeup_pd(pd, rate, contract, beta, gamma):
    rate_change = rate - contract
    return expit(-beta * rate_change), np.minimum(0.99, pd * np.exp(gamma * rate_change))
