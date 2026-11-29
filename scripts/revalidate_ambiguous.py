#!/usr/bin/env python3
import csv
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = ROOT / "experiment" / "radamsa_baseline" / "campaign_410100.csv"
TARGET = ROOT / "target" / "insert_asan"
OUTPUT = ROOT / "experiment" / "training_positive_revalidation.json"


def main():
    results = []
    with CAMPAIGN.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["category"] != "memory_error_confirmed":
                continue
            payload_path = ROOT / row["payload_file"]
            payload = payload_path.read_bytes()
            try:
                execution = subprocess.run(
                    [str(TARGET), payload],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=2,
                )
                stderr = execution.stderr.decode("utf-8", "replace")
                returncode = execution.returncode
                confirmed_lines = [
                    line.strip() for line in stderr.splitlines()
                    if "ERROR: AddressSanitizer:" in line or "SUMMARY: AddressSanitizer:" in line
                ]
                if any("SUMMARY: AddressSanitizer:" in line for line in confirmed_lines):
                    category = "specific_asan_report"
                elif any("ERROR: AddressSanitizer:" in line for line in confirmed_lines):
                    category = "asan_error_without_summary"
                elif "AddressSanitizer:DEADLYSIGNAL" in stderr:
                    category = "deadlysignal_without_diagnostic"
                elif returncode not in (0, 1):
                    category = "abnormal_without_asan_report"
                else:
                    category = "normal_on_reproduction"
            except subprocess.TimeoutExpired:
                stderr = ""
                returncode = None
                confirmed_lines = []
                category = "timeout_on_reproduction"
            results.append({
                "id": row["id"],
                "payload_file": row["payload_file"],
                "returncode": returncode,
                "reclassification": category,
                "asan_lines": confirmed_lines,
                "stderr_prefix": stderr[:1000],
            })

    OUTPUT.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    counts = {}
    for result in results:
        category = result["reclassification"]
        counts[category] = counts.get(category, 0) + 1
    print(json.dumps({"reproduced": len(results), "counts": counts}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
