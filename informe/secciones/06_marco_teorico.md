# Marco teórico

## Fuzzing

El fuzzing consiste en ejecutar un programa con entradas generadas o mutadas para buscar fallos, abortos y vulnerabilidades. Una campaña debe registrar semillas, mutaciones, entradas, tiempos y resultados para permitir reproducibilidad.

## AddressSanitizer

AddressSanitizer es una instrumentación de compilación que detecta accesos inválidos a memoria, desbordamientos y usos después de liberar. El texto `AddressSanitizer` y su resumen deben utilizarse para confirmar un defecto de memoria.

## Cobertura

Gcov registra líneas y bloques ejecutados durante una corrida instrumentada. Lcov organiza y presenta esa información. Los resultados de cobertura deben medir un binario separado y utilizar el mismo procedimiento para ambas estrategias.

## Clasificación supervisada

Un clasificador supervisado aprende una relación entre características de entradas y etiquetas conocidas. En este trabajo se contemplan Random Forest y regresión logística. Cada positivo debe representar un defecto confirmado, no simplemente una salida distinta de cero.
