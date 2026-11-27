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

## Resultado experimental final

En las cinco campañas finales, M1 encontró más entradas con ASan confirmado en promedio que B0: 717.4 frente a 348.4 por campaña. Sin embargo, M1 introdujo costo de generación e inferencia y su tiempo total varió ampliamente entre campañas.

M1 produjo el primer fallo muy rápidamente en todas las campañas piloto, pero esta métrica debe relacionarse con su selección posterior y el costo total de 2.000 candidatos.

No se modificaron las condiciones de las campañas para favorecer una estrategia. La conclusión se limita al programa `insert.c`, las semillas utilizadas y el entorno registrado.

## Cobertura y costo

Todas las campañas alcanzaron 80.0% de líneas y 100.0% de funciones, por lo que no hubo diferencia observable de cobertura. M1 encontró aproximadamente el doble de fallos ASan confirmados por campaña, pero su costo total promedio fue mayor y varió según el tamaño de generación e inferencia. Por lo tanto, el beneficio en fallos no implica automáticamente mejor eficiencia global ni mejora de cobertura.
