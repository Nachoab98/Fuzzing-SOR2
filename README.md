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
python3 scripts/probe_activity1.py
python3 scripts/classify_existing_payloads.py
python3 scripts/baseline_radamsa.py --executions 1000 --seed 20261026
python3 scripts/train_classifier.py
python3 scripts/ml_selector.py --candidates 2000 --execute 1000
python3 scripts/run_comparison.py --campaigns 5 --executions 1000 --candidates 2000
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

## Resultados pendientes

Las campañas finales de 1.000 ejecuciones y cinco repeticiones por estrategia deben ejecutarse y conservarse antes de informar resultados definitivos.
