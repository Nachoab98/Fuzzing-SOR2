#!/usr/bin/env python3
import argparse
import csv
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "target" / "insert_cov"
OUTPUT = ROOT / "experiment" / "coverage"


def payloads_from_directory(directory):
    return sorted(directory.glob("*.bin"))


def payloads_from_csv(csv_path):
    paths = []
    with csv_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row.get("payload_file"):
                paths.append(ROOT / row["payload_file"])
    return paths


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--payload-dir", type=str, default="")
    parser.add_argument("--payload-csv", type=str, default="")
    parser.add_argument("--name", type=str, required=True)
    args = parser.parse_args()

    if args.payload_dir:
        payload_paths = payloads_from_directory(ROOT / args.payload_dir)
    elif args.payload_csv:
        payload_paths = payloads_from_csv(ROOT / args.payload_csv)
    else:
        raise RuntimeError("Indique --payload-dir o --payload-csv")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    subprocess.run(["bash", "-lc", f"cd {ROOT} && find target -name '*.gcda' -delete"], check=True)

    for payload_path in payload_paths:
        payload = payload_path.read_bytes().replace(b"\x00", b"")
        if not payload:
            continue
        try:
            subprocess.run([str(TARGET), payload], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2)
        except (subprocess.TimeoutExpired, ValueError, OSError):
            pass

    report_dir = OUTPUT / args.name
    report_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "lcov", "--capture", "--directory", str(ROOT / "target"),
        "--output-file", str(report_dir / "coverage.info")
    ], check=True)
    subprocess.run([
        "genhtml", str(report_dir / "coverage.info"),
        "--output-directory", str(report_dir / "html")
    ], check=True)
    print(json_dump := str(report_dir / "coverage.info"))


if __name__ == "__main__":
    main()
