# Actividad 6 — Análisis y corrección de fallos

## Defecto confirmado

AddressSanitizer confirmó un desbordamiento de pila en `insert_record`, línea 9, causado por `sprintf(query_buffer, "INSERT INTO tabla VALUES ('%s');", data)`.

La operación escribe la cadena completa en `char query_buffer[50]` sin validar la longitud disponible. Una entrada de 22 bytes produjo `WRITE of size 53`, y una entrada de 100 bytes produjo `WRITE of size 131`.

## Función y causa raíz

- Función: `insert_record`.
- Operación: `sprintf` sobre `query_buffer`.
- Tipo: `stack-buffer-overflow`.
- Causa: longitud de entrada y texto fijo no verificadas antes de escribir.

## Corrección aplicada

Se creó `target/insert_fixed.c`.

La corrección:

1. calcula el tamaño requerido; 
2. compara con `sizeof(query_buffer)`;
3. rechaza entradas demasiado largas;
4. usa `snprintf` en lugar de `sprintf`;
5. verifica el resultado de escritura.

## Verificación realizada

Dentro del contenedor Linux:

- `user` produjo una consulta válida y terminó normalmente.
- Una entrada de 58 caracteres fue rechazada porque requería 93 bytes y el buffer dispone de 50.
- La ejecución rechazada terminó con código 1 y no produjo ASan.

## Evidencia GDB

Se conservaron dos trazas:

- `experiment/gdb_insert_asan.txt`: AddressSanitizer confirmó `stack-buffer-overflow` en `sprintf` y señaló `query_buffer`.
- `experiment/gdb_insert_normal.txt`: el binario normal terminó por SIGABRT y mostró el backtrace `_sprintf_chk` → `insert_record` → `main`.

El comando batch quedó registrado en `experiment/gdb_normal_commands.txt` y el comando ASan en `experiment/gdb_commands.txt`.

## Protecciones y conceptos

- ASLR modifica ubicaciones de memoria, pero no impide esta escritura incorrecta.
- NX reduce ejecución de datos como código, pero no evita corrupción de pila.
- Stack canaries detectan modificaciones de marcos antes de algunos retornos.
- AddressSanitizer detecta el acceso inválido durante la ejecución.

Diferencia: la corrección evita el desbordamiento; ASan detecta el defecto; ASLR/NX/canarios corresponden a mitigación o protección adicional.
