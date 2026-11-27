# Presentación — 10 minutos

## Diapositiva 1: Título

Trabajo Final Integrador A5 — Priorización Radamsa mediante Machine Learning.

## Diapositiva 2: Pregunta

¿En qué medida un clasificador supervisado modifica fallos ASan y cobertura respecto de Radamsa directo?

## Diapositiva 3: Objetivo

Implementar B0 y M1 con presupuestos equivalentes y análisis reproducible.

## Diapositiva 4: Programa y defecto

`insert.c` usa `sprintf` sobre `query_buffer[50]`.

## Diapositiva 5: Entorno

Ubuntu Linux, GCC, ASan, Radamsa, gcov/lcov, GDB, Python y scikit-learn.

## Diapositiva 6: Experimento

- Semillas independientes.
- Cinco campañas B0.
- Cinco campañas M1.
- 1.000 ejecuciones por campaña.
- Etiquetas solo con ASan confirmado.

## Diapositiva 7: Modelo

Características sencillas, regresión logística y Random Forest, con validación y limitaciones documentadas.

## Diapositiva 8: Resultados

Mostrar tabla final, gráficos y cobertura solamente después de ejecutar las campañas finales.

## Diapositiva 9: Corrección

Validación de longitud, rechazo seguro y `snprintf`.

## Diapositiva 10: Conclusiones

Presentar resultados positivos, negativos o inconclusos con método y costo completo.
