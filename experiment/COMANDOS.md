# Comandos y registro del experimento

Los tiempos y resultados deben copiarse desde los logs JSON/CSV reales. No completar manualmente con resultados estimados.

## Protocolo corregido

El entrenamiento usa `seeds/training/`. Cada positivo se reproduce y debe volver a generar `ERROR: AddressSanitizer` o `SUMMARY: AddressSanitizer`. Timeouts, problemas del entorno, abortos sin diagnóstico y positivos no reproducidos se excluyen.

Las campañas 500000 quedan supersedidas por problemas de reproducibilidad. La repetición corregida usa `seeds/testing/`, payloads persistidos por campaña y rangos de semillas no solapados. Para 1.000 ejecuciones y 2.000 candidatos, los IDs esperados son 702000, 704000, 706000, 708000 y 710000.

## Construcción

```bash
docker compose build
docker compose run --rm fuzzing bash scripts/build.sh
```

Dentro del contenedor:

```bash
python3 scripts/baseline_radamsa.py --executions 1000 --seed 410100 --seeds-dir seeds/training
python3 scripts/revalidate_ambiguous.py
python3 scripts/train_classifier.py --campaign-csv experiment/radamsa_baseline/campaign_410100.csv --output-dir models/training_campaign
python3 scripts/run_comparison.py --campaigns 5 --executions 1000 --candidates 2000 --base-seed 700000 --seed-dir seeds/testing --model models/training_campaign/random_forest.joblib
python3 scripts/summarize_comparison.py
```

## Registro de salida

El orquestador escribe un resumen JSON por campaña en CSV y JSON; la salida global se conserva en `experiment/final_corrected_700000.log`.

```bash
docker run --rm -v "$PWD:/workspace" fuzzing_a5-fuzzing:latest bash -lc 'cd /workspace && python3 scripts/run_comparison.py --campaigns 5 --executions 1000 --candidates 2000 --base-seed 300000' 2>&1 | tee experiment/final_experiment_output.log
```

## Cobertura uniforme

Para cada campaña B0 y M1, se ejecuta:

```bash
python3 scripts/coverage.py --payload-csv experiment/radamsa_baseline/campaign_SEED.csv --name b0_SEED
python3 scripts/coverage.py --payload-csv experiment/ml_prioritization/campaign_SEED.csv --name m1_SEED
```

Al terminar las diez campañas:

```bash
bash scripts/finalize_experiment.sh
```

## Archivos de evidencia

- `campaign_<seed>.csv`: entrada, semilla, hash, tiempo, código de salida, categoría y firma por ejecución.
- `campaign_<seed>_summary.json`: cantidades por categoría, throughput, tiempo total y fallos normalizados.
- `comparison_summary.json`: resultados B0/M1 por campaña.
- `final_corrected_700000.log`: comando del orquestador y respuesta final.
- `coverage/<strategy>_<seed>/coverage.info`: reporte lcov de cada campaña.
- `coverage/coverage_summary.csv`: consolidado de cobertura.
