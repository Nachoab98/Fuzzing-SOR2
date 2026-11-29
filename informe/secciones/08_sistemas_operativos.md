# Análisis de capas del sistema operativo

## Sistema de archivos y entradas

Las entradas de Radamsa se generan como bytes y se transmiten al objetivo como argumento de proceso. Los bytes nulos no pueden representarse dentro de `argv` como texto y deben excluirse o gestionarse mediante otra interfaz.

## Memoria

`query_buffer` reside en el marco de pila de `insert_record`. `sprintf` escribe sin límite conocido respecto del arreglo destino. Si el formato y el contenido exceden 50 bytes, puede sobrescribir datos del marco de pila.

## Sistema operativo y procesos

Cada ejecución utiliza `execve` o su mecanismo equivalente para iniciar el objetivo. Linux aplica límites de tamaño a los argumentos y puede rechazar una lista excesiva. Los retornos y señales permiten distinguir ejecutaciones normales, terminaciones anormales y problemas de entorno.

## Protecciones

- ASLR modifica la ubicación de regiones del proceso.
- NX impide que muchas regiones marcadas como datos sean ejecutables.
- Stack canaries pueden detectar modificaciones antes de retornar desde una función vulnerable.
- AddressSanitizer instrumenta el binario y detecta operaciones inválidas durante la ejecución.

Estas protecciones tienen funciones distintas: prevenir ejecución indebida, mitigar el impacto o detectar el acceso inválido.

## Creación y ejecución de procesos

El controlador Python crea un proceso separado para el objetivo mediante `subprocess.run`, que en Linux utiliza las interfaces de creación y ejecución de procesos del sistema. El argumento se entrega como un elemento de `argv`; no se pasa por un intérprete de comandos. Esto evita que caracteres del payload se interpreten como sintaxis de shell.

Los argumentos de proceso son cadenas terminadas en NUL. Por esa razón, un byte NUL interno no puede representarse como parte normal de un argumento y Python rechaza la invocación. Linux también impone un límite agregado al tamaño de argumentos y entorno; `execve` puede fallar con `E2BIG` cuando se supera. Un candidato que excede ese límite produce un error de ejecución del entorno, no un fallo de memoria del programa. La campaña registra ambos casos aparte (Linux man-pages project, 2023).

## Espacio de direcciones y pila

Cada ejecución tiene un espacio de direcciones virtual propio. `insert_record` crea un marco de pila que contiene `query_buffer`, un arreglo automático de 50 bytes. La pila es memoria del proceso; no debe confundirse el tamaño del arreglo C con los límites de memoria virtual asignados por el sistema operativo.

La llamada a `sprintf` construye la cadena completa: prefijo de consulta, argumento y sufijo. El terminador NUL también ocupa espacio. `sprintf` no recibe la capacidad de destino y exige que el llamador garantice espacio suficiente; si la escritura rebasa el objeto, el comportamiento de C es indefinido. `snprintf` recibe la capacidad y escribe como máximo esa cantidad de bytes incluyendo el terminador; también devuelve la longitud que se habría requerido, lo que permite detectar truncamiento (Linux man-pages project, 2023). ASan instrumenta accesos y añade redzones alrededor de objetos para detectar el acceso fuera del límite durante la ejecución instrumentada (Free Software Foundation, s. f.; The Clang Team, s. f.).

## Diagnóstico mediante códigos y señales

El código de retorno distingue el final normal y los errores de uso definidos por el programa. Una terminación por señal se representa de manera distinta en `subprocess`; el controlador la clasifica como terminación anormal no confirmada salvo que el stderr contenga un reporte ASan explícito. Los timeouts se identifican con el mecanismo de timeout de Python y no se confunden con una terminación por señal.

La salida de GDB del binario normal mostró `SIGABRT` y una cadena de llamadas que termina en `_sprintf_chk`, `insert_record` y `main`. La compilación instrumentada ASan identificó directamente `stack-buffer-overflow` y la ubicación del buffer. Son evidencias complementarias: GDB describe el estado de una ejecución concreta, mientras ASan aporta la detección de límites de memoria.

## Prevención, detección y mitigación

| Mecanismo | Función principal | Límite en este experimento |
|---|---|---|
| Validación de longitud y `snprintf` | Prevención en el código | Debe comprobarse el resultado y no truncar silenciosamente datos inválidos |
| AddressSanitizer | Detección durante pruebas | Requiere recompilar y ejecutar la ruta problemática |
| Stack canary | Detección de ciertas corrupciones al retornar | No detecta todos los accesos fuera de límites ni reemplaza validación |
| ASLR | Aleatorización del espacio de direcciones | No evita una escritura fuera del buffer |
| NX | Restringe ejecución de páginas de datos | No impide por sí solo la corrupción de memoria |
| Fortificación de biblioteca | Puede comprobar algunos tamaños conocidos | Depende del compilador, optimización, biblioteca y tamaño visible |

En la ejecución normal bajo GDB se observó una terminación de glibc con el mensaje `buffer overflow detected` y una llamada `_sprintf_chk`. Ese resultado pertenece a la configuración compilada examinada; no debe generalizarse a todas las compilaciones de `sprintf`. La compilación ASan permitió identificar con mayor precisión el objeto local y la escritura fuera de sus límites.
