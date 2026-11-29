# Resultados y análisis

Los resultados se presentan en dos modalidades que mantienen separados sus presupuestos y denominadores: mismo número de ejecuciones del programa y mismo tiempo de pared. Las campañas `500100`–`500500` y los pilotos `300000`–`400000` se conservan como historial, pero quedaron supersedidos tras la auditoría de trazabilidad y no se usan como resultados finales.

## Modalidad 1: presupuesto equivalente de ejecuciones

B0 ejecutó 1.000 mutaciones por campaña. M1 generó 2.000 candidatos, los puntuó con Random Forest y ejecutó los 1.000 mejor clasificados. Las parejas usaron semillas compartidas dentro de cada pareja y rangos no solapados entre campañas.

| Semilla | B0 ASan | M1 ASan | B0 timeout | M1 timeout | B0 total (s) | M1 total (s) | B0 primer ASan (s) | M1 primer ASan (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 702000 | 208 | 501 | 168 | 206 | 1344.42 | 1403.49 | 2.24 | 346.64 |
| 704000 | 250 | 677 | 106 | 3 | 1160.77 | 425.68 | 1.27 | 131.93 |
| 706000 | 396 | 748 | 2 | 1 | 274.78 | 363.70 | 0.97 | 67.93 |
| 708000 | 403 | 700 | 0 | 0 | 248.24 | 319.25 | 0.86 | 77.30 |
| 710000 | 384 | 698 | 1 | 0 | 250.79 | 282.51 | 0.69 | 64.20 |

| Métrica, media ± desviación estándar muestral | B0 | M1 |
|---|---:|---:|
| Reportes ASan reproducibles por 1.000 ejecuciones | 328.2 ± 92.0 | 664.8 ± 95.2 |
| Tiempo total de estrategia (s) | 655.80 ± 548.75 | 558.93 ± 475.13 |
| Throughput total (objetivos/s) | 2.65 | 2.50 |
| Primer reporte ASan desde el inicio de estrategia (s) | 1.20 ± 0.62 | 137.60 ± 120.01 |
| Timeouts por campaña | 55.4 | 42.0 |
| Problemas de entorno por campaña | 3.0 | 5.6 |

Las medianas de duración total fueron 274.78 s para B0 y 363.70 s para M1. Por tanto, la menor media de M1 no describe una ventaja estable: hay una fuerte dispersión temporal y la mediana invierte el orden. M1 tuvo 3.29 ejecuciones/s durante su propia fase de ejecución, sin contar la preparación; ese throughput parcial no reemplaza el 2.50 ejecuciones/s del ciclo total. La generación y selección retrasaron el primer reporte observado con M1.

## Modalidad 2: presupuesto equivalente de tiempo

Se ejecutaron cinco parejas finales con límite nominal de 30 segundos por estrategia y semillas 1050000, 1080000, 1110000, 1140000 y 1170000. B0 midió generación, ejecución y registro. M1 midió carga del modelo, generación de lotes, extracción, inferencia, ordenamiento, ejecución y registro. El timeout individual del objetivo fue 2 segundos; M1 generó lotes de hasta 200 candidatos y seleccionó la mitad con mayor puntaje.

| Semilla | B0 reportes | M1 reportes | B0 primer ASan (s) | M1 primer ASan (s) |
|---:|---:|---:|---:|---:|
| 1050000 | 58 | 64 | 0.310 | 13.565 |
| 1080000 | 60 | 63 | 0.124 | 11.952 |
| 1110000 | 64 | 71 | 0.701 | 12.368 |
| 1140000 | 64 | 68 | 0.727 | 9.824 |
| 1170000 | 58 | 65 | 0.257 | 12.326 |

| Reportes acumulados medios (desviación estándar muestral) | B0 | M1 |
|---|---:|---:|
| 5 s | 9.2 (2.17) | 0.0 (0.00) |
| 10 s | 19.2 (1.92) | 0.4 (0.89) |
| 15 s | 29.4 (3.58) | 22.0 (4.30) |
| 20 s | 39.4 (3.65) | 40.6 (5.90) |
| 25 s | 49.8 (5.07) | 54.0 (3.00) |
| 30 s nominales | 60.8 (3.03) | 66.2 (3.27) |

La curva [time_budget_curve.png](../../experiment/time_budget/time_budget_curve.png) representa estas medias cada cinco segundos y la banda de dispersión entre cinco campañas. B0 detectó primero; M1 apenas había comenzado a ejecutar a los 10 segundos y alcanzó a B0 alrededor de los 20. Al cierre nominal, M1 registró 5.4 reportes más en promedio. Estos son reportes de ejecuciones, no defectos independientes.

La primera corrida temporal quedó supersedida al descubrirse que el controlador podía cerrar B0 hasta 1.9 s antes del límite cuando entraba en la ventana final de timeout, aunque el último proceso completara pronto. Se corrigió el cierre y se repitieron las cinco parejas con semillas nuevas. Los 30 s son el límite nominal: la curva incluye solo eventos con tiempo acumulado menor o igual a 30 s. El cierre efectivo de la estrategia puede ocurrir ligeramente antes o después mientras termina una operación activa y se registra su resultado; `actual_elapsed_seconds` conserva ese tiempo. Las medias observadas fueron 30.016746 s para B0 y 30.020465 s para M1; la mayor diferencia absoluta respecto de 30 s fue 0.027576 s. Se conserva así el sobrepaso máximo de hasta 0.028 s sin ajustar ni descartar resultados.

En M1 se generaron en promedio 208,6 candidatos por campaña. De ellos, 200 por campaña completaron extracción de características y puntuación: el clasificador seleccionó los 100 de mayor puntaje y descartó por puntaje los otros 100. Se iniciaron en promedio 74,2 ejecuciones del objetivo por campaña, contando la invocación final que quedó censurada por el límite en cuatro de las cinco campañas. Los 25,8 candidatos seleccionados restantes por campaña no llegaron a iniciarse antes del cierre; quedaron pendientes y no se reanudan en esta modalidad. Sus payloads están guardados, pero los logs no identifican individualmente esos pendientes como reanudables. En una campaña se generaron además 43 candidatos en un lote final incompleto, sin extracción ni puntuación (8,6 en promedio); no son candidatos descartados por el modelo.

## Desglose del costo de M1

En la modalidad de 1.000 ejecuciones, Random Forest tomó 4.61 s de entrenamiento una sola vez. M1 promedió 122.12 s para su bloque de generación y primera extracción de características, 15.33 s para el bloque de puntuación que incluye una segunda extracción, y 421.47 s para ejecutar los candidatos seleccionados; su estrategia total promedió 558.93 s. Los registros de esta modalidad no separan la extracción ni el ordenamiento, por lo que no se atribuyen tiempos retrospectivos a esas etapas.

En las campañas temporales corregidas, M1 promedió 0.158 s en carga del modelo, 10.453 s en generación, 1.048 s en extracción, 0.249 s en inferencia, 0.00024 s en ordenamiento, 17.807 s ejecutando el objetivo y 0.007 s en escritura de filas CSV. B0 promedió 3.710 s en generación, 22.890 s en ejecución y 0.029 s en escritura de filas CSV. El cierre completo fue 30.017 s en B0 y 30.020 s en M1. Al restar las etapas registradas del tiempo de cierre queda un residual aritmético de 3.388 s para B0 y 0.298 s para M1. No es una etapa medida por separado: agrupa operaciones de control y manejo que no cubren los cronómetros de etapa. En B0, por ejemplo, el cronómetro de generación cubre la llamada a Radamsa, pero no la limpieza, el hash ni la escritura del payload; la escritura de una fila CSV sí está cronometrada, aunque no la preparación completa del evento. La instrumentación no permite atribuir el residual a operaciones individuales ni comparar su composición como si fuera una medición aislada.

## Evaluación del modelo

El dataset revalidado conservó 823 observaciones concluyentes: 116 positivos ASan reproducibles y 707 normales; 177 observaciones no concluyentes o no reproducidas fueron excluidas. La separación agrupada reservó tres familias de entrenamiento y dos de evaluación, con 271 negativos y 53 positivos en validación.

| Modelo | Matriz [[TN, FP], [FN, TP]] | Precisión positiva | Recall positivo | F1 positivo | Exactitud balanceada |
|---|---|---:|---:|---:|---:|
| Random Forest | [[271, 0], [0, 53]] | 1.000 | 1.000 | 1.000 | 1.000 |
| Regresión logística | [[256, 15], [12, 41]] | 0.732 | 0.774 | 0.752 | 0.859 |

La matriz perfecta de Random Forest se refiere solamente a la partición disponible y no prueba generalización externa. El resultado del clasificador se interpreta junto con las campañas independientes, no como sustituto de ellas.

## Cobertura, firmas y causas

Las diez campañas de presupuesto por ejecuciones alcanzaron 8/10 líneas (80 %) y 2/2 funciones (100 %) según `experiment/coverage/coverage_summary.csv`. La cobertura fue idéntica en B0 y M1. En este objetivo pequeño la línea vulnerable ya pertenece al camino habitual; obtener más reportes no amplió el conjunto de líneas cubiertas.

Cada campaña B0 y M1 presentó dos firmas diagnósticas normalizadas. La revisión de código agrupó esas formas bajo una causa raíz: el desbordamiento de `query_buffer` por `sprintf` en `insert_record`. Por tanto, los conteos de reportes, firmas y defectos independientes se mantienen separados. No se infieren vulnerabilidades nuevas a partir de cada payload repetido.

Los datos originales son `experiment/comparison/campaign_table.csv`, `aggregate.json`, `experiment/coverage/coverage_summary.csv`, los archivos `experiment/time_budget/*/events.csv` y sus `summary.json`. Las gráficas y consolidaciones se regeneran con `scripts/summarize_time_budget.py`; los resultados temporales no reemplazan la modalidad por ejecuciones.
