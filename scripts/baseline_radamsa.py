#!/usr/bin/env python3
import argparse
import csv
import hashlib
import json
import re
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "target" / "insert_asan"
SEEDS_DIR = ROOT / "seeds"
OUTPUT_DIR = ROOT / "experiment" / "radamsa_baseline"


def classify(returncode, stderr, timed_out, env_error):
    text = stderr.decode("utf-8", "replace")
    if env_error:
        return "environment_problem", env_error
    if timed_out:
        return "timeout", ""
    if "ERROR: AddressSanitizer:" in text or "SUMMARY: AddressSanitizer:" in text:
        return "memory_error_confirmed", extract_signature(text)
    if returncode not in (0, 1):
        return "abnormal_termination_unconfirmed", ""
    if returncode == 1:
        return "usage_error", ""
    return "normal", ""


def extract_signature(text):
    error_type = "unknown_asan_error"
    for line in text.splitlines():
        if "ERROR: AddressSanitizer:" in line:
            error_type = line.split("ERROR: AddressSanitizer:", 1)[1].split(" on address", 1)[0].strip()
            break
        if "SUMMARY: AddressSanitizer:" in line:
            error_type = line.split("SUMMARY: AddressSanitizer:", 1)[1].split(" ../../", 1)[0].strip()
    frame = next(
        (re.search(r"in insert_record (target/insert\.c:\d+)", line) for line in text.splitlines()
         if "in insert_record target/insert.c:" in line),
        None,
    )
    location = frame.group(1) if frame else "insert_record"
    return f"{error_type}|{location}"


def radamsa(seed_bytes, seed, timeout=10):
    result = subprocess.run(
        ["radamsa", "-s", str(seed)],
        input=seed_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
    )
    result.check_returncode()
    return result.stdout


def execute(payload, timeout):
    started = time.perf_counter()
    timed_out = False
    env_error = ""
    try:
        result = subprocess.run(
            [str(TARGET), payload],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
        )
        returncode = result.returncode
        stdout = result.stdout
        stderr = result.stderr
    except subprocess.TimeoutExpired:
        timed_out = True
        returncode = None
        stdout = b""
        stderr = b""
    except (ValueError, OSError) as error:
        returncode = None
        stdout = b""
        stderr = b""
        env_error = repr(error)
    elapsed = time.perf_counter() - started
    category, signature = classify(returncode, stderr, timed_out, env_error)
    return {
        "elapsed_seconds": elapsed,
        "returncode": returncode,
        "category": category,
        "signature": signature,
        "stdout": stdout.decode("utf-8", "replace"),
        "stderr": stderr.decode("utf-8", "replace"),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--executions", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=20261026)
    parser.add_argument("--timeout", type=float, default=2.0)
    parser.add_argument("--seeds-dir", "--seed-dir", dest="seeds_dir", type=str, default="seeds")
    args = parser.parse_args()

    seed_directory = ROOT / args.seeds_dir
    seed_directory.mkdir(parents=True, exist_ok=True)
    if not any(seed_directory.iterdir()):
        for name, data in {
            "user.txt": b"user",
            "test.txt": b"test",
            "data.txt": b"data",
            "admin.txt": b"admin",
        }.items():
            (seed_directory / name).write_bytes(data)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    payload_dir = OUTPUT_DIR / "payloads" / f"campaign_{args.seed}"
    payload_dir.mkdir(parents=True, exist_ok=True)
    campaign_seed = args.seed
    start_wall = time.perf_counter()

    csv_path = OUTPUT_DIR / f"campaign_{campaign_seed}.csv"
    fieldnames = [
        "id", "campaign_seed", "radamsa_seed", "source_seed", "input_size_bytes",
        "elapsed_seconds", "returncode", "category", "signature",
        "payload_sha256", "payload_file"
    ]

    unique_signatures = set()
    counts = {}
    first_confirmed_elapsed = None

    with csv_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()

        for execution_id in range(1, args.executions + 1):
            source_path = (sorted(seed_directory.glob("*"))[(execution_id - 1) % len(list(seed_directory.glob("*")))])
            source_bytes = source_path.read_bytes()
            radamsa_seed = campaign_seed + execution_id
            try:
                payload = radamsa(source_bytes, radamsa_seed)
            except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
                row = {
                    "id": execution_id,
                    "campaign_seed": campaign_seed,
                    "radamsa_seed": radamsa_seed,
                    "source_seed": source_path.name,
                    "input_size_bytes": 0,
                    "elapsed_seconds": 0,
                    "returncode": None,
                    "category": "environment_problem",
                    "signature": repr(error),
                    "payload_sha256": "",
                    "payload_file": "",
                }
                writer.writerow(row)
                counts["environment_problem"] = counts.get("environment_problem", 0) + 1
                continue

            payload = payload.replace(b"\x00", b"")
            payload_sha = hashlib.sha256(payload).hexdigest()
            payload_file = payload_dir / f"{execution_id:06d}.bin"
            payload_file.write_bytes(payload)

            result = execute(payload, args.timeout)
            category = result["category"]
            counts[category] = counts.get(category, 0) + 1
            if category == "memory_error_confirmed":
                unique_signatures.add(result["signature"])
                if first_confirmed_elapsed is None:
                    first_confirmed_elapsed = time.perf_counter() - start_wall

            writer.writerow({
                "id": execution_id,
                "campaign_seed": campaign_seed,
                "radamsa_seed": radamsa_seed,
                "source_seed": source_path.name,
                "input_size_bytes": len(payload),
                "elapsed_seconds": result["elapsed_seconds"],
                "returncode": result["returncode"],
                "category": category,
                "signature": result["signature"],
                "payload_sha256": payload_sha,
                "payload_file": str(payload_file.relative_to(ROOT)),
            })

    total_elapsed = time.perf_counter() - start_wall
    summary = {
        "executions_requested": args.executions,
        "executions_registered": sum(counts.values()),
        "campaign_seed": campaign_seed,
        "timeout_seconds": args.timeout,
        "target": str(TARGET.relative_to(ROOT)),
        "total_elapsed_seconds": total_elapsed,
        "executions_per_second": sum(counts.values()) / total_elapsed if total_elapsed else 0,
        "first_confirmed_memory_error_elapsed_seconds": first_confirmed_elapsed,
        "counts": counts,
        "distinct_confirmed_signatures": len(unique_signatures),
    }
    (OUTPUT_DIR / f"campaign_{campaign_seed}_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
