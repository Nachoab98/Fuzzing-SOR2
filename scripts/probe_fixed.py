#!/usr/bin/env python3
"""Compile and verify the bounds-checked target, saving reproducible evidence."""

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "target" / "insert_fixed.c"
BINARY = ROOT / "target" / "insert_fixed_asan"
OUTPUT = ROOT / "experiment" / "activity6" / "fixed_results.json"


def run_case(case_id: str, payload: str, expected_returncode: int, required_bytes: int):
    completed = subprocess.run(
        [str(BINARY), payload],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    stdout = completed.stdout
    stderr = completed.stderr
    has_asan_report = "AddressSanitizer" in stderr
    expected_query = f"Ejecutando: INSERT INTO tabla VALUES ('{payload}');\n"
    if expected_returncode == 0:
        passed = completed.returncode == 0 and stdout == expected_query and not stderr and not has_asan_report
    else:
        expected_message = (
            f"Entrada demasiado larga: se requieren {required_bytes} bytes, disponibles 50\n"
        )
        passed = completed.returncode == expected_returncode and stdout == "" and stderr == expected_message and not has_asan_report

    return {
        "id": case_id,
        "input_bytes": len(payload.encode("utf-8")),
        "required_bytes": required_bytes,
        "expected_returncode": expected_returncode,
        "returncode": completed.returncode,
        "stdout": stdout,
        "stderr": stderr,
        "asan_report": has_asan_report,
        "passed": passed,
    }


def main() -> int:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    compiler_version = subprocess.run(
        ["gcc", "--version"], capture_output=True, text=True, check=True
    ).stdout.splitlines()[0]
    compile_command = [
        "gcc",
        "-O1",
        "-g",
        "-fsanitize=address",
        "-fno-omit-frame-pointer",
        str(SOURCE),
        "-o",
        str(BINARY),
    ]
    compile_result = subprocess.run(compile_command, capture_output=True, text=True, check=False)
    if compile_result.returncode != 0:
        raise RuntimeError(f"No se pudo compilar insert_fixed.c:\n{compile_result.stderr}")

    cases = [
        run_case("short_input", "user", 0, 35),
        run_case("maximum_accepted_19_bytes", "A" * 19, 0, 50),
        run_case("first_rejected_20_bytes", "A" * 20, 1, 51),
        run_case("rejected_58_bytes", "A" * 58, 1, 89),
    ]
    result = {
        "compiled_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": "target/insert_fixed.c",
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "binary": "target/insert_fixed_asan",
        "compiler": compiler_version,
        "compile_command": "gcc -O1 -g -fsanitize=address -fno-omit-frame-pointer target/insert_fixed.c -o target/insert_fixed_asan",
        "buffer_bytes": 50,
        "formula_ascii": "27 prefix + input bytes + 3 suffix + 1 NUL",
        "cases": cases,
        "all_passed": all(case["passed"] for case in cases),
    }
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"Evidencia guardada en {OUTPUT.relative_to(ROOT)}")
    return 0 if result["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
