#!/usr/bin/env python3
import argparse
import csv
import hashlib
import json
import subprocess
import time
from pathlib import Path

import joblib

from train_classifier import extract_features

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "target" / "insert_asan"
SEEDS_DIR = ROOT / "seeds"
OUTPUT_DIR = ROOT / "experiment" / "ml_prioritization"


def radamsa(seed_bytes, radamsa_seed):
    result = subprocess.run(
        ["radamsa", "-s", str(radamsa_seed)],
        input=seed_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=10,
        check=True,
    )
    return result.stdout.replace(b"\x00", b"")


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
        stderr = result.stderr.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        returncode = None
        stderr = ""
        timed_out = True
    except (ValueError, OSError) as error:
        returncode = None
        stderr = ""
        env_error = repr(error)

    elapsed = time.perf_counter() - started
    if env_error:
        category = "environment_problem"
        signature = env_error
    elif timed_out:
        category = "timeout"
        signature = ""
    elif "AddressSanitizer" in stderr:
        category = "memory_error_confirmed"
        signature = next(
            (line.strip() for line in stderr.splitlines() if "SUMMARY: AddressSanitizer:" in line),
            "AddressSanitizer error confirmed",
        )
    elif returncode not in (0, 1):
        category = "abnormal_termination_unconfirmed"
        signature = ""
    elif returncode == 1:
        category = "usage_error"
        signature = ""
    else:
        category = "normal"
        signature = ""

    return elapsed, returncode, category, signature


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign-seed", type=int, default=20261126)
    parser.add_argument("--candidates", type=int, default=2000)
    parser.add_argument("--execute", type=int, default=1000)
    parser.add_argument("--timeout", type=float, default=2.0)
    parser.add_argument("--model", type=str, default="models/trained/random_forest.joblib")
    parser.add_argument("--seed-dir", type=str, default="seeds")
    args = parser.parse_args()

    model_path = ROOT / args.model
    model = joblib.load(model_path)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    candidate_dir = OUTPUT_DIR / "candidates"
    candidate_dir.mkdir(parents=True, exist_ok=True)

    seed_directory = ROOT / args.seed_dir
    seed_directory.mkdir(parents=True, exist_ok=True)
    seed_files = sorted(seed_directory.glob("*.txt"))
    if not seed_files:
        for name, data in {"user.txt": b"user", "test.txt": b"test", "data.txt": b"data", "admin.txt": b"admin"}.items():
            path = seed_directory / name
            path.write_bytes(data)
            seed_files.append(path)

    started_generation = time.perf_counter()
    candidates = []
    for index in range(1, args.candidates + 1):
        seed_path = seed_files[(index - 1) % len(seed_files)]
        seed_bytes = seed_path.read_bytes()
        radamsa_seed = args.campaign_seed + index
        payload = radamsa(seed_bytes, radamsa_seed)
        features = extract_features(payload, seed_size=len(seed_bytes))
        candidates.append({
            "candidate_id": index,
            "radamsa_seed": radamsa_seed,
            "source_seed": seed_path.name,
            "seed_size": len(seed_bytes),
            "payload": payload,
        })
    generation_elapsed = time.perf_counter() - started_generation

    started_inference = time.perf_counter()
    feature_rows = []
    for candidate in candidates:
        feature_rows.append(extract_features(candidate["payload"], seed_size=candidate["seed_size"]))
    import pandas as pd
    feature_frame = pd.DataFrame(feature_rows)
    scores = model.predict_proba(feature_frame)[:, 1]
    inference_elapsed = time.perf_counter() - started_inference

    ranked = sorted(
        zip(candidates, scores),
        key=lambda item: item[1],
        reverse=True,
    )
    selected = ranked[:args.execute]

    csv_path = OUTPUT_DIR / f"campaign_{args.campaign_seed}.csv"
    fieldnames = [
        "execution_id", "candidate_id", "campaign_seed", "radamsa_seed", "source_seed",
        "input_size_bytes", "prediction_score", "elapsed_seconds", "returncode",
        "category", "signature", "payload_sha256", "payload_file"
    ]
    counts = {}
    signatures = set()
    first_confirmed_elapsed = None
    started_execution = time.perf_counter()

    with csv_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        for execution_id, (candidate, score) in enumerate(selected, start=1):
            payload = candidate["payload"]
            payload_hash = hashlib.sha256(payload).hexdigest()
            payload_file = candidate_dir / f"candidate_{candidate['candidate_id']:06d}.bin"
            payload_file.write_bytes(payload)
            elapsed, returncode, category, signature = execute(payload, args.timeout)
            counts[category] = counts.get(category, 0) + 1
            if category == "memory_error_confirmed":
                signatures.add(signature)
                if first_confirmed_elapsed is None:
                    first_confirmed_elapsed = time.perf_counter() - started_execution
            writer.writerow({
                "execution_id": execution_id,
                "candidate_id": candidate["candidate_id"],
                "campaign_seed": args.campaign_seed,
                "radamsa_seed": candidate["radamsa_seed"],
                "source_seed": candidate["source_seed"],
                "input_size_bytes": len(payload),
                "prediction_score": float(score),
                "elapsed_seconds": elapsed,
                "returncode": returncode,
                "category": category,
                "signature": signature,
                "payload_sha256": payload_hash,
                "payload_file": str(payload_file.relative_to(ROOT)),
            })

    execution_elapsed = time.perf_counter() - started_execution
    summary = {
        "campaign_seed": args.campaign_seed,
        "candidate_count": args.candidates,
        "executions_requested": args.execute,
        "executions_registered": sum(counts.values()),
        "generation_elapsed_seconds": generation_elapsed,
        "inference_elapsed_seconds": inference_elapsed,
        "execution_elapsed_seconds": execution_elapsed,
        "total_prioritization_elapsed_seconds": generation_elapsed + inference_elapsed + execution_elapsed,
        "executions_per_second_executed": sum(counts.values()) / execution_elapsed if execution_elapsed else 0,
        "candidate_discarded_count": args.candidates - args.execute,
        "first_confirmed_memory_error_elapsed_seconds": first_confirmed_elapsed,
        "distinct_confirmed_signatures": len(signatures),
        "counts": counts,
    }
    (OUTPUT_DIR / f"campaign_{args.campaign_seed}_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
