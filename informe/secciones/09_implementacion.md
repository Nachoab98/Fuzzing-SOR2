# Implementación

## Componentes del prototipo

- `target/insert.c`: programa objetivo original.
- `scripts/build.sh`: compilación normal, ASan y gcov.
- `scripts/probe_activity1.py`: pruebas iniciales clasificadas.
- `Dockerfile` y `docker-compose.yml`: entorno Linux reproducible.
- `fuzzer.py` y `methods/balanced_fuzzer.py`: generación y recolección.
- `ml_classifier.py` y `models/ml_classifier.py`: características y entrenamiento.
- `scripts/baseline_radamsa.py`: baseline B0 con CSV por ejecución y payloads aislados por campaña.
- `scripts/revalidate_ambiguous.py`: reproducción de positivos ASan del corpus de entrenamiento.
- `scripts/train_classifier.py`: características, exclusión de no concluyentes y validación agrupada por familia.
- `scripts/ml_selector.py`: generación de candidatos, puntuación, selección y registro de costos M1.
- `scripts/run_comparison.py`: orquestación de cinco campañas B0/M1 con rangos de semillas no solapados.
- `scripts/coverage.py` y `scripts/summarize_coverage.py`: medición y consolidación lcov.
- `scripts/finalize_experiment.sh`: resumen de resultados y barrido de cobertura.

## Compilación ASan

La compilación de referencia utiliza `-O1 -g -fsanitize=address -fno-omit-frame-pointer`. `-O1` permite optimización y estabilidad relativa, `-g` aporta símbolos, ASan instrumenta memoria y el frame pointer mejora el seguimiento de la pila.

## Construcción de etiquetas

El controlador conserva la categoría observada por cada ejecución. El entrenamiento acepta `normal` como clase negativa y `memory_error_confirmed` como clase positiva solo cuando la misma entrada se reproduce con reporte ASan explícito. Timeouts, problemas del entorno y terminaciones anormales sin diagnóstico no se fuerzan a ninguna de las dos clases.

Los payloads se guardan bajo un directorio identificado por la campaña. El CSV conserva el hash SHA-256, la ruta, la semilla Radamsa y la semilla fuente. Esto permite comprobar la integridad del payload y evita sobrescribir una campaña anterior al repetir una semilla distinta.

## Implementación realizada

- `scripts/build.sh` creó los binarios normal, ASan y gcov.
- `scripts/probe_activity1.py` ejecutó casos normales, incorrectos y mutados y escribió `experiment/activity1/activity1_results.json`.
- `scripts/classify_existing_payloads.py` reclasificó las 200 entradas existentes según evidencia ASan real.
- `scripts/baseline_radamsa.py` implementó una campaña CSV con semillas, tiempos, categorías y deduplicación por firma ASan.
- `scripts/baseline_radamsa.py --executions 20 --seed 20261026` produjo una primera prueba estructurada con 20 ejecuciones.

Los datos completos se encuentran en `experiment/radamsa_baseline/` y la reclasificación existente en `experiment/balanced/asan_reclassification.json`.

## Actividades 3 y 4 realizadas

- `scripts/train_classifier.py` calcula las características requeridas y evalúa regresión logística y Random Forest.
- El script guarda los modelos en `models/trained/` y el reporte en `training_report.json`.
- `scripts/ml_selector.py` genera candidatos con Radamsa, calcula características, obtiene probabilidades, ordena, descarta candidatos y ejecuta solamente las entradas seleccionadas.
- M1 registra generación, inferencia, ejecución, candidatos descartados y tiempo hasta el primer error confirmado.

El tiempo M1 hasta el primer fallo se mide desde el inicio de la generación, por lo que incluye el costo de construir y puntuar candidatos. También se reporta throughput total de estrategia además del throughput de la fase de ejecución.

Se conservaron expresamente los resultados negativos o inconclusos y no se alteraron para favorecer al modelo.
