#!/usr/bin/env python3
import json
import platform
import subprocess
from pathlib import Path

import sklearn
import pandas
import matplotlib

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "experiment" / "environment.json"


def command_output(command):
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=10).stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return "not available"


def main():
    report = {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "gcc": command_output(["gcc", "--version"]),
        "gdb": command_output(["gdb", "--version"]),
        "lcov": command_output(["lcov", "--version"]),
        "radamsa": command_output(["radamsa", "--version"]),
        "scikit_learn": sklearn.__version__,
        "pandas": pandas.__version__,
        "matplotlib": matplotlib.__version__,
    }
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
