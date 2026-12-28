"""Check C: how the income-group rate gap limit shapes the S6 search.

Validation data only; S6 and results/selected.json are not changed. This repeats
search() of front.py with the limit as an argument: same objective, bounds, 20%
approval floor, NSGA-II settings, seed 2026 and selection rule. front.py is left
as it is, and the 100 bp run must reproduce its saved output exactly.

PD is a step function, so limits are rarely met exactly. A limit is called
blocking when moving the chosen default cutoff to the next validation PD level,
everything else unchanged, breaks it. Run from THESIS_REVISED.
"""
from front import *

LIMITS = [50, 100, 150, 200, None]
NAMES = ['k', 'cap', 'disc', 'w', 'tau']
FLOOR = .2


def limited(limit, seed=2026):
    b = get('main', 'val')
    b['cuts'] = np.quantile(b['inc'], [.2, .8]).tolist()
    target = stats(b, 'S2')['weighted_pd']
    random.seed(seed)
    creator.create('ReturnRisk', base.Fitness, weights=(1., -1.))
    creator.create('Rates', list, fitness=creator.ReturnRisk)
    tool = base.Toolbox()
    low, high = map(list, zip(*v.BOUNDS))
    tool.register('individual', lambda: creator.Rates([random.uniform(x, y) for x, y in v.BOUNDS]))
    tool.register('population', tools.initRepeat, list, tool.individual)
    store = {}

    def score(x):
        if tuple(x) in store: return store[tuple(x)]
        k, z, e, p, u = decision(b, 'S6', x)
        viol = max(0, FLOOR - k.mean())
        if limit is not None: viol += max(0, abs(gap(b, z, k)) / limit - 1)
        if viol: return -1e9 * (1 + viol), 1 + viol
        w = b['a'] * k
        store[tuple(x)] = e[k].sum(), (p * w).sum() / w.sum()
        return store[tuple(x)]
    tool.register('evaluate', score)
    tool.register('mate', tools.cxSimulatedBinaryBounded, eta=15, low=low, up=high)
    tool.register('mutate', tools.mutPolynomialBounded, eta=12, low=low, up=high, indpb=.4)
    tool.register('select', tools.selNSGA2)
    algorithms.eaMuPlusLambda(tool.population(n=100), tool, mu=100, lambda_=100, cxpb=.7, mutpb=.3, ngen=60, verbose=False)
    best = -np.inf; pts = []
    for x, (profit, risk) in sorted(store.items(), key=lambda kv: (kv[1][1], -kv[1][0])):
        if profit <= best: continue
        best = profit
        pts.append({**stats(b, 'S6', x), **dict(zip(NAMES, x))})
    label = 'none' if limit is None else str(limit)
    front = pd.DataFrame(pts)
    ok = front[front.weighted_pd <= target] if len(front) else front
    if not len(ok): return dict(limit_bp=label, seed=seed, front_points=len(front), feasible_distinct=len(store), s2_risk_ceiling=target, status='no feasible choice')
    assert front.approval.min() >= FLOOR and (limit is None or front.gap_bp.abs().max() <= limit)
    c = ok.sort_values(['expected', 'weighted_pd'], ascending=[False, True]).iloc[0]
    theta = [float(c[n]) for n in NAMES]
    if limit == 100:
        opt = json.loads(Path('results/selected.json').read_text())
        saved = pd.read_csv('results/front.csv')
        assert (theta, int(c.name), b['cuts'], target, len(store), seed, len(front)) == \
            (opt['theta'], opt['selected'], opt['cuts'], opt['s2_limit'], opt['feasible_distinct'], opt['seed'], len(saved)), 'S6 not reproduced'
        np.testing.assert_allclose(front[['expected', 'weighted_pd', 'gap_bp']], saved[['expected', 'weighted_pd', 'gap_bp']], rtol=1e-9)
    levels = np.unique(b['p']); up = levels[levels > theta[4]]
    nxt = stats(b, 'S6', theta[:4] + [float(up[0])]) if len(up) else None
    blocks = []
    if nxt:
        if limit is not None and abs(nxt['gap_bp']) > limit: blocks.append('gap')
        if nxt['weighted_pd'] > target: blocks.append('s2_risk_ceiling')
    at = [f'{n}_{side}' for n, x, lo, hi in zip(NAMES, theta, low, high) for side, z in [('min', lo), ('max', hi)] if abs(x - z) <= .001 * (hi - lo)]
    return dict(limit_bp=label, seed=seed, status='ok', front_points=len(front), feasible_distinct=len(store), **dict(zip(NAMES, theta)),
                approval=c.approval, weighted_pd=c.weighted_pd, expected=c.expected, principal=c.principal, rate=c.rate, gap_bp=c.gap_bp,
                s2_risk_ceiling=target, approval_slack=c.approval - FLOOR, risk_slack=target - c.weighted_pd,
                gap_slack_bp=np.nan if limit is None else limit - abs(c.gap_bp),
                next_tau=up[0] if len(up) else np.nan, next_gap_bp=nxt['gap_bp'] if nxt else np.nan,
                next_weighted_pd=nxt['weighted_pd'] if nxt else np.nan, next_expected=nxt['expected'] if nxt else np.nan,
                blocking='+'.join(blocks) or 'none', at_bounds='+'.join(at) or 'none')


if __name__ == '__main__':
    from multiprocessing import Pool
    with Pool(2, maxtasksperchild=1) as pool:
        out = pd.DataFrame(pool.map(limited, LIMITS, chunksize=1))
    out.to_csv('results/gap_limits.csv', index=False)
    print(out.T.to_string())
