# Defensa — Fuzzing con priorización supervisada

**Duración prevista:** 10 minutos · **11 diapositivas**  
**Presenta:** Ignacio Aranda Bao · **Legajo:** 41666999  
**Docente:** Benjamin Chuquimango · **Asignatura:** Sistemas Operativos II — A5

## Diapositiva 1 — Portada

**¿Puede el aprendizaje automático cambiar lo que encuentra un fuzzer?**  
Comparación entre Radamsa directo (B0) y priorización supervisada (M1).

**Notas para exponer:** El trabajo compara dos maneras de usar las mismas entradas mutadas. La pregunta no es si el modelo puede clasificar los casos, sino si esa clasificación cambia los defectos que se encuentran bajo presupuestos comparables.

## Diapositiva 2 — ¿Qué es fuzzing?

- Técnica automatizada de pruebas que genera o muta entradas para un programa.
- Ejecuta cada entrada y observa señales como fallos, reportes de ASan y cobertura.
- Usa las señales para orientar nuevas pruebas o comparar estrategias.
- Ciclo básico: **generar → ejecutar → observar → repetir**.

**Notas para exponer:** En vez de escribir todos los casos a mano, el fuzzer produce muchas variantes a partir de semillas. Un sanitizador como ASan ayuda a detectar accesos de memoria inválidos. En este proyecto se compara la ejecución directa con una estrategia que ordena las entradas antes de ejecutarlas. Referencia conceptual: Zhu et al. (2022).

## Diapositiva 3 — El problema concreto

- `insert.c` concatena una entrada en `query_buffer[50]` mediante `sprintf`.
- La escritura no limita la longitud y puede exceder el buffer.
- La ejecución instrumentada confirmó un `stack-buffer-overflow` con ASan.

**Pregunta:** ¿Priorizar entradas con un clasificador supervisado modifica los reportes ASan y la cobertura respecto de ejecutar Radamsa directamente?

**Notas para exponer:** Este objetivo es pequeño y controlado, lo que permite observar la falla y repetir campañas. También limita el alcance de las conclusiones: no se extrapola a otros programas ni formatos.

## Diapositiva 4 — Dos estrategias, mismo objetivo

- **B0:** Radamsa muta una entrada y el programa objetivo se ejecuta directamente.
- **M1:** genera candidatos, extrae 13 características de bytes, aplica Random Forest, ordena y ejecuta los seleccionados.
- Ambas estrategias observan ASan y registran el resultado.
- Presupuesto por ejecuciones: 2.000 candidatos y 1.000 seleccionados; en lotes temporales, hasta 200 por lote.
- En 30 segundos, la generación, selección, ejecución y registro cuentan dentro del reloj.

**Notas para exponer:** B0 minimiza el procesamiento previo. M1 invierte tiempo en generar y puntuar candidatos antes de ejecutar el objetivo. Esa diferencia es central: el modelo puede cambiar qué entradas se prueban, pero su costo también cuenta cuando el presupuesto es temporal.

## Diapositiva 5 — Diseño experimental

- Cinco campañas independientes por estrategia y semillas de prueba controladas.
- **Presupuesto por ejecuciones:** 1.000 ejecuciones del objetivo por campaña.
- **Presupuesto temporal:** 30 segundos nominales por campaña; generación, selección, ejecución y registro cuentan dentro del límite.
- Se comparan reportes ASan confirmados, tiempo al primer reporte, cobertura y costo.

**Notas para exponer:** Se usaron dos comparaciones porque responder preguntas distintas. Con mil ejecuciones se observa el efecto al igualar el número de ejecuciones objetivo. Con treinta segundos se mide la estrategia completa, incluyendo el trabajo previo de M1.

## Diapositiva 6 — El selector supervisado

- **13 características** describen longitud, diversidad, entropía y clases de bytes.
- **823 casos concluyentes:** 116 positivos reproducibles con ASan y 707 normales; 177 no concluyentes excluidos.
- Separación de entrenamiento y prueba por familias de semillas.
- Partición: 3 familias para entrenamiento y 2 para prueba.
- Exactitud balanceada: **Random Forest 1,00**; **regresión logística 0,859**.

**Alcance:** evaluación pequeña sobre este corpus; no demuestra generalización universal.

**Notas para exponer:** La separación por familia reduce el riesgo de que variantes cercanas aparezcan a ambos lados de la evaluación. El resultado perfecto de Random Forest es una observación sobre este conjunto y esta partición, no una garantía para otros programas.

## Diapositiva 7 — Con 1.000 ejecuciones, M1 reporta más

| Métrica | B0 | M1 |
|---|---:|---:|
| Media de reportes ASan confirmados | 328,2 | 664,8 |
| Mediana de reportes | 384 | 698 |
| Cobertura de líneas / funciones | 80 % / 100 % | 80 % / 100 % |
| Firmas ASan normalizadas | 2 | 2 |

**Notas para exponer:** En las cinco campañas, M1 produjo más reportes confirmados con mil ejecuciones por brazo. Eso no significa que encontrara más causas raíz: ambos métodos registraron dos firmas y la misma cobertura. La mejora observada se limita a la frecuencia de reportes de este defecto.

## Diapositiva 8 — Con 30 segundos, el costo de priorizar cuenta

- Reportes ASan promedio: **B0 60,8 · M1 66,2**.
- Ejecuciones del objetivo: **B0 151,6 · M1 74,2**.
- Primer reporte: **B0 0,42 s · M1 12,01 s**.
- M1 generó 208,6 candidatos en promedio: descartó 100, seleccionó 108,6, ejecutó 74,2 y dejó 34,4 seleccionados pendientes al cerrar el presupuesto.
- Límite nominal: 30 s. El cierre efectivo tuvo un sobrepaso máximo observado de **0,027576 s**.

**Notas para exponer:** M1 terminó con algo más de reportes, pero ejecutó aproximadamente la mitad de objetivos y tardó más en obtener el primero. Los seleccionados que no llegaron a ejecutarse quedaron pendientes cuando terminó el presupuesto; no cuentan como ejecuciones ni como hallazgos.

## Diapositiva 9 — Rapidez y volumen no son lo mismo

- Con 1.000 ejecuciones, tiempo medio al primer ASan: **B0 1,20 s · M1 137,60 s**.
- Duración total media: **B0 655,80 s · M1 558,93 s**.
- Las medianas fueron **274,78 s** y **363,70 s**, respectivamente; hubo alta variabilidad entre campañas.
- El costo medio de generar e inferir para M1 fue de aproximadamente **122,12 s** y **15,33 s**.

**Lectura:** el total de reportes favorece a M1, pero no la detección inicial; el tiempo total no define un ganador estable.

**Notas para exponer:** El promedio de duración total puede ocultar la dispersión entre campañas. Por eso se presentan también las medianas. La métrica que importa depende del objetivo: maximizar reportes acumulados no equivale a encontrar el primer fallo antes.

## Diapositiva 10 — Corrección del desbordamiento

- Se valida la longitud antes de construir la consulta.
- Se reemplazó `sprintf` por `snprintf` y se rechazan entradas que exceden la capacidad.
- Para una entrada de 58 bytes: **27 prefijo + 58 entrada + 3 sufijo + 1 NUL = 89 bytes**; el buffer tiene 50.
- Los límites se verificaron con ASan: 19 bytes se aceptan; 20 y 58 se rechazan sin desbordamiento.

**Notas para exponer:** El cálculo incluye el terminador NUL. Con el prefijo y sufijo fijos, 19 bytes de entrada ocupan exactamente 50 bytes. La prueba reproducible queda en `experiment/activity6/fixed_results.json`.

## Diapositiva 11 — Conclusiones

- M1 elevó los reportes ASan acumulados en estas campañas de ejecuciones equivalentes.
- Bajo 30 segundos, la ventaja en reportes fue pequeña y la primera detección llegó más tarde.
- La cobertura no cambió y no se observó más de una causa raíz.
- El resultado depende del objetivo, las semillas, el modelo y el presupuesto; no hay un ganador general.

**Siguiente paso:** ampliar la evaluación a más programas y formatos, y repetir con campañas adicionales.

**Notas para exponer:** La conclusión principal es condicional. La priorización resultó útil para acumular más reportes en este programa con mil ejecuciones, pero sus costos y la detección tardía importan bajo tiempo limitado. La evaluación futura debe ampliar objetivos y corpus antes de generalizar.

## Fuentes de cifras

- Campañas de 1.000 ejecuciones: `experiment/comparison/aggregate.json` y `experiment/comparison/campaign_table.csv`.
- Campañas de 30 segundos: `experiment/time_budget/time_budget_summary.json`.
- Clasificador: `models/training_campaign/training_report.json`.
- Corrección: `experiment/activity6/fixed_results.json`.
- Concepto de fuzzing: Zhu, X. et al. (2022), “Fuzzing: A Survey for Roadmap”, *ACM Computing Surveys*.
