# Fuzzing A5 — Radamsa y priorización ML

## Objetivo

Comparar Radamsa sin priorización (B0) con un selector basado en clasificación supervisada (M1) sobre `target/insert.c`, observando errores con ASan y cobertura con gcov/lcov.

## Entorno

El entorno de reproducción está definido por `Dockerfile` y `docker-compose.yml`. No requiere AFL++ ni redes neuronales.

Desde PowerShell:

```powershell
docker compose build
docker compose run --rm fuzzing bash
```

Los comandos siguientes se ejecutan dentro del contenedor, desde `/workspace`.

## Resultados finales incluidos

| Componente | Artefactos canónicos |
|---|---|
| Entrenamiento | `experiment/radamsa_baseline/campaign_410100.csv`, `payloads/campaign_410100/`, `experiment/training_positive_revalidation.json` |
| Modelo | `models/training_campaign/random_forest.joblib`, `logistic_regression.joblib`, `training_report.json` |
| Comparación B0/M1 por ejecuciones | Semillas **702000, 704000, 706000, 708000 y 710000**; CSV, resumen JSON y payloads por campaña bajo `experiment/radamsa_baseline/` y `experiment/ml_prioritization/` |
| Resumen y gráficos | `experiment/comparison/campaign_table.csv`, `aggregate.json`, `comparison_summary.json`, `comparison_plot.png` |
| Cobertura | `experiment/coverage/coverage_summary.csv`, `coverage_summary.json` y diez `coverage.info` finales |
| Presupuesto temporal | Cinco parejas, semillas **1050000, 1080000, 1110000, 1140000 y 1170000**, 30 s nominales; cada corrida conserva `events.csv`, `summary.json` y payloads |
| Resumen temporal | `experiment/time_budget/campaign_summary.csv`, `time_curves.csv`, `time_budget_summary.json`, `time_budget_curve.png` |
| Corrección de `insert.c` | `target/insert_fixed.c`, `scripts/probe_fixed.py`, `experiment/activity6/fixed_results.json` |
| Logs de la comparación final | `experiment/final_corrected_700000.log` y `experiment/finalization_700000.log` |

La semilla base `700000` del orquestador produce los identificadores 702000–710000: `run_comparison.py` suma un paso de 2.000 antes de cada una de las cinco campañas. Los archivos de campañas 500100–500500 y los pilotos temporales anteriores se conservan como historial y no son los resultados finales del informe.

Las cifras que identifican esta versión son: en 1.000 ejecuciones, M1 promedió 664,8 reportes ASan y B0 328,2; con 30 s, M1 promedió 66,2 y B0 60,8. La cobertura de ambas estrategias fue 80 % de líneas y 100 % de funciones. El clasificador se entrenó con 823 casos concluyentes (116 positivos revalidados, 707 normales); la exactitud balanceada guardada es 1,00 para Random Forest y 0,859 para regresión logística.

Los payloads finales de entrenamiento, comparación y presupuesto temporal están excluidos del contexto `COPY` de Docker para no inflar la imagen, pero `.gitignore` los deja visibles para versionarlos. `docker compose run` monta el repositorio en `/workspace`, por lo que las corridas pueden leerlos.

`experiment/training_positive_revalidation.json` es la evidencia que consume el entrenamiento final: solo conserva como positivos los casos que vuelven a producir un diagnóstico ASan explícito. `experiment/training_ambiguous_revalidation.json` es evidencia suplementaria histórica y no es entrada del modelo final.

## Verificar el checkout sin repetir experimentos

Este control es de solo lectura: comprueba que estén los artefactos finales, que sus rutas existan, que las semillas y métricas coincidan, que los payloads estén disponibles y que el selector mida el primer reporte desde el inicio de la estrategia. No compila ni ejecuta campañas.

```bash
python3 scripts/verify_final_artifacts.py
```

La verificación final espera 823 ejemplos de entrenamiento (116 positivos revalidados y 707 normales), diez campañas de comparación, diez campañas temporales y cuatro casos aprobados para la corrección de `insert.c`.

## Reproducir los experimentos definitivos

Estos comandos regeneran resultados y pueden reemplazar archivos de salida existentes. No se ejecutaron durante la comprobación de este checkout.

### Preparar binarios y entrenar el clasificador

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

Aunque el script conserva el nombre `revalidate_ambiguous.py`, reproduce los positivos ASan de `campaign_410100.csv` y escribe `experiment/training_positive_revalidation.json`.

### Comparación de cinco campañas B0/M1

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
  2>&1 | tee experiment/finalization_700000.log
```

El script de finalización consolida comparación, calcula cobertura por campaña y genera el resumen correspondiente.

### Presupuesto temporal de 30 segundos

```bash
set -o pipefail
bash scripts/run_time_budget_suite.sh 2>&1 | tee experiment/time_budget/final_run.log
```

El conjunto ejecuta B0 y M1 para las cinco semillas temporales, usa lotes M1 de hasta 200 candidatos y selecciona el 50 %. Después genera tablas, curva y resumen agregado. El límite es nominal; los resultados guardados conservan el tiempo efectivo de cierre.

En M1, «generado» cuenta cada payload producido; «descartado» cuenta los evaluados que quedaron fuera de la mitad mejor puntuada; «seleccionado» es esa mitad; y «ejecutado» cuenta las invocaciones al programa objetivo. Un lote parcial generado cuando ya no queda presupuesto puede quedar sin puntuar, por lo que no es seleccionado ni descartado. Los seleccionados que no alcanzan turno de ejecución al cerrar el presupuesto quedan pendientes en esa campaña: no se trasladan a otra.

La lectura conjunta de los cinco `events.csv` M1 confirma 1.043 candidatos generados: 1.000 puntuados, de los cuales 500 fueron seleccionados y 500 descartados, más 43 del lote final parcial que quedó sin puntuar. De los 500 seleccionados, hubo 374 intentos registrados: 371 invocaciones al objetivo y 3 errores de entorno que impidieron lanzarlo; los otros 126 seleccionados quedaron pendientes al cierre. Estos conteos describen los artefactos ya guardados, no son nuevas mediciones.

El presupuesto nominal comienza en 30 s y abarca generación, extracción de características, inferencia, selección y ejecución. El tiempo efectivo se registra al completar la operación en curso y su registro; en las diez corridas guardadas el sobrepaso máximo fue 0,0276 s (≈0,028 s). Por eso 30 s es el límite nominal y hasta 30,028 s es el mayor cierre efectivo observado; no se modifica el presupuesto nominal.

Al terminar, volver a ejecutar `python3 scripts/verify_final_artifacts.py` comprueba la integridad de los artefactos sin volver a ejecutar las campañas.

## Estructura del proyecto

- `target/`: objetivo original, versión corregida y compilaciones.
- `scripts/`: entrenamiento, revalidación, selección, campañas, cobertura, resumen y verificación estática de artefactos.
- `seeds/training/`, `seeds/testing/`: corpus de entrenamiento y corpus de prueba.
- `experiment/`: datasets, payloads, eventos, resúmenes, logs, cobertura y gráficos.
- `models/training_campaign/`: modelos y métricas de entrenamiento finales.
- `docs/`: explicación técnica del proyecto.
- `informe/`: informe final y fuentes editables.
- `defensa/`: presentación de defensa.
