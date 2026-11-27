# Pregunta y objetivos

## Pregunta de investigación

¿En qué medida la priorización de entradas mediante un clasificador supervisado modifica la detección de fallos de memoria y la cobertura de código respecto de Radamsa sin priorización, considerando presupuestos equivalentes de ejecución y tiempo?

## Objetivo general

Implementar y evaluar un prototipo reproducible que compare Radamsa directo con una estrategia que genera candidatos, los caracteriza, los puntúa con un clasificador supervisado y ejecuta los mejor posicionados.

## Objetivos específicos

1. Analizar `insert.c` y sus operaciones de memoria.
2. Preparar compilaciones normal, ASan y cobertura.
3. Ejecutar una campaña baseline con Radamsa.
4. Extraer características y entrenar un clasificador sencillo.
5. Implementar la priorización M1.
6. Comparar B0 y M1 mediante campañas independientes.
7. Verificar fallos reproducibles y aplicar correcciones cuando corresponda.
8. Documentar resultados negativos o positivos sin alterarlos.
