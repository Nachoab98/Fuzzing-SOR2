# Comandos y registro del experimento

Los tiempos y resultados deben copiarse desde los logs JSON/CSV reales. No completar manualmente con resultados estimados.

## Construcción

```bash
docker compose build
docker compose run --rm fuzzing bash scripts/build.sh
```

Dentro del contenedor:

```bash
python3 scripts/classify_existing_payloads.py
python3 scripts/train_classifier.py
python3 scripts/run_comparison.py --campaigns 5 --executions 1000 --candidates 2000 --base-seed 300000
python3 scripts/summarize_comparison.py
```

## Registro de salida

Ejemplo de redirección:

```bash
docker run --rm -v "$PWD:/workspace" fuzzing_a5-fuzzing:latest bash -lc 'cd /workspace && python3 scripts/run_comparison.py --campaigns 5 --executions 1000 --candidates 2000 --base-seed 300000' 2>&1 | tee experiment/final_experiment_output.log
```

## Cobertura uniforme

Para cada campaña B0 y M1, se ejecuta:

```bash
python3 scripts/coverage.py --payload-csv experiment/radamsa_baseline/campaign_SEED.csv --name b0_SEED
python3 scripts/coverage.py --payload-csv experiment/ml_prioritization/campaign_SEED.csv --name m1_SEED
```
