import unittest

import numpy as np

from v2_profit import interest_pv, price_outcomes, takeup_pd


class CashFlowTest(unittest.TestCase):
    def test_discounted_interest_matches_monthly_schedule(self):
        principal, annual_rate, term, discount = 1200, 0.12, 12, 0.04
        payment = principal * 0.01 / (1 - 1.01 ** -term)
        balance, present_value = principal, 0
        for month in range(1, 6):
            interest = balance * 0.01
            present_value += interest / (1 + discount / 12) ** month
            balance -= payment - interest
        self.assertAlmostEqual(interest_pv(principal, annual_rate, term, 5, discount),
                               present_value)
        self.assertEqual(interest_pv(principal, 0, term, term, 0), 0)

    def test_single_mode_reproduces_legacy_outcomes(self):
        repaid, default = price_outcomes(100, 0.1, 36, 12, 0.6, 0, "single")
        self.assertAlmostEqual(repaid, 10)
        self.assertAlmostEqual(default, -60)

    def test_behavior_applies_at_contract_rate_and_caps_pd(self):
        acceptance, pd = takeup_pd(np.array([0.1, 0.9]), np.array([0.1, 0.3]),
                                   np.array([0.1, 0.1]), 25, 10)
        self.assertEqual(acceptance[0], 0.5)
        self.assertLess(acceptance[1], 0.5)
        np.testing.assert_array_equal(pd, [0.1, 0.99])


if __name__ == "__main__":
    unittest.main()
