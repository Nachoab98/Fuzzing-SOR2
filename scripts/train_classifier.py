#!/usr/bin/env python3
import argparse
import json
import math
import joblib
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]


def entropy(data):
    if not data:
        return 0.0
    counts = Counter(data)
    size = len(data)
    return -sum((count / size) * math.log2(count / size) for count in counts.values())


def extract_features(payload, seed_size=0):
    if not payload:
        printable = 0.0
    else:
        printable = sum(32 <= b <= 126 for b in payload) / len(payload)

    categories = {
        "control_bytes": sum(b < 32 for b in payload),
        "printable_bytes": sum(32 <= b <= 126 for b in payload),
        "whitespace_bytes": sum(b in (9, 10, 13, 32) for b in payload),
        "ascii_letters_bytes": sum(65 <= b <= 90 or 97 <= b <= 122 for b in payload),
        "ascii_digits_bytes": sum(48 <= b <= 57 for b in payload),
        "punctuation_bytes": sum(not (b < 32 or b in range(48, 58) or b in range(65, 91) or b in range(97, 123) or b > 126) for b in payload),
        "high_bytes": sum(b >= 127 for b in payload),
        "nul_bytes": sum(b == 0 for b in payload),
    }
    return {
        "length": len(payload),
        "distinct_bytes": len(set(payload)),
        "printable_proportion": printable,
        "entropy": entropy(payload),
        **categories,
        "size_difference_seed": len(payload) - seed_size,
    }


def load_existing_reclassification():
    path = ROOT / "experiment" / "campanas_en_desuso" / "training" / "balanced" / "asan_reclassification.json"
    records = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for record in records:
        payload_ref = str(record["payload"])
        old_prefix = "experiment/balanced/"
        if payload_ref.startswith(old_prefix):
            payload_ref = "experiment/campanas_en_desuso/training/balanced/" + payload_ref[len(old_prefix):]
        payload_path = ROOT / payload_ref
        payload = payload_path.read_bytes()
        row = extract_features(payload, seed_size=0)
        row["label"] = 1 if record["category"] == "memory_error_confirmed" else 0
        row["family"] = "unknown_legacy"
        row["payload"] = record["payload"]
        row["campaign"] = "balanced_legacy"
        rows.append(row)
    return pd.DataFrame(rows)


def load_campaign_csv(csv_path):
    df = pd.read_csv(csv_path)
    seed_sizes = {
        seed_path.name: len(seed_path.read_bytes())
        for seed_path in ROOT.glob("seeds/**/*.txt")
    }
    validation_path = ROOT / "experiment" / "training_positive_revalidation.json"
    validation_records = json.loads(validation_path.read_text(encoding="utf-8"))
    validation = {str(record["id"]): record["reclassification"] for record in validation_records}
    rows = []
    for _, record in df.iterrows():
        category = record["category"]
        if category == "memory_error_confirmed":
            if validation.get(str(record["id"])) not in {"specific_asan_report", "asan_error_without_summary"}:
                continue
        elif category != "normal":
            continue
        payload_path = ROOT / str(record["payload_file"])
        payload = payload_path.read_bytes() if payload_path.exists() else b""
        source_seed = str(record["source_seed"])
        seed_size = seed_sizes.get(source_seed, len(source_seed.encode("utf-8")))
        row = extract_features(payload, seed_size=seed_size)
        row["label"] = 1 if category == "memory_error_confirmed" else 0
        row["family"] = f"{record['campaign_seed']}:{record['source_seed']}"
        row["payload"] = str(record["payload_file"])
        row["campaign"] = str(record["campaign_seed"])
        rows.append(row)
    frame = pd.DataFrame(rows)
    frame.attrs["source_rows"] = len(df)
    frame.attrs["excluded_rows"] = len(df) - len(frame)
    return frame


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign-csv", type=str, default="")
    parser.add_argument("--output-dir", type=str, default="models/trained")
    args = parser.parse_args()

    if args.campaign_csv:
        frame = load_campaign_csv(ROOT / args.campaign_csv)
        split_mode = "campaign_family"
    else:
        frame = load_existing_reclassification()
        split_mode = "legacy_random"

    if len(frame) < 10 or len(set(frame["label"])) < 2:
        raise RuntimeError("Dataset insuficiente: se requieren al menos 10 filas y ambas clases.")

    feature_columns = [column for column in frame.columns if column not in {"label", "family", "payload", "campaign"}]
    X = frame[feature_columns]
    y = frame["label"]

    if split_mode == "campaign_family":
        families = frame["family"]
        if len(set(families)) < 2:
            raise RuntimeError("Se necesitan al menos dos familias de semillas para separar entrenamiento y validación.")
        splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=20261026)
        train_idx, test_idx = next(splitter.split(X, y, groups=families))
        X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
        y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
        split_detail = {
            "mode": split_mode,
            "train_families": sorted(set(families.iloc[train_idx])),
            "test_families": sorted(set(families.iloc[test_idx])),
        }
    else:
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, random_state=20261026, stratify=y
        )
        split_detail = {
            "mode": split_mode,
            "warning": "El dataset legado no conserva familias/campañas de origen; esta división no demuestra generalización por semillas.",
        }

    models = {
        "logistic_regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, class_weight="balanced", random_state=20261026)),
        "random_forest": RandomForestClassifier(n_estimators=200, random_state=20261026, class_weight="balanced", n_jobs=-1),
    }

    results = {}
    output_dir = ROOT / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    for name, model in models.items():
        training_started = time.perf_counter()
        model.fit(X_train, y_train)
        training_seconds = time.perf_counter() - training_started
        prediction = model.predict(X_test)
        results[name] = {
            "training_seconds": training_seconds,
            "accuracy": float(accuracy_score(y_test, prediction)),
            "balanced_accuracy": float(balanced_accuracy_score(y_test, prediction)),
            "classification_report": classification_report(y_test, prediction, output_dict=True, zero_division=0),
            "confusion_matrix": confusion_matrix(y_test, prediction).tolist(),
        }
        joblib.dump(model, output_dir / f"{name}.joblib")

    report = {
        "rows": len(frame),
        "source_rows": frame.attrs.get("source_rows", len(frame)),
        "excluded_nonconclusive_rows": frame.attrs.get("excluded_rows", 0),
        "positive_rows": int(y.sum()),
        "negative_rows": int(len(y) - y.sum()),
        "feature_columns": feature_columns,
        "split": split_detail,
        "results": results,
    }
    (output_dir / "training_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
