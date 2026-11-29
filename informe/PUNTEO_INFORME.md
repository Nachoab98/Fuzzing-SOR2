# Punteo para revisar el informe

- **Portada:** completar nombre, legajo, docente y fecha de entrega.
- **Resumen:** problema, método B0/M1, resultados principales y limitación de generalización (200–250 palabras).
- **Problema, pregunta y objetivos:** explicar `sprintf`/buffer 50 y mantener la pregunta alineada con detección, tiempo y cobertura.
- **Marco teórico:** fuzzing y Radamsa; ASan; gcov/lcov; clasificación supervisada; validación por familias; ASLR, NX, canarios y límites de `argv`.
- **Metodología:** entorno/versiones; corpus separado training/testing; etiquetas ASan reproducibles; cinco campañas independientes por estrategia; 1.000 ejecuciones y costo de los 2.000 candidatos M1.
- **Implementación:** compilaciones; características; entrenamiento; selector; logs; deduplicación; corrección con validación de tamaño y `snprintf`.
- **Resultados:** modalidad por 1.000 ejecuciones y modalidad por 30 segundos, cinco parejas en cada una, tablas/curva temporal, medias/medianas/desviaciones, reportes ASan, firmas y causa raíz, categorías de timeout/entorno, tiempo al primer reporte y costo total.
- **Cobertura:** explicar binario/procedimiento común; informar 80% de líneas y 100% de funciones en las diez campañas; discutir que no hubo diferencia observable.
- **Discusión y limitaciones:** objetivo pequeño, cinco familias de prueba, variación por timeouts, resultado de validación del modelo y límites de generalización.
- **Conclusiones:** M1 elevó reportes ASan promedio, pero tardó más al primer reporte; no amplió cobertura. No afirmar superioridad universal.
- **Referencias:** confirmar metadatos/DOI y ajustar a APA 7 y a la normativa exacta de la cátedra; la plantilla incluye más de cinco referencias académicas recientes.
- **Anexos:** comandos, entorno, logs, trazas GDB, evidencia de la corrección y rutas de los CSV/JSON.

La versión final se amplió y exportó en DOCX/PDF. El PDF tiene 30 páginas; verificar cualquier requerimiento institucional de paginación y estilo cuando se obtenga la consigna general, que no estaba en el repositorio.
