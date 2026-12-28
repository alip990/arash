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
