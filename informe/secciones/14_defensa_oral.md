# Preparación de defensa oral — 10 minutos

## Estructura sugerida

1. Problema y pregunta — 1 minuto.
2. Programa objetivo y desbordamiento — 1 minuto.
3. Entorno, ASan y Radamsa — 1 minuto.
4. Características y clasificador — 2 minutos.
5. Estrategia M1 y presupuesto experimental — 2 minutos.
6. Resultados y limitaciones — 2 minutos.
7. Conclusiones y corrección — 1 minuto.

## Preguntas probables

### ¿Por qué no contabilizar toda salida distinta de cero como crash?

Porque el programa puede devolver un código distinto de cero por uso incorrecto o el sistema puede rechazar argumentos demasiado grandes. Para clase positiva exijo un reporte ASan concreto; timeouts y problemas del entorno quedan separados.

### ¿Qué evitan ASLR, NX y los canarios?

ASLR aleatoriza ubicaciones de memoria; NX marca regiones de datos como no ejecutables; los canarios pueden detectar corrupción de determinados marcos de pila antes del retorno. Ninguna sustituye una corrección de límites. ASan detecta accesos inválidos durante la ejecución instrumentada.

### ¿Cómo se confirman fallos distintos?

Se reproduce el payload y se agrupan diagnósticos ASan normalizando direcciones aleatorias por tipo de error y ubicación fuente. Varias entradas pueden reproducir el mismo defecto, así que no se cuentan automáticamente como bugs distintos.

### ¿Por qué el dataset balanceado puede sesgar el modelo?

Porque se construyó deliberadamente hasta alcanzar una cantidad fijada por clase y puede no representar la distribución real de una campaña. También puede permitir que el modelo aprenda longitudes o patrones artificiales.

### ¿Cómo se separan entrenamiento y prueba por semillas?

El entrenamiento usa `seeds/training/` y la evaluación independiente usa `seeds/testing/`. La validación interna reserva familias completas para prueba; ninguna semilla de prueba se utiliza para ajustar el modelo.

### ¿Qué costo aporta M1 además de ejecutar 1.000 casos?

Generar 2.000 candidatos, persistirlos, extraer características, calcular probabilidades y ordenar. Por eso se informa tanto el tiempo de ejecución seleccionada como el tiempo total de M1 desde que comienza la generación.

### ¿Por qué las campañas piloto no son el experimento final?

Usaron presupuestos pequeños o tenían problemas de trazabilidad y se emplearon para validar el prototipo. No cumplen el control final de presupuesto, independencia y conservación de cada payload.

### ¿Qué significa una cobertura igual o diferente entre B0 y M1?

Cobertura igual significa que ambas estrategias ejercitaron el mismo conjunto de líneas o funciones medido, aunque puedan diferir en errores detectados. Cobertura distinta indica que una llegó a código adicional, pero no demuestra por sí sola más defectos.

### ¿Puede M1 tener mejores fallos pero peor cobertura?

Sí. Puede seleccionar entradas que reproducen más un defecto ya conocido sin alcanzar nuevas rutas. También puede mejorar cobertura y no encontrar errores. Son métricas distintas y se deben analizar por separado.

### ¿Qué conclusiones siguen siendo válidas aunque M1 no supere a B0?

Siguen siendo válidos la implementación del selector, la medición de su costo, el análisis de generalización y el resultado negativo o inconcluso, siempre que los datos y presupuestos sean reproducibles.
