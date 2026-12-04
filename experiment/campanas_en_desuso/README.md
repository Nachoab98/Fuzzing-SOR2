# Campañas y material en desuso

Este directorio conserva corridas, datos y código que fueron supersedidos durante la preparación de la versión final. Se guardan por trazabilidad; no son la fuente de las cifras del informe ni forman parte de los comandos finales de reproducción.

## Contenido

- `radamsa_baseline/` y `ml_prioritization/`: CSV y resúmenes de campañas anteriores a las semillas finales 702000–710000.
- `ml_prioritization/candidates/`: candidatos de las corridas antiguas 500200, 500300 y 600050.
- `ml_prioritization/candidates_legacy_flat/`: payloads antiguos que estaban en una carpeta compartida y numerados solo por candidato. Se preservaron tal como estaban; no existe una asignación fiable de cada archivo a cada campaña.
- `coverage/`: cobertura de campañas 500100–500500 y pilotos.
- `time_budget/`: parejas y pilotos anteriores a las cinco parejas finales 1050000, 1080000, 1110000, 1140000 y 1170000.
- `training/`: dataset balanceado anterior y revalidación suplementaria ambigua, fuera del entrenamiento final.
- `legacy/`: implementación anterior, clasificadores/modelos, semillas antiguas y copias del modelo previo.
- `logs/`: log de finalización mixto y log de la comparación antigua 500000.

## Limitaciones del material histórico

Algunos CSV antiguos de B0 contienen rutas de payload que ya no tenían archivos correspondientes en el checkout. En la priorización M1, las rutas de los payloads compartidos se ajustaron a su ubicación archivada, pero la carpeta original no separaba los archivos por campaña. Por eso estos registros sirven como historial y no como una reconstrucción completa de cada ejecución.

El archivo `logs/finalization_700000_mixto.log` contiene salidas mezcladas con corridas antiguas; no debe citarse como evidencia final. El log de comparación final es `experiment/final_corrected_700000.log`.

## Artefactos finales que permanecen activos

Se conservan en sus rutas activas la campaña de entrenamiento 410100, las campañas finales 702000–710000, el modelo de `models/training_campaign/`, las cinco parejas temporales finales, los resúmenes finales de comparación/cobertura, la evidencia de `insert_fixed.c` y el informe entregado. La verificación estática se ejecuta con `python3 scripts/verify_final_artifacts.py` y no lanza campañas.
