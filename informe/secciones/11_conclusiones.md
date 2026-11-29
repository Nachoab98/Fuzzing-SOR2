# Conclusiones

Las conclusiones siguientes se limitan a `insert.c`, a las familias de semillas incluidas y al entorno Linux/ Docker documentado. No se generalizan automáticamente a programas con otros formatos o estructuras de control.

## Defecto observado

El proyecto confirmó un desbordamiento de pila real en `insert_record` por uso inseguro de `sprintf`. La corrección usa `snprintf`, controla el tamaño requerido y rechaza entradas inválidas.

ASLR, NX y canarios son mitigaciones o mecanismos de protección asociados al proceso. AddressSanitizer pertenece a la detección instrumentada. La validación y límites correctos corresponden a prevención en el código.

## Resultado experimental corregido

En cinco campañas independientes, M1 detectó en promedio 664.8 ejecuciones con ASan confirmado frente a 328.2 para B0, bajo 1.000 ejecuciones del objetivo por campaña. Las dos estrategias reportaron dos firmas normalizadas. Esta diferencia indica que el ordenamiento del modelo concentró más entradas que dieron un reporte ASan en este objetivo.

El primer ASan se detectó en promedio a 1.20 segundos en B0 y 137.60 segundos en M1 contando generación e inferencia. M1 tuvo menor throughput total promedio (2.50 frente a 2.65 ejecuciones del objetivo por segundo), aunque el throughput durante su fase de ejecución fue mayor. La mediana de tiempo total fue 363.70 s para M1 y 274.78 s para B0. En consecuencia, una mayor cantidad de fallos no equivale a una detección más rápida ni a una estrategia de menor costo.

Los tiempos mostraron alta dispersión entre campañas, asociada en parte a payloads que activaron los timeouts. Por eso se informan medias, medianas, desviación estándar y categorías de entorno por separado; no se interpreta el promedio aislado como una ventaja estable.

## Cobertura

Las diez campañas de presupuesto equivalente de ejecuciones alcanzaron 8/10 líneas (80 %) y 2/2 funciones (100 %). La cobertura fue idéntica para B0 y M1. En este objetivo pequeño, los reportes adicionales de M1 no ampliaron las líneas cubiertas. Los porcentajes de corridas anteriores quedan supersedidos por esta medición uniforme.

## Revisión de validez

Las cifras de la corrida `500000` quedan supersedidas por la auditoría que detectó sobrescritura de payloads, positivos ASan no reproducibles y rangos de semillas solapados. El experimento corregido `700000` reemplaza esos datos: conserva payloads por campaña, excluye etiquetas no concluyentes y utiliza rangos separados.
