#!/usr/bin/env python3
"""Read-only consistency check for the final report's saved experiment artifacts.

This script does not compile targets, execute campaigns, or rewrite results.
Run it from the repository root with: python3 scripts/verify_final_artifacts.py
"""

import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COMPARISON_SEEDS = [702000, 704000, 706000, 708000, 710000]
TIME_SEEDS = [1050000, 1080000, 1110000, 1140000, 1170000]
ACCEPTED_POSITIVE_LABELS = {
    "specific_asan_report",
    "asan_error_without_summary",
}


class Audit:
    def __init__(self):
        self.checks = 0
        self.errors = []

    def require(self, condition, message):
        self.checks += 1
        if not condition:
            self.errors.append(message)

    def file(self, relative_path):
        path = ROOT / relative_path
        self.require(path.is_file(), f"Falta el archivo: {relative_path}")
        return path


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def close(actual, expected, tolerance=1e-6):
    return math.isclose(float(actual), float(expected), rel_tol=0, abs_tol=tolerance)


def main():
    audit = Audit()

    # Final comparison: 5 paired campaigns and their saved target inputs.
    table_path = audit.file("experiment/comparison/campaign_table.csv")
    aggregate_path = audit.file("experiment/comparison/aggregate.json")
    orchestrator_path = audit.file("experiment/comparison/comparison_summary.json")
    table = read_csv(table_path) if table_path.exists() else []
    seeds_in_table = [int(row["seed"]) for row in table]
    audit.require(seeds_in_table == COMPARISON_SEEDS,
                  f"Semillas de comparación inesperadas: {seeds_in_table}")

    for seed in COMPARISON_SEEDS:
        for strategy, folder in (("B0", "radamsa_baseline"), ("M1", "ml_prioritization")):
            csv_path = audit.file(f"experiment/{folder}/campaign_{seed}.csv")
            summary_path = audit.file(f"experiment/{folder}/campaign_{seed}_summary.json")
            rows = read_csv(csv_path) if csv_path.exists() else []
            audit.require(len(rows) == 1000,
                          f"{strategy} {seed}: se esperaban 1000 registros, hay {len(rows)}")
            audit.require(all(int(row["campaign_seed"]) == seed for row in rows),
                          f"{strategy} {seed}: CSV contiene otra semilla")
            for row in rows:
                payload = row.get("payload_file", "")
                if payload:
                    audit.require((ROOT / payload).is_file(),
                                  f"Payload ausente en {strategy} {seed}: {payload}")
            if summary_path.exists():
                summary = read_json(summary_path)
                audit.require(summary.get("campaign_seed") == seed,
                              f"Resumen {strategy} {seed}: semilla incorrecta")

    if table:
        audit.require(all(int(row["B0_executions"]) == 1000 and
                          int(row["M1_executions"]) == 1000 for row in table),
                      "La tabla final no conserva 1000 ejecuciones por brazo")
    if aggregate_path.exists():
        aggregate = read_json(aggregate_path)
        audit.require(close(aggregate["mean"]["B0_confirmed_ASan"], 328.2),
                      "Media B0 de reportes ASan no coincide con la cifra publicada")
        audit.require(close(aggregate["mean"]["M1_confirmed_ASan"], 664.8),
                      "Media M1 de reportes ASan no coincide con la cifra publicada")
        audit.require(close(aggregate["mean"]["B0_first_confirmed_seconds"], 1.2045715706030022),
                      "Tiempo B0 al primer ASan no coincide con los datos guardados")
        audit.require(close(aggregate["mean"]["M1_first_confirmed_seconds"], 137.60002294000006),
                      "Tiempo M1 al primer ASan no coincide con los datos guardados")
    if orchestrator_path.exists():
        orchestrator = read_json(orchestrator_path)
        audit.require(orchestrator.get("base_seed") == 700000 and
                      orchestrator.get("seed_spacing") == 2000,
                      "El orquestador no documenta base 700000 y paso 2000")
        actual_seeds = [item["B0"]["campaign_seed"] for item in orchestrator.get("campaign_results", [])]
        audit.require(actual_seeds == COMPARISON_SEEDS,
                      f"El resumen del orquestador refiere semillas distintas: {actual_seeds}")

    # Coverage summary for the same ten final campaigns.
    coverage_path = audit.file("experiment/coverage/coverage_summary.csv")
    coverage = read_csv(coverage_path) if coverage_path.exists() else []
    final_coverage = [row for row in coverage if int(row.get("seed", -1)) in COMPARISON_SEEDS]
    audit.require(len(final_coverage) == 10,
                  f"Se esperaban 10 filas de cobertura final; hay {len(final_coverage)}")
    audit.require(all(close(row["line_coverage_percent"], 80) and
                      close(row["function_coverage_percent"], 100) for row in final_coverage),
                  "La cobertura final no coincide con 80% de líneas y 100% de funciones")
    for seed in COMPARISON_SEEDS:
        for strategy in ("b0", "m1"):
            audit.file(f"experiment/coverage/{strategy}_{seed}/coverage.info")

    # Training set, positive reproduction evidence, and serialized models.
    train_csv_path = audit.file("experiment/radamsa_baseline/campaign_410100.csv")
    revalidation_path = audit.file("experiment/training_positive_revalidation.json")
    training_report_path = audit.file("models/training_campaign/training_report.json")
    rf_path = audit.file("models/training_campaign/random_forest.joblib")
    lr_path = audit.file("models/training_campaign/logistic_regression.joblib")
    train_rows = read_csv(train_csv_path) if train_csv_path.exists() else []
    audit.require(len(train_rows) == 1000, "La campaña de entrenamiento no tiene 1000 filas")
    categories = Counter(row["category"] for row in train_rows)
    audit.require(categories["normal"] == 707 and categories["memory_error_confirmed"] == 143,
                  f"Categorías de entrenamiento inesperadas: {dict(categories)}")
    revalidation = read_json(revalidation_path) if revalidation_path.exists() else []
    revalidation_counts = Counter(row["reclassification"] for row in revalidation)
    accepted_positives = sum(revalidation_counts[label] for label in ACCEPTED_POSITIVE_LABELS)
    audit.require(len(revalidation) == 143 and accepted_positives == 116,
                  f"Revalidación positiva inesperada: {dict(revalidation_counts)}")
    for row in revalidation:
        audit.require((ROOT / row["payload_file"]).is_file(),
                      f"Falta payload revalidado: {row['payload_file']}")
    if training_report_path.exists():
        training_report = read_json(training_report_path)
        audit.require((training_report.get("source_rows"), training_report.get("rows"),
                       training_report.get("excluded_nonconclusive_rows"),
                       training_report.get("positive_rows"), training_report.get("negative_rows"))
                      == (1000, 823, 177, 116, 707),
                      "El reporte del modelo no coincide con el dataset revalidado")
        audit.require(training_report.get("split", {}).get("mode") == "campaign_family" and
                      len(training_report.get("split", {}).get("train_families", [])) == 3 and
                      len(training_report.get("split", {}).get("test_families", [])) == 2,
                      "La validación del modelo no separa las cinco familias esperadas")
        results = training_report.get("results", {})
        audit.require(close(results.get("random_forest", {}).get("balanced_accuracy", -1), 1.0),
                      "Métrica de Random Forest no coincide con training_report.json")
        audit.require(close(results.get("logistic_regression", {}).get("balanced_accuracy", -1),
                            0.8591171760774212),
                      "Métrica de regresión logística no coincide con training_report.json")

    # Time-budget runs: only inspect their persisted summaries/events/payloads.
    time_summary_path = audit.file("experiment/time_budget/time_budget_summary.json")
    audit.file("experiment/time_budget/campaign_summary.csv")
    audit.file("experiment/time_budget/time_curves.csv")
    audit.file("experiment/time_budget/time_budget_curve.png")
    if time_summary_path.exists():
        time_report = read_json(time_summary_path)
        audit.require(time_report.get("campaign_seeds") == TIME_SEEDS and
                      time_report.get("paired_campaigns") == 5,
                      "Las semillas del presupuesto temporal no coinciden con el informe")
        audit.require(len(time_report.get("campaigns", [])) == 10,
                      "El resumen temporal no contiene las diez campañas")
        for seed in TIME_SEEDS:
            for strategy in ("b0", "m1"):
                run_id = f"{strategy}_{seed}"
                summary_file = audit.file(f"experiment/time_budget/{run_id}/summary.json")
                event_file = audit.file(f"experiment/time_budget/{run_id}/events.csv")
                if event_file.exists():
                    for row in read_csv(event_file):
                        payload = row.get("payload_file", "")
                        if payload:
                            audit.require((ROOT / payload).is_file(),
                                          f"Payload temporal ausente: {payload}")
                if summary_file.exists():
                    saved = read_json(summary_file)
                    audit.require(saved.get("campaign_seed") == seed and
                                  saved.get("strategy") == strategy and
                                  close(saved.get("budget_seconds", -1), 30),
                                  f"Resumen temporal inválido: {run_id}")
        means = time_report["aggregate"]
        audit.require(close(means["B0"]["mean"]["confirmed_asan_reports"], 60.8) and
                      close(means["M1"]["mean"]["confirmed_asan_reports"], 66.2),
                      "Medias ASan temporales no coinciden con los resultados publicados")
        audit.require(close(means["B0"]["mean"]["first_confirmed_asan_seconds"], 0.4239419800025644) and
                      close(means["M1"]["mean"]["first_confirmed_asan_seconds"], 12.00706468020071),
                      "Tiempo al primer ASan temporal no coincide con los resultados guardados")

        # Reconcile M1 candidates across batch decisions, execution attempts,
        # and campaign closure; a partial unscored batch is neither selected
        # nor discarded, and selected candidates can remain pending.
        candidate_totals = Counter()
        maximum_overrun = 0.0
        for seed in TIME_SEEDS:
            run_id = f"m1_{seed}"
            summary_file = ROOT / "experiment" / "time_budget" / run_id / "summary.json"
            event_file = ROOT / "experiment" / "time_budget" / run_id / "events.csv"
            if not (summary_file.exists() and event_file.exists()):
                continue
            saved = read_json(summary_file)
            events = read_csv(event_file)
            batches = [row for row in events if row["event_type"] == "candidate_batch"]
            attempts = [row for row in events if row["event_type"] == "target_execution"]
            generated = int(saved["generated_candidates"])
            scored = sum(int(row["batch_generated"] or 0) for row in batches)
            selected = sum(int(row["batch_selected"] or 0) for row in batches)
            discarded = sum(int(row["batch_discarded"] or 0) for row in batches)
            environment_errors = sum(row["category"] == "environment_problem" for row in attempts)
            pending = selected - len(attempts)
            unscored = generated - scored
            candidate_totals.update({
                "generated": generated,
                "scored": scored,
                "selected": selected,
                "discarded": discarded,
                "target_invocations": int(saved["target_executions"]),
                "target_attempts": len(attempts),
                "environment_errors": environment_errors,
                "pending": pending,
                "unscored": unscored,
            })
            maximum_overrun = max(maximum_overrun, float(saved["budget_overrun_seconds"]))
            audit.require(generated == scored + unscored and scored == selected + discarded,
                          f"Conteo de candidatos M1 inconsistente: {run_id}")
            audit.require(int(saved["target_executions"]) ==
                          len(attempts) - environment_errors and pending >= 0,
                          f"Ejecuciones o pendientes M1 inconsistentes: {run_id}")
        expected_candidate_totals = {
            "generated": 1043, "scored": 1000, "selected": 500, "discarded": 500,
            "target_invocations": 371, "target_attempts": 374,
            "environment_errors": 3, "pending": 126, "unscored": 43,
        }
        audit.require(candidate_totals == expected_candidate_totals,
                      f"Conteos agregados M1 inesperados: {dict(candidate_totals)}")
        audit.require(maximum_overrun <= 0.028 and close(maximum_overrun, 0.027575566004088614,
                                                        tolerance=1e-9),
                      f"Sobrepaso temporal máximo inesperado: {maximum_overrun}")

    # Confirm the implementation measures M1's first finding from strategy start,
    # before generation, rather than from the start of target execution.
    selector_path = audit.file("scripts/ml_selector.py")
    selector = selector_path.read_text(encoding="utf-8") if selector_path.exists() else ""
    campaign_start = selector.find("started_campaign = time.perf_counter()")
    generation_start = selector.find("started_generation = time.perf_counter()")
    first_report = selector.find("first_confirmed_elapsed = time.perf_counter() - started_campaign")
    audit.require(0 <= campaign_start < generation_start < first_report,
                  "El selector no mide el primer reporte desde el inicio de la estrategia")
    training_script = audit.file("scripts/train_classifier.py")
    train_source = training_script.read_text(encoding="utf-8") if training_script.exists() else ""
    audit.require('training_positive_revalidation.json' in train_source and
                  'specific_asan_report' in train_source and
                  'asan_error_without_summary' in train_source,
                  "El entrenamiento no usa la revalidación positiva final")

    # Correction proof, logs, plots, code, model artifacts, and final report files.
    fixed_path = audit.file("experiment/activity6/fixed_results.json")
    source_path = audit.file("target/insert_fixed.c")
    if fixed_path.exists() and source_path.exists():
        fixed = read_json(fixed_path)
        digest = hashlib.sha256(source_path.read_bytes()).hexdigest()
        audit.require(fixed.get("all_passed") is True and
                      all(case.get("passed") for case in fixed.get("cases", [])),
                      "La evidencia de la corrección contiene casos fallidos")
        audit.require(fixed.get("source_sha256") == digest,
                      "La evidencia de la corrección no corresponde al insert_fixed.c actual")
    for path in (
        "experiment/final_corrected_700000.log",
        "experiment/campanas_en_desuso/README.md",
        "experiment/comparison/comparison_plot.png",
        "experiment/comparison/architecture_b0_m1.png",
        "informe/TPFinal_SOR2_2026_2s_Ignacio_Aranda_Bao.docx",
        "informe/TPFinal_SOR2_2026_2s_Ignacio_Aranda_Bao.pdf",
    ):
        audit.file(path)

    if audit.errors:
        print(f"FALLÓ: {len(audit.errors)} de {audit.checks} comprobaciones")
        for error in audit.errors:
            print(f"- {error}")
        return 1
    print(f"OK: {audit.checks} comprobaciones de artefactos, métricas y código; no se ejecutaron campañas.")
    print("Comparación final: 702000–710000; presupuesto temporal: 1050000–1170000.")
    print("Entrenamiento: 823 casos (116 positivos revalidados, 707 normales).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
