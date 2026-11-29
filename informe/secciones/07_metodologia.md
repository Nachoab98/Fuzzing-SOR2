# Metodología y herramientas

## Entorno

Se utiliza Linux aislado mediante Docker o WSL, con GCC/Clang, Radamsa, AddressSanitizer, gcov/lcov, GDB y Python con scikit-learn, pandas y matplotlib.

## Estrategias

- **B0:** Radamsa genera y ejecuta directamente las entradas.
- **M1:** Radamsa genera candidatos, Python calcula características, el modelo puntúa candidatos, se seleccionan los mejor posicionados y se ejecutan las entradas seleccionadas.

## Presupuesto experimental

Cada campaña debe partir de 1.000 ejecuciones del programa objetivo. Para comparar por tiempo y por ejecuciones, las herramientas y el entorno deben mantenerse constantes. Las campañas de entrenamiento no pueden reutilizar las semillas de prueba.

## Registro obligatorio

Cada ejecución registra identificador, semilla, configuración, tamaño, tiempo, código de salida, stderr ASan, categoría del resultado y campaña.

## Validación de etiquetas

Una entrada se etiqueta como positiva solamente si su ejecución con el binario ASan contiene un reporte de AddressSanitizer confirmado. Los timeouts, argumentos inválidos y errores de generación no se convierten en positivos.

Las entradas existentes fueron reclasificadas mediante `scripts/classify_existing_payloads.py`. El baseline nuevo mediante `scripts/baseline_radamsa.py` registra semilla de campaña, semilla Radamsa, semilla fuente, tamaño, tiempo, código de salida, categoría, firma ASan, hash y ruta del payload.

## Confirmación de etiquetas y almacenamiento

Solo se incluyen como positivos los casos que contienen una línea `ERROR: AddressSanitizer:` o `SUMMARY: AddressSanitizer:` y que vuelven a producir un reporte ASan al reproducir el mismo payload. Timeouts al reproducir, terminaciones anormales sin diagnóstico, entradas normales y fallos del entorno quedan excluidos del entrenamiento.

Los payloads se guardan por campaña para conservar su contenido y permitir repetir la ejecución. Las semillas de campañas consecutivas usan rangos no solapados; B0 y M1 comparten el rango dentro de cada campaña para facilitar la comparación pareada.

## Características del modelo

El módulo calcula longitud, bytes distintos, proporción imprimible, entropía, categorías de bytes y diferencia de tamaño respecto de la semilla. El entrenamiento conserva el dato de familia de campaña para usar `GroupShuffleSplit` cuando el CSV contiene metadatos completos.

El dataset legado carece de esa trazabilidad y utiliza una división aleatoria únicamente como evaluación preliminar. No se presenta como validación independiente por familias de semillas.

## Variables experimentales

La variable independiente es la estrategia de selección: B0 o M1. Las variables dependientes son la cantidad de ejecuciones con reportes ASan, el número de firmas normalizadas, el tiempo de la primera detección, el tiempo total, el throughput y la cobertura de líneas y funciones. Para M1 se registran adicionalmente el costo de generar candidatos y el costo de calcular probabilidades.

Se mantienen constantes el programa objetivo, el corpus de prueba, el compilador, las opciones de compilación, el contenedor Linux y el timeout por ejecución. En cada pareja de campañas, B0 y M1 utilizan el mismo rango de semillas Radamsa, mientras que los rangos de campañas diferentes no se solapan. De esta manera se reduce el efecto de que una estrategia reciba semillas inherentemente más productivas que la otra.

## Protocolo reproducible

1. Construir los binarios normal, ASan y gcov mediante `scripts/build.sh`.
2. Ejecutar una campaña de 1.000 casos sobre el corpus `seeds/training/`.
3. Reproducir nuevamente los positivos de entrenamiento y excluir timeouts, errores del entorno y positivos no reproducibles.
4. Entrenar Random Forest y regresión logística, reservando familias completas mediante `GroupShuffleSplit`.
5. Ejecutar cinco parejas B0/M1 sobre `seeds/testing/`, cada una con 1.000 ejecuciones del objetivo; M1 genera y puntúa 2.000 candidatos y ejecuta los 1.000 mejor puntuados.
6. Medir cobertura de las entradas conservadas para cada estrategia, restableciendo los contadores antes de cada campaña.
7. Consolidar tablas, curvas y promedios desde CSV y JSON; no se transcriben métricas manualmente desde una salida parcial.

## Amenazas a la validez

El objetivo es un programa pequeño y el defecto principal se activa mediante entradas largas. Por eso las cifras no se generalizan automáticamente a programas con parsers complejos, varios formatos de entrada o múltiples defectos. Las semillas de prueba representan solo cinco familias de cadenas.

La instrumentación ASan aumenta el costo de ejecución y puede cambiar la duración observada respecto del binario sin instrumentar. Este costo se mantiene simétrico entre B0 y M1. El sistema anfitrión, la carga de CPU y la virtualización Docker/WSL pueden introducir variación temporal; por ello se conservan cinco campañas, tiempos por etapa y dispersión estadística.

La exactitud de validación no equivale a beneficio de fuzzing. La utilidad del modelo depende de cómo se comporta sobre semillas no vistas y de si el número adicional de candidatos compensa la demora antes de ejecutar el objetivo. Por esto se informan explícitamente tanto las detecciones como el costo total de la estrategia.
