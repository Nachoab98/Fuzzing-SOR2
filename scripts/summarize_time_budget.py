#!/usr/bin/env python3
import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "experiment" / "time_budget"
FINAL_SEEDS = [1050000, 1080000, 1110000, 1140000, 1170000]
BUDGET_SECONDS = 30
CURVE_STEP_SECONDS = 5


def main():
    summaries = []
    run_events = {}
    for seed in FINAL_SEEDS:
        for strategy in ("b0", "m1"):
            run_dir = BASE / f"{strategy}_{seed}"
            summary_path = run_dir / "summary.json"
            event_path = run_dir / "events.csv"
            if not summary_path.exists() or not event_path.exists():
                raise FileNotFoundError(f"Falta la ejecución {strategy}_{seed}")
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            summary["run_id"] = f"{strategy}_{seed}"
            summary["strategy"] = strategy
            summaries.append(summary)
            run_events[(strategy, seed)] = pd.read_csv(event_path)

    summary_frame = pd.DataFrame(summaries)
    summary_frame.to_csv(BASE / "campaign_summary.csv", index=False)

    curve_times = list(range(0, BUDGET_SECONDS, CURVE_STEP_SECONDS)) + [BUDGET_SECONDS]
    curve_rows = []
    for strategy in ("b0", "m1"):
        for time_limit in curve_times:
            counts = []
            for seed in FINAL_SEEDS:
                events = run_events[(strategy, seed)]
                executions = events[
                    (events["event_type"] == "target_execution")
                    & (events["category"] == "memory_error_confirmed")
                    & (events["campaign_elapsed_seconds"] <= time_limit)
                ]
                counts.append(len(executions))
            curve_rows.append({
                "strategy": strategy.upper(),
                "elapsed_seconds": time_limit,
                "mean_cumulative_asan_reports": sum(counts) / len(counts),
                "std_cumulative_asan_reports": pd.Series(counts).std(ddof=1),
                "campaign_counts": json.dumps(counts),
            })

    curve_frame = pd.DataFrame(curve_rows)
    curve_frame.to_csv(BASE / "time_curves.csv", index=False)

    aggregate = {}
    numeric_columns = [
        "target_executions", "generated_candidates", "discarded_candidates",
        "model_load_seconds", "feature_extraction_seconds", "inference_seconds",
        "sorting_seconds", "target_execution_seconds", "logging_seconds",
        "first_confirmed_asan_seconds", "confirmed_asan_reports",
        "distinct_normalized_signatures", "actual_elapsed_seconds",
    ]
    for strategy in ("b0", "m1"):
        subset = summary_frame[summary_frame["strategy"] == strategy]
        aggregate[strategy.upper()] = {
            "mean": subset[numeric_columns].mean(numeric_only=True).to_dict(),
            "median": subset[numeric_columns].median(numeric_only=True).to_dict(),
            "std": subset[numeric_columns].std(numeric_only=True).to_dict(),
        }

    report = {
        "budget_seconds_per_campaign": BUDGET_SECONDS,
        "campaign_seeds": FINAL_SEEDS,
        "paired_campaigns": len(FINAL_SEEDS),
        "m1_candidate_batch": 200,
        "m1_select_fraction": 0.5,
        "curve_step_seconds": CURVE_STEP_SECONDS,
        "aggregate": aggregate,
        "campaigns": summaries,
    }
    (BASE / "time_budget_summary.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    fig, axis = plt.subplots(figsize=(8, 5))
    for strategy, color in (("B0", "#1f77b4"), ("M1", "#d95f02")):
        subset = curve_frame[curve_frame["strategy"] == strategy]
        mean = subset["mean_cumulative_asan_reports"].to_numpy()
        std = subset["std_cumulative_asan_reports"].fillna(0).to_numpy()
        times = subset["elapsed_seconds"].to_numpy()
        axis.plot(times, mean, marker="o", label=strategy, color=color)
        axis.fill_between(times, mean - std, mean + std, color=color, alpha=0.16)
    axis.set_title("Errores ASan acumulados bajo presupuesto temporal común")
    axis.set_xlabel("Tiempo desde inicio de estrategia (s)")
    axis.set_ylabel("Reportes ASan confirmados (media de 5 campañas)")
    axis.set_xlim(0, BUDGET_SECONDS)
    axis.set_ylim(bottom=0)
    axis.grid(True, alpha=0.3)
    axis.legend()
    fig.tight_layout()
    fig.savefig(BASE / "time_budget_curve.png", dpi=180)
    print(summary_frame[[
        "run_id", "actual_elapsed_seconds", "target_executions",
        "confirmed_asan_reports", "first_confirmed_asan_seconds",
        "target_execution_seconds", "generated_candidates",
        "feature_extraction_seconds", "inference_seconds", "sorting_seconds",
    ]].to_string(index=False))
    print(json.dumps(aggregate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
