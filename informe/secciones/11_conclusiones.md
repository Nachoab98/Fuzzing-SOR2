# Conclusiones

Las conclusiones definitivas quedan pendientes hasta completar las campañas y verificar los resultados. Una conclusión puede ser positiva, negativa o inconclusa siempre que esté respaldada por datos reproducibles.

Antes de evaluar hipótesis se deben resolver las limitaciones actuales:

1. Confirmar fallos con ASan.
2. Evitar tratar códigos de salida, timeouts y fallos del entorno como memoria inválida.
3. Separar entrenamiento y prueba por familias de semillas.
4. Mantener presupuestos equivalentes.
5. Medir cobertura con el mismo procedimiento.
6. Repetir al menos cinco campañas por estrategia.

## Defecto observado

El proyecto confirmó un desbordamiento de pila real en `insert_record` por uso inseguro de `sprintf`. La corrección usa `snprintf`, controla el tamaño requerido y rechaza entradas inválidas.

ASLR, NX y canarios son mitigaciones o mecanismos de protección asociados al proceso. AddressSanitizer pertenece a la detección instrumentada. La validación y límites correctos corresponden a prevención en el código.
