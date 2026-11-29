# Actividad 5 — Comparación experimental piloto

## Procedimiento implementado

`run_comparison.py` ejecuta por semilla independiente una campaña B0 mediante Radamsa directo y una campaña M1 mediante generación, puntuación, ranking y ejecución seleccionada. `coverage.py` usa el binario gcov separado y lcov para las entradas registradas.

## Prueba piloto realizada

Se ejecutaron cinco campañas piloto con 20 ejecuciones por estrategia y 200 candidatos M1 por campaña.

| Campaña | B0 positivos ASan | M1 positivos ASan | B0 fallos distintos piloto | M1 fallos distintos piloto |
|---|---:|---:|---:|---:|
| 300100 | 5 | 20 | 1 | 2 |
| 300200 | 3 | 20 | 1 | 2 |
| 300300 | 7 | 20 | 2 | 2 |
| 300400 | 5 | 20 | 2 | 2 |
| 300500 | 6 | 20 | 2 | 2 |

## Cobertura piloto

Para la campaña 300100:

- B0: 80.0% de líneas, 8 de 10.
- M1: 80.0% de líneas, 8 de 10.
- Funciones: 100%, 2 de 2.

Los resultados muestran que M1 encontró más entradas ASan en estas campañas piloto, pero no permiten afirmar superioridad para el presupuesto final. La partición aleatoria del modelo, el pequeño tamaño y el sesgo del dataset pueden explicar parte del resultado.

## Corrida 500000 supersedida

Las cifras de `500100`–`500500` no son válidas para conclusiones: una auditoría detectó sobrescritura de payloads, positivos no reproducibles y rangos de semillas solapados. Se conservan como registro histórico, pero no se citan como resultados.

## Experimento final corregido

Se completaron cinco campañas B0/M1 con semillas `702000`, `704000`, `706000`, `708000` y `710000`. Cada pareja usó 1.000 ejecuciones del objetivo por estrategia; M1 generó 2.000 candidatos y ejecutó los 1.000 mejor puntuados. Los payloads se guardaron bajo carpetas por campaña.

Promedios entre cinco campañas:

- Fallos ASan: B0 `328.2 ± 92.0`; M1 `664.8 ± 95.2`.
- Timeouts: B0 `55.4`; M1 `42.0`.
- Problemas del entorno: B0 `3.0`; M1 `5.6`.
- Firmas ASan normalizadas: `2` para ambas.
- Tiempo total: B0 `655.80 ± 548.75 s`; M1 `558.93 ± 475.13 s`.
- Mediana de tiempo total: B0 `274.78 s`; M1 `363.70 s`.
- Primer fallo ASan: B0 `1.20 ± 0.62 s`; M1 `137.60 ± 120.01 s` desde el inicio total de la estrategia.
- Throughput total promedio: B0 `2.65`; M1 `2.50` ejecuciones objetivo/s.
- M1 durante ejecución: `3.29` ejecuciones objetivo/s, sin incluir generación e inferencia.

Interpretación: M1 aumentó el número de ejecuciones con ASan, pero el primer fallo apareció mucho más tarde y el throughput total medio fue ligeramente inferior. La media del tiempo total está influida por gran dispersión; la mediana muestra M1 más lenta. La cobertura de estas campañas está siendo consolidada con lcov.
