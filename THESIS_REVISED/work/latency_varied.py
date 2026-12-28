"""Check D: time decide() on 1,000 different validation loans.

latency.json repeats one synthetic example. Here every request is a different
loan. Requests are built before timing starts; no loan data is written out.
Run alone, from THESIS_REVISED, after work/decision.py has built the artifact.
"""
import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd

import decision as service

SEED, WARMUP, REQUESTS = 2026, 50, 1000


def main():
    chosen = np.random.default_rng(SEED).choice(len(np.load('work/mainval.npy')), WARMUP + REQUESTS, replace=False)
    t = pd.read_parquet('work/cache.parquet').iloc[np.load('work/mainval.npy')[chosen]].copy()
    saved = np.load('work/mainchosenval.npy')[chosen]
    # The cache holds filled values; the model was trained with these set to missing.
    for name in sorted(service.NULLABLE):
        t[name] = t[name].astype(float).mask(t['missing_' + name])
    requests = service._applications(t)
    distinct = len({json.dumps(x, sort_keys=True) for x in requests[WARMUP:]})
    assert distinct == REQUESTS
    service._load()
    for x in requests[:WARMUP]:
        service.decide(x)
    elapsed, answers = np.empty(REQUESTS), []
    for i, x in enumerate(requests[WARMUP:]):
        start = time.perf_counter_ns()
        answer = service.decide(x)
        elapsed[i] = (time.perf_counter_ns() - start) / 1e6
        answers.append(answer)
    error = float(np.abs(np.array([a['probability_default'] for a in answers]) - saved[WARMUP:]).max())
    assert error <= service.PROBABILITY_ATOL
    # Same machine state, repeated example, to separate input variety from machine noise.
    repeated = service.benchmark(json.loads(Path('work/example.json').read_text()), REQUESTS, WARMUP)
    report = dict(
        latency=dict(requests=REQUESTS, distinct_requests=distinct, warmup_requests=WARMUP,
                     median_ms=float(np.median(elapsed)), p95_ms=float(np.percentile(elapsed, 95)), max_ms=float(elapsed.max()),
                     scope='different validation loans, sequential, in process; includes validation, excludes artifact loading, JSON parsing and network'),
        same_session_repeated_example={k: repeated[k] for k in ('requests', 'median_ms', 'p95_ms')},
        threads=dict(prediction_thread_count=1, **{k: os.environ.get(k) for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS')}),
        load_average_1min=os.getloadavg()[0], hardware=service._hardware(), versions=service._versions(), sample_seed=SEED,
        max_abs_probability_difference=error, approved=sum(a['approved'] for a in answers),
        requests_with_imputation=sum(bool(a['imputed_fields']) for a in answers), policy_note=service.POLICY_NOTE)
    service._write_json(Path('results/latency_varied.json'), report)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
