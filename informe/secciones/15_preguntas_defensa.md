# Preguntas y respuestas para la defensa

## ¿Por qué una salida distinta de cero no alcanza para afirmar que hubo un fallo de memoria?

Un programa puede devolver un código distinto de cero por argumentos incorrectos, una señal, un timeout o un error del entorno. En este trabajo se considera positivo un reporte de AddressSanitizer que identifique un acceso inválido. Los otros casos se registran por separado y no se convierten en ejemplos positivos.

## ¿Cuál es la causa raíz del defecto encontrado?

`insert_record` escribe el texto fijo de la consulta y el argumento en `query_buffer[50]` mediante `sprintf`. La función no conoce el tamaño del arreglo destino y no limita la escritura. ASan informó `stack-buffer-overflow` en esa operación.

## ¿AddressSanitizer previene el defecto?

No. ASan instrumenta el programa y detecta accesos inválidos cuando se ejecuta la ruta que los produce. La prevención está en corregir el código: validar el tamaño disponible y emplear una función limitada, como `snprintf`, comprobando también su resultado.

## ¿Qué diferencia hay entre ASLR, NX, canarios y ASan?

ASLR aleatoriza ubicaciones de memoria; NX marca regiones de datos como no ejecutables; los canarios detectan ciertas corrupciones de pila antes del retorno de una función. ASan instrumenta accesos y detecta errores en ejecución. No son mecanismos equivalentes y ninguno sustituye la corrección del código.

## ¿Cómo evitan que varias entradas que disparan el mismo defecto inflen los fallos distintos?

Cada ejecución registra una firma normalizada por tipo de error y ubicación del objetivo. Se eliminan PID y direcciones aleatorias del diagnóstico. Las entradas distintas con la misma firma se cuentan como varias reproducciones de un mismo tipo, no como defectos independientes. El análisis del código agrupa los reportes que señalan `insert_record` en una misma causa raíz.

## ¿Por qué se separan las semillas por familias?

Una separación aleatoria puede dejar mutaciones muy parecidas en entrenamiento y validación. Separar familias completas permite probar si el modelo generaliza a semillas distintas. Las campañas finales usan un directorio de prueba separado del utilizado para entrenar.

## ¿Qué se hace con los timeouts?

Se registran como `timeout`, con presupuesto temporal definido, pero no se etiquetan como fallos de memoria. Tampoco se incorporan como negativos confirmados al entrenamiento, porque no se conoce el resultado que habría producido una ejecución completada.

## ¿Qué costo introduce M1?

M1 genera el doble de candidatos que ejecuta, extrae características, calcula probabilidades y ordena candidatos. Por eso se reportan por separado generación, inferencia, ejecución y tiempo total. Comparar únicamente ejecuciones por segundo de la fase de ejecución ocultaría parte de ese costo.

## ¿Por qué puede aumentar la cantidad de fallos sin aumentar cobertura?

El programa tiene pocos caminos. Una entrada larga puede disparar el mismo desbordamiento en una ruta ya alcanzada. Puede cambiar la frecuencia de detección de un defecto sin visitar líneas o funciones nuevas.

## ¿Una exactitud de validación alta demuestra que el modelo es útil?

No por sí sola. La utilidad se mide en campañas independientes, con semillas no usadas para entrenar, y por cantidad y tiempo de fallos confirmados, cobertura y costo de M1. La evaluación del modelo es solo una comprobación intermedia.

## ¿Qué conclusión sería válida si M1 no mejora los resultados?

Que, para este programa, corpus, clasificador y presupuesto, la priorización no aportó una mejora medible o que su costo superó el beneficio. Una conclusión negativa o inconclusa es válida si respeta el mismo protocolo y reporta límites y variabilidad.

## ¿Qué significa que la corrección pasó la prueba?

La versión corregida acepta una entrada normal y rechaza una entrada que no cabe en el buffer antes de escribirla. En esa reproducción no se observó un reporte ASan. Esto verifica los casos probados, no demuestra ausencia absoluta de defectos.
