#!/usr/bin/env python3
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "target" / "insert_asan"
SOURCE = ROOT / "experiment" / "balanced" / "payloads"
OUTPUT = ROOT / "experiment" / "balanced" / "asan_reclassification.json"


def main():
    records = []
    for payload_path in sorted(SOURCE.glob("*.bin")):
        payload = payload_path.read_bytes()
        category = "environment_problem"
        signature = ""
        returncode = None
        stderr = ""
        try:
            result = subprocess.run(
                [str(TARGET), payload],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=2,
            )
            returncode = result.returncode
            stderr = result.stderr.decode("utf-8", "replace")
            if "AddressSanitizer" in stderr:
                category = "memory_error_confirmed"
                for line in stderr.splitlines():
                    if "SUMMARY: AddressSanitizer:" in line:
                        signature = line.strip()
                        break
            elif returncode in (0, 1):
                category = "usage_error" if returncode == 1 else "normal"
            else:
                category = "abnormal_termination_unconfirmed"
        except subprocess.TimeoutExpired:
            category = "timeout"
        except (ValueError, OSError) as error:
            signature = repr(error)

        records.append({
            "payload": str(payload_path.relative_to(ROOT)),
            "previous_name_label": "crash" if "crash" in payload_path.name else "success",
            "category": category,
            "signature": signature,
            "returncode": returncode,
        })

    OUTPUT.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    counts = {}
    for record in records:
        counts[record["category"]] = counts.get(record["category"], 0) + 1
    print(json.dumps(counts, indent=2, ensure_ascii=False))
    print(f"Reclasificación guardada en {OUTPUT}")


if __name__ == "__main__":
    main()
