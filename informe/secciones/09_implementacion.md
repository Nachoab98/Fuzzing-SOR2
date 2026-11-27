# Implementación

## Componentes previstos

- `target/insert.c`: programa objetivo original.
- `scripts/build.sh`: compilación normal, ASan y gcov.
- `scripts/probe_activity1.py`: pruebas iniciales clasificadas.
- `Dockerfile` y `docker-compose.yml`: entorno Linux reproducible.
- `fuzzer.py` y `methods/balanced_fuzzer.py`: generación y recolección.
- `ml_classifier.py` y `models/ml_classifier.py`: características y entrenamiento.
- Nuevos scripts para baseline, selector M1 y experimentos B0/M1.

## Compilación ASan

La compilación de referencia utiliza `-O1 -g -fsanitize=address -fno-omit-frame-pointer`. `-O1` permite optimización y estabilidad relativa, `-g` aporta símbolos, ASan instrumenta memoria y el frame pointer mejora el seguimiento de la pila.

## Limitación actual

Los datos existentes son una colección inicial y no constituyen aún una campaña baseline completa ni una comparación M1/B0. También contienen una dependencia entre archivos duplicados que debe resolverse en una única implementación principal.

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

Se conservaron expresamente los resultados negativos o inconclusos y no se alteraron para favorecer al modelo.
