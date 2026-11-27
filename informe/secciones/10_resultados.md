# Resultados

## Evidencias verificadas

Hasta el momento se dispone de:

- `insert.c` original;
- un binario ELF existente;
- 200 entradas binarias: 100 nombradas como crash y 100 nombradas como exitosas;
- un registro automático de 200 filas utilizado por el entrenamiento actual;
- logs de dos ejecuciones de recolección y una evaluación de clasificadores;
- métricas reportadas para los clasificadores existentes.

## Restricciones de interpretación

Las métricas actuales no pueden presentarse como validación de fallos de memoria porque el código etiqueta `exit_code != 0` como crash sin confirmar ASan. Además, no existe registro suficiente de campaña, tiempo, semillas ni validación por familias.

## Datos pendientes

- resultados ASan de las entradas;
- baseline de aproximadamente 1.000 ejecuciones;
- cobertura gcov/lcov;
- cinco campañas B0;
- cinco campañas M1;
- tiempo hasta el primer fallo;
- fallos distintos y reproducciones;
- costo de entrenamiento e inferencia.

Las secciones con datos pendientes deben dejarse explícitas hasta que existan archivos y logs verificables.

## Evidencia real de la Actividad 1

Se obtuvo un entorno Linux aislado mediante Docker e imagen Ubuntu. Las compilaciones normal, ASan y gcov fueron creadas dentro de `/workspace/target`.

La prueba inicial confirmó dos desbordamientos reales de pila:

- Entrada normal `user`: terminó con código 0 y sin ASan.
- Entrada de 22 bytes `A`: generó `AddressSanitizer: stack-buffer-overflow` en `sprintf` dentro de `insert_record`.
- Sin argumento y con argumentos adicionales: terminaciones controladas por código 1.
- Entrada de 100 bytes `A`: generó el mismo desbordamiento de pila.
- Mutación Radamsa `usre`: terminó normalmente sin ASan.

## Corrección de memoria

Se creó `target/insert_fixed.c` con validación de longitud y `snprintf`. La entrada normal `user` produjo una consulta válida. Una entrada larga fue rechazada con el mensaje de capacidad insuficiente y terminó con código 1 sin reporte ASan.

La corrección confirma que el defecto puede evitarse en el código. AddressSanitizer continúa siendo necesario para detectar otros fallos no cubiertos por esta validación.

## Reclasificación del dataset existente

Las 200 entradas de `experiment/balanced/payloads/` fueron ejecutadas nuevamente contra el binario ASan:

- 100 con `memory_error_confirmed`.
- 100 con resultado `normal`.

Esta reclasificación reemplaza la etiqueta anterior basada solamente en código de salida distinto de cero. La exactitud del muestreo original sigue limitada porque el recolector buscaba deliberadamente 100 casos de cada clase.

## Prueba de baseline Radamsa

Se ejecutó una prueba estructurada de 20 entradas en el contenedor. Registró:

- 15 ejecuciones normales.
- 5 errores de memoria confirmados.
- 1 firma ASan distinta entre los positivos.
- Tiempo total de aproximadamente 3.34 segundos.
- Rendimiento aproximado de 5.98 ejecuciones por segundo.

Esta prueba demuestra el registro de baseline, pero no reemplaza todavía la campaña objetivo de 1.000 ejecuciones.

## Evaluación preliminar del clasificador

Sobre las 200 entradas reclasificadas se obtuvo:

- Regresión logística: exactitud `0.86`, exactitud balanceada `0.86`, matriz `[24,1;6,19]`.
- Random Forest: exactitud `1.00`, exactitud balanceada `1.00`, matriz `[25,0;0,25]`.

Este resultado se obtuvo con división aleatoria y el corpus legado no conserva familias ni campañas de semillas. Por ello no demuestra generalización real. Random Forest guardó `1.00` en esta partición, pero puede reflejar que aprendió patrones artificiales del conjunto balanceado.

## Prueba funcional de M1

Se ejecutó una prueba con 200 candidatos y 20 entradas seleccionadas:

- 18 errores ASan confirmados.
- 2 problemas del entorno.
- 180 candidatos descartados.
- Generación: aproximadamente 9.18 segundos.
- Inferencia: aproximadamente 2.44 segundos.
- Ejecución seleccionada: aproximadamente 5.81 segundos.

Esta campaña es una prueba técnica del prototipo, no una campaña experimental completa.

## Comparación piloto B0/M1

Se ejecutó el orquestador con cinco semillas piloto, 20 ejecuciones por estrategia y 200 candidatos por campaña M1:

| Semilla | B0 ASan confirmados | M1 ASan confirmados |
|---:|---:|---:|
| 300100 | 5 | 20 |
| 300200 | 3 | 20 |
| 300300 | 7 | 20 |
| 300400 | 5 | 20 |
| 300500 | 6 | 20 |

Cobertura lcov piloto para la campaña 300100:

- B0: 80.0% de líneas.
- M1: 80.0% de líneas.
- Ambas estrategias: 100% de funciones.

Estos valores son pilotos y no cumplen el presupuesto final de 1.000 ejecuciones por campaña ni permiten concluir generalización. Además, el modelo fue evaluado originalmente sobre una partición aleatoria del dataset balanceado legado.

## Estado del experimento final independiente

El orquestador está ejecutando cinco campañas B0 y cinco M1 con semillas exclusivas de `seeds/testing/`, 1.000 ejecuciones por campaña y 2.000 candidatos M1 por campaña. El modelo utilizado es Random Forest entrenado sobre `campaign_410100.csv`.

Los archivos definitivos serán `campaign_500100` a `campaign_500500`. Las campañas 300000 y 400000 son pilotos o datos históricos y no deben mezclarse con el resultado independiente final.

## Resultados finales independientes

La ejecución final utilizó las semillas `seeds/testing/`, 1.000 ejecuciones por campaña y cinco campañas para cada estrategia. M1 generó 2.000 candidatos por campaña y seleccionó 1.000.

| Campaña | B0 ASan | M1 ASan | B0 tiempo s | M1 tiempo s | B0 ejec/s | M1 ejec/s |
|---:|---:|---:|---:|---:|---:|---:|
| 500100 | 368 | 748 | 253.25 | 292.98 | 3.9487 | 4.1799 |
| 500200 | 352 | 739 | 310.71 | 702.33 | 3.2184 | 1.6889 |
| 500300 | 351 | 717 | 566.42 | 892.57 | 1.7655 | 1.4740 |
| 500400 | 358 | 632 | 590.53 | 1121.42 | 1.6934 | 1.1283 |
| 500500 | 313 | 751 | 700.60 | 319.61 | 1.4273 | 4.3708 |

Promedios:

- Errores ASan confirmados: B0 `348.4`, M1 `717.4`.
- Tiempo B0: `484.30 s` por campaña.
- Tiempo total M1: `665.78 s` por campaña, incluyendo generación e inferencia.
- Ejecuciones por segundo de objetivos ejecutados: B0 `2.4107`, M1 `2.5684`.
- Primer error M1: promedio `0.0746 s` después del inicio de ejecución seleccionada.
- Firmas ASan distintas: `2` en todas las campañas.

Los timeouts y problemas de entorno se mantienen separados y no se cuentan como fallos de memoria.

## Cobertura final uniforme

Las cinco campañas B0 y las cinco M1 se midieron con el mismo binario gcov y el mismo procedimiento lcov:

| Estrategia | Campaña | Líneas cubiertas | Líneas totales | Cobertura líneas | Cobertura funciones |
|---|---:|---:|---:|---:|---:|
| B0 | 500100 | 8 | 10 | 80.0% | 100.0% |
| B0 | 500200 | 8 | 10 | 80.0% | 100.0% |
| B0 | 500300 | 8 | 10 | 80.0% | 100.0% |
| B0 | 500400 | 8 | 10 | 80.0% | 100.0% |
| B0 | 500500 | 8 | 10 | 80.0% | 100.0% |
| M1 | 500100 | 8 | 10 | 80.0% | 100.0% |
| M1 | 500200 | 8 | 10 | 80.0% | 100.0% |
| M1 | 500300 | 8 | 10 | 80.0% | 100.0% |
| M1 | 500400 | 8 | 10 | 80.0% | 100.0% |
| M1 | 500500 | 8 | 10 | 80.0% | 100.0% |

La cobertura fue idéntica en las diez campañas. Esto indica que, para este programa pequeño, M1 encontró muchos más fallos ASan confirmados sin ampliar la proporción de líneas ejecutadas dentro del barrido realizado.
