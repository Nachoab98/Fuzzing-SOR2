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

## Limitación pendiente

El presupuesto obligatorio final todavía debe ejecutarse con 1.000 ejecuciones por campaña y al menos cinco campañas independientes por estrategia.
