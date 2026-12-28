set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
python3 work/prepare.py >work/prep.log
python3 work/legacy.py >results/legacy.txt
python3 work/models.py >work/models.log
python3 work/policy.py >work/policy.log
python3 work/scenarios.py >results/scenarios.log
python3 work/bridge.py >results/bridge.txt
python3 work/graphics.py
(cd bnpl_thesis_code/code && python3 -m unittest test_v2_profit)
python3 work/stability.py >work/stable.log
python3 work/mlp.py
python3 work/front.py >work/front.log
python3 work/evaluate_s6.py
python3 work/robustness.py >work/robustness.log
python3 work/weekly.py --legacy results/short.csv >work/weekly.log
python3 work/decision.py >work/decision.log
python3 work/matched.py
python3 work/benchmark_grade.py
python3 work/gap_limits.py
python3 work/latency_varied.py
python3 work/test_alignment.py
