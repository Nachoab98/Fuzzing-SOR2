#!/usr/bin/env bash
set -euo pipefail

budget_seconds=30
campaign_seeds=(1050000 1080000 1110000 1140000 1170000)

mkdir -p experiment/time_budget
for campaign_seed in "${campaign_seeds[@]}"; do
  python3 scripts/run_time_budget.py \
    --strategy b0 \
    --campaign-seed "$campaign_seed" \
    --budget-seconds "$budget_seconds"
  python3 scripts/run_time_budget.py \
    --strategy m1 \
    --campaign-seed "$campaign_seed" \
    --budget-seconds "$budget_seconds" \
    --candidate-batch 200 \
    --select-fraction 0.5 \
    --model models/training_campaign/random_forest.joblib
done

python3 scripts/summarize_time_budget.py
