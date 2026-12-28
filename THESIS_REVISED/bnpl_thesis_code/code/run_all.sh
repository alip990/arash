#!/usr/bin/env bash
# Reproduce all results of the thesis, from raw data to tables and figures.
#
# Before running, place the raw files in ../data (see data/README.md):
#   data/accepted_2007_to_2018Q4.csv   LendingClub accepted loans 2007-2018 (main dataset)
#   data/credit_risk_dataset.csv       Credit Risk Dataset (robustness dataset, included)
# data/lc_processed.parquet (the cleaned LendingClub data) is included, so steps 1-2
# run without the 1.6 GB raw file. Step 4 needs the raw file.
set -e
cd "$(dirname "$0")"

echo "== 1. Main dataset (LendingClub): descriptive statistics =="
python3 eda_lc.py

echo "== 2. Main dataset: Stage 1 model comparison and Stage 2 pricing + GA =="
PREP_MODULE=prep_lc python3 stage1_benchmark.py
python3 stage2_lc.py

echo "== 3. Robustness dataset (Credit Risk Dataset) =="
python3 eda.py
python3 stage1_benchmark.py
python3 stage2_dynamic.py

echo "== 4. Second version: profit measures and validity checks (needs raw CSV) =="
python3 run_v2.py

echo "Done. Outputs are in ../results and ../figures."
