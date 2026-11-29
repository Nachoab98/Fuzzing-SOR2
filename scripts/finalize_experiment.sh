#!/usr/bin/env bash
set -euo pipefail

python3 scripts/summarize_comparison.py

for seed in 702000 704000 706000 708000 710000; do
  python3 scripts/coverage.py \
    --payload-csv "experiment/radamsa_baseline/campaign_${seed}.csv" \
    --name "b0_${seed}"
  python3 scripts/coverage.py \
    --payload-csv "experiment/ml_prioritization/campaign_${seed}.csv" \
    --name "m1_${seed}"
done

python3 scripts/summarize_coverage.py
