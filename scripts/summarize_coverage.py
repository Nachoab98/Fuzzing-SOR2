#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "experiment" / "coverage"
FINAL_SEEDS = {"702000", "704000", "706000", "708000", "710000"}


def parse_info(path):
    lines_found = lines_hit = 0
    functions_found = functions_hit = 0
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("DA:"):
            parts = line[3:].split(",")
            if len(parts) >= 2:
                lines_found += 1
                if int(parts[1]) > 0:
                    lines_hit += 1
        elif line.startswith("FN:"):
            functions_found += 1
        elif line.startswith("FNDA:"):
            count = line[5:].split(",", 1)[0]
            if int(count) > 0:
                functions_hit += 1
    return {
        "lines_found": lines_found,
        "lines_hit": lines_hit,
        "line_coverage_percent": 100 * lines_hit / lines_found if lines_found else 0,
        "functions_found": functions_found,
        "functions_hit": functions_hit,
        "function_coverage_percent": 100 * functions_hit / functions_found if functions_found else 0,
    }


def main():
    rows = []
    for info in sorted(BASE.glob("*/coverage.info")):
        name = info.parent.name
        if name.startswith(("b0_", "m1_")) and name[3:] in FINAL_SEEDS:
            row = {"campaign_name": name, "strategy": name[:2], "seed": name[3:]}
            row.update(parse_info(info))
            rows.append(row)

    import pandas as pd
    frame = pd.DataFrame(rows)
    frame.to_csv(BASE / "coverage_summary.csv", index=False)
    (BASE / "coverage_summary.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(frame.to_string(index=False))


if __name__ == "__main__":
    main()
