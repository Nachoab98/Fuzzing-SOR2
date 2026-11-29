#!/usr/bin/env python3
import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(command):
    return subprocess.run(command, cwd=ROOT, check=True, text=True, capture_output=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaigns", type=int, default=5)
    parser.add_argument("--executions", type=int, default=1000)
    parser.add_argument("--candidates", type=int, default=2000)
    parser.add_argument("--base-seed", type=int, default=300000)
    parser.add_argument("--seed-dir", type=str, default="seeds/testing")
    parser.add_argument("--model", type=str, default="models/training_campaign/random_forest.joblib")
    parser.add_argument("--only-m1", action="store_true")
    args = parser.parse_args()

    output = ROOT / "experiment" / "comparison"
    output.mkdir(parents=True, exist_ok=True)

    campaigns = []
    seed_spacing = max(args.executions, args.candidates)
    for campaign_number in range(1, args.campaigns + 1):
        campaign_seed = args.base_seed + campaign_number * seed_spacing

        if not args.only_m1:
            run([
                "python3", "scripts/baseline_radamsa.py",
                "--executions", str(args.executions),
                "--seed", str(campaign_seed),
                "--seed-dir", args.seed_dir,
            ])
        b0_summary = json.loads(
            (ROOT / "experiment" / "radamsa_baseline" / f"campaign_{campaign_seed}_summary.json").read_text(encoding="utf-8")
        )

        m1 = run([
            "python3", "scripts/ml_selector.py",
            "--campaign-seed", str(campaign_seed),
            "--candidates", str(args.candidates),
            "--execute", str(args.executions),
            "--seed-dir", args.seed_dir,
            "--model", args.model,
        ])
        m1_summary = json.loads(
            (ROOT / "experiment" / "ml_prioritization" / f"campaign_{campaign_seed}_summary.json").read_text(encoding="utf-8")
        )

        campaigns.append({"campaign": campaign_number, "B0": b0_summary, "M1": m1_summary})

    report = {
        "campaigns": args.campaigns,
        "executions_per_campaign": args.executions,
        "m1_candidates_per_campaign": args.candidates,
        "base_seed": args.base_seed,
        "seed_spacing": seed_spacing,
        "seed_dir": args.seed_dir,
        "model": args.model,
        "campaign_results": campaigns,
    }
    (output / "comparison_summary.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
