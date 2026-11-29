# Marco teórico

## Fuzzing

El fuzzing consiste en ejecutar un programa con entradas generadas o mutadas para buscar fallos, abortos y vulnerabilidades. Una campaña debe registrar semillas, mutaciones, entradas, tiempos y resultados para permitir reproducibilidad.

## AddressSanitizer

AddressSanitizer es una instrumentación de compilación que detecta accesos inválidos a memoria, desbordamientos y usos después de liberar. El texto `AddressSanitizer` y su resumen deben utilizarse para confirmar un defecto de memoria.

## Cobertura

Gcov registra líneas y bloques ejecutados durante una corrida instrumentada. Lcov organiza y presenta esa información. Los resultados de cobertura deben medir un binario separado y utilizar el mismo procedimiento para ambas estrategias.

## Clasificación supervisada

Un clasificador supervisado aprende una relación entre características de entradas y etiquetas conocidas. En este trabajo se contemplan Random Forest y regresión logística. Cada positivo debe representar un defecto confirmado, no simplemente una salida distinta de cero.

## Generación basada en mutaciones

Radamsa es el generador de mutaciones elegido para este prototipo. Parte de un corpus semilla y aplica transformaciones que alteran contenido, longitud o estructura de los bytes. La semilla y el parámetro de mutación deben guardarse junto con cada ejecución: sin ellos una entrada no puede regenerarse de manera controlada.

Un corpus pequeño no representa todos los formatos posibles. En este caso, las semillas son cadenas de texto sencillas porque el programa objetivo acepta un argumento textual. La capacidad de encontrar el defecto depende de que una mutación produzca una cadena suficientemente larga para que el texto combinado exceda el buffer local.

## Fallos, defectos y reproducciones

Una ejecución con reporte ASan es una observación de fallo. Varias entradas pueden activar la misma causa raíz y no deben interpretarse automáticamente como vulnerabilidades diferentes. Se registran por separado:

- cantidad de ejecuciones con reporte de memoria;
- cantidad de firmas normalizadas por tipo y ubicación;
- cantidad de entradas que reproducen una firma ya observada.

La firma normalizada elimina PID y direcciones, que cambian entre procesos por ASLR. La ubicación del código y el tipo de error permiten agrupar síntomas equivalentes sin ocultar el archivo y la línea involucrados.

## Cobertura y su interpretación

La cobertura de líneas aproxima qué líneas instrumentadas fueron ejecutadas, mientras que la cobertura de funciones registra si una función fue alcanzada. No mide la cantidad de errores ni la calidad semántica de las entradas. Un mismo camino puede ejecutarse muchas veces con datos distintos y mantener la misma cobertura.

La cobertura de gcov/lcov se mide con una compilación aparte de la instrumentada con ASan. Así se evita atribuir al sanitizador cambios en la instrumentación de cobertura. Es indispensable borrar los datos de cobertura entre campañas y medir las entradas de cada estrategia con el mismo binario.

## Métricas de clasificación y de fuzzing

La exactitud puede parecer alta cuando una clase es mayoritaria, por lo que también se informa exactitud balanceada, precisión, recall y matriz de confusión. Sin embargo, estas métricas describen la partición de datos y no reemplazan el experimento de fuzzing.

En la comparación de estrategias, la unidad de análisis es la campaña. Se reportan ejecuciones completas, fallos ASan, firmas distintas, tiempo hasta el primer fallo, throughput y cobertura. Para M1 se separan generación, inferencia y ejecución para no esconder el costo de puntuar candidatos descartados.

## Instrumentación de memoria y cobertura

AddressSanitizer combina instrumentación durante la compilación con una biblioteca de ejecución. Detecta determinados accesos fuera de rango y otros usos inválidos de memoria; no es una prueba formal de ausencia de defectos ni un mecanismo de prevención. Su costo de ejecución forma parte del entorno de medición, por lo que las dos estrategias comparadas deben ejecutar el mismo binario instrumentado (Free Software Foundation, s. f.; The Clang Team, s. f.).

La cobertura gcov utiliza datos generados por un binario compilado con instrumentación de cobertura. `--coverage` habilita los componentes de generación de datos y su vinculación con gcov. LCOV captura esos datos y puede generar vistas HTML; en este trabajo se extraen porcentajes de líneas y funciones desde el formato LCOV (Free Software Foundation, s. f.; Linux Test Project, s. f.).

ASan y gcov se mantienen como compilaciones distintas. Para las comparaciones de cobertura se ejecutan exactamente las entradas conservadas en los CSV sobre la misma compilación gcov. Antes de cada campaña se limpian los contadores para que no se acumulen resultados de otras campañas. Esta decisión separa dos preguntas: si el programa detecta un fallo de memoria y qué partes del código fueron recorridas.

## Priorización supervisada

La clasificación supervisada requiere ejemplos etiquetados con el resultado correcto. En el proyecto, `memory_error_confirmed` corresponde a positivos y `normal` a negativos. Timeouts, problemas del entorno y terminaciones anormales sin diagnóstico no aportan una etiqueta binaria concluyente; por eso se excluyen del entrenamiento. Cuando un positivo no se reproduce al volver a ejecutar el mismo payload, tampoco se usa como etiqueta positiva.

Random Forest construye varios árboles de decisión con muestras y subconjuntos de características y combina sus probabilidades para clasificar. `predict_proba` entrega probabilidades por clase; M1 utiliza la probabilidad de la clase positiva como puntaje para ordenar los candidatos (scikit-learn developers, s. f.). Regresión logística se utiliza como comparación de modelo sencillo, no como una segunda estrategia de fuzzing.

El conjunto de datos usado para estimar la capacidad de generalización debe mantenerse separado del conjunto de prueba. Si dos mutaciones casi idénticas aparecen en ambos lados de una separación aleatoria, el clasificador puede reconocer detalles de una familia en vez de aprender señales que se mantengan en semillas nuevas. `GroupShuffleSplit` permite mantener grupos completos fuera del entrenamiento y separar por familia de semilla (scikit-learn developers, s. f.).

La puntuación de probabilidad no significa que la entrada vaya a provocar un fallo. El clasificador aprende asociaciones del corpus observado; puede equivocarse si las familias de prueba cambian o si una característica simple, como longitud o proporción de caracteres imprimibles, se correlaciona accidentalmente con las etiquetas del entrenamiento. Por eso el resultado decisivo es el experimento sobre familias independientes, no una exactitud alta aislada.

## Presupuestos y comparación justa

B0 genera una entrada y ejecuta el objetivo directamente. M1 genera un lote mayor, extrae características, calcula puntajes y ejecuta solo una fracción. Para comparar con el presupuesto solicitado, las estrategias mantienen igual el número de ejecuciones del objetivo; M1 registra además los candidatos generados y descartados, así como el tiempo que consume cada etapa.

Se informan dos medidas de throughput para M1: ejecuciones del objetivo por segundo durante la fase de ejecución y ejecuciones por segundo respecto del tiempo total de la estrategia. La segunda incluye generación e inferencia y representa mejor el costo práctico de priorizar. El tiempo hasta el primer fallo también se mide desde el comienzo de la estrategia; medirlo solo desde la primera entrada seleccionada ocultaría la demora del análisis de candidatos.

Cada campaña tiene una semilla de Radamsa reproducible y un rango distinto de las otras campañas. Dentro de una campaña, B0 y M1 usan la misma familia de semillas y rango para permitir comparación pareada; entre campañas no se solapan los rangos. Se presentan las cinco repeticiones por separado y sus resúmenes, en lugar de tratar las miles de entradas de una misma campaña como observaciones estadísticamente independientes.
