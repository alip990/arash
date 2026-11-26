#!/usr/bin/env bash
# Reproduce every artifact of the thesis end-to-end.
# Prereq: data/accepted_2007_to_2018Q4.csv (LendingClub, HF CC0 mirror) +
#         data/credit_risk_dataset.csv (robustness set).
set -e
cd "$(dirname "$0")"

echo "== PRIMARY (LendingClub) =="
python3 eda_lc.py
PREP_MODULE=prep_lc python3 stage1_benchmark.py
python3 stage2_lc.py

echo "== ROBUSTNESS (credit_risk_dataset) =="
python3 eda.py
python3 stage1_benchmark.py
python3 stage2_dynamic.py

echo "== THESIS DOCUMENT =="
python3 build_thesis.py
echo "All artifacts regenerated: ../results ../figures ../docs"
