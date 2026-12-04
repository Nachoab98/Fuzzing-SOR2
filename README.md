# Fuzzing A5: Radamsa y priorización con Machine Learning

Repositorio del Trabajo Final de Sistemas Operativos y Redes 2. Este proyecto evalúa experimentalmente si un clasificador supervisado puede priorizar entradas mutadas por Radamsa frente al fuzzing convencional sin priorización sobre el programa objetivo `insert.c`.

## Estado del repositorio

- **Estado:** repositorio institucional privado, en revisión técnica y académica.
- **Licencia:** pendiente de definición.
- **Citación académica:** pendiente de revisión y decisión sobre publicación.
- No se incorpora todavía una licencia ni una cita definitiva.

## Descripción del proyecto

La evaluación compara dos estrategias:

- **B0:** generación directa de entradas con Radamsa y ejecución secuencial.
- **M1:** generación de entradas con Radamsa, extracción de características, puntuación con Random Forest y ejecución de las mejores entradas.

El objetivo es estudiar si M1 modifica la detección de fallos de memoria, el tiempo hasta el primer reporte y la cobertura respecto de B0. Las campañas utilizan el mismo objetivo, compilaciones instrumentadas, conjuntos de semillas y presupuestos por ejecución o por tiempo. Este proyecto no demuestra vulnerabilidades universales ni generaliza automáticamente a otros programas.

## Herramientas y arquitectura experimental

Componentes principales:

- `target/insert.c`: programa objetivo original. Contiene un desbordamiento de pila intencional en `insert_record`, producido por `sprintf` sobre `char query_buffer[50]`.
- `target/insert_asan`: compilación con AddressSanitizer para clasificación de reportes de memoria.
- `target/insert_cov`: compilación separada con gcov para medición de cobertura.
- Radamsa: generación y mutación determinista de entradas a partir de semillas.
- Python y scikit-learn: extracción de características y clasificación con Random Forest; se conservó además un modelo de regresión logística como referencia.
- `scripts/baseline_radamsa.py`: campaña B0.
- `scripts/ml_selector.py`: generación, extracción, inferencia, ranking y ejecución M1.
- `scripts/train_classifier.py`: entrenamiento y partición por familias de semillas.
- `scripts/coverage.py` y `lcov`: ejecución de las entradas guardadas y cálculo de cobertura.
- GDB: análisis complementario de las trazas y backtraces del defecto.

### Flujo B0

1. Leer una semilla desde `seeds/testing/`.
2. Generar una entrada mediante Radamsa.
3. Ejecutar `target/insert_asan`.
4. Clasificar normal, timeout, problema de entorno o reporte ASan confirmado.
5. Guardar CSV, resumen y payload binario.

### Flujo M1

1. Generar un conjunto candidato mediante Radamsa.
2. Extraer longitud, longitud relativa a la semilla, diversidad de bytes, entropía y conteos por categorías de caracteres.
3. Obtener la probabilidad positiva con Random Forest.
4. Ordenar los candidatos y ejecutar los mejor puntuados.
5. Registrar la generación, inferencia, ejecución, clasificación y tiempo hasta el primer reporte ASan confirmado.

## Requisitos de instalación

### Entorno medido

La ejecución final registrada se realizó en Linux dentro de Docker sobre WSL2. El entorno efectivo fue Ubuntu 22.04 con:

| Componente | Versión registrada |
|---|---|
| Plataforma | Linux 6.6.87.2-microsoft-standard-WSL2 x86_64 |
| Python | 3.10.12 |
| GCC | 11.4.0 |
| GDB | 12.1 |
| lcov | 1.14 |
| Radamsa | 0.8a |
| scikit-learn | 1.7.2 |
| pandas | 2.3.3 |
| matplotlib | 3.10.9 |

El entorno no registró un inventario de CPU y RAM, por lo que no se atribuyen aquí requisitos de hardware mínimos o máximos que no hayan sido medidos. Para las campañas incluidas se recomienda una instalación Linux o virtualizada compatible con Docker, suficiente RAM para ejecutar contenedores y suficientes recursos de disco para CSV, payloads y informes de cobertura. Las ejecuciones ASan deben tolerar límites de virtualización y errores temporales del entorno; estos casos se registran y no se cuentan como fallos de memoria.

### Dependencias

El contenedor instala GCC y herramientas de compilación, GDB, git, lcov y Radamsa. Python recibe las dependencias de `requirements.txt`:

```text
numpy
pandas
matplotlib
scikit-learn
joblib
python-docx
```

Radamsa se clona y compila dentro de la imagen Docker. AddressSanitizer se habilita con GCC mediante `-fsanitize=address`; gcov se habilita con `--coverage`.

### Preparación con Docker

Desde Windows PowerShell:

```powershell
docker compose build
docker compose run --rm fuzzing bash
```

Dentro del contenedor, el directorio raíz se monta en `/workspace`. Los comandos experimentales siguientes se ejecutan desde ese directorio.

## Compilación

```bash
bash scripts/build.sh
```

La compilación crea:

- `target/insert`: binario normal.
- `target/insert_asan`: binario con ASan.
- `target/insert_cov`: binario instrumentado con gcov.

## Ejecución reproducible

### 1. Preparación y entrenamiento

```bash
bash scripts/build.sh
python3 scripts/probe_fixed.py
python3 scripts/probe_activity1.py
python3 scripts/baseline_radamsa.py \
  --executions 1000 \
  --seed 410100 \
  --seeds-dir seeds/training
python3 scripts/revalidate_ambiguous.py
python3 scripts/train_classifier.py \
  --campaign-csv experiment/radamsa_baseline/campaign_410100.csv \
  --output-dir models/training_campaign
```

`revalidate_ambiguous.py` vuelve a ejecutar los casos de entrenamiento y conserva únicamente los positivos reproducibles como evidencia. Guarda `experiment/training_positive_revalidation.json`. El entrenamiento acepta `specific_asan_report` y `asan_error_without_summary`, conserva `normal` como negativo y excluye los casos no concluyentes.

### 2. Comparación con 1.000 ejecuciones por brazo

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

`run_comparison.py` genera semillas `702000`, `704000`, `706000`, `708000` y `710000`; el paso es 2.000. M1 genera 2.000 candidatos por campaña y ejecuta los 1.000 mejor puntuados. `finalize_experiment.sh` genera los resúmenes agregados y cobertura para los diez brazos.

### 3. Campañas con presupuesto temporal

```bash
set -o pipefail
bash scripts/run_time_budget_suite.sh \
  2>&1 | tee experiment/time_budget/final_run.log
```

El conjunto utiliza cinco parejas B0/M1, semillas `1050000`, `1080000`, `1110000`, `1140000` y `1170000`, y presupuesto nominal de 30 segundos por estrategia. M1 usa lotes de 200 candidatos y ejecuta la mitad mejor puntuada. Al terminar se generan tablas, curvas y resumen agregado.

### 4. Verificación sin repetir campañas

```bash
python3 scripts/verify_final_artifacts.py
```

Este control es de solo lectura. Verifica rutas, semillas, tamaños de CSV, payloads, modelos, métricas, cobertura, resultados temporales y evidencia de corrección. No compila ni ejecuta campañas.

## Datasets y organización

### Semillas

- `seeds/training/`: cinco familias de texto usadas para construir el modelo.
- `seeds/testing/`: cinco familias independientes usadas en las campañas finales.
- Las familias de entrenamiento y prueba no se mezclan.

### Entrenamiento

La campaña final de entrenamiento es `experiment/radamsa_baseline/campaign_410100.csv`, con 1.000 ejecuciones. Contiene 143 casos categorizados inicialmente como memoria y 707 normales. Tras revalidar ASan reproduciblemente, quedaron 116 positivos válidos y 707 negativos válidos: 823 casos concluyentes.

Los 177 registros restantes no se incorporaron al modelo: timeouts, problemas de entorno, señales o categorías no concluyentes no son ejemplos negativos confirmados.

La evidencia positiva final está en `experiment/training_positive_revalidation.json`. Los modelos y el reporte están en `models/training_campaign/`.

### Entradas candidatas y campañas

- `experiment/radamsa_baseline/campaign_<semilla>.csv`: resultados B0.
- `experiment/ml_prioritization/campaign_<semilla>.csv`: resultados M1.
- Los payloads originales están bajo `payloads/campaign_<semilla>/` dentro de la carpeta correspondiente.
- M1 también conserva candidatos ejecutados en `experiment/ml_prioritization/candidates/campaign_<semilla>/`.
- Los registros históricos supersedidos están bajo `experiment/campanas_en_desuso/` y no forman parte de las conclusiones finales.

### Cobertura

`experiment/coverage/` contiene el resumen agregado y los archivos `coverage.info` de las diez campañas finales. `scripts/coverage.py` limpia contadores gcov antes de cada campaña y ejecuta los payloads conservados sobre `target/insert_cov`.

### Presupuesto temporal

`experiment/time_budget/` contiene, para cada semilla y estrategia, `summary.json`, `events.csv` y payloads. Los resúmenes agregados son `campaign_summary.csv`, `time_curves.csv`, `time_budget_summary.json` y `time_budget_curve.png`.

## Metodología

### Comparación experimental

B0 aplica Radamsa directamente y ejecuta una entrada por iteración. M1 genera candidatos adicionales, extrae características, carga el Random Forest, selecciona el mejor 50 % o los 1.000 mejores candidatos según el presupuesto y ejecuta solo ese conjunto seleccionado.

Se mantuvieron constantes el programa objetivo, el binario ASan, el timeout de 2 segundos por ejecución, el compilador, el contenedor y el corpus de prueba dentro de cada modalidad. Las cinco campañas por modalidad tienen semillas independientes y controladas.

### Presupuestos y ejecuciones

- Modalidad por ejecuciones: cinco campañas pareadas, 1.000 ejecuciones por brazo, 2.000 candidatos M1 por campaña.
- Modalidad temporal: cinco campañas pareadas, presupuesto nominal de 30 segundos por brazo y lotes M1 de hasta 200 candidatos.
- Los 30 segundos incluyen, según la estrategia, generación y, en M1, carga del modelo, características, inferencia y selección además de ejecución.
- El cierre efectivo puede terminar ligeramente después del límite para completar la operación en curso y guardar el evento.
- Las ejecuciones generadas por B0 y M1 se clasifican por stderr ASan explícito, timeout, código de salida, señal no confirmada o problema de entorno.

### Métricas

- Reportes ASan confirmados por ejecución.
- Tiempo desde el inicio de la estrategia hasta el primer reporte ASan confirmado.
- Firmas ASan normalizadas por combinación de tipo de error y ubicación.
- Cobertura de líneas y funciones.
- Ejecuciones por segundo.
- Tiempos totales y por etapa disponibles en los registros.

Un reporte ASan no equivale a una vulnerabilidad independiente. La firma distingue errores diagnosticados con el mismo formato normalizado, no representa necesariamente un defecto aislado por exploits o variantes de entrada.

### Costo M1

En la comparación de 1.000 ejecuciones se miden generación e inferencia; el costo de extracción y ranking no se separó en los registros históricos disponibles. En el presupuesto temporal sí se conservan carga del modelo, extracción, inferencia y ordenamiento por separado.

En las campañas temporales M1:

- «generado» cuenta cada payload producido.
- «puntuado» cuenta candidatos evaluados por el modelo.
- «seleccionado» cuenta candidatos asignados a la mitad mejor puntuada.
- «descartado» cuenta candidatos evaluados fuera de esa mitad.
- «ejecutado» cuenta invocaciones efectivas al objetivo.

Los registros finales tienen 1.043 candidatos M1 generados: 1.000 puntuados, 500 seleccionados, 500 descartados y 43 del lote parcial sin puntuar. De los seleccionados hubo 371 invocaciones al objetivo y 3 errores de entorno; 126 seleccionados quedaron pendientes al cerrarse el presupuesto.

## Resultados finales y limitaciones

### Presupuesto fijo de 1.000 ejecuciones

Promedios entre las cinco campañas finales:

| Métrica | B0 Radamsa | M1 Random Forest |
|---|---:|---:|
| Reportes ASan confirmados | 328,2 ± 92,0 | 664,8 ± 95,2 |
| Tiempo al primer ASan confirmado | 1,20 ± 0,62 s | 137,60 ± 120,01 s |
| Cobertura de líneas | 80 % | 80 % |
| Cobertura de funciones | 100 % | 100 % |
| Firmas normalizadas observadas | 2 | 2 |

M1 encontró más reportes ASan por campaña en esta modalidad, pero tardó mucho más en encontrar el primer reporte porque la generación y puntuación ocurren antes de la ejecución. El tiempo total fue muy variable entre campañas; el promedio B0 fue 655,80 s y el M1 558,93 s.

Las firmas ASan no deben interpretarse como cinco vulnerabilidades independientes ni como dos vulnerabilidades adicionales. Ambas estrategias observan dos firmas normalizadas asociadas a la causa observada del objetivo. El valor relevante es una comparación de reportes y firmas dentro de estas campañas, no un conteo de vulnerabilidades de producto.

### Presupuesto fijo de 30 segundos

Promedios entre cinco parejas:

| Métrica | B0 Radamsa | M1 Random Forest |
|---|---:|---:|
| Reportes ASan confirmados | 60,8 ± 3,03 | 66,2 ± 3,27 |
| Tiempo al primer ASan confirmado | 0,424 ± 0,274 s | 12,007 ± 1,363 s |
| Ejecuciones objetivo | 151,6 | 74,2 |
| Candidatos generados | 152,4 | 208,6 |

M1 produjo una media mayor de reportes ASan en 30 segundos nominales, pero solo después de invertir tiempo inicial en generación, características e inferencia. B0 encontró el primer reporte mucho antes. La cobertura no diferenció las estrategias: todas las campañas finales alcanzaron 80 % de líneas y 100 % de funciones.

Los cierres efectivos fueron alrededor de 30 s. El sobrepaso máximo observado fue 30,027576 s, es decir, 0,027576 s por encima del presupuesto nominal. Los eventos posteriores a 30 s no se incorporaron como hallazgos, y el tiempo efectivo conserva la operación que estaba cerrándose.

### Evidencias

- Tabla y gráficas: `experiment/comparison/campaign_table.csv`, `experiment/comparison/aggregate.json`, `experiment/comparison/comparison_summary.json` y `experiment/comparison/comparison_plot.png`.
- Cobertura: `experiment/coverage/coverage_summary.csv`, `coverage_summary.json` y los diez directorios finales.
- Presupuesto temporal: `experiment/time_budget/time_budget_summary.json`, `campaign_summary.csv`, `time_curves.csv` y `time_budget_curve.png`.
- Corrección: `target/insert_fixed.c`, `scripts/probe_fixed.py` y `experiment/activity6/fixed_results.json`.
- ASan y GDB: `experiment/gdb_insert_asan.txt`, `experiment/gdb_insert_normal.txt`, `experiment/gdb_commands.txt` y `experiment/gdb_normal_commands.txt`.
- Informe académico: `informe/TPFinal_SOR2_2026_2s_Ignacio_Aranda_Bao.pdf`.

### Limitaciones

- El objetivo es pequeño y tiene una ruta de desbordamiento dominada por entradas largas.
- Se evaluaron cinco familias de prueba y cinco campañas por modalidad.
- El primer resultado temporal depende del costo de generación y selección previo a la ejecución.
- ASan puede hacer que el tiempo observado sea diferente al de un binario normal.
- Docker/WSL, carga del anfitrión y virtualización pueden introducir variación temporal.
- Random Forest obtuvo 1,00 de exactitud balanceada en la partición guardada; la regresión logística obtuvo 0,8591. Deben interpretarse como medidas sobre el corpus y no como resultados que prueben generalización a proyectos externos.
- No se puede inferir que M1 sea superior universalmente; sus ventajas dependen del objetivo, corpus, presupuesto y costo del clasificador.
- El hardware exacto no quedó registrado en `experiment/environment.json`, por lo que no se realiza una comparación de hardware.

## Corrección del defecto

La versión corregida `target/insert_fixed.c` calcula el tamaño requerido, valida `sizeof(query_buffer)`, reemplaza `sprintf` por `snprintf` y verifica el valor de retorno.

La prueba reproducible `scripts/probe_fixed.py` comprobó:

- `user` genera una consulta válida.
- Una entrada de 19 bytes requiere exactamente 50 bytes y se acepta.
- Una entrada de 20 bytes requiere 51 bytes y se rechaza.
- Una entrada de 58 bytes requiere 89 bytes y se rechaza.

Las entradas rechazadas terminan con código 1 y no producen reportes ASan.

## Archivos históricos

Las campañas antiguas, pilotos y datos supersedidos se conservan solamente como registro histórico bajo `experiment/campanas_en_desuso/`. No se deben citar como resultados finales. En especial, las campañas `300xxx`, `500xxx` y los pilotos temporales anteriores no forman parte de este README ni del informe final.

## Autores y contexto académico

- **Ignacio Aranda Bao:** autor principal y desarrollador.
- **Benjamín Chuquimango:** coautor y director académico.
- **Institución:** Universidad Nacional de General Sarmiento.
- **Año:** 2026.
- **Asignatura:** Trabajo Final de Sistemas Operativos y Redes 2.
- **Cuatrimestre:** Segundo cuatrimestre de 2026.

## Documento académico

El informe editable y final se encuentra en `informe/`:

- `TPFinal_SOR2_2026_2s_Ignacio_Aranda_Bao.pdf`
- `TPFinal_SOR2_2026_2s_Ignacio_Aranda_Bao.docx`
- `TPFinal_SOR2_S2_Plantilla.docx`

El control recomendado antes de citar cifras o entregar resultados es:

```bash
python3 scripts/verify_final_artifacts.py
```
