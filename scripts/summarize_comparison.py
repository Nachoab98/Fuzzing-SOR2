#!/usr/bin/env python3
import json
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "experiment" / "comparison"


def b0_count(seed, category):
    path = ROOT / "experiment" / "radamsa_baseline" / f"campaign_{seed}.csv"
    if not path.exists():
        return None
    frame = pd.read_csv(path)
    return int((frame["category"] == category).sum())


def m1_count(seed, category):
    path = ROOT / "experiment" / "ml_prioritization" / f"campaign_{seed}.csv"
    if not path.exists():
        return None
    frame = pd.read_csv(path)
    return int((frame["category"] == category).sum())


def main():
    summary_path = REPORT / "comparison_summary.json"
    if not summary_path.exists():
        raise RuntimeError("No existe comparison_summary.json")

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    rows = []
    for result in summary["campaign_results"]:
        campaign = result["campaign"]
        b0 = result["B0"]
        m1 = result["M1"]
        rows.append({
            "campaign": campaign,
            "seed": b0["campaign_seed"],
            "B0_executions": b0["executions_registered"],
            "M1_executions": m1["executions_registered"],
            "B0_confirmed_ASan": b0_count(b0["campaign_seed"], "memory_error_confirmed"),
            "M1_confirmed_ASan": m1_count(m1["campaign_seed"], "memory_error_confirmed"),
            "B0_distinct_signatures": b0["distinct_confirmed_signatures"],
            "M1_distinct_signatures": m1["distinct_confirmed_signatures"],
            "B0_total_seconds": b0["total_elapsed_seconds"],
            "M1_total_seconds": m1["total_prioritization_elapsed_seconds"],
            "B0_executions_per_second": b0["executions_per_second"],
            "M1_executions_per_second": m1["executions_per_second_executed"],
            "M1_first_confirmed_seconds": m1["first_confirmed_memory_error_elapsed_seconds"],
        })

    frame = pd.DataFrame(rows)
    frame.to_csv(REPORT / "campaign_table.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    axes[0].plot(frame["campaign"], frame["B0_confirmed_ASan"], marker="o", label="B0 Radamsa")
    axes[0].plot(frame["campaign"], frame["M1_confirmed_ASan"], marker="o", label="M1 priorización")
    axes[0].set_title("Errores ASan confirmados")
    axes[0].set_xlabel("Campaña")
    axes[0].set_ylabel("Cantidad")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(frame["campaign"], frame["B0_distinct_signatures"], marker="o", label="B0")
    axes[1].plot(frame["campaign"], frame["M1_distinct_signatures"], marker="o", label="M1")
    axes[1].set_title("Firmas ASan distintas")
    axes[1].set_xlabel("Campaña")
    axes[1].set_ylabel("Cantidad")
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(REPORT / "comparison_plot.png", dpi=160)

    aggregate = frame.mean(numeric_only=True).to_dict()
    (REPORT / "aggregate.json").write_text(json.dumps({"mean": aggregate, "campaign_table": rows}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(frame.to_string(index=False))
    print(json.dumps({"mean": aggregate}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
