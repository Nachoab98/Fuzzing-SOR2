# Fuzzing A5 — Radamsa y priorización ML

## Objetivo

Comparar Radamsa sin priorización (B0) con un selector propio basado en clasificación supervisada (M1) sobre `target/insert.c`, usando ASan y cobertura gcov/lcov.

## Entorno

El entorno reproducible está definido en `Dockerfile` y `docker-compose.yml`. No incluye ni exige AFL++ ni redes neuronales.

```powershell
docker compose build
docker compose run --rm fuzzing bash
```

Dentro del contenedor:

```bash
bash scripts/build.sh
python3 scripts/probe_fixed.py
python3 scripts/probe_activity1.py
python3 scripts/baseline_radamsa.py --executions 1000 --seed 410100 --seeds-dir seeds/training
python3 scripts/revalidate_ambiguous.py
python3 scripts/train_classifier.py --campaign-csv experiment/radamsa_baseline/campaign_410100.csv --output-dir models/training_campaign
python3 scripts/run_comparison.py --campaigns 5 --executions 1000 --candidates 2000 --base-seed 700000 --seed-dir seeds/testing --model models/training_campaign/random_forest.joblib
bash scripts/finalize_experiment.sh
```

## Archivos principales

- `target/insert.c`: programa original.
- `target/insert_fixed.c`: corrección verificable.
- `scripts/build.sh`: compilaciones normal, ASan y gcov.
- `scripts/probe_activity1.py`: pruebas de la Actividad 1.
- `scripts/baseline_radamsa.py`: baseline estructurado B0.
- `scripts/train_classifier.py`: características y entrenamiento.
- `scripts/ml_selector.py`: selección M1.
- `scripts/run_comparison.py`: campañas comparativas.
- `scripts/coverage.py`: medición uniforme lcov.
- `docs/`: puntos técnicos para el informe.
- `informe/secciones/`: informe académico separado por secciones.

## Regla de etiquetado

Solamente `memory_error_confirmed` se considera positivo y requiere un reporte ASan. Timeouts, terminaciones anormales sin confirmar y problemas del entorno no se etiquetan como fallos de memoria.

## Estado de resultados

Se completaron las cinco parejas B0/M1 de 1.000 ejecuciones (semillas 702000–710000) y su cobertura lcov. Los resúmenes están en `experiment/comparison/campaign_table.csv`, `aggregate.json` y `experiment/coverage/coverage_summary.csv`.

También se completaron cinco parejas temporales corregidas de 30 segundos (semillas 1050000–1170000). La curva y sus datos están en `experiment/time_budget/time_budget_curve.png`, `time_curves.csv`, `campaign_summary.csv` y `time_budget_summary.json`; cada campaña conserva `events.csv` y `summary.json`. Los pilotos temporales anteriores se mantienen como historial, pero no se usan como resultados finales.

La versión editable y PDF corregidos se generan con `python scripts/fill_report_template.py` y se guardan en `informe/TPFinal_SOR2_2026_2s_Ignacio_Aranda_Bao.docx` y `.pdf`. El paquete `python-docx` está incluido en `requirements.txt`. Las campañas 500100–500500 fueron supersedidas y no se citan como resultados válidos.
