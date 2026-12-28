"""Standalone checks of saved results. Run from THESIS_REVISED:

    python -m unittest work/test_alignment.py -v

Reads only files under results/: no raw data, model fitting or project imports.
"""
import csv
import json
import unittest
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'results'

# Experimental design (configuration, not numerical benchmarks).
RUNS = ('main', 'time')
BASE_RULES = ('S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'threshold', 'ceiling')
MATCHED_RULES = ('threshold_matched', 'ceiling_matched')
GRID_RULES = ('S3', 'S5', 'S6', 'threshold', 'ceiling')
BETAS = (0, 10, 25, 50)
GAMMAS = (0, 5, 10)
THETA = ['k', 'cap', 'disc', 'w', 'tau']
HURDLE = 0.03          # hurdle in the definition of sharpe3
MAX_GAP_BP = 100       # validation search constraint
MIN_APPROVAL = 0.20    # validation search constraint

RTOL = 1e-7
STATS = [
    'n', 'approval', 'takeup', 'principal', 'funded_share', 'expected',
    'weighted_pd', 'default', 'rate', 'gap_bp', 'surplus', 'roi', 'months',
    'mean_ret', 'sd', 'sharpe', 'sharpe3', 'index',
]
WEEKLY_KEYS = ['product', 'pricing', 'merchant_fee', 'pd_scenario']
WEEKLY_COLUMNS = WEEKLY_KEYS + [
    'policy', 'n_requested', 'n_approved', 'approval_rate',
    'requested_principal_usd', 'approved_principal_usd',
    'principal_weighted_pd_approved', 'mean_apr_approved',
    'expected_fee_usd', 'expected_interest_usd', 'expected_credit_loss_usd',
    'expected_net_usd', 'return_on_requested_principal',
    'return_on_approved_principal', 'breakeven_merchant_fee_zero_apr',
    'status', 'six_month_reference_return',
    'return_difference_vs_six_month_reference',
]


def read_csv(path):
    if not path.is_file():
        raise AssertionError(f'Missing result file: {path}')
    return pd.read_csv(path, float_precision='round_trip')


def find_weekly_files():
    """Locate weekly result files by schema, since the filename may vary."""
    found = []
    for path in sorted(RESULTS.rglob('*.csv')):
        with path.open(encoding='utf-8-sig', errors='replace', newline='') as f:
            header = next(csv.reader(f), [])
        if set(WEEKLY_COLUMNS) <= set(header):
            found.append(path)
    return found


class ResultCase(unittest.TestCase):
    def close(self, actual, expected, msg='', rtol=RTOL, atol=1e-10):
        np.testing.assert_allclose(
            np.asarray(actual, dtype=float), np.asarray(expected, dtype=float),
            rtol=rtol, atol=atol, err_msg=msg)

    def at_least(self, larger, smaller, msg=''):
        larger, smaller = float(larger), float(smaller)
        slack = RTOL * max(1.0, abs(larger), abs(smaller))
        self.assertGreaterEqual(larger + slack, smaller, msg)

    def in_unit_interval(self, values, msg=''):
        values = np.asarray(values, dtype=float)
        self.assertTrue(np.isfinite(values).all(), msg)
        self.assertTrue(
            ((values >= -1e-12) & (values <= 1 + 1e-12)).all(), msg)

    def check_stats(self, d):
        """Identities shared by the front, test and grid outputs."""
        self.assertFalse(d.empty)
        self.assertEqual(set(STATS) - set(d.columns), set())
        self.assertTrue(np.isfinite(d[STATS].to_numpy(float)).all(),
                        'Non-finite statistics')
        for c in ('approval', 'takeup', 'funded_share', 'weighted_pd',
                  'default'):
            self.in_unit_interval(d[c], c)
        for c in ('n', 'principal', 'rate', 'sd'):
            self.assertTrue((d[c] > 0).all(), c)
        for c in ('n', 'months'):
            self.close(d[c], d[c].round(), c + ' must be an integer')
        self.assertTrue((d.months >= 2).all())
        self.assertTrue((d.takeup <= d.approval + 1e-12).all())

        self.close(d.sharpe, d.mean_ret / d.sd, 'sharpe')
        self.close(d.sharpe3, (d.mean_ret - HURDLE) / d.sd, 'sharpe3')
        self.close(d['index'] * d.default, d.roi, 'index')

        # ROI is a weighted mean of the monthly returns, so its distance from
        # their simple mean is bounded by the sample standard deviation.
        bound = d.sd * (d.months - 1) / np.sqrt(d.months)
        self.assertTrue(
            ((d.roi - d.mean_ret).abs() <= bound * (1 + RTOL) + 1e-10).all(),
            'ROI is incompatible with the monthly returns')

    def check_common_denominators(self, d, msg=''):
        """Every policy must be evaluated on the same applicant pool."""
        pool = d.n / d.approval
        self.close(pool, np.full(len(d), pool.iloc[0]), msg + ' applicants')
        self.close(pool, pool.round(), msg + ' applicants not integer')
        requested = d.principal / d.funded_share
        self.close(requested, np.full(len(d), requested.iloc[0]),
                   msg + ' requested principal')


class TestValidationFront(ResultCase):
    @classmethod
    def setUpClass(cls):
        cls.front = read_csv(RESULTS / 'front.csv')
        path = RESULTS / 'selected.json'
        if not path.is_file():
            raise AssertionError(f'Missing result file: {path}')
        cls.opt = json.loads(path.read_text(encoding='utf-8'))

    def test_statistics_and_financial_identities(self):
        d = self.front
        self.check_stats(d)
        self.check_common_denominators(d, 'front')
        self.assertEqual(set(d.rule), {'S6'})
        self.close(d.takeup, d.approval, 'takeup')
        self.close(d.surplus, d.expected, 'validation surplus is expected')
        self.close(d.surplus, d.roi * d.principal, 'surplus = roi * principal')

    def test_search_constraints(self):
        d = self.front
        self.assertGreaterEqual(len(d), 5)
        self.assertLessEqual(d.gap_bp.abs().max(), MAX_GAP_BP + 1e-6)
        self.assertGreaterEqual(d.approval.min(), MIN_APPROVAL - 1e-12)
        self.assertTrue(np.isfinite(d[THETA].to_numpy(float)).all())
        self.assertTrue((d.weighted_pd <= d.tau + 1e-12).all())
        self.assertTrue((d.default <= d.tau + 1e-12).all())

    def test_front_is_ordered_and_non_dominated(self):
        for c in ('weighted_pd', 'expected'):
            with self.subTest(column=c):
                x = self.front[c].to_numpy(float)
                # Allow only for floating-point summation order.
                slack = 1e-10 * max(1.0, np.abs(x).max())
                self.assertTrue((np.diff(x) >= -slack).all())

    def test_selected_metadata(self):
        opt = self.opt
        self.assertEqual(
            {'theta', 'selected', 'cuts', 's2_limit', 'feasible_distinct',
             'seed'} - set(opt), set())
        self.assertEqual(len(opt['theta']), len(THETA))
        self.assertEqual(len(opt['cuts']), 2)
        self.assertTrue(np.isfinite(opt['theta'] + opt['cuts']).all())
        self.assertLess(opt['cuts'][0], opt['cuts'][1])
        self.in_unit_interval([opt['s2_limit']], 's2_limit')
        self.assertIsInstance(opt['seed'], int)
        self.assertGreaterEqual(opt['feasible_distinct'], len(self.front))

    def test_selected_policy_is_best_within_risk_limit(self):
        d, opt = self.front, self.opt
        flags = d.selected.astype(str).str.strip().str.lower()
        self.assertTrue(flags.isin(['true', 'false']).all())
        chosen = np.flatnonzero(flags.eq('true'))
        self.assertEqual(chosen.tolist(), [opt['selected']])
        row = d.iloc[chosen[0]]
        self.close(row[THETA], opt['theta'], 'selected theta', rtol=1e-12)
        self.assertLessEqual(row.weighted_pd, opt['s2_limit'] + 1e-12)
        eligible = d[d.weighted_pd <= opt['s2_limit']]
        self.assertFalse(eligible.empty)
        self.at_least(row.expected, eligible.expected.max(),
                      'A better eligible policy exists')


class TestPolicyControls(ResultCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_csv(RESULTS / 's6_test.csv')
        cls.opt = json.loads(
            (RESULTS / 'selected.json').read_text(encoding='utf-8'))

    def runs(self):
        for run in RUNS:
            with self.subTest(run=run):
                yield run, self.data[self.data.run == run].set_index('rule')

    def test_complete_unique_design(self):
        keys = list(zip(self.data.run, self.data.rule))
        self.assertEqual(len(keys), len(set(keys)), 'Duplicate policy rows')
        self.assertEqual(set(keys),
                         set(product(RUNS, BASE_RULES + MATCHED_RULES)))

    def test_statistics_and_financial_identities(self):
        d = self.data
        self.check_stats(d)
        self.close(d.takeup, d.approval, 'takeup')
        self.close(d.surplus, d.roi * d.principal, 'surplus = roi * principal')

    def test_common_applicant_pool(self):
        for run, d in self.runs():
            self.check_common_denominators(d, run)
            self.close(d.loc['S1', 'approval'], 1, 'S1 approves everyone')
            for c in ('n', 'principal', 'months'):
                self.assertTrue(
                    (d[c] <= d.loc['S1', c] * (1 + RTOL)).all(), c)

    def test_matched_controls_use_s6_approvals(self):
        same = ['n', 'approval', 'takeup', 'principal', 'funded_share',
                'weighted_pd', 'default', 'months']
        for run, d in self.runs():
            for rule in MATCHED_RULES:
                self.close(d.loc[rule, same], d.loc['S6', same],
                           f'{run} {rule}')

    def test_expected_surplus_dominance(self):
        for run, d in self.runs():
            e = d.expected
            # At contract rates, S3 keeps exactly the positive-EV loans.
            for rule in ('S1', 'S2', 'threshold', 'threshold_matched'):
                self.at_least(e['S3'], e[rule], f'{run}: S3 vs {rule}')
            # Each control keeps every positive-EV loan under the same tau.
            for rule in ('threshold', 'ceiling'):
                self.at_least(e[rule], e[rule + '_matched'], f'{run}: {rule}')
            for rule in ('S3', 'S4', 'S5', 'S6', 'threshold', 'ceiling'):
                self.assertGreater(e[rule], 0, f'{run}: {rule}')
            self.assertLessEqual(d.loc['threshold', 'n'], d.loc['S3', 'n'])

    def test_risk_cutoff_and_ceiling_rates(self):
        tau = self.opt['theta'][-1]
        for run, d in self.runs():
            for rule in ('S6', 'threshold', 'ceiling') + MATCHED_RULES:
                self.assertLessEqual(d.loc[rule, 'weighted_pd'], tau + 1e-12,
                                     f'{run} {rule}')
            for rule in ('ceiling', 'ceiling_matched'):
                self.assertGreaterEqual(d.loc[rule, 'rate'], 0.06 - 1e-12)
                self.assertLessEqual(d.loc[rule, 'rate'], 0.30 + 1e-12)

    def test_agreement_with_original_policy_results(self):
        mapping = {'n': 'n', 'surplus': 'simulated',
                   'expected': 'expected', 'roi': 'ratio'}
        for run, d in self.runs():
            old = read_csv(RESULTS / f'{run}_policies.csv')
            self.assertTrue(old.strategy.is_unique)
            old = old.set_index('strategy')
            shared = [r for r in BASE_RULES if r in old.index]
            self.assertTrue(shared, f'{run}: no policies to reconcile')
            for new_col, old_col in mapping.items():
                self.close(d.loc[shared, new_col], old.loc[shared, old_col],
                           f'{run} {new_col}')


class TestBehaviourGrid(ResultCase):
    @classmethod
    def setUpClass(cls):
        cls.grid = read_csv(RESULTS / 's6_grid.csv')
        cls.test = read_csv(RESULTS / 's6_test.csv').set_index(['run', 'rule'])
        cls.opt = json.loads(
            (RESULTS / 'selected.json').read_text(encoding='utf-8'))

    def test_complete_unique_grid(self):
        g = self.grid
        keys = list(zip(g.run, g.rule, g.beta, g.gamma))
        self.assertEqual(len(keys), len(set(keys)), 'Duplicate grid cells')
        self.assertEqual(set(keys), set(product(RUNS, GRID_RULES, BETAS,
                                                GAMMAS)))

    def test_statistics_and_financial_identities(self):
        g = self.grid
        self.check_stats(g)
        self.close(g.surplus, g.expected, 'grid surplus is expected')
        self.assertTrue((g.expected > 0).all(), 'Only positive-EV loans kept')
        # ROI uses principal actually taken up, not all approved principal.
        taken = g.surplus / g.roi
        self.assertTrue((taken > 0).all())
        self.assertTrue((taken <= g.principal * (1 + RTOL)).all())
        for run, d in g.groupby('run'):
            with self.subTest(run=run):
                self.check_common_denominators(d, run)

    def test_zero_beta_means_half_takeup(self):
        g = self.grid[self.grid.beta == 0]
        self.assertFalse(g.empty)
        self.close(g.takeup, 0.5 * g.approval, 'takeup')
        self.close(g.surplus, 0.5 * g.roi * g.principal, 'surplus')

    def test_beta_does_not_change_approvals_or_prices(self):
        fixed = ['n', 'approval', 'principal', 'funded_share', 'rate',
                 'gap_bp']
        for key, d in self.grid.groupby(['run', 'rule', 'gamma']):
            with self.subTest(cell=key):
                base = np.tile(d[fixed].iloc[0].to_numpy(float), (len(d), 1))
                self.close(d[fixed], base, str(key), atol=1e-6)

    def test_contract_rate_policies_are_invariant(self):
        # S3 and threshold keep the contract rate, so the rate change is zero.
        for rule in ('S3', 'threshold'):
            for run in RUNS:
                with self.subTest(run=run, rule=rule):
                    g = self.grid
                    d = g[(g.run == run) & (g.rule == rule)]
                    self.assertFalse(d.empty)
                    base = np.tile(d[STATS].iloc[0].to_numpy(float),
                                   (len(d), 1))
                    self.close(d[STATS], base, f'{run} {rule}', atol=1e-6)

    def test_baseline_matches_policy_results(self):
        g = self.grid[self.grid.gamma == 0]
        fixed = ['n', 'approval', 'principal', 'funded_share', 'rate',
                 'gap_bp']
        for _, row in g.iterrows():
            with self.subTest(run=row.run, rule=row['rule'], beta=row.beta):
                ref = self.test.loc[(row.run, row['rule'])]
                self.close(row[fixed], ref[fixed], 'approvals', atol=1e-6)
                if row.beta == 0:
                    self.close(row.expected, 0.5 * ref.expected, 'expected')
                    self.close(row.roi, ref.expected / ref.principal, 'roi')
                    self.close(row.weighted_pd, ref.weighted_pd, 'PD')

    def test_risk_cutoff_after_behavioural_adjustment(self):
        g = self.grid[self.grid.rule.isin(['S6', 'threshold', 'ceiling'])]
        tau = self.opt['theta'][-1]
        for c in ('weighted_pd', 'default'):
            self.assertTrue((g[c] <= tau + 1e-12).all(), c)


class TestWeeklyResults(ResultCase):
    @classmethod
    def setUpClass(cls):
        paths = find_weekly_files()
        if not paths:
            raise AssertionError(
                f'No CSV under {RESULTS} has the weekly result columns')
        cls.tables = [(p.relative_to(ROOT).as_posix(), read_csv(p))
                      for p in paths]

    def each(self):
        for name, d in self.tables:
            with self.subTest(file=name):
                self.assertFalse(d.empty)
                yield d

    def money(self, actual, expected, scale, msg):
        """Compare money with a tolerance relative to gross flows."""
        error = np.abs(np.asarray(actual, float) - np.asarray(expected, float))
        limit = 1e-8 * np.maximum(1.0, np.asarray(scale, float))
        self.assertTrue((error <= limit).all(), msg)

    def test_unique_scenarios_and_domains(self):
        for d in self.each():
            self.assertFalse(d.duplicated(WEEKLY_KEYS + ['policy']).any())
            self.assertTrue((d.n_requested > 0).all())
            self.assertTrue(d.n_approved.between(0, d.n_requested).all())
            self.assertTrue((d.requested_principal_usd > 0).all())
            self.assertTrue((d.approved_principal_usd >= 0).all())
            self.assertTrue((d.approved_principal_usd
                             <= d.requested_principal_usd * (1 + RTOL)).all())
            for c in ('merchant_fee', 'expected_fee_usd',
                      'expected_interest_usd', 'expected_credit_loss_usd'):
                self.assertTrue((d[c] >= 0).all(), c)
            active = d[d.n_approved > 0]
            self.in_unit_interval(active.principal_weighted_pd_approved, 'PD')
            self.assertTrue((active.mean_apr_approved >= 0).all())
            six_week = d['product'].astype(str).str.startswith('six_week')
            self.assertTrue(six_week.any(), 'No six-week product rows')
            self.assertEqual(set(d.loc[six_week, 'status']),
                             {'hypothetical_simulation'})

    def test_accounting_identities(self):
        for d in self.each():
            fee, interest = d.expected_fee_usd, d.expected_interest_usd
            loss, net = d.expected_credit_loss_usd, d.expected_net_usd
            self.close(d.approval_rate, d.n_approved / d.n_requested,
                       'approval rate')
            self.money(fee, d.merchant_fee * d.approved_principal_usd,
                       d.approved_principal_usd, 'merchant fee')
            self.money(net, fee + interest - loss, fee + interest + loss,
                       'net = fee + interest - loss')
            self.close(d.return_on_requested_principal,
                       net / d.requested_principal_usd, 'requested return')
            a = d[d.approved_principal_usd > 0]
            self.close(a.return_on_approved_principal,
                       a.expected_net_usd / a.approved_principal_usd,
                       'approved return')

    def test_zero_approval_rows_have_no_flows(self):
        for d in self.each():
            empty = d[d.n_approved == 0]
            for c in ('approved_principal_usd', 'expected_fee_usd',
                      'expected_interest_usd', 'expected_credit_loss_usd',
                      'expected_net_usd'):
                self.close(empty[c], np.zeros(len(empty)), c)

    def test_credit_loss_bounds(self):
        for d in self.each():
            slack = 1 + RTOL
            self.assertTrue((d.expected_credit_loss_usd
                             <= d.approved_principal_usd * slack).all())
            m = d[(d.pd_scenario == 'model_pd') & (d.n_approved > 0)]
            self.assertTrue((m.expected_credit_loss_usd
                             <= m.principal_weighted_pd_approved
                             * m.approved_principal_usd * slack).all())

    def test_zero_apr_and_breakeven_fee(self):
        for d in self.each():
            z = d[(d.pricing == 'zero_apr') & (d.n_approved > 0)]
            self.assertFalse(z.empty, 'No zero-APR rows')
            zeros = np.zeros(len(z))
            self.close(z.mean_apr_approved, zeros, 'APR')
            self.close(z.expected_interest_usd, zeros, 'interest')
            self.close(z.breakeven_merchant_fee_zero_apr,
                       z.expected_credit_loss_usd / z.approved_principal_usd,
                       'break-even fee')
            self.close(z.return_on_approved_principal,
                       z.merchant_fee - z.breakeven_merchant_fee_zero_apr,
                       'margin over break-even fee')

    def test_six_month_reference_difference(self):
        for d in self.each():
            r = d[d.six_month_reference_return.notna()]
            self.assertFalse(r.empty, 'No six-month reference values')
            self.close(r.return_difference_vs_six_month_reference,
                       r.return_on_requested_principal
                       - r.six_month_reference_return, 'reference difference')

    def test_policy_controls(self):
        for d in self.each():
            everyone = d[d.policy == 'approve_all']
            self.assertFalse(everyone.empty, 'No approve_all control')
            self.close(everyone.n_approved, everyone.n_requested, 'count')
            self.close(everyone.approved_principal_usd,
                       everyone.requested_principal_usd, 'principal')

            positive = d[d.policy == 'positive_ev_scenario_pd']
            self.assertFalse(positive.empty, 'No positive-EV policy')
            pairs = positive.merge(everyone, on=WEEKLY_KEYS, how='left',
                                   suffixes=('', '_all'), validate='one_to_one')
            self.assertTrue(pairs.n_requested_all.notna().all(),
                            'Positive-EV row without approve_all control')
            self.close(pairs.n_requested, pairs.n_requested_all, 'applicants')
            self.close(pairs.requested_principal_usd,
                       pairs.requested_principal_usd_all, 'requested')
            slack = 1e-8 * pairs.requested_principal_usd
            self.assertTrue((pairs.expected_net_usd >= -slack).all())
            self.assertTrue((pairs.expected_net_usd + slack
                             >= pairs.expected_net_usd_all).all(),
                            'Selection is worse than approving everyone')


if __name__ == '__main__':
    unittest.main()
