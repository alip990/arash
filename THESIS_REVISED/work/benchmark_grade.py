"""Check B: does the calibrated model rank risk better than LendingClub's grades?

Exploratory: both test splits were used before. Higher score means riskier, so
FICO is negated. The interval resamples loans, using the same draw for both AUCs.
The model takes grade as an input. Run from THESIS_REVISED.
"""
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score, average_precision_score
from matched import load, RESAMPLES

SEED = 7


def auc(pos, neg):
    """AUC from counts of defaults and non-defaults at each ascending score level."""
    below = np.cumsum(neg) - neg
    return (pos * (below + neg / 2)).sum() / (pos.sum() * neg.sum())


def main():
    rows = []
    for run in ['main', 'time']:
        b = load(run); y = b['y']; n = len(y)
        saved = pd.read_csv(f'results/{run}_models.csv').query("tag=='chosen' and split=='test'").iloc[0]
        scores = dict(model=b['scores']['model'], sub_grade=b['scores']['sub_grade'],
                      grade=np.unique(b['grade'], return_inverse=True)[1], int_rate=b['scores']['int_rate'], fico=-b['fico'])
        level = {k: np.unique(scores[k], return_inverse=True)[1] for k in ['model', 'sub_grade']}
        size = {k: v.max() + 1 for k, v in level.items()}

        def both(i):
            out = []
            for k in ['model', 'sub_grade']:
                c, z = level[k][i], y[i]
                pos = np.bincount(c, z, size[k])
                out.append(auc(pos, np.bincount(c, minlength=size[k]) - pos))
            return out[0] - out[1]
        rng = np.random.RandomState(SEED)
        lo, hi = np.percentile([both(rng.randint(0, n, n)) for _ in range(RESAMPLES)], [2.5, 97.5])
        table = {k: (roc_auc_score(y, s), average_precision_score(y, s)) for k, s in scores.items()}
        np.testing.assert_allclose(table['model'], [saved.auc, saved.ap], rtol=1e-9)
        delta = table['model'][0] - table['sub_grade'][0]
        np.testing.assert_allclose(both(np.arange(n)), delta, atol=1e-12)
        for k, (a, p) in table.items():
            extra = dict(auc_minus_sub_grade=delta, lo=lo, hi=hi, resamples=RESAMPLES, bootstrap_seed=SEED) if k == 'model' else {}
            rows.append(dict(run=run, score=k, learner=saved.model if k == 'model' else '', n=n, default=y.mean(), auc=a, ap=p, **extra))
    out = pd.DataFrame(rows)
    out.to_csv('results/benchmark_grade.csv', index=False)
    print(out.to_string())


if __name__ == '__main__':
    main()
