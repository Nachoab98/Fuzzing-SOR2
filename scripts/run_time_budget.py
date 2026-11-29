#!/usr/bin/env python3
import argparse
import csv
import hashlib
import json
import math
import subprocess
import time
from pathlib import Path

import joblib
import pandas as pd

from baseline_radamsa import classify, radamsa
from train_classifier import extract_features

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "target" / "insert_asan"
SEED_DIR = ROOT / "seeds" / "testing"
OUT_ROOT = ROOT / "experiment" / "time_budget"
FIELDS = [
    "event_type", "strategy", "campaign_seed", "batch_id", "candidate_id",
    "radamsa_seed", "source_seed", "input_size_bytes", "prediction_score",
    "category", "signature", "returncode", "elapsed_seconds",
    "campaign_elapsed_seconds", "payload_sha256", "payload_file",
    "batch_generated", "batch_selected", "batch_discarded",
    "feature_seconds", "inference_seconds", "sorting_seconds",
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--strategy", choices=("b0", "m1"), required=True)
    parser.add_argument("--campaign-seed", type=int, required=True)
    parser.add_argument("--budget-seconds", type=float, default=300.0)
    parser.add_argument("--target-timeout", type=float, default=2.0)
    parser.add_argument("--candidate-batch", type=int, default=200)
    parser.add_argument("--select-fraction", type=float, default=0.5)
    parser.add_argument("--model", default="models/training_campaign/random_forest.joblib")
    args = parser.parse_args()

    if not 0 < args.select_fraction <= 1:
        raise ValueError("--select-fraction debe estar en (0, 1]")
    seeds = sorted(SEED_DIR.glob("*.txt"))
    if not seeds:
        raise FileNotFoundError(f"No hay semillas de prueba en {SEED_DIR}")

    run_dir = OUT_ROOT / f"{args.strategy}_{args.campaign_seed}"
    payload_dir = run_dir / "payloads"
    payload_dir.mkdir(parents=True, exist_ok=True)
    event_path = run_dir / "events.csv"
    summary_path = run_dir / "summary.json"
    model = None
    started = time.perf_counter()
    model_load_seconds = 0.0
    if args.strategy == "m1":
        model_started = time.perf_counter()
        model = joblib.load(ROOT / args.model)
        model_load_seconds = time.perf_counter() - model_started

    counts = {}
    signatures = set()
    first_asan_elapsed = None
    total_generated = 0
    total_discarded = 0
    target_execution_seconds = 0.0
    generation_seconds_total = 0.0
    target_invocations = 0
    feature_seconds_total = 0.0
    inference_seconds_total = 0.0
    sorting_seconds_total = 0.0
    logging_seconds_total = 0.0
    candidate_id = 0

    def elapsed():
        return time.perf_counter() - started

    def remaining():
        return max(0.0, args.budget_seconds - elapsed())

    def emit(writer, row):
        nonlocal logging_seconds_total
        log_started = time.perf_counter()
        writer.writerow(row)
        logging_seconds_total += time.perf_counter() - log_started

    with event_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        handle.flush()

        if args.strategy == "b0":
            while remaining() > 0.01:
                candidate_id += 1
                source = seeds[(candidate_id - 1) % len(seeds)]
                radamsa_seed = args.campaign_seed + candidate_id
                source_bytes = source.read_bytes()
                gen_started = time.perf_counter()
                try:
                    payload = radamsa(source_bytes, radamsa_seed, timeout=max(0.01, remaining()))
                except subprocess.TimeoutExpired as error:
                    emit(writer, {
                        "event_type": "generation_timeout", "strategy": "b0",
                        "campaign_seed": args.campaign_seed, "candidate_id": candidate_id,
                        "radamsa_seed": radamsa_seed, "source_seed": source.name,
                        "elapsed_seconds": time.perf_counter() - gen_started,
                        "campaign_elapsed_seconds": elapsed(), "category": "generator_timeout",
                    })
                    break
                except (FileNotFoundError, subprocess.CalledProcessError, OSError) as error:
                    emit(writer, {
                        "event_type": "generation_error", "strategy": "b0",
                        "campaign_seed": args.campaign_seed, "candidate_id": candidate_id,
                        "radamsa_seed": radamsa_seed, "source_seed": source.name,
                        "elapsed_seconds": time.perf_counter() - gen_started,
                        "campaign_elapsed_seconds": elapsed(), "category": "environment_problem",
                        "signature": repr(error),
                    })
                    break
                generation_seconds = time.perf_counter() - gen_started
                generation_seconds_total += generation_seconds
                payload = payload.replace(b"\x00", b"")
                total_generated += 1
                digest = hashlib.sha256(payload).hexdigest()
                payload_path = payload_dir / f"{candidate_id:06d}.bin"
                payload_path.write_bytes(payload)
                emit(writer, {
                    "event_type": "generation", "strategy": "b0",
                    "campaign_seed": args.campaign_seed, "candidate_id": candidate_id,
                    "radamsa_seed": radamsa_seed, "source_seed": source.name,
                    "input_size_bytes": len(payload), "elapsed_seconds": generation_seconds,
                    "campaign_elapsed_seconds": elapsed(), "payload_sha256": digest,
                    "payload_file": str(payload_path.relative_to(ROOT)),
                })

                time_left = remaining()
                if time_left <= 0.01:
                    break
                execution_limit = min(args.target_timeout, time_left)
                target_started = time.perf_counter()
                budget_censored = time_left < args.target_timeout
                try:
                    result = subprocess.run(
                        [str(TARGET), payload], stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE, timeout=execution_limit,
                    )
                    category, signature = classify(result.returncode, result.stderr, False, "")
                    returncode = result.returncode
                    target_invocations += 1
                except subprocess.TimeoutExpired:
                    category = "budget_censored" if budget_censored else "timeout"
                    signature = ""
                    returncode = None
                    target_invocations += 1
                except (ValueError, OSError) as error:
                    category, signature, returncode = "environment_problem", repr(error), None
                target_seconds = time.perf_counter() - target_started
                target_execution_seconds += target_seconds
                counts[category] = counts.get(category, 0) + 1
                if category == "memory_error_confirmed":
                    signatures.add(signature)
                    if first_asan_elapsed is None:
                        first_asan_elapsed = elapsed()
                emit(writer, {
                    "event_type": "target_execution", "strategy": "b0",
                    "campaign_seed": args.campaign_seed, "candidate_id": candidate_id,
                    "radamsa_seed": radamsa_seed, "source_seed": source.name,
                    "input_size_bytes": len(payload), "category": category,
                    "signature": signature, "returncode": returncode,
                    "elapsed_seconds": target_seconds, "campaign_elapsed_seconds": elapsed(),
                    "payload_sha256": digest,
                    "payload_file": str(payload_path.relative_to(ROOT)),
                })
                if category == "budget_censored" or remaining() <= 0.01:
                    break

        else:
            batch_id = 0
            while remaining() > 0.01:
                batch_id += 1
                candidates = []
                batch_gen_started = time.perf_counter()
                generation_timed_out = False
                for _ in range(args.candidate_batch):
                    if remaining() <= 0.01:
                        break
                    candidate_id += 1
                    source = seeds[(candidate_id - 1) % len(seeds)]
                    radamsa_seed = args.campaign_seed + candidate_id
                    try:
                        source_bytes = source.read_bytes()
                        payload = radamsa(source_bytes, radamsa_seed, timeout=max(0.01, remaining()))
                    except subprocess.TimeoutExpired:
                        generation_timed_out = True
                        emit(writer, {
                            "event_type": "generation_timeout", "strategy": "m1",
                            "campaign_seed": args.campaign_seed, "batch_id": batch_id,
                            "candidate_id": candidate_id, "radamsa_seed": radamsa_seed,
                            "source_seed": source.name, "category": "generator_timeout",
                            "campaign_elapsed_seconds": elapsed(),
                        })
                        break
                    except (FileNotFoundError, subprocess.CalledProcessError, OSError) as error:
                        emit(writer, {
                            "event_type": "generation_error", "strategy": "m1",
                            "campaign_seed": args.campaign_seed, "batch_id": batch_id,
                            "candidate_id": candidate_id, "radamsa_seed": radamsa_seed,
                            "source_seed": source.name, "category": "environment_problem",
                            "signature": repr(error), "campaign_elapsed_seconds": elapsed(),
                        })
                        break
                    payload = payload.replace(b"\x00", b"")
                    digest = hashlib.sha256(payload).hexdigest()
                    payload_path = payload_dir / f"{candidate_id:06d}.bin"
                    payload_path.write_bytes(payload)
                    candidates.append({
                        "candidate_id": candidate_id,
                        "radamsa_seed": radamsa_seed,
                        "source_seed": source.name,
                        "payload": payload,
                        "payload_path": payload_path,
                        "digest": digest,
                        "seed_size": len(source_bytes),
                    })
                    total_generated += 1

                if generation_timed_out or remaining() <= 0.01:
                    break
                if not candidates:
                    break
                batch_generation_seconds = time.perf_counter() - batch_gen_started
                generation_seconds_total += batch_generation_seconds
                feature_started = time.perf_counter()
                feature_rows = [
                    extract_features(candidate["payload"], seed_size=candidate["seed_size"])
                    for candidate in candidates
                ]
                feature_frame = pd.DataFrame(feature_rows)
                feature_seconds = time.perf_counter() - feature_started
                inference_seconds = 0.0
                sort_seconds = 0.0
                ranked = []
                if remaining() > 0.01:
                    inference_started = time.perf_counter()
                    scores = model.predict_proba(feature_frame)[:, 1]
                    inference_seconds = time.perf_counter() - inference_started
                    sorting_started = time.perf_counter()
                    ranked = sorted(zip(candidates, scores), key=lambda item: item[1], reverse=True)
                    selected_count = min(len(ranked), max(1, math.ceil(len(ranked) * args.select_fraction))) if ranked else 0
                    selected = ranked[:selected_count]
                    discarded_count = max(0, len(candidates) - selected_count)
                    sort_seconds = time.perf_counter() - sorting_started
                else:
                    selected_count = 0
                    selected = []
                    discarded_count = len(candidates)
                feature_seconds_total += feature_seconds
                inference_seconds_total += inference_seconds
                sorting_seconds_total += sort_seconds
                total_discarded += discarded_count
                emit(writer, {
                    "event_type": "candidate_batch", "strategy": "m1",
                    "campaign_seed": args.campaign_seed, "batch_id": batch_id,
                    "elapsed_seconds": batch_generation_seconds,
                    "campaign_elapsed_seconds": elapsed(),
                    "batch_generated": len(candidates), "batch_selected": selected_count,
                    "batch_discarded": discarded_count,
                    "feature_seconds": feature_seconds,
                    "inference_seconds": inference_seconds,
                    "sorting_seconds": sort_seconds,
                })

                for candidate, score in selected:
                    time_left = remaining()
                    if time_left <= 0.01:
                        break
                    execution_limit = min(args.target_timeout, time_left)
                    budget_censored = time_left < args.target_timeout
                    target_started = time.perf_counter()
                    try:
                        result = subprocess.run(
                            [str(TARGET), candidate["payload"]], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=execution_limit,
                        )
                        category, signature = classify(result.returncode, result.stderr, False, "")
                        returncode = result.returncode
                        target_invocations += 1
                    except subprocess.TimeoutExpired:
                        category = "budget_censored" if budget_censored else "timeout"
                        signature = ""
                        returncode = None
                        target_invocations += 1
                    except (ValueError, OSError) as error:
                        category, signature, returncode = "environment_problem", repr(error), None
                    target_seconds = time.perf_counter() - target_started
                    target_execution_seconds += target_seconds
                    counts[category] = counts.get(category, 0) + 1
                    if category == "memory_error_confirmed":
                        signatures.add(signature)
                        if first_asan_elapsed is None:
                            first_asan_elapsed = elapsed()
                    emit(writer, {
                        "event_type": "target_execution", "strategy": "m1",
                        "campaign_seed": args.campaign_seed, "batch_id": batch_id,
                        "candidate_id": candidate["candidate_id"],
                        "radamsa_seed": candidate["radamsa_seed"],
                        "source_seed": candidate["source_seed"],
                        "input_size_bytes": len(candidate["payload"]),
                        "prediction_score": float(score), "category": category,
                        "signature": signature, "returncode": returncode,
                        "elapsed_seconds": target_seconds,
                        "campaign_elapsed_seconds": elapsed(),
                        "payload_sha256": candidate["digest"],
                        "payload_file": str(candidate["payload_path"].relative_to(ROOT)),
                    })
                    if category == "budget_censored" or remaining() <= 0.01:
                        break

    total_elapsed = elapsed()
    summary = {
        "strategy": args.strategy,
        "campaign_seed": args.campaign_seed,
        "budget_seconds": args.budget_seconds,
        "actual_elapsed_seconds": total_elapsed,
        "budget_overrun_seconds": max(0.0, total_elapsed - args.budget_seconds),
        "target_timeout_seconds": args.target_timeout,
        "target_executions": target_invocations,
        "generated_candidates": total_generated,
        "discarded_candidates": total_discarded,
        "model_load_seconds": model_load_seconds,
        "generation_seconds": generation_seconds_total,
        "feature_extraction_seconds": feature_seconds_total,
        "inference_seconds": inference_seconds_total,
        "sorting_seconds": sorting_seconds_total,
        "target_execution_seconds": target_execution_seconds,
        "logging_seconds": logging_seconds_total,
        "first_confirmed_asan_seconds": first_asan_elapsed,
        "confirmed_asan_reports": counts.get("memory_error_confirmed", 0),
        "distinct_normalized_signatures": len(signatures),
        "counts": counts,
        "events_csv": str(event_path.relative_to(ROOT)),
    }
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
