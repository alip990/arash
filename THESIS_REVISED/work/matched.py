"""Check A: rankings compared at equal volume on the (already used) test splits.

Exploratory. Contract rates and observed cash, total_pymnt - funded_amnt.
Loans are ranked by calibrated PD, sub_grade or int_rate, lowest first, with ties
in random order. Three volumes: the S2 loan count, the S2 funded principal and a
budget of 70% of requested principal. For the last two, loans are taken in rank
order up to the last one at which cumulative funded principal is within target.
Reads saved splits and probabilities only. Run from THESIS_REVISED.
"""
import numpy as np, pandas as pd

TIE_SEEDS = list(range(20))
CI_TIE_SEED = 0
BOOT_SEED = 7      # the seed used for the intervals in policy.py
RESAMPLES = 1000
BUDGET = .70
METRICS = ['n', 'principal', 'default', 'surplus', 'surplus_per_dollar']


def load(run):
    d = pd.read_parquet('work/cache.parquet')
    t = d.iloc[np.load(f'work/{run}test.npy')]
    A = t.funded_amnt.to_numpy(float)
    b = dict(a=A, y=t.default.to_numpy(), cash=t.total_pymnt.to_numpy(float) - A,
             s2=t.grade.isin(list('ABC')).to_numpy(), requested=t.loan_amnt.sum(),
             month=t.issue_month.to_numpy(), grade=t.grade.to_numpy(), fico=t.fico.to_numpy(float),
             scores=dict(model=np.load(f'work/{run}chosentest.npy'),
                         sub_grade=np.unique(t.sub_grade.to_numpy(str), return_inverse=True)[1].astype(float),
                         int_rate=t.int_rate.to_numpy(float)))
    assert all(np.isfinite(s).all() and len(s) == len(t) for s in b['scores'].values())
    return b


def order(score, seed):
    return np.lexsort((np.random.default_rng(seed).random(len(score)), score))


def take(b, ranked, rule, target):
    m = int(target) if rule == 'count' else np.searchsorted(np.cumsum(b['a'][ranked]), target, side='right')
    keep = np.zeros(len(ranked), bool)
    keep[ranked[:m]] = True
    return keep


def book(b, keep):
    total, cash = b['a'][keep].sum(), b['cash'][keep].sum()
    return dict(zip(METRICS, [int(keep.sum()), total, b['y'][keep].mean(), cash, cash / total]))


def boot(x):
    rng = np.random.RandomState(BOOT_SEED)
    return np.percentile([rng.choice(x, len(x)).sum() for _ in range(RESAMPLES)], [2.5, 97.5])


def main():
    rows, cis = [], []
    for run in ['main', 'time']:
        b = load(run)
        old = pd.read_csv(f'results/{run}_policies.csv').set_index('strategy')
        # S3 is the saved rule: expected surplus above zero at the contract rate.
        from front import get, decision
        f = get(run, 'test')
        for rule in ['S1', 'S2', 'S3']:
            s = book(b, decision(f, rule)[0])
            for new, was in [('n', 'n'), ('principal', 'funded'), ('default', 'default'), ('surplus', 'observed')]:
                np.testing.assert_allclose(s[new], old.loc[rule, was], rtol=1e-9)
            rows.append(dict(run=run, comparison='reference', ranking=rule, target=np.nan, seeds=0,
                             **{f'{k}_{x}': v for k, v in s.items() for x in ('mean', 'min', 'max')}))
        s2 = book(b, b['s2'])
        targets = [('count', s2['n'])]
        if run == 'main':
            assert s2['n'] == 83380 and round(b['cash'].sum() / 1e6, 2) == 104. and round(s2['surplus'] / 1e6, 2) == 88.57
            targets += [('principal', s2['principal']), ('budget70', BUDGET * b['requested'])]
        for rule, target in targets:
            for name, score in b['scores'].items():
                reps = pd.DataFrame([book(b, take(b, order(score, s), rule, target)) for s in TIE_SEEDS])
                agg = {f'{k}_{x}': getattr(reps[k], x)() for k in METRICS for x in ('mean', 'min', 'max')}
                rows.append(dict(run=run, comparison=rule, ranking=name, target=target, seeds=len(TIE_SEEDS), **agg))
        keep = take(b, order(b['scores']['model'], CI_TIE_SEED), 'count', s2['n'])
        diff = b['cash'] * (keep.astype(float) - b['s2'])
        months = pd.Series(diff).groupby(b['month']).sum().to_numpy()
        for unit, x in [('loan', diff), ('issue_month', months)]:
            lo, hi = boot(x)
            cis.append(dict(run=run, comparison='count', a='model', b='S2', unit=unit, units=len(x), diff=diff.sum(),
                            lo=lo, hi=hi, resamples=RESAMPLES, tie_seed=CI_TIE_SEED, bootstrap_seed=BOOT_SEED,
                            only_model=int((keep & ~b['s2']).sum()), only_s2=int((b['s2'] & ~keep).sum())))
    pd.DataFrame(rows).to_csv('results/matched.csv', index=False)
    pd.DataFrame(cis).to_csv('results/matched_ci.csv', index=False)
    show = pd.DataFrame(rows)
    print(show[['run', 'comparison', 'ranking', 'n_mean', 'principal_mean', 'default_mean', 'surplus_mean', 'surplus_min', 'surplus_max', 'surplus_per_dollar_mean']].to_string())
    print(pd.DataFrame(cis).to_string())


if __name__ == '__main__':
    main()
