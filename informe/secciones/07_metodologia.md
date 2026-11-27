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

## Características del modelo

El módulo calcula longitud, bytes distintos, proporción imprimible, entropía, categorías de bytes y diferencia de tamaño respecto de la semilla. El entrenamiento conserva el dato de familia de campaña para usar `GroupShuffleSplit` cuando el CSV contiene metadatos completos.

El dataset legado carece de esa trazabilidad y utiliza una división aleatoria únicamente como evaluación preliminar. No se presenta como validación independiente por familias de semillas.
