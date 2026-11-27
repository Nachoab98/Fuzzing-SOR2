#!/usr/bin/env python3
import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "target" / "insert_asan"
OUTPUT = ROOT / "experiment" / "activity1"


def classify(stderr: bytes, returncode: int, timed_out: bool):
    text = stderr.decode("utf-8", "replace")
    if timed_out:
        return "timeout"
    if "AddressSanitizer" in text or "SUMMARY: AddressSanitizer" in text:
        return "memory_error_confirmed"
    if returncode not in (0, 1):
        return "abnormal_termination_unconfirmed"
    if returncode == 1:
        return "usage_error"
    return "normal"


def execute(args):
    started = time.perf_counter()
    timed_out = False
    try:
        result = subprocess.run(
            [str(TARGET), *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=2,
        )
        returncode = result.returncode
        stdout = result.stdout
        stderr = result.stderr
    except subprocess.TimeoutExpired as error:
        timed_out = True
        returncode = None
        stdout = error.stdout or b""
        stderr = error.stderr or b""
    elapsed = time.perf_counter() - started
    category = classify(stderr, returncode or 0, timed_out)
    return {
        "returncode": returncode,
        "elapsed_seconds": elapsed,
        "category": category,
        "stdout": stdout.decode("utf-8", "replace"),
        "stderr": stderr.decode("utf-8", "replace"),
    }


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    cases = [
        {"id": "normal_short", "args": ["user"]},
        {"id": "normal_boundary", "args": ["A" * 22]},
        {"id": "incorrect_missing_arg", "args": []},
        {"id": "incorrect_extra_arg", "args": ["one", "two"]},
        {"id": "overflow_ascii", "args": ["A" * 100]},
    ]

    try:
        mutated = subprocess.run(
            ["radamsa"],
            input=b"user",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
        ).stdout
        if b"\x00" not in mutated:
            cases.append({"id": "radamsa_mutation", "args": [mutated.decode("utf-8", "replace")]} )
    except (FileNotFoundError, subprocess.CalledProcessError) as error:
        cases.append({"id": "radamsa_unavailable", "args": [], "environment_error": repr(error)})

    records = []
    for case in cases:
        record = {"id": case["id"]}
        if "environment_error" in case:
            record.update({"category": "environment_problem", "error": case["environment_error"]})
        else:
            record.update(execute(case["args"]))
        record["args_count"] = len(case["args"])
        record["input_size_bytes"] = sum(len(value.encode("utf-8", "replace")) for value in case["args"])
        records.append(record)

    report = OUTPUT / "activity1_results.json"
    report.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(records, indent=2, ensure_ascii=False))
    print(f"Resultados guardados en {report}")


if __name__ == "__main__":
    main()
