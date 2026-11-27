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
