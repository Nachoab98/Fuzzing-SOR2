# Comandos para reproducir la versión final

La guía canónica y el inventario de artefactos están en `README.md`. Este archivo conserva los comandos experimentales precisos. La comprobación actual no vuelve a ejecutar campañas.

## Entrada al contenedor

```powershell
docker compose build
docker compose run --rm fuzzing bash
```

Los comandos siguientes se ejecutan dentro de `/workspace`.

## Preparación y entrenamiento

```bash
bash scripts/build.sh
python3 scripts/probe_fixed.py
python3 scripts/probe_activity1.py
python3 scripts/baseline_radamsa.py --executions 1000 --seed 410100 --seeds-dir seeds/training
python3 scripts/revalidate_ambiguous.py
python3 scripts/train_classifier.py \
  --campaign-csv experiment/radamsa_baseline/campaign_410100.csv \
  --output-dir models/training_campaign
```

`revalidate_ambiguous.py` reproduce los positivos ASan del CSV de entrenamiento y guarda `experiment/training_positive_revalidation.json`. El entrenamiento consume esa evidencia; acepta `specific_asan_report` y `asan_error_without_summary`, conserva `normal` como negativo y excluye los demás casos.

## Comparación por ejecuciones y cobertura

```bash
python3 scripts/run_comparison.py \
  --campaigns 5 \
  --executions 1000 \
  --candidates 2000 \
  --base-seed 700000 \
  --seed-dir seeds/testing \
  --model models/training_campaign/random_forest.joblib \
  2>&1 | tee experiment/final_corrected_700000.log

bash scripts/finalize_experiment.sh \
  2>&1 | tee experiment/finalization_final_700000.log
```

El paso de semilla es 2.000; el comando genera 702000, 704000, 706000, 708000 y 710000. `finalize_experiment.sh` consolida la tabla y calcula cobertura para los diez brazos. Los CSV, resúmenes JSON, payloads y `coverage.info` quedan junto a cada campaña.

## Presupuesto temporal

```bash
set -o pipefail
bash scripts/run_time_budget_suite.sh 2>&1 | tee experiment/time_budget/final_run.log
```

El script ejecuta cinco parejas B0/M1 de 30 segundos nominales con semillas 1050000, 1080000, 1110000, 1140000 y 1170000. Guarda `events.csv`, `summary.json` y payloads por corrida; al terminar genera `campaign_summary.csv`, `time_curves.csv`, `time_budget_summary.json` y `time_budget_curve.png`.

En los artefactos M1, candidatos generados, descartados, seleccionados y ejecutados son conteos distintos. El lote que se generó pero no llegó a puntuarse queda sin selección/clasificación; los seleccionados que no alcanzan turno al cerrarse el presupuesto quedan pendientes y no pasan a otra campaña. En las cinco corridas guardadas hay 1.043 generados (1.000 puntuados y 43 sin puntuar), 500 seleccionados, 500 descartados, 371 invocaciones al objetivo, 3 errores de entorno al intentar lanzar candidatos y 126 seleccionados pendientes.

Los 30 s son el presupuesto nominal contado desde el inicio de la estrategia. El cierre efectivo incluye completar la operación en curso y registrar su evento; el máximo observado entre las diez corridas fue 30,0276 s (sobrepaso de 0,0276 s, aproximadamente 0,028 s).

## Verificación de artefactos guardados

```bash
python3 scripts/verify_final_artifacts.py
```

Este comando es de solo lectura: no compila programas ni ejecuta campañas. Comprueba seeds, tablas, payloads, modelos, métricas, logs, gráficos y la evidencia de la corrección de `insert.c`.

## Historial

Las campañas antiguas, los pilotos temporales, modelos y código legado se conservan en `experiment/campanas_en_desuso/`. No son la evidencia final citada en el informe. El log histórico de finalización se archivó porque mezclaba salidas antiguas; el comando de arriba crea un log nuevo si se repite el paso.
