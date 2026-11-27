# Actividad 1 — Preparación y análisis del programa

## Estado de ejecución

Esta sección se completa con las evidencias obtenidas al ejecutar los scripts incluidos en el repositorio. Hasta que se ejecuten y se conserven los resultados, no deben presentarse fallos ni tiempos como observados.

## Programa objetivo

`target/insert.c` recibe exactamente un argumento de línea de comandos. Construye una consulta fija con `sprintf` en `query_buffer`, que tiene capacidad para 50 bytes, y añade el texto recibido sin validar su longitud.

La operación problemática es:

```c
char query_buffer[50];
sprintf(query_buffer, "INSERT INTO tabla VALUES ('%s');", data);
```

El prefijo y sufijo ya ocupan espacio dentro del arreglo. Una entrada suficientemente larga puede escribir más allá de `query_buffer` y producir un desbordamiento de pila detectado por AddressSanitizer.

## Compilaciones

- `target/insert`: compilación normal para ejecución funcional.
- `target/insert_asan`: `gcc -O1 -g -fsanitize=address -fno-omit-frame-pointer target/insert.c -o target/insert_asan`
  - `-O1`: optimización moderada que conserva suficiente información para reproducir fallos.
  - `-g`: símbolos y números de línea para diagnóstico.
  - `-fsanitize=address`: habilita AddressSanitizer.
  - `-fno-omit-frame-pointer`: mejora y estabiliza los stack traces.
- `target/insert_cov`: `gcc -O0 -g --coverage target/insert.c -o target/insert_cov`
  - `--coverage`: añade instrumentación gcov y datos de ejecución.

## Casos previstos

1. Entrada normal corta.
2. Argumento que alcanza aproximadamente el límite disponible.
3. Argumento excesivamente largo.
4. Sin argumento.
5. Argumento adicional.
6. Entrada mutada por Radamsa.

## Clasificación de resultados

- `normal`: terminó con código 0 sin ASan confirmado.
- `usage_error`: terminó por la validación de argumentos con código 1.
- `memory_error_confirmed`: el stderr contiene la señal de AddressSanitizer.
- `abnormal_termination_unconfirmed`: código de salida anormal sin confirmación ASan.
- `timeout`: expiró el límite temporal.
- `environment_problem`: fallo del entorno, Radamsa, cargador o límites del sistema.

## Protección y detección

AddressSanitizer detecta acceso inválido a memoria en la ejecución instrumentada, pero no demuestra explotación ni reemplaza a las mitigaciones del sistema. ASLR dispersa posiciones de memoria, NX impide ejecutar muchas zonas como código y los stack canaries detectan modificaciones de ciertos marcos de pila. Las correcciones de prevención deben evitar primero el desbordamiento mediante operaciones limitadas por tamaño y validación de entrada.

## Evidencias reales obtenidas

Las compilaciones se ejecutaron dentro de Ubuntu mediante Docker. Se obtuvieron los siguientes resultados:

| Caso | Código | Clasificación | Evidencia principal |
|---|---:|---|---|
| `user` | 0 | Normal | Ejecutó la consulta y terminó sin ASan |
| 22 bytes `A` | 1 | `memory_error_confirmed` | `stack-buffer-overflow`, `sprintf`, `insert_record` |
| Sin argumento | 1 | `usage_error` | Uso correcto indicado por el programa |
| Dos argumentos | 1 | `usage_error` | Uso correcto indicado por el programa |
| 100 bytes `A` | 1 | `memory_error_confirmed` | Escritura fuera de `query_buffer` |
| Mutación Radamsa `usre` | 0 | Normal | Entrada mutada ejecutada sin ASan |

Las entradas de 22 y 100 bytes confirmaron `AddressSanitizer: stack-buffer-overflow` en `sprintf` de `insert_record`, línea 9 del fuente. El desbordamiento corresponde al arreglo `query_buffer[50]`.

## Cobertura inicial

El binario `insert_cov` se ejecutó con la entrada normal `user`. La primera medición gcov informó `81.82%` de líneas ejecutadas sobre 11 líneas contabilizadas por gcov para `insert.c`. Esta medida todavía no constituye cobertura acumulada de una campaña y se considera preliminar.

## Evidencia del dataset existente

Las 200 entradas existentes fueron reclasificadas nuevamente contra `target/insert_asan`:

- 100 entradas: `memory_error_confirmed`.
- 100 entradas: `normal`.

Por lo tanto, se puede usar el conjunto como dataset inicial con confirmación ASan, pero no como campaña aleatoria completa ni como 1.000 ejecuciones independientes. El balance exacto fue construido por el recolector anterior y puede incorporar sesgo de muestreo.
