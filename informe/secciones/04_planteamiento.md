# Planteamiento del problema

El fuzzing genera entradas para ejercitar un programa y descubrir comportamientos anómalos. Radamsa puede producir mutaciones útiles, pero no garantiza que la mayoría de las entradas seleccionadas estén cerca de defectos de memoria. Una estrategia de priorización podría concentrar ejecuciones en candidatos con características más asociadas a fallos previos.

Este proyecto analiza esa hipótesis sin asumir que Machine Learning mejora los resultados. Se mantiene Radamsa como generador y se incorpora un clasificador supervisado que solamente puede cambiar el orden o selección de candidatos.

El programa objetivo contiene una operación de copia con `sprintf` sobre un buffer de pila de 50 bytes. Las entradas pueden exceder ese límite y generar accesos inválidos o desbordamientos.
