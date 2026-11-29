#!/usr/bin/env python3
import argparse
import html
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "informe" / "TPFinal_SOR2_S2_Plantilla.docx"
OUTPUT_DOCX = ROOT / "informe" / "TPFinal_SOR2_2026_2s_Ignacio_Aranda_Bao.docx"
OUTPUT_PDF = ROOT / "informe" / "TPFinal_SOR2_2026_2s_Ignacio_Aranda_Bao.pdf"
CHART = ROOT / "experiment" / "comparison" / "comparison_plot.png"
TIME_CHART = ROOT / "experiment" / "time_budget" / "time_budget_curve.png"
ARCHITECTURE_CHART = ROOT / "experiment" / "comparison" / "architecture_b0_m1.png"
CAMPAIGNS = [702000, 704000, 706000, 708000, 710000]

TITLE = "Comparación experimental de Radamsa y priorización supervisada para detectar errores de memoria"
SUMMARY = [
    "Este trabajo evalúa si ordenar entradas mutadas con un clasificador supervisado modifica la detección de errores de memoria y la cobertura respecto de ejecutar Radamsa sin priorización. Se utilizó como objetivo el programa C insert.c, que concatena una entrada en un buffer local de 50 bytes mediante sprintf. La ejecución instrumentada con AddressSanitizer confirmó un desbordamiento de pila; posteriormente se verificó una corrección basada en validación de longitud y snprintf.",
    "Se implementaron dos estrategias: B0 genera y ejecuta directamente cada entrada de Radamsa; M1 genera 2.000 candidatos, calcula características sencillas, los puntúa con Random Forest y ejecuta los 1.000 mejor puntuados. El modelo se entrenó con una campaña independiente; los positivos se reprodujeron y se excluyeron los timeouts, errores del entorno y etiquetas no concluyentes. La evaluación reservó familias de semillas completas.",
    "Se realizaron cinco campañas independientes por estrategia, con 1.000 ejecuciones del objetivo por campaña y semillas de prueba separadas. M1 registró en promedio 664,8 ejecuciones con reporte ASan frente a 328,2 en B0. Sin embargo, el primer reporte apareció en promedio a 137,60 s en M1 y a 1,20 s en B0. En cinco parejas con un presupuesto de 30 s, M1 acumuló 66,2 reportes frente a 60,8 para B0, pero su primer reporte demoró 12,01 s frente a 0,42 s. La cobertura fue idéntica: 80 % de líneas y 100 % de funciones. Los resultados sugieren más detecciones totales para M1 en este objetivo, pero no una detección inicial más rápida ni una ventaja generalizable."
]
KEYWORDS = "fuzzing; Radamsa; AddressSanitizer; clasificación supervisada; cobertura de código"

PROBLEM = [
    "El fuzzing somete un programa a entradas generadas o mutadas y observa si la ejecución produce fallos. Es especialmente útil cuando el espacio de entradas es demasiado amplio para enumerarlo manualmente. Aun así, generar más casos no garantiza alcanzar antes un defecto: la mayoría de las entradas pueden recorrer código ya conocido o terminar sin información nueva. Las encuestas recientes describen el fuzzing como una familia de estrategias con compromisos distintos entre diversidad, realimentación, restricciones del formato, priorización y costo de ejecución (Zhu et al., 2022; Mallissery & Wu, 2024).",
    "El problema concreto de este trabajo es el uso de una operación de formato no limitada en un programa C. insert.c recibe un argumento de texto y lo concatena con una consulta fija mediante sprintf en query_buffer[50]. La capacidad incluye tanto el prefijo y sufijo fijos como el terminador NUL. Una entrada de 22 caracteres ya provocó una escritura de 53 bytes y AddressSanitizer identificó un stack-buffer-overflow en insert_record, línea 9. Una entrada más larga volvió a activar el mismo tipo de error.",
    "Un desbordamiento de pila puede detener el proceso, alterar datos cercanos o producir comportamiento indefinido. La protección concreta depende de la compilación, biblioteca, plataforma y mitigaciones activas. En la prueba con GDB, la configuración normal terminó con SIGABRT y el backtrace pasó por _sprintf_chk e insert_record; la compilación con AddressSanitizer señaló explícitamente el acceso fuera del límite. Ninguna de estas observaciones demuestra explotación, y este proyecto no realiza intentos de explotación ni evasión de mitigaciones.",
    "La pregunta experimental no presupone que el aprendizaje automático sea superior. La priorización puede aumentar la proporción de entradas que producen errores conocidos, pero requiere crear y puntuar candidatos que quizá nunca se ejecuten. La literatura de fuzzing basada en aprendizaje agrupa métodos y dominios diversos, por lo que las métricas publicadas no permiten extrapolar un resultado directamente a un programa pequeño y textual como este (Wang et al., 2020). Se requiere comparar ambas estrategias con el mismo objetivo, corpus, instrumentación y presupuesto, y contabilizar explícitamente el costo añadido por M1.",
    "El alcance es la Fase 1: prototipo, medición reproducible y explicación técnica. Radamsa es el generador de ambas estrategias; B0 no consulta un modelo y M1 sí. No se implementan redes neuronales, aprendizaje por refuerzo ni una comparación experimental con AFL++. Las cinco campañas de prueba se mantienen separadas de las familias de entrenamiento para reducir fuga de información."
]

QUESTION = "¿En qué medida la priorización de entradas de Radamsa mediante un clasificador supervisado modifica la cantidad de errores de memoria confirmados, el tiempo hasta el primer error y la cobertura, frente a Radamsa sin priorización, bajo presupuestos de 1.000 ejecuciones del objetivo y considerando el costo total de generación e inferencia?"
GENERAL_OBJECTIVE = "Implementar y evaluar experimentalmente un prototipo reproducible que compare Radamsa directo con una estrategia de priorización mediante Random Forest, midiendo errores ASan, tiempo hasta la primera detección, cobertura y costo total en campañas independientes."
SPECIFIC_OBJECTIVES = [
    "Analizar insert.c, confirmar el desbordamiento con AddressSanitizer y verificar una corrección que rechace entradas que exceden el buffer.",
    "Implementar campañas reproducibles B0 y M1, extracción de características, entrenamiento con etiquetas reproducibles y validación separada por familias de semillas.",
    "Comparar cinco campañas independientes por estrategia con 1.000 ejecuciones del objetivo, informando fallos ASan, firmas, cobertura, tiempos y costos de priorización."
]

THEORY = [
    ("Heading 3", "4.1 Fuzzing y generación de entradas"),
    ("Normal", "El fuzzing es una técnica dinámica: ejecuta un programa con una secuencia de entradas y clasifica las observaciones obtenidas. Una campaña suele partir de semillas válidas y producir variantes por mutación; otras técnicas exploran caminos mediante cobertura, restricciones o modelos del formato. La diversidad de estrategias refleja que el espacio de entradas, el oráculo de fallos y el presupuesto cambian de un programa a otro. La encuesta de Zhu et al. (2022) organiza el campo en estrategias y desafíos, y es útil para situar una implementación sin reducir el fuzzing a una sola herramienta. Su amplitud también implica que una categoría general no basta para predecir qué método funcionará mejor en un objetivo concreto."),
    ("Normal", "Radamsa realiza mutaciones sobre entradas existentes. En este trabajo recibe cadenas cortas como corpus y utiliza una semilla determinista por candidato. B0 conserva una ejecución directa por mutación. M1 conserva Radamsa como generador, pero introduce un selector que prioriza candidatos según características de bytes y un modelo entrenado. Por tanto, la comparación estudia la política de selección y no reemplaza el generador. El corpus textual es pequeño y apropiado para el argumento de línea de comandos del objetivo; no representa protocolos binarios ni formatos estructurados (Helin, n.d.)."),
    ("Heading 3", "4.2 Oráculos, sanitizadores y cobertura"),
    ("Normal", "Un oráculo determina qué observación se considera fallo. Un código de salida distinto de cero no identifica por sí mismo un error de memoria: puede corresponder a uso incorrecto, señal, timeout o problema de lanzamiento. AddressSanitizer instrumenta accesos y reporta errores de memoria como escrituras fuera de límites. En este experimento se acepta un positivo cuando stderr contiene una línea ERROR o SUMMARY explícita de ASan y el payload vuelve a reproducir un reporte al ejecutarse otra vez. Las ejecuciones que expiran o no pueden lanzarse se conservan en categorías separadas."),
    ("Normal", "La cobertura de líneas y funciones es una medida de recorrido, no una medida directa de corrección, seguridad o número de defectos. Para evitar mezclar instrumentaciones, las campañas de errores usan el binario ASan y las coberturas usan una compilación aparte con gcov. LCOV captura los contadores; antes de cada campaña se limpian los archivos de datos. Cada conjunto de payloads B0/M1 se procesa con el mismo procedimiento. Zhu et al. (2022) describen cobertura como una realimentación común del fuzzing, pero su valor depende del criterio elegido y no garantiza que nuevas ejecuciones ejerciten nuevas líneas."),
    ("Heading 3", "4.3 Priorización y aprendizaje supervisado"),
    ("Normal", "En clasificación supervisada, cada ejemplo debe llevar una etiqueta coherente con el fenómeno que se quiere predecir. Aquí la clase positiva representa un reporte ASan reproducible; la clase negativa representa una ejecución normal. Los timeouts, errores de entorno y terminaciones anormales sin diagnóstico no son etiquetas binarias válidas. Este filtrado reduce el tamaño del conjunto, pero evita enseñar al modelo que una ejecución inconclusa equivale a normalidad o a un defecto confirmado."),
    ("Normal", "Wang et al. (2020) revisan la aplicación de técnicas de aprendizaje automático al fuzzing y muestran que los objetivos, representaciones, señales y diseños experimentales varían ampliamente. Su revisión justifica probar modelos sencillos, pero no respalda la suposición de que cualquier clasificador mejorará cualquier campaña. El presente prototipo se limita a longitud, bytes distintos, proporción imprimible, entropía, frecuencias por categorías y diferencia de tamaño respecto de la semilla. Random Forest ordena candidatos por la probabilidad estimada de la clase positiva; la implementación utiliza RandomForestClassifier de scikit-learn y regresión logística sirve como comparación de modelo (scikit-learn developers, n.d.-b)."),
    ("Normal", "La separación por familias intenta responder si el modelo conserva desempeño ante semillas no utilizadas para ajustar sus parámetros. Sin esa separación, variantes casi idénticas podrían aparecer en entrenamiento y validación. En este caso se agruparon por semilla fuente: tres familias quedaron en entrenamiento y dos en validación interna mediante GroupShuffleSplit (scikit-learn developers, n.d.-a). Esta validación sigue siendo pequeña y procede de una campaña de entrenamiento; el criterio decisivo es el comportamiento en las cinco campañas independientes de prueba."),
    ("Heading 3", "4.4 Antecedentes experimentales y relación con el prototipo"),
    ("Normal", "Böhme y Falk (2020) analizan el costo de descubrir vulnerabilidades mediante fuzzing y formalizan por qué el tiempo y la distribución de los hallazgos importan, no solo el total de ejecuciones. Esa perspectiva sustenta reportar tanto el tiempo hasta el primer ASan como la duración total. Su estudio no evalúa el clasificador usado aquí ni el objetivo insert.c; sirve como motivación metodológica, no como línea base cuantitativa."),
    ("Normal", "Xue et al. (2024) presentan xFuzz, un enfoque guiado por aprendizaje automático para contratos inteligentes. El trabajo muestra que la priorización aprendida puede ser útil cuando hay señales específicas del dominio, como estados y dependencias entre contratos. Esas características no existen en insert.c, por lo que el resultado no se traslada directamente a una cadena pasada por argv. Esta diferencia hace importante distinguir una demostración de concepto de una generalización entre dominios."),
    ("Normal", "Wei et al. (2022) estudian fuzzing de bibliotecas de aprendizaje profundo con datos de código abierto. Aunque el dominio es distinto, su trabajo subraya que las campañas dependen de un oráculo adecuado y de entradas que alcancen las interfaces relevantes. No se usan bibliotecas de aprendizaje profundo en este proyecto; la referencia es comparativa y sirve para explicar por qué la validez de una entrada y el resultado del objetivo deben comprobarse en el dominio real."),
    ("Normal", "Mallissery y Wu (2024) ofrecen una revisión de métodos de fuzzing y sus mecanismos de cobertura, mutación y guía. Como toda encuesta, sintetiza resultados heterogéneos y no reemplaza una comparación controlada en el objetivo local. En conjunto, estos antecedentes apoyan tres decisiones: no favorecer M1 de antemano, usar un presupuesto explícito y medir por separado detección, cobertura y sobrecarga."
    )
]

METHOD = [
    "El diseño es experimental comparativo, con cinco pares de campañas independientes en un entorno controlado. La unidad de análisis es la campaña, no cada ejecución individual, porque las ejecuciones dentro de una campaña comparten corpus, herramienta, modelo y condición de sistema. B0 y M1 usan el mismo objetivo, el corpus de prueba seeds/testing, la compilación ASan y un timeout máximo de dos segundos por ejecución.",
    "Cada pareja comparte el rango Radamsa asociado a la semilla de campaña; los rangos de parejas distintas no se solapan. Las campañas finales usan semillas base 700000 y separación de 2000, generando identificadores 702000, 704000, 706000, 708000 y 710000. El entrenamiento utiliza seeds/training y no consume las familias test_alpha a test_epsilon.",
    "B0 solicita y ejecuta 1.000 entradas de Radamsa. M1 genera 2.000 candidatos, calcula 13 características, obtiene probabilidades con Random Forest y ejecuta los 1.000 candidatos mejor puntuados. M1 registra también el costo de los 1.000 candidatos descartados. El tiempo total M1 incluye generación, inferencia y ejecución. El tiempo hasta el primer fallo se mide desde el inicio de la estrategia para que la demora de selección no quede oculta.",
    "El conjunto de entrenamiento original de 1.000 ejecuciones tuvo 143 reportes ASan estrictos, 707 normales, 148 timeouts y dos problemas de entorno. Al volver a ejecutar los 143 positivos con el mismo payload, 116 produjeron nuevamente un reporte ASan y 27 expiraron. El conjunto supervisado final quedó en 823 observaciones: 116 positivos reproducibles y 707 normales; se excluyeron 177 resultados no concluyentes o no reproducidos. La validación GroupShuffleSplit dejó tres familias de entrenamiento y dos de validación.",
    "El modelo Random Forest alcanzó exactitud y exactitud balanceada de 1,00 en esa partición de familias; regresión logística alcanzó exactitud 0,9167 y exactitud balanceada 0,8591. Estas cifras se tratan como evaluación preliminar del modelo: son cinco familias de un programa corto, no una estimación universal. El entrenamiento de Random Forest tomó 4,61 segundos y el de regresión logística 0,20 segundos en el contenedor documentado."
]

THEORY_EXTRA = [
    ("Heading 3", "4.5 Modelo de proceso, aislamiento y memoria"),
    ("Normal", "El objetivo recibe el texto como argumento del proceso y lo copia a un arreglo local. En Linux, el lanzador crea un proceso hijo y solicita cargar el ejecutable; los argumentos pasan como cadenas terminadas en NUL y comparten límites del sistema con el entorno. Estos límites son distintos de los límites del arreglo C: una entrada puede caber en argv y aun así exceder query_buffer. La página de manual de execve describe los errores de argumentos y los límites de lanzamiento (Linux man-pages project, 2023a), mientras printf(3) documenta que sprintf no limita la escritura y que snprintf acepta la capacidad disponible (Linux man-pages project, 2023b)."),
    ("Normal", "El buffer query_buffer ocupa memoria dentro del marco de pila de insert_record durante cada invocación. La pila es memoria virtual privada del proceso; su disposición exacta depende de ABI, compilador, optimizaciones, bibliotecas y opciones de seguridad. Cuando sprintf escribe la consulta completa, la cadena incluye prefijo, argumento, sufijo y byte NUL. El error ocurre si la longitud total supera la capacidad de 50 bytes. Este mecanismo permite explicar el hallazgo sin atribuirlo a una falla del planificador, de la red o de un protocolo."),
    ("Normal", "Cada candidato se ejecuta en un proceso separado. Esa decisión evita que corrupción o terminación de un caso contamine el estado del siguiente y permite asociar el resultado al hash del payload. A cambio, la creación de procesos forma parte del costo de cada ejecución y el sistema operativo administra el cambio de contexto, la carga de argv, las tuberías de salida y la recolección del estado de terminación. B0 y M1 usan el mismo mecanismo, con lo que ese costo común se conserva en la comparación."),
    ("Heading 3", "4.6 Instrumentación, mitigaciones y alcance del diagnóstico"),
    ("Normal", "AddressSanitizer inserta comprobaciones de memoria durante la compilación y utiliza una biblioteca de ejecución que detecta accesos incompatibles con las regiones válidas. En este proyecto, el resultado útil incluye el tipo stack-buffer-overflow, la función y la ubicación fuente. La instrumentación tiene costo temporal y altera el binario; por ese motivo sus tiempos describen el objetivo instrumentado, no el comportamiento de producción. El manual de GCC y la documentación de Clang describen las opciones de instrumentación y los requisitos generales de ASan (Free Software Foundation, n.d.-c; The Clang Team, n.d.)."),
    ("Normal", "ASLR cambia las ubicaciones de memoria entre ejecuciones; NX impide ejecutar ciertas páginas de datos; los canarios intentan detectar modificaciones de la pila al retornar; y las comprobaciones fortificadas pueden detectar algunos tamaños conocidos en funciones de biblioteca. En las pruebas, el binario normal mostró _sprintf_chk en el backtrace y finalizó mediante SIGABRT, mientras ASan produjo el diagnóstico explícito. Estas observaciones describen mitigaciones y detección; no prueban que el defecto sea explotable ni que una protección concreta esté activa en toda ejecución."),
    ("Normal", "gcov y lcov usan un binario de cobertura separado del binario ASan. GCC instrumenta el programa para registrar líneas y funciones ejecutadas; lcov consolida los contadores en un informe. Este diseño evita combinar dos instrumentaciones con objetivos distintos. La cobertura observada sirve para responder si una estrategia alcanzó líneas adicionales dentro de este programa, pero no contabiliza por sí sola condiciones, estados, calidad de entradas ni vulnerabilidades (Free Software Foundation, n.d.-b; Linux Test Project, n.d.)."),
    ("Heading 3", "4.7 Métricas de detección y unidad de análisis"),
    ("Normal", "Un reporte ASan es una observación reproducible de una ejecución concreta. Una firma normalizada agrupa diagnósticos por tipo y ubicación, pero puede separar formas de reporte de una misma causa raíz. Un defecto independiente requiere revisión del comportamiento y del código; no se infiere contando líneas CSV, mensajes o payloads. En este objetivo se obtuvieron dos firmas normalizadas y una causa raíz conocida: el desbordamiento en sprintf. Por ello se informan por separado reportes, firmas y causas."),
    ("Normal", "El tiempo hasta el primer hallazgo refleja cuánto tarda una estrategia en entregar evidencia inicial; el total de reportes refleja productividad acumulada; el throughput total divide ejecuciones del objetivo por el tiempo de toda la estrategia; y el throughput de la fase de ejecución excluye preparación. Las métricas responden preguntas distintas. En particular, M1 puede priorizar entradas que elevan la tasa condicional de errores durante la ejecución y, al mismo tiempo, consumir tiempo en candidatos que no alcanzan el objetivo."),
]

METHOD_EXTRA = [
    "Modalidad 1: presupuesto equivalente de ejecuciones. Se mantiene el protocolo final de cinco parejas independientes. B0 ejecuta 1.000 mutaciones; M1 genera 2.000 candidatos y ejecuta los 1.000 mejor puntuados. Se registran las ejecuciones con ASan confirmado, categorías restantes, firmas normalizadas, cobertura, tiempo total y tiempo al primer reporte. Esta modalidad iguala el número de ejecuciones del objetivo, pero permite distinto costo de generación y selección.",
    "Modalidad 2: presupuesto equivalente de tiempo. Se ejecutaron cinco parejas finales con semillas 1050000, 1080000, 1110000, 1140000 y 1170000; B0 y M1 recibieron un límite de pared de 30 segundos por campaña. La corrida inicial 900000–1020000 se conserva como piloto técnico, pero quedó supersedida porque B0 terminaba antes del presupuesto al encontrar una ejecución dentro de la ventana final de timeout. El reloj corregido de M1 incluye carga del modelo, generación, extracción de características, inferencia, ordenamiento, ejecución y registro; B0 incluye generación, ejecución y registro. Ambas estrategias usaron el mismo objetivo instrumentado, corpus de prueba, timeout de dos segundos y entorno Docker/Ubuntu. Los lotes de candidatos de M1 fueron de hasta 200, con selección de la mitad mejor puntuados.",
    "El controlador temporal verifica el tiempo restante antes de comenzar una nueva operación y limita los subprocesos de generación y del objetivo a ese restante. Se corrigió el cierre anticipado de B0 cuando el último caso podía completarse antes del timeout restante, y M1 ya no calcula características después de agotarse el presupuesto. El sobrepaso máximo corregido fue 0,028 segundos. Los CSV conservan eventos con tiempo acumulado, de modo que la curva cuenta únicamente reportes cuyo evento ocurrió dentro de los 30 segundos nominales. Se informa el sobrepaso para mantener trazabilidad del límite efectivo.",
    "La unidad de repetición es la campaña. Para la curva temporal se calcula, en cada marca de 5 segundos, el número acumulado de ejecuciones con reporte ASan en cada una de las cinco campañas y luego se informa media y desviación estándar entre campañas. Una marca temporal es inclusiva: solo cuenta un evento cuyo campaign_elapsed_seconds no supera esa marca. Los reportes no equivalen a fallos independientes; las cinco campañas de ambas estrategias produjeron dos firmas normalizadas.",
    "Las métricas se calculan desde campaign_table.csv y aggregate.json para presupuesto de ejecuciones, y desde los eventos/summary.json de experiment/time_budget para presupuesto temporal. Las medias y medianas resumen campañas; la desviación estándar usa dispersión muestral. No se agrupan las 5.000 ejecuciones como observaciones independientes para inferencia estadística, ya que comparten campaña y condiciones.",
    "La medición de etapas de M1 depende del protocolo. La campaña temporal separa carga, generación, extracción, inferencia, ordenamiento y ejecución. En la modalidad de 1.000 ejecuciones, los registros disponibles no aíslan extracción ni ordenamiento: la generación incluye trabajo de preparación y el intervalo de inferencia incorpora extracción de características. Por ello esas dos etapas no se desglosan retrospectivamente como si hubieran sido medidas por separado.",
]

TOOLS = [
    ("Docker con Ubuntu 22.04", "Entorno Linux aislado y reproducible.", "Fija las herramientas del sistema y separa el objetivo del anfitrión Windows; WSL se usa para la integración de Docker."),
    ("GCC y AddressSanitizer", "Compilar y detectar accesos fuera de rango.", "ASan aporta diagnósticos de pila con función y fuente; ambos brazos ejecutan la misma compilación instrumentada."),
    ("Radamsa", "Mutar semillas para producir candidatos.", "Mantiene una sola estrategia generadora común; la semilla `-s` hace regenerables las mutaciones."),
    ("gcov y lcov", "Medir líneas y funciones ejecutadas.", "Separan cobertura de ASan y proporcionan un formato repetible para ambas estrategias."),
    ("Python y subprocess", "Orquestar campañas y procesos.", "Permite registrar cada lanzamiento, duración, código de retorno y clasificación de resultado."),
    ("scikit-learn", "Entrenar Random Forest y regresión logística.", "Implementa clasificadores supervisados estándar y `predict_proba` para priorizar candidatos."),
    ("pandas y matplotlib", "Consolidar CSV/JSON y graficar campañas.", "Facilitan tablas reproducibles y curvas por campaña sin cálculos manuales."),
    ("GDB", "Inspeccionar una reproducción del defecto.", "El backtrace muestra `_sprintf_chk`, `insert_record` y `main`; complementa el diagnóstico ASan."),
    ("Git", "Versionar código, configuración y evidencias.", "Mantiene historial de scripts y reportes; la publicación remota se deja al autor del repositorio.")
]

DESIGN = [
    "La arquitectura comparte un mismo corpus de semillas y dos rutas de selección. La salida de ambas se reproduce posteriormente con el binario de cobertura; el modelo no modifica el programa objetivo ni el generador Radamsa.",
    "B0 ejecuta cada mutación inmediatamente. M1 acumula 2.000 candidatos, calcula características en Python, consulta la probabilidad positiva del Random Forest, ordena y selecciona 1.000. La campaña conserva semilla, hash, ruta de payload, puntuación, duración y resultado. Las entradas seleccionadas se guardan bajo un directorio identificado por campaña para evitar sobrescrituras."
]

IMPLEMENTATION = [
    ("Heading 3", "Compilaciones y parámetros"),
    ("Normal", "La compilación ASan usa `gcc -O1 -g -fsanitize=address -fno-omit-frame-pointer target/insert.c -o target/insert_asan`. `-O1` aplica optimización moderada; `-g` incluye símbolos; `-fsanitize=address` instrumenta comprobaciones de memoria; `-fno-omit-frame-pointer` mejora la legibilidad del backtrace. La compilación de cobertura usa `gcc -O0 -g --coverage target/insert.c -o target/insert_cov`. La compilación normal se conserva para comportamiento no instrumentado y GDB."),
    ("Heading 3", "Componentes principales"),
    ("Normal", "`scripts/build.sh` crea las variantes del objetivo. `scripts/baseline_radamsa.py` produce B0 y registra CSV con semilla, tamaño, hash, categoría y tiempo. `scripts/revalidate_ambiguous.py` vuelve a ejecutar los positivos del entrenamiento. `scripts/train_classifier.py` crea características y valida por familia. `scripts/ml_selector.py` ejecuta la selección M1. `scripts/run_comparison.py` orquesta pares de campañas y `scripts/finalize_experiment.sh` consolida los CSV, reportes y coberturas."),
    ("Normal", "Cada campaña conserva archivos CSV y payloads aislados. Los resultados completos se encuentran en `experiment/radamsa_baseline/`, `experiment/ml_prioritization/`, `experiment/comparison/` y `experiment/coverage/`. El entorno medido fue Ubuntu 22.04 sobre WSL2/Docker, Python 3.10.12, GCC 11.4.0, Radamsa 0.8a, GDB 12.1, lcov 1.14, scikit-learn 1.7.2, pandas 2.3.3 y matplotlib 3.10.9."),
    ("Heading 3", "Características y puntuación"),
    ("Normal", "Las 13 características son longitud; bytes distintos; proporción imprimible; entropía de Shannon; cantidades de bytes de control, imprimibles, espacios, letras, dígitos, puntuación, valores altos y NUL; y diferencia de tamaño respecto de la semilla. El modelo usa `predict_proba` para producir el puntaje de la clase ASan positiva. La inferencia se mide por lote antes de ordenar y seleccionar."),
    ("Normal", "La extracción es deliberadamente sencilla y comprensible, pero puede aprender atajos como la longitud del payload. El caso de uso no establece causalidad entre una característica y el defecto: el puntaje es una asociación aprendida en 823 ejemplos y se evalúa finalmente en cinco familias de prueba nuevas."),
    ("Heading 3", "Corrección del defecto"),
    ("Normal", "`target/insert_fixed.c` calcula el espacio requerido por el prefijo, dato, sufijo y terminador. Si la entrada excede el buffer de 50 bytes, la función la rechaza antes de escribir. Luego usa `snprintf` con la capacidad del arreglo y verifica el retorno. La prueba reproducible `scripts/probe_fixed.py` acepta `user` y el máximo de 19 bytes; rechaza 20 bytes y 58 bytes antes de escribir. Para 58 bytes, el tamaño requerido es 89 bytes (27 de prefijo + 58 de entrada + 3 de sufijo + 1 NUL). Los resultados ASan se conservan en `experiment/activity6/fixed_results.json`."),
    ("Heading 3", "Evidencia con GDB"),
    ("Normal", "`experiment/gdb_insert_normal.txt` conserva un backtrace del binario normal que termina por SIGABRT en `_sprintf_chk`, `insert_record` y `main`. `experiment/gdb_insert_asan.txt` conserva el informe ASan con `stack-buffer-overflow`, la dirección de `query_buffer` y la ubicación `target/insert.c:9`. La advertencia de GDB sobre no poder desactivar ASLR dentro del contenedor no invalida el backtrace; documenta una limitación del contenedor."),
]

TESTS = [
    "La verificación funcional ejecutó una entrada normal (`user`), entradas con longitud de 22 y 100 caracteres, ausencia de argumento, argumentos adicionales y una mutación corta de Radamsa. ASan confirmó un desbordamiento al escribir 53 bytes en la entrada de 22 caracteres y 131 bytes en la entrada de 100. Las llamadas sin argumentos requeridos fueron errores de uso; la mutación `usre` terminó normalmente.",
    "`scripts/probe_fixed.py` recompila `target/insert_fixed.c` con ASan y guarda cada resultado en `experiment/activity6/fixed_results.json`. La prueba acepta `user` y 19 bytes (50 bytes requeridos en total), y rechaza 20 bytes (51 requeridos) y 58 bytes (89 requeridos), sin reporte ASan. GDB reprodujo en el binario original el abort de la biblioteca fortificada; ASan identificó directamente la escritura fuera de límites.",
    "El entrenamiento usó una campaña de 1.000 ejecuciones y una revalidación individual de positivos. La evaluación agrupada reservó familias completas. Las campañas finales ejecutaron 1.000 objetivos por brazo y almacenaron todos los resultados en CSV; M1 también almacenó puntaje, candidatos descartados, generación e inferencia.",
    "La cobertura se midió después de cada campaña con `scripts/coverage.py`, el mismo binario gcov y contadores reiniciados. Las diez campañas independientes resultaron en 8 de 10 líneas y 2 de 2 funciones ejecutadas. El mismo procedimiento evitó acumular datos de campañas previas."
]

LIMITATIONS = [
    "El objetivo es pequeño, tiene pocas rutas y un defecto dominante de longitud. Los resultados no se generalizan automáticamente a parsers complejos, aplicaciones reales ni otros tipos de vulnerabilidad.",
    "El entrenamiento contiene 116 positivos reproducibles y cinco familias de semillas. El valor perfecto de Random Forest en la partición de familias es sensible al corpus y no constituye garantía de generalización externa.",
    "Los timeouts presentan gran variabilidad entre campañas y elevan la dispersión de los tiempos. Se usó un límite fijo de dos segundos; un sistema más cargado podría alterar las duraciones.",
    "Las firmas ASan normalizadas distinguen dos formas diagnósticas, pero la revisión de fuente atribuye ambas al mismo desbordamiento de `sprintf` en `insert_record`. Por ello se informa por separado número de reportes y causa raíz, sin afirmar dos vulnerabilidades independientes.",
    "La métrica de cobertura queda saturada en 80 % de líneas y 100 % de funciones para ambas estrategias. El pequeño objetivo limita su poder discriminatorio; no mide condiciones de rama ni profundidad semántica.",
    "La modalidad temporal tiene cinco repeticiones y un límite de 30 segundos. Aunque todos los pares se ejecutaron con semillas controladas y el mismo procedimiento, el tiempo disponible es corto y las mutaciones comparten solo cinco familias fuente. La curva no estima el rendimiento en campañas largas ni permite atribuir diferencias pequeñas a un efecto causal general.",
    "El tiempo de pared presenta un sobrepaso acotado porque la campaña termina al cerrar una operación activa y registrar su resultado. La curva trunca conteos a los 30 segundos nominales, mientras el resumen incluye el tiempo efectivo. Esta diferencia se conserva explícita; no se recortó ni alteró una ejecución ASan para ajustar artificialmente el presupuesto.",
    "En la comparación por ejecuciones, extracción de características y ordenamiento no se midieron de forma separada. Los registros de esa modalidad no permiten reconstruirlos. La medición temporal sí los separa y sirve para describir su orden de magnitud bajo ese protocolo, pero no sustituye una nueva medición etapa por etapa en la campaña de 1.000 ejecuciones.",
    "La consigna general de la asignatura y sus reglas bibliográficas no estaban dentro de los archivos disponibles. Se aplicó un estilo autor-fecha uniforme con DOI o enlaces técnicos disponibles, pero la adecuación final a una norma institucional específica debe confirmarse con esa consigna.",
    "El repositorio está disponible en el espacio de trabajo local, pero no se encontró una URL pública verificable ni un enlace remoto en los archivos revisados. Por ello el informe no afirma que el proyecto esté publicado en GitHub."
]

FUTURE = [
    "Como extensión, se recomienda evaluar objetivos adicionales con gramáticas y defectos distintos, ampliar familias de entrenamiento y prueba, y repetir cada bloque con semillas preregistradas. Una evaluación sobre más programas permitiría estimar mejor la generalización del selector.",
    "También se puede añadir cobertura de ramas o edges, deduplicación basada en stack traces y un presupuesto temporal estricto complementario al presupuesto de ejecuciones. Cualquier cambio debe aplicarse de igual manera a B0 y M1, y medir el costo de generación y puntuación de candidatos.",
    "La clasificación puede comparar umbrales de selección, Random Forest y regresión logística bajo validación agrupada. Es preferible mantener el modelo simple y contrastar su utilidad en datos de prueba antes de aumentar la complejidad. Redes neuronales, aprendizaje por refuerzo y la comparación completa con AFL++ quedan fuera del alcance de esta Fase 1."
]

CONCLUSIONS = [
    "La investigación preguntó en qué medida un clasificador supervisado modifica la detección de errores de memoria, el tiempo al primer fallo y la cobertura frente a Radamsa sin priorización. En el programa insert.c, con el corpus y el presupuesto estudiados, M1 produjo más ejecuciones con reporte ASan: promedio 664,8 por campaña frente a 328,2 para B0. Esta diferencia no se tradujo en una primera detección más rápida: el promedio del primer ASan fue 137,60 s para M1, contando generación e inferencia, y 1,20 s para B0.",
    "La duración total promedio fue 558,93 s para M1 y 655,80 s para B0, pero la mediana fue 363,70 s para M1 y 274,78 s para B0, con desviaciones estándar superiores a 475 s. Por tanto, la media de M1 no debe interpretarse como ventaja estable; la dispersión y los timeouts influyen marcadamente. El throughput total promedio fue 2,50 ejecuciones del objetivo por segundo en M1 y 2,65 en B0, mientras que el throughput de la fase de ejecución M1 (sin generar ni puntuar) fue mayor. La sobrecarga total y la demora a la primera detección son parte del resultado, no un costo externo a la estrategia.",
    "La cobertura fue igual en las diez campañas: 80 % de las líneas y 100 % de las funciones. Para este programa reducido, la priorización no amplió la cobertura observada; concentró más reportes ASan en líneas ya ejecutadas. Se registraron dos firmas normalizadas por estrategia, aunque el análisis de causa raíz las atribuye a un único defecto de desbordamiento en `sprintf`. Reportes repetidos no se cuentan como defectos nuevos.",
    "El trabajo confirma la vulnerabilidad mediante ASan y GDB, implementa una corrección verificable con comprobación previa del tamaño y `snprintf`, y entrega scripts, registros y datos reproducibles. La validación del modelo utilizó 823 ejemplos concluyentes y separación por familias; pese al resultado elevado de Random Forest, el tamaño pequeño del corpus mantiene riesgo de sobreajuste y limita inferencias fuera de la prueba ejecutada.",
    "En respuesta a la pregunta, M1 aumentó la cantidad de ejecuciones con errores ASan observadas en estas campañas, pero no mejoró el tiempo hasta el primer fallo ni la cobertura, y su eficiencia total fue variable. En la evaluación temporal corregida de 30 s, M1 acumuló 66,2 reportes por campaña frente a 60,8 en B0; B0 alcanzó el primer reporte aproximadamente 11,58 s antes en promedio. No se concluye que ML sea universalmente superior a Radamsa: la evidencia se limita a cinco familias de prueba, un objetivo y una configuración. La conclusión metodológica central es que el resultado depende del objetivo, el modelo, la validación y el presupuesto, y debe reportar tanto detecciones como costo."
]

REFERENCES = [
    ("Böhme, M., & Falk, B. (2020). ", "Fuzzing: On the exponential cost of vulnerability discovery", ". In Proceedings of the 28th ACM Joint Meeting on European Software Engineering Conference and Symposium on the Foundations of Software Engineering (pp. 713–724). Association for Computing Machinery. https://doi.org/10.1145/3368089.3409729"),
    ("Free Software Foundation. (n.d.-a). ", "Debugging with GDB", ". GDB documentation. https://sourceware.org/gdb/current/onlinedocs/gdb/"),
    ("Free Software Foundation. (n.d.-b). ", "gcov: A test coverage program", ". GCC documentation. https://gcc.gnu.org/onlinedocs/gcc/Gcov.html"),
    ("Free Software Foundation. (n.d.-c). ", "Instrumentation options", ". GCC documentation. https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html"),
    ("Helin, A. (n.d.). ", "Radamsa: A general-purpose fuzzer", ". GitLab. https://gitlab.com/akihe/radamsa"),
    ("Linux man-pages project. (2023a). ", "execve(2): Execute program", ". man-pages 6.03. https://manpages.debian.org/bookworm/manpages-dev/execve.2.en.html"),
    ("Linux man-pages project. (2023b). ", "printf(3), sprintf(3), snprintf(3): Formatted output conversion", ". man-pages 6.03. https://manpages.debian.org/bookworm/manpages-dev/sprintf.3.en.html"),
    ("Linux Test Project. (n.d.). ", "LCOV: README file for the LTP GCOV extension", ". GitHub. https://github.com/linux-test-project/lcov"),
    ("Mallissery, S., & Wu, Y.-S. (2024). ", "Demystify the fuzzing methods: A comprehensive survey", ". ACM Computing Surveys, 56(3), 1–38. https://doi.org/10.1145/3623375"),
    ("The Clang Team. (n.d.). ", "AddressSanitizer", ". LLVM documentation. https://clang.llvm.org/docs/AddressSanitizer.html"),
    ("scikit-learn developers. (n.d.-a). ", "GroupShuffleSplit", ". https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupShuffleSplit.html"),
    ("scikit-learn developers. (n.d.-b). ", "RandomForestClassifier", ". https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html"),
    ("Wang, Y., Jia, P., Liu, L., Huang, C., & Liu, Z. (2020). ", "A systematic review of fuzzing based on machine learning techniques", ". PLOS ONE, 15(8), e0237749. https://doi.org/10.1371/journal.pone.0237749"),
    ("Wei, A., Deng, Y., Yang, C., & Zhang, L. (2022). ", "Free lunch for testing: Fuzzing deep-learning libraries from open source", ". In Proceedings of the 44th International Conference on Software Engineering (pp. 995–1007). Association for Computing Machinery. https://doi.org/10.1145/3510003.3510041"),
    ("Xue, Y., Ye, J., Zhang, W., Sun, J., Ma, L., Wang, H., & Zhao, J. (2024). ", "xFuzz: Machine learning guided cross-contract fuzzing", ". IEEE Transactions on Dependable and Secure Computing, 21(2), 515–529. https://doi.org/10.1109/TDSC.2022.3182373"),
    ("Zhu, X., Wen, S., Camtepe, S., & Xiang, Y. (2022). ", "Fuzzing: A survey for roadmap", ". ACM Computing Surveys, 54(11s), 1–36. https://doi.org/10.1145/3512345"),
]


def set_cell(cell, value, bold=False, font_size=9):
    cell.text = ""
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(2)
    run = paragraph.add_run(str(value))
    run.bold = bold
    run.font.size = Pt(font_size)
    run.font.name = "Arial"


def shade_cell(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shade = OxmlElement("w:shd")
    shade.set(qn("w:fill"), fill)
    tc_pr.append(shade)


def set_table_borders(table):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        border = OxmlElement(f"w:{edge}")
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), "4")
        border.set(qn("w:space"), "0")
        border.set(qn("w:color"), "AAB7C0")
        borders.append(border)
    tbl_pr.append(borders)


def add_table_after(document, anchor, headers, rows, font_size=8.5):
    table = document.add_table(rows=1, cols=len(headers))
    set_table_borders(table)
    for index, header in enumerate(headers):
        set_cell(table.rows[0].cells[index], header, bold=True, font_size=font_size)
        shade_cell(table.rows[0].cells[index], "D9EAF2")
    for row in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row):
            set_cell(cells[index], value, font_size=font_size)
    table._tbl.getparent().remove(table._tbl)
    anchor._p.addnext(table._tbl)
    return table


def insert_after(anchor, text, style="Normal"):
    element = OxmlElement("w:p")
    anchor._p.addnext(element)
    paragraph = Paragraph(element, anchor._parent)
    paragraph.style = style
    paragraph.add_run(text)
    return paragraph


def insert_before(document, anchor, text, style="Normal"):
    element = OxmlElement("w:p")
    anchor._p.addprevious(element)
    paragraph = Paragraph(element, document._body)
    paragraph.style = style
    paragraph.add_run(text)
    return paragraph


def replace_paragraph(document, needle, blocks, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    paragraph = next((p for p in document.paragraphs if needle.casefold() in p.text.casefold()), None)
    if paragraph is None:
        raise ValueError(f"No se encontró el ancla DOCX: {needle}")
    if not blocks:
        paragraph._element.getparent().remove(paragraph._element)
        return None
    first_style = paragraph.style
    paragraph.text = ""
    if isinstance(blocks[0], tuple):
        first_style_name, first_text = blocks[0]
        paragraph.style = first_style_name
    else:
        first_text = blocks[0]
        paragraph.style = first_style
    paragraph.alignment = align
    paragraph.paragraph_format.space_after = Pt(6)
    paragraph.paragraph_format.line_spacing = 1.15
    paragraph.add_run(first_text)
    current = paragraph
    for block in blocks[1:]:
        if isinstance(block, tuple):
            style, text = block
        else:
            style, text = "Normal", block
        current = insert_after(current, text, style)
        current.alignment = align if style == "Normal" else WD_ALIGN_PARAGRAPH.LEFT
        current.paragraph_format.space_after = Pt(6)
        if style == "Normal":
            current.paragraph_format.line_spacing = 1.15
    return current


def find_paragraph(document, needle):
    return next((p for p in document.paragraphs if needle.casefold() in p.text.casefold()), None)


def remove_paragraphs(document, predicates):
    for paragraph in list(document.paragraphs):
        text = paragraph.text.strip()
        if any(predicate(text) for predicate in predicates):
            paragraph._element.getparent().remove(paragraph._element)


def find_table(document, first_cell_text):
    for table in document.tables:
        if table.rows and table.rows[0].cells and first_cell_text.casefold() in table.rows[0].cells[0].text.casefold():
            return table
    raise ValueError(f"No se encontró la tabla DOCX: {first_cell_text}")


def fill_table(table, headers, rows, font_size=8.5):
    while len(table.rows) > 1:
        table._tbl.remove(table.rows[-1]._tr)
    for index, header in enumerate(headers):
        set_cell(table.rows[0].cells[index], header, bold=True, font_size=font_size)
        shade_cell(table.rows[0].cells[index], "D9EAF2")
    for values in rows:
        cells = table.add_row().cells
        for index, value in enumerate(values):
            set_cell(cells[index], value, font_size=font_size)


def insert_picture_after(document, anchor, image_path, width=6.1):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(image_path), width=Inches(width))
    paragraph._p.getparent().remove(paragraph._p)
    anchor._p.addnext(paragraph._p)
    return paragraph


def insert_picture_before(document, anchor, image_path, width=6.1):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(image_path), width=Inches(width))
    paragraph._p.getparent().remove(paragraph._p)
    anchor._p.addprevious(paragraph._p)
    return paragraph


def move_body_block_before(start_paragraph, stop_paragraph, anchor_paragraph):
    nodes = []
    current = start_paragraph._p
    stop = stop_paragraph._p
    while current is not stop:
        if current is None:
            raise ValueError("No se pudo ubicar el bloque a reordenar en el documento")
        nodes.append(current)
        current = current.getnext()
    for node in nodes:
        node.getparent().remove(node)
    for node in nodes:
        anchor_paragraph._p.addprevious(node)


def add_references(document):
    instruction = find_paragraph(document, "Formato APA 7ma edición")
    if instruction is None:
        instruction = find_paragraph(document, "Formato APA")
    if instruction is None:
        raise ValueError("No se encontró el ancla de referencias")
    anchor = instruction
    for index, (before, title, after) in enumerate(REFERENCES):
        if index == 0:
            paragraph = anchor
            paragraph.text = ""
        else:
            paragraph = insert_after(anchor, "")
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        paragraph.paragraph_format.left_indent = Inches(0.5)
        paragraph.paragraph_format.first_line_indent = Inches(-0.5)
        paragraph.paragraph_format.space_after = Pt(7)
        paragraph.paragraph_format.line_spacing = 1.0
        paragraph.add_run(before)
        title_run = paragraph.add_run(title)
        title_run.italic = True
        paragraph.add_run(after)
        anchor = paragraph


def build_pdf_html(document, html_path, chart_path):
    blocks = []
    chart_uri = chart_path.as_uri()
    for child in document.element.body.iterchildren():
        if isinstance(child, CT_P):
            paragraph = Paragraph(child, document._body)
            text = html.escape(paragraph.text).replace("\n", "<br>")
            style_name = paragraph.style.name if paragraph.style else "Normal"
            if child.xpath(".//w:drawing"):
                blip = child.xpath(".//a:blip")
                if blip:
                    rel_id = blip[0].get(qn("r:embed"))
                    image_part = document.part.related_parts[rel_id]
                    mime = image_part.content_type
                    image_data = __import__("base64").b64encode(image_part.blob).decode("ascii")
                    blocks.append(f'<figure><img src="data:{mime};base64,{image_data}" alt="Figura del informe"></figure>')
            elif style_name.startswith("Heading 1"):
                blocks.append(f"<h1>{text}</h1>")
            elif style_name.startswith("Heading 2"):
                blocks.append(f"<h2>{text}</h2>")
            elif style_name.startswith("Heading 3"):
                blocks.append(f"<h3>{text}</h3>")
            elif text:
                blocks.append(f"<p>{text}</p>")
        elif isinstance(child, CT_Tbl):
            table = Table(child, document._body)
            row_html = []
            for row_index, row in enumerate(table.rows):
                cells = []
                for cell in row.cells:
                    cell_text = "<br>".join(html.escape(p.text) for p in cell.paragraphs if p.text)
                    tag = "th" if row_index == 0 else "td"
                    cells.append(f"<{tag}>{cell_text}</{tag}>")
                row_html.append("<tr>" + "".join(cells) + "</tr>")
            blocks.append("<table>" + "".join(row_html) + "</table>")
    css = """
    @page { size: Letter; margin: 0.72in 0.78in 0.72in 0.78in; }
    body { font-family: Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #202a35; }
    h1 { font-size: 17pt; color: #174b63; border-bottom: 1px solid #9db8c5; padding-bottom: 5px; page-break-before: always; }
    h2 { font-size: 13pt; color: #285d72; margin-top: 16px; }
    h3 { font-size: 11pt; color: #285d72; margin-top: 12px; }
    p { text-align: justify; margin: 0 0 8px; }
    table { width: 100%; border-collapse: collapse; margin: 9px 0 15px; font-size: 8.5pt; page-break-inside: avoid; }
    th { background: #d9eaf2; font-weight: bold; text-align: left; }
    th, td { border: 0.6px solid #8499a3; padding: 5px; vertical-align: top; }
    figure { text-align: center; margin: 10px 0 16px; }
    img { max-width: 100%; height: auto; }
    """
    html_doc = "<!doctype html><html lang='es'><head><meta charset='utf-8'><style>" + css + "</style></head><body>" + "".join(blocks) + "</body></html>"
    html_path.write_text(html_doc, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Genera los archivos del informe A5.")
    parser.add_argument(
        "--prepare-html",
        type=Path,
        help="Guarda el HTML imprimible en esta ruta y omite la exportación PDF local.",
    )
    args = parser.parse_args()
    if not TEMPLATE.exists():
        raise FileNotFoundError(TEMPLATE)
    if not CHART.exists() or not TIME_CHART.exists():
        raise FileNotFoundError(CHART)
    if not ARCHITECTURE_CHART.exists():
        raise FileNotFoundError(ARCHITECTURE_CHART)
    document = Document(TEMPLATE)
    for paragraph in document.paragraphs:
        if paragraph.text.strip() == "Primer Semestre 2026":
            for run in paragraph.runs:
                run.text = run.text.replace("Primer Semestre 2026", "Segundo Semestre 2026")
            break
    for paragraph in list(document.paragraphs):
        blips = paragraph._p.xpath(".//a:blip")
        if blips:
            for blip in blips:
                rel_id = blip.get(qn("r:embed"))
                if rel_id:
                    document.part.drop_rel(rel_id)
            paragraph._element.getparent().remove(paragraph._element)
    title_paragraph = replace_paragraph(document, "[TÍTULO COMPLETO Y ESPECÍFICO", [TITLE], WD_ALIGN_PARAGRAPH.CENTER)
    title_paragraph.runs[0].bold = True
    title_paragraph.runs[0].font.size = Pt(16)

    replace_paragraph(document, "Instruction: Word genera el índice", [])
    replace_paragraph(document, "Instrucción: 200 a 250 palabras", SUMMARY)
    replace_paragraph(document, "Palabras clave:", ["Palabras clave: " + KEYWORDS], WD_ALIGN_PARAGRAPH.LEFT)
    replace_paragraph(document, "[Instrucción: Describir el contexto", PROBLEM)
    replace_paragraph(document, "Instrucción: Una sola pregunta", [])
    replace_paragraph(document, "[Escribir aqui la pregunta", [QUESTION])
    replace_paragraph(document, "[Instrucción: Una sola oración", [])
    replace_paragraph(document, "[Escribir aquí el objetivo general", [GENERAL_OBJECTIVE])
    replace_paragraph(document, "[Instrucción: 3 a 5 objetivos", [])
    for needle, objective in zip(["[Objetivo especifico 1]", "[Objetivo especifico 2]", "[Objetivo especifico 3]"], SPECIFIC_OBJECTIVES):
        replace_paragraph(document, needle, [objective])
    replace_paragraph(document, "[Instruccion: Análisis de las referencias", THEORY + THEORY_EXTRA)
    replace_paragraph(document, "[Instruccion: Indicar el tipo de diseño", METHOD + METHOD_EXTRA)
    replace_paragraph(document, "[Instruccion: Listar las herramientas", [], WD_ALIGN_PARAGRAPH.LEFT)
    replace_paragraph(document, "[Instrucción: Describir la arquitectura", DESIGN)
    replace_paragraph(document, "Figura 1. [Título descriptivo", ["Figura 1. Arquitectura experimental B0/M1 y medición compartida. Fuente: elaboración propia."] , WD_ALIGN_PARAGRAPH.CENTER)
    replace_paragraph(document, "Instrucción: Describir detalladamente", IMPLEMENTATION)
    replace_paragraph(document, "[Instruccion: Analizar la solución", [
    ("Heading 3", "9.1 Límites entre aplicación, proceso y memoria"),
    "El proyecto se analiza desde las capas de un sistema operativo Linux, no desde OSI: no implementa ni compara protocolos de red. Las capas relevantes son la aplicación, la interfaz de procesos del sistema, el espacio de direcciones y memoria del proceso, las bibliotecas de ejecución y la instrumentación de prueba.",
        "Capa de aplicación. El controlador Python genera bytes, registra metadatos y lanza insert_asan mediante subprocess. El objetivo valida argc y llama a insert_record. El dato de usuario no se interpreta por un shell: se entrega como argumento individual de argv.",
        "Interfaz de procesos. En Linux, el lanzamiento llega a execve. Los argumentos son cadenas terminadas en NUL y el sistema limita el tamaño agregado de argv y el entorno. Un NUL incrustado no puede viajar como parte del argumento y un tamaño excesivo puede producir E2BIG. Esos casos se registran como límites de interfaz o problemas de entorno, no como fallos de memoria (Linux man-pages project, 2023a).",
        "Memoria de usuario y biblioteca C. query_buffer[50] es un arreglo automático dentro del marco de pila de insert_record. sprintf escribe prefijo, argumento, sufijo y terminador sin recibir capacidad de destino. snprintf recibe el tamaño disponible y permite comprobar truncamiento mediante su valor de retorno. La corrección valida antes de escribir y luego usa snprintf.",
        "Instrumentación y diagnóstico. ASan añade comprobaciones en compilación y una biblioteca de ejecución; gcov registra contadores en una compilación separada. GDB inspecciona el proceso y los marcos de pila. Se conservaron los reportes y se ejecutó exactamente el mismo procedimiento de cobertura en los dos brazos.",
        "Protecciones. ASLR aleatoriza ubicaciones de memoria; NX restringe la ejecución de páginas de datos; los canarios detectan algunas corrupciones al retornar; `_FORTIFY_SOURCE` puede emitir llamadas comprobadas como `_sprintf_chk` cuando el compilador conoce tamaños. Son mitigaciones o detecciones parciales: no sustituyen la comprobación de límites. AddressSanitizer detecta en pruebas; la corrección del tamaño previene el defecto en el código.",
        ("Heading 3", "9.1 Recorrido de una entrada y responsabilidades del sistema operativo"),
        "El controlador conserva la entrada como bytes y la pasa como un argumento individual a subprocess. No construye una línea de comandos para que un shell la interprete. Esta separación reduce ambigüedad de escapado y permite que el hash identifique exactamente el contenido ejecutado. El kernel configura el espacio de direcciones del nuevo proceso y coloca argv y el entorno durante la carga; los NUL no forman parte del argumento transportable. Una falla de límite de argv sería distinta del desbordamiento interno de query_buffer.",
        "El proceso recibe memoria virtual con segmentos de código, datos, biblioteca y pila. El arreglo local pertenece al espacio del proceso y su límite lógico es el tamaño declarado en C; el sistema de memoria virtual no conoce automáticamente el significado de cada arreglo. Sin instrumentación, una escritura indebida puede alterar memoria adyacente y el resultado depende de compilador, biblioteca y protecciones. ASan agrega redzones y comprobaciones de ejecución que ayudan a detectar la escritura en pruebas, pero no cambia la necesidad de una validación correcta en el programa.",
        "La política de ejecución es un proceso por payload: se crean tuberías, se espera hasta el resultado o timeout, se captura stderr y se recoge el código de salida. El límite de dos segundos está pensado para evitar que un caso bloquee indefinidamente la campaña. Un timeout no es un reporte ASan; se registra separado porque puede indicar ejecución lenta, bloqueo u otra condición no resuelta. Los errores de lanzamiento tampoco se convierten en positivos.",
        "El contenedor fija la distribución y las herramientas de usuario, mientras Docker/WSL y el kernel anfitrión siguen participando en planificación, almacenamiento y recursos. Por esta razón, los tiempos absolutos pueden variar entre máquinas. La comparación interna reduce parte de esta amenaza al mantener ambas estrategias en el mismo entorno y reportar cinco campañas independientes; no elimina la variación de carga ni convierte los tiempos observados en una propiedad universal del algoritmo.",
        ("Heading 3", "9.2 Interpretación de ASLR, NX y stack canaries"),
        "ASLR dificulta predecir direcciones al aleatorizar posiciones; NX marca páginas como no ejecutables; los canarios verifican una marca antes del retorno de ciertas funciones. Estas protecciones tienen objetivos distintos y no impiden que una función escriba más bytes que la capacidad de un arreglo. El ensayo de GDB registró que no podía cambiar ASLR desde el contenedor, de modo que no se usa como medición del efecto de esa mitigación. NX y canarios se describen como mecanismos del entorno, no como resultados cuantificados de las campañas.",
        "La prueba de GDB ofrece contexto del binario normal: la ruta pasa por una función fortificada y termina en SIGABRT. La prueba ASan aporta una localización más directa del acceso y del objeto de pila. Ambas evidencias son complementarias: GDB describe la terminación observada; ASan identifica el error de memoria instrumentado. Ninguna demuestra una cadena de explotación ni sustituye una revisión del origen y la corrección.",
    ])
    replace_paragraph(document, "Capa [N]", [("Heading 3", "Capa de aplicación y proceso")])
    replace_paragraph(document, "Rol en el proyecto", ["Rol: el controlador coordina Radamsa, las características, el clasificador, el objetivo y el registro reproducible."])
    replace_paragraph(document, "Protocolos o mecanismos", ["Mecanismos: argv/execve, espacio virtual y pila, ASan, gcov/lcov, GDB y aislamiento de procesos; no se evalúan protocolos de red."])
    replace_paragraph(document, "Amenazas y mitigaciones", ["Amenazas: argumentos limitados por el sistema, desbordamientos y carga variable. Mitigaciones observadas o descritas: validación de longitud, snprintf, ASLR, NX, canarios y detección ASan."])
    replace_paragraph(document, "Instrucción: Describir que se probo", TESTS)
    results_last = replace_paragraph(document, "Instrucción: Interpretar los datos", [
        ("Heading 2", "9.1 Modalidad 1: presupuesto equivalente de ejecuciones"),
        "Se realizaron cinco campañas independientes por estrategia, con 1.000 ejecuciones de insert_asan por campaña. M1 generó y puntuó 2.000 candidatos y ejecutó 1.000. La tabla compara las campañas corregidas 702000–710000; las campañas 500100–500500 se excluyeron por problemas de reproducibilidad documentados en sus logs y no se mezclan con los datos finales.",
        "M1 produjo más ejecuciones con reportes ASan en cada una de las cinco campañas. El promedio fue 664,8 para M1 y 328,2 para B0; la mediana fue 698 y 384, respectivamente. Sin embargo, el tiempo hasta el primer reporte fue peor para M1: 137,60 s en promedio frente a 1,20 s en B0. La cifra M1 incluye generar y puntuar candidatos antes de empezar a ejecutar el lote seleccionado.",
        "El tiempo total promedio fue 558,93 s en M1 y 655,80 s en B0, pero la mediana contradice una lectura simple: 363,70 s en M1 frente a 274,78 s en B0. La desviación estándar supera 475 s en ambas estrategias y refleja campañas con muchos timeouts. El throughput total promedio fue 2,50 ejecuciones/s para M1 y 2,65 para B0. M1 fue más rápido durante su fase de ejecución (3,29 ejecuciones/s), pero esa cifra excluye generación e inferencia y no representa el costo completo.",
        "La cobertura fue 80 % de líneas y 100 % de funciones en las cinco campañas B0 y las cinco M1. En este objetivo, el aumento de reportes ASan ocurrió sin cubrir líneas adicionales. El resultado es compatible con varias mutaciones que alcanzan el mismo `sprintf` en un camino ya cubierto.",
        "Las dos firmas ASan normalizadas por estrategia corresponden a formas diagnósticas que, tras revisar la fuente, se agrupan bajo una misma causa raíz: el desbordamiento en `insert_record`. Por lo tanto, el número de reproducciones ASan no se presenta como el número de defectos independientes.",
        ("Heading 2", "9.2 Modalidad 2: presupuesto equivalente de tiempo"),
        "La segunda modalidad concede 30 segundos de pared a cada estrategia y repite cinco campañas corregidas. B0 produjo en promedio 60,8 reportes ASan confirmados (desviación estándar muestral 3,0) y M1 produjo 66,2 (3,3). El primer reporte ocurrió en 0,42 s en promedio con B0 y 12,01 s con M1. M1 reportó 0,4 casos acumulados a los 10 s, 22,0 a los 15 s y 66,2 a los 30 s; B0 registró 19,2, 29,4 y 60,8 en esos mismos puntos. La demora inicial de M1 refleja el tiempo empleado en formar y puntuar lotes antes de ejecutar.",
        "La curva acumulada muestra que B0 detecta antes y M1 alcanza un total mayor hacia el final de los 30 segundos en este corpus. A los 15 segundos B0 presenta 29,4 reportes medios y M1 22,0; a los 20 segundos M1 supera a B0 y al cierre la diferencia es de 5,4 reportes por campaña. La diferencia final debe interpretarse como número de ejecuciones con reporte, no como defectos nuevos: ambas estrategias encontraron las mismas dos firmas normalizadas y la revisión de código atribuye los reportes al mismo defecto.",
        "En M1 se generaron 208,6 candidatos por campaña en promedio. El lote puntuado fue de 200: Random Forest seleccionó los 100 mejor puntuados y descartó por puntaje los otros 100. De los seleccionados se invocó el objetivo con 74,2 en promedio; esto incluye una ejecución censurada por el límite en cuatro de las cinco campañas. Los 25,8 seleccionados restantes quedaron pendientes al corte y no se reanudan. En una campaña se generaron 43 candidatos adicionales en un lote final incompleto, sin extracción ni puntuación; por eso el promedio generado supera en 8,6 al promedio puntuado. Esos 8,6 no son descartes del modelo. Los payloads se guardan por campaña, pero los candidatos pendientes no tienen una marca individual de reanudación en el log.",
        "B0 inició en promedio 151,6 ejecuciones del objetivo por campaña. La Tabla 6 presenta los tiempos medidos por etapa y el residual frente al cierre.",
        "El presupuesto nominal es de 30,000 s y se cuenta desde el inicio de cada estrategia. El cierre efectivo promedió 30,0167 s para B0 y 30,0205 s para M1. La mayor diferencia absoluta observada respecto del límite fue 0,0276 s, causada por finalizar y registrar la operación que ya estaba en curso. `actual_elapsed_seconds` conserva el tiempo efectivo de cierre; la curva incluye solamente eventos con marca de tiempo menor o igual a 30,000 s. Una ejecución iniciada antes del límite puede terminar como `budget_censored` al agotarse el tiempo.",
        ("Heading 3", "9.3 Desglose del costo computacional"),
        "El ajuste del modelo se efectuó una vez antes de las campañas: Random Forest tomó 4,61 s y regresión logística 0,20 s; no son costos por campaña. Para 30 s, el residual calculado entre el cierre y las etapas registradas es 3,388 s en B0 y 0,298 s en M1. No se midió como una etapa independiente. El código deja fuera de los cronómetros de etapa operaciones de control y parte del manejo de payloads, hashes, construcción de eventos y coordinación del bucle; en B0, además, la etapa generación mide la llamada a Radamsa y deja fuera limpieza, hash y escritura del payload. El tiempo de fila CSV sí se mide, pero no abarca toda la preparación del evento. Por tanto, el residual es la diferencia aritmética y su composición no está desglosada; no se interpreta como una medición independiente del overhead de una sola operación.",
        "En la modalidad de 1.000 ejecuciones, M1 promedió 122,12 s en generación, 15,33 s en el intervalo de inferencia y 421,47 s en la fase de ejecución, frente a 558,93 s de estrategia completa; las cifras de etapa redondeadas suman 558,92 s y la diferencia de 0,01 s corresponde al redondeo publicado. Ese intervalo de inferencia también contiene extracción repetida; extracción y ordenamiento no se midieron por separado. Los registros B0 no separan generación y ejecución en el detalle disponible. No se estiman etapas ausentes.",
        ("Heading 3", "9.4 Evaluación del clasificador y cobertura"),
        "En validación por familias, el conjunto de prueba tenía 271 casos normales y 53 positivos reproducibles. Random Forest obtuvo matriz de confusión [[271, 0], [0, 53]], precisión, recall y F1 de 1,00 para ambas clases. Regresión logística obtuvo [[256, 15], [12, 41]]; para la clase positiva alcanzó precisión 0,732, recall 0,774 y F1 0,752. La matriz perfecta de Random Forest sobre dos familias reservadas no elimina riesgo de sobreajuste: el resultado se circunscribe a una sola campaña de entrenamiento y un programa pequeño.",
        "La cobertura uniforme fue 8/10 líneas (80 %) y 2/2 funciones (100 %) para cada una de las diez campañas de presupuesto por ejecuciones. Es una igualdad exacta en los archivos lcov, no una estimación. El objetivo tiene pocas funciones y la línea que contiene sprintf es alcanzada por ambos brazos; por ello la métrica se satura y no diferencia la calidad de los candidatos más allá del oráculo ASan.",
        ("Heading 3", "9.5 Lectura conjunta de los dos presupuestos"),
        "La modalidad por ejecuciones responde qué sucede cuando ambas estrategias ejecutan la misma cantidad de objetivos. M1 genera más reportes ASan en promedio, pero el primer hallazgo llega más tarde y el throughput total medio resulta ligeramente inferior a B0. La modalidad temporal responde qué sucede cuando la disponibilidad de tiempo es la misma: M1 termina con más reportes observados, aunque ofrece menos ejecuciones del objetivo y demora alrededor de diez segundos en su primer reporte. En los dos diseños, la selección mejora la concentración de positivos al costo de una etapa de preparación.",
        "Las modalidades no deben confundirse ni fusionarse en una sola cifra. La de 1.000 ejecuciones prueba productividad a igual cantidad de ejecuciones del objetivo; la de 30 segundos prueba productividad integral a igual tiempo de pared. Sus conteos tienen denominadores de tiempo y tamaños de muestra distintos. Juntas describen un intercambio: M1 concentra más entradas positivas en el corpus actual y supera el total de B0 dentro de 30 segundos, mientras B0 obtiene evidencia inicial antes y lanza más procesos en ese intervalo.",
    ])
    replace_paragraph(document, "[Instruccion: Identificar al menos dos", LIMITATIONS)
    replace_paragraph(document, "[Instrucción: Proponer al menos una", FUTURE)
    replace_paragraph(document, "[Instrucción: Sintetizar los aportes", CONCLUSIONS)
    add_references(document)
    replace_paragraph(document, "[Instrucción: Opcional. Incluir código", [
        "Anexo A — Comandos de reproducción",
        "En PowerShell, desde la raíz del proyecto: `docker compose build`; `docker compose run --rm fuzzing bash`.",
        "Dentro del contenedor: `bash scripts/build.sh`; `python3 scripts/probe_fixed.py`; `python3 scripts/baseline_radamsa.py --executions 1000 --seed 410100 --seeds-dir seeds/training`; `python3 scripts/revalidate_ambiguous.py`; `python3 scripts/train_classifier.py --campaign-csv experiment/radamsa_baseline/campaign_410100.csv --output-dir models/training_campaign`.",
        "Campañas: `python3 scripts/run_comparison.py --campaigns 5 --executions 1000 --candidates 2000 --base-seed 700000 --seed-dir seeds/testing --model models/training_campaign/random_forest.joblib`; consolidación y cobertura: `bash scripts/finalize_experiment.sh`.",
        "Anexo B — Diagnóstico reproducible",
        "GDB normal: `gdb -batch -x experiment/gdb_normal_commands.txt`. La documentación oficial describe el uso del depurador y la inspección de procesos detenidos (Free Software Foundation, n.d.-a). Evidencia ASan, traza GDB, logs completos, hashes y payloads están almacenados en `experiment/`.",
        "Anexo C — Archivos de resultados",
        "La tabla por campaña se encuentra en `experiment/comparison/campaign_table.csv`; media, mediana y desviación estándar en `aggregate.json`; salida cruda en `final_corrected_700000.log`; cobertura por campaña en `experiment/coverage/coverage_summary.csv`. La tabla temporal, curvas y logs están en `experiment/time_budget/`: `campaign_summary.csv`, `time_curves.csv`, `time_budget_summary.json` y `time_budget_curve.png`. Las campañas 500100–500500 y el piloto 300000/400000 se conservaron como historial, pero se marcaron supersedidos y no se usan como resultados finales."
    ])
    replace_paragraph(document, "Anexo A — [Título del anexo]", [], WD_ALIGN_PARAGRAPH.LEFT)

    section_titles = {
        "1. Resumen ejecutivo": "1. Resumen ejecutivo",
        "2. Planteamiento del problema": "2. Planteamiento del problema",
        "3. Pregunta de investigación y objetivos": "3. Pregunta de investigación y objetivos",
        "3.1 Pregunta de investigación": "3.1 Pregunta de investigación",
        "3.2 Objetivo general": "3.2 Objetivo general",
        "3.3 Objetivos específicos": "3.3 Objetivos específicos",
        "4. Marco teórico": "4. Marco teórico",
        "4.1 Fuzzing y generación de entradas": "4.1 Fuzzing y generación de entradas",
        "4.2 Oráculos, sanitizadores y cobertura": "4.2 Oráculos, sanitizadores y cobertura",
        "4.3 Priorización y aprendizaje supervisado": "4.3 Priorización y aprendizaje supervisado",
        "4.4 Antecedentes experimentales y relación con el prototipo": "4.4 Antecedentes experimentales y relación con el prototipo",
        "4.5 Modelo de proceso, aislamiento y memoria": "4.5 Modelo de proceso, aislamiento y memoria",
        "4.6 Instrumentación, mitigaciones y alcance del diagnóstico": "4.6 Instrumentación, mitigaciones y alcance del diagnóstico",
        "4.7 Métricas de detección y unidad de análisis": "4.7 Métricas de detección y unidad de análisis",
        "5. Metodología": "5. Metodología",
        "5.1 Enfoque metodológico": "5.1 Enfoque metodológico",
        "5.2 Herramientas y justificación": "5.2 Herramientas y justificación",
        "6. Implementación y desarrollo": "6. Implementación y desarrollo",
        "6.1 Diseño de la solución": "6.1 Diseño de la solución",
        "6.2 Implementación por componente": "6.2 Implementación por componente",
        "6.3 Análisis según modelo OSI o capas del SO": "7. Análisis según las capas del sistema operativo",
        "9.1 Límites entre aplicación, proceso y memoria": "7.1 Límites entre aplicación, proceso y memoria",
        "9.1 Recorrido de una entrada y responsabilidades del sistema operativo": "7.2 Recorrido de una entrada y responsabilidades del sistema operativo",
        "9.2 Interpretación de ASLR, NX y stack canaries": "7.3 Interpretación de ASLR, NX y stack canaries",
        "6.4 Pruebas y verificación": "8. Pruebas y verificación",
        "7. Resultados y análisis": "9. Resultados y análisis",
        "7.1 Comparación con los objetivos": "10. Comparación con los objetivos",
        "7.2 Limitaciones identificadas": "11. Limitaciones identificadas",
        "7.3 Propuestas de mejora y trabajo futuro": "12.2 Trabajo futuro",
        "8. Conclusiones y trabajo futuro": "12.1 Conclusiones",
        "9. Referencias bibliográficas": "13. Referencias bibliográficas",
        "10. Anexos": "14. Anexos",
        "Índice de contenidos": "Índice de contenidos",
    }
    for paragraph in document.paragraphs:
        replacement = section_titles.get(paragraph.text.strip())
        if replacement:
            paragraph.text = replacement

    future_heading = next(p for p in document.paragraphs
                          if p.style and p.style.name.startswith("Heading 2")
                          and p.text.strip() == "12.2 Trabajo futuro")
    conclusions_heading = next(p for p in document.paragraphs
                               if p.style and p.style.name.startswith("Heading 2")
                               and p.text.strip() == "12.1 Conclusiones")
    references_heading = next(p for p in document.paragraphs
                              if p.style and p.style.name.startswith("Heading 2")
                         and p.text.strip() == "13. Referencias bibliográficas")
    move_body_block_before(conclusions_heading, references_heading, future_heading)
    conclusions_heading.style = "Heading 3"
    future_heading.style = "Heading 3"
    section12_heading = insert_before(document, conclusions_heading, "12. Conclusiones y trabajo futuro", "Heading 2")
    section12_heading.paragraph_format.page_break_before = True
    annex_heading = next(p for p in document.paragraphs
                         if p.style and p.style.name.startswith("Heading 2")
                         and p.text.strip() == "14. Anexos")
    annex_heading.paragraph_format.page_break_before = True

    toc_heading = find_paragraph(document, "Índice de contenidos")
    summary_heading = next(p for p in document.paragraphs if p.style and p.style.name.startswith("Heading 2") and p.text.strip() == "1. Resumen ejecutivo")
    toc_items = [
        "1. Resumen ejecutivo — 2",
        "2. Planteamiento del problema — 4",
        "3. Pregunta de investigación y objetivos — 5",
        "4. Marco teórico — 5",
        "5. Metodología — 10",
        "\u00a0\u00a0 5.1 Enfoque metodológico — 10",
        "\u00a0\u00a0 5.2 Herramientas y justificación — 13",
        "6. Implementación y desarrollo — 13",
        "\u00a0\u00a0 6.1 Diseño de la solución — 13",
        "\u00a0\u00a0 6.2 Implementación por componente — 14",
        "7. Análisis según las capas del sistema operativo — 16",
        "8. Pruebas y verificación — 18",
        "9. Resultados y análisis — 19",
        "\u00a0\u00a0 9.1 Presupuesto equivalente de ejecuciones — 19",
        "\u00a0\u00a0 9.2 Presupuesto equivalente de tiempo — 22",
        "\u00a0\u00a0 9.3 Desglose del costo computacional — 23",
        "\u00a0\u00a0 9.4 Evaluación del clasificador y cobertura — 25",
        "\u00a0\u00a0 9.5 Lectura conjunta de los dos presupuestos — 25",
        "10. Comparación con los objetivos — 26",
        "11. Limitaciones identificadas — 26",
        "12. Conclusiones y trabajo futuro — 28",
        "\u00a0\u00a0 12.1 Conclusiones — 28",
        "\u00a0\u00a0 12.2 Trabajo futuro — 29",
        "13. Referencias bibliográficas — 29",
        "14. Anexos — 31",
    ]
    # Replace the template's short, stale contents list with the final section map.
    in_toc = False
    for paragraph in list(document.paragraphs):
        if paragraph == toc_heading:
            in_toc = True
            continue
        if in_toc and paragraph == summary_heading:
            break
        if in_toc:
            paragraph._element.getparent().remove(paragraph._element)
    current = toc_heading
    for item in toc_items:
        current = insert_after(current, item, "Normal")

    problem_heading = next(p for p in document.paragraphs
                           if p.style and p.style.name.startswith("Heading 2")
                           and p.text.strip() == "2. Planteamiento del problema")
    summary_heading.paragraph_format.page_break_before = True
    move_body_block_before(summary_heading, problem_heading, toc_heading)
    in_contents = False
    toc_set = set(toc_items)
    for paragraph in list(document.paragraphs):
        if paragraph._p is toc_heading._p:
            in_contents = True
            continue
        if paragraph._p is problem_heading._p:
            break
        if in_contents and paragraph.text not in toc_set:
            paragraph._element.getparent().remove(paragraph._element)
    problem_heading.paragraph_format.page_break_before = True

    student_table = next(table for table in document.tables if table.rows and table.rows[0].cells[0].text.strip() == "Alumno/a")
    student_values = ["Ignacio Aranda Bao", "41666999", "Benjamin Chuquimango", "28/11/2026"]
    for row, value in zip(student_table.rows, student_values):
        set_cell(row.cells[1], value, font_size=10)

    tools_table = next(table for table in document.tables if table.rows and "Herramienta / Tecnología" in table.rows[0].cells[0].text)
    fill_table(tools_table, ["Herramienta / Tecnología", "Propósito en el trabajo", "Justificación de la elección"], TOOLS, font_size=8)
    tools_heading = [p for p in document.paragraphs if p.text.strip() == "5.2 Herramientas y justificación"][-1]
    tools_heading.paragraph_format.keep_with_next = True
    tools_caption = insert_after(tools_heading, "Tabla 1. Herramientas del entorno experimental y función en el proyecto.", "Normal")
    tools_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tools_caption.paragraph_format.keep_with_next = True
    for run in tools_caption.runs:
        run.italic = True

    for paragraph in document.paragraphs:
        if paragraph.text.strip() in {
            "6.3 Priorización y aprendizaje supervisado",
            "9.3 Interpretación de ASLR, NX y stack canaries",
        }:
            paragraph.paragraph_format.keep_with_next = True

    objective_table = next(table for table in document.tables if table.rows and "Objetivo especifico" in table.rows[0].cells[0].text)
    objective_rows = [
        (SPECIFIC_OBJECTIVES[0], "ASan confirmó el desbordamiento; insert_fixed.c rechaza entradas largas sin reporte ASan.", "Cumplido"),
        (SPECIFIC_OBJECTIVES[1], "Se implementaron B0/M1, características, revalidación y GroupShuffleSplit.", "Cumplido"),
        (SPECIFIC_OBJECTIVES[2], "Cinco campañas pareadas, 1.000 ejecuciones por brazo y cobertura lcov comparable.", "Cumplido"),
    ]
    fill_table(objective_table, ["Objetivo específico", "Resultado obtenido", "Estado"], objective_rows, font_size=8)
    objectives_heading = [p for p in document.paragraphs if p.text.strip() == "10. Comparación con los objetivos"][-1]
    objectives_caption = insert_after(objectives_heading, "Tabla 8. Cumplimiento de los objetivos específicos con evidencia observada.", "Normal")
    objectives_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in objectives_caption.runs:
        run.italic = True

    architecture_caption = find_paragraph(document, "Figura 1. Arquitectura experimental")
    insert_picture_before(document, architecture_caption, ARCHITECTURE_CHART, width=6.25)
    add_table_after(document, architecture_caption,
        ["Flujo", "Generación y selección", "Ejecución y medición"],
        [
            ("B0", "Semilla de prueba → Radamsa → una mutación por iteración", "insert_asan inmediato → resultado/tiempo CSV"),
            ("M1", "Semilla de prueba → Radamsa × 2.000 → características → Random Forest → ranking", "Ejecutar top 1.000 → resultado/tiempo/costos CSV"),
            ("Compartido", "Mismo objetivo, familias de prueba y rango Radamsa pareado", "Cobertura gcov/lcov con binario aparte; GDB para reproducción"),
        ], font_size=8)
    architecture_table_caption = insert_after(architecture_caption, "Tabla 2. Flujo de generación, selección y medición de las estrategias.", "Normal")
    architecture_table_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in architecture_table_caption.runs:
        run.italic = True

    results_heading = [p for p in document.paragraphs if p.text.strip() == "9. Resultados y análisis"][-1]
    campaign_table = add_table_after(document, results_heading,
        ["Semilla", "B0 ASan", "M1 ASan", "B0 tiempo (s)", "M1 total (s)", "B0 primer ASan (s)", "M1 primer ASan (s)"],
        [
            (702000, 208, 501, "1344.42", "1403.49", "2.24", "346.64"),
            (704000, 250, 677, "1160.77", "425.68", "1.27", "131.93"),
            (706000, 396, 748, "274.78", "363.70", "0.97", "67.93"),
            (708000, 403, 700, "248.24", "319.25", "0.86", "77.30"),
            (710000, 384, 698, "250.79", "282.51", "0.69", "64.20"),
        ], font_size=7.5)
    results_table_caption = insert_after(results_heading, "Tabla 3. Resultados de campañas pareadas con presupuesto de 1.000 ejecuciones. Fuente: campaign_table.csv.", "Normal")
    results_table_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in results_table_caption.runs:
        run.italic = True

    temporal_heading = find_paragraph(document, "9.2 Modalidad 2: presupuesto equivalente de tiempo")
    chart_paragraph = insert_picture_before(document, temporal_heading, CHART)
    caption_paragraph = insert_after(chart_paragraph, "Figura 2. Resultados por campaña: reportes ASan, firmas normalizadas, duración total y tiempo al primer ASan. Fuente: elaboración propia a partir de los CSV.", "Normal")
    caption_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in caption_paragraph.runs:
        run.italic = True
    add_table_after(document, caption_paragraph,
        ["Campaña", "B0 líneas", "M1 líneas", "Funciones B0/M1"],
        [(seed, "8/10 (80%)", "8/10 (80%)", "2/2 (100%)") for seed in CAMPAIGNS], font_size=8)
    coverage_caption = insert_after(caption_paragraph, "Tabla 4. Cobertura lcov por campaña. Fuente: coverage_summary.csv.", "Normal")
    coverage_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in coverage_caption.runs:
        run.italic = True

    time_curve_paragraph = insert_picture_after(document, temporal_heading, TIME_CHART, width=6.1)
    time_caption = insert_after(time_curve_paragraph, "Figura 3. Reportes ASan acumulados durante campañas de 30 segundos (media y desviación estándar entre cinco campañas). Fuente: elaboración propia a partir de events.csv.", "Normal")
    time_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in time_caption.runs:
        run.italic = True
    time_table = add_table_after(document, time_caption,
        ["Semilla", "B0 reportes", "M1 reportes", "B0 1.er ASan (s)", "M1 1.er ASan (s)"],
        [(1050000, 58, 64, "0.310", "13.565"), (1080000, 60, 63, "0.124", "11.952"),
         (1110000, 64, 71, "0.701", "12.368"), (1140000, 64, 68, "0.727", "9.824"),
         (1170000, 58, 65, "0.257", "12.326")], font_size=8)
    temporal_table_caption = insert_after(time_caption, "Tabla 5. Reportes ASan y tiempo al primer reporte en las cinco parejas de 30 segundos. Fuente: summary.json y events.csv.", "Normal")
    temporal_table_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in temporal_table_caption.runs:
        run.italic = True

    cost_heading = next(p for p in document.paragraphs
                        if p.style and p.style.name.startswith("Heading 3")
                        and p.text.strip() == "9.3 Desglose del costo computacional")
    cost_caption = insert_after(cost_heading, "Tabla 6. Desglose de costos medidos y residual temporal calculado (s).", "Normal")
    cost_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in cost_caption.runs:
        run.italic = True
    add_table_after(document, cost_caption,
        ["Etapa", "B0 30 s: media (s)", "M1 30 s: media (s)", "B0 1.000: media (s)", "M1 1.000: media (s)"],
        [("Entrenamiento RF (una vez, fuera de campaña)", "—", "—", "—", "4,61"),
         ("Carga del modelo", "0", "0,158", "No aplica", "No medida"),
         ("Generación", "3,71", "10,453", "Incluida en total", "122,12*"),
         ("Extracción de características", "0", "1,048", "No aplica", "No separada"),
         ("Inferencia", "0", "0,249", "No aplica", "15,33**"),
         ("Ordenamiento", "0", "0,00024", "No aplica", "No medida"),
         ("Registro de filas CSV", "0,029", "0,007", "No separada", "No separada"),
         ("Ejecución del objetivo", "22,890", "17,807", "Incluida en total", "421,47"),
         ("Residual no desglosado (calculado)", "3,388", "0,298", "No disponible", "≈0,01 por redondeo*"),
         ("Estrategia completa", "30,017", "30,020", "655,80", "558,93")], font_size=7.0)

    model_heading = [p for p in document.paragraphs if p.text.strip() == "9.4 Evaluación del clasificador y cobertura"][-1]
    model_caption = insert_after(model_heading, "Tabla 7. Matrices de confusión y métricas de la clase positiva (ASan reproducible) en la partición por familias.", "Normal")
    model_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in model_caption.runs:
        run.italic = True
    add_table_after(document, model_caption,
        ["Modelo", "Matriz [[TN, FP], [FN, TP]]", "Precisión", "Recall", "F1", "Exactitud"],
        [("Random Forest", "[[271, 0], [0, 53]]", "1,000", "1,000", "1,000", "1,000"),
         ("Regresión logística", "[[256, 15], [12, 41]]", "0,732", "0,774", "0,752", "0,917")], font_size=7.5)

    # Remove remaining template guidance and the student-only note while retaining real headings.
    remove_paragraphs(document, [
        lambda text: text.startswith("Instrucción:") or text.startswith("Instruccion:") or text.startswith("Instruction:"),
        lambda text: text.startswith("[Instrucción:") or text.startswith("[Instruccion:") or text.startswith("[Instruction:"),
        lambda text: "Borre esta instrucción" in text or "Borre esta instruccion" in text,
        lambda text: text.startswith("NOTA PARA EL ALUMNO") or text.startswith("Este documento es la plantilla oficial"),
        lambda text: text.startswith("Renombrar el archivo antes de subir"),
        lambda text: text.startswith("Aqui tiene un ejemplo") or text.startswith("arquitectural del Sistema IoT"),
        lambda text: text.startswith("https://www.researchgate.net/figure/"),
        lambda text: text.startswith("Autor, A. A."),
        lambda text: text.startswith("FIN DEL DOCUMENTO")
    ])

    for paragraph in document.paragraphs:
        if paragraph.style and paragraph.style.name.startswith("Heading"):
            paragraph.paragraph_format.keep_with_next = True
        if paragraph.style and paragraph.style.name == "Normal":
            paragraph.paragraph_format.space_after = Pt(6)
            if paragraph.text and not paragraph.text.startswith("Figura"):
                paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    document.core_properties.title = TITLE
    document.core_properties.subject = "Trabajo Final Integrador A5, Fase 1"
    document.core_properties.author = "Ignacio Aranda Bao"
    for section in document.sections:
        for paragraph in section.footer.paragraphs:
            for run in paragraph.runs:
                run.text = run.text.replace("TPFinal_SOR2_2026_1s_ApellidoNombre", "TPFinal_SOR2_2026_2s_Ignacio_Aranda_Bao")
    document.save(OUTPUT_DOCX)

    if not OUTPUT_DOCX.exists() or OUTPUT_DOCX.stat().st_size < 10000:
        raise RuntimeError("El DOCX de salida parece incompleto")

    if args.prepare_html:
        html_path = args.prepare_html if args.prepare_html.is_absolute() else ROOT / args.prepare_html
        html_path.parent.mkdir(parents=True, exist_ok=True)
        render_doc = Document(OUTPUT_DOCX)
        build_pdf_html(render_doc, html_path, CHART)
        print(f"DOCX: {OUTPUT_DOCX} ({OUTPUT_DOCX.stat().st_size} bytes)")
        print(f"HTML para impresión: {html_path}")
        print(f"Resumen ejecutivo: {sum(len(paragraph.split()) for paragraph in SUMMARY)} palabras")
        return

    # Create an HTML rendering from the filled DOCX for local PDF printing with Edge.
    with tempfile.TemporaryDirectory(prefix="sor2_report_") as temp_dir:
        html_path = Path(temp_dir) / "report.html"
        pdf_temp_path = Path(temp_dir) / "report.pdf"
        render_doc = Document(OUTPUT_DOCX)
        build_pdf_html(render_doc, html_path, CHART)
        edge_paths = [
            Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Google" / "Chrome" / "Application" / "chrome.exe",
            Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
            Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        ]
        edge = next((candidate for candidate in edge_paths if candidate.exists()), None)
        if edge is None:
            raise FileNotFoundError("Microsoft Edge no está disponible para imprimir el PDF")
        profile = Path(temp_dir) / "edge-profile"
        result = subprocess.run([
            str(edge), "--headless=new", "--disable-gpu", "--disable-gpu-compositing", "--no-sandbox", "--no-first-run", "--no-default-browser-check",
            "--no-pdf-header-footer", f"--user-data-dir={profile}",
            f"--print-to-pdf={pdf_temp_path}", html_path.as_uri()
        ], capture_output=True, text=True, timeout=180)
        if result.returncode != 0 or not pdf_temp_path.exists():
            raise RuntimeError(f"Edge no pudo exportar PDF: {result.stderr[-2000:]}")
        shutil.copyfile(pdf_temp_path, OUTPUT_PDF)

    if not OUTPUT_PDF.exists() or OUTPUT_PDF.stat().st_size < 10000:
        raise RuntimeError("El PDF de salida parece incompleto")
    summary_words = sum(len(paragraph.split()) for paragraph in SUMMARY)
    print(f"DOCX: {OUTPUT_DOCX} ({OUTPUT_DOCX.stat().st_size} bytes)")
    print(f"PDF: {OUTPUT_PDF} ({OUTPUT_PDF.stat().st_size} bytes)")
    print(f"Resumen ejecutivo: {summary_words} palabras")
    print("Portada: Segundo Semestre 2026; fecha de entrega 28/11/2026.")


def build_pdf_html(document, html_path, chart_path):
    import html as html_module
    blocks = []
    chart_uri = chart_path.as_uri()
    for child in document.element.body.iterchildren():
        if isinstance(child, CT_P):
            paragraph = Paragraph(child, document._body)
            text = html_module.escape(paragraph.text).replace("\n", "<br>")
            style_name = paragraph.style.name if paragraph.style else "Normal"
            paragraph_classes = []
            if paragraph.paragraph_format.page_break_before:
                paragraph_classes.append("page-break-before")
            if paragraph.paragraph_format.keep_with_next:
                paragraph_classes.append("keep-with-next")
            class_attr = f" class='{ ' '.join(paragraph_classes) }'" if paragraph_classes else ""
            if child.xpath(".//w:drawing"):
                blip = child.xpath(".//a:blip")
                if blip:
                    rel_id = blip[0].get(qn("r:embed"))
                    image_part = document.part.related_parts[rel_id]
                    mime = image_part.content_type
                    image_data = __import__("base64").b64encode(image_part.blob).decode("ascii")
                    blocks.append(f'<figure><img src="data:{mime};base64,{image_data}" alt="Figura del informe"></figure>')
            elif style_name.startswith("Heading 1"):
                blocks.append(f"<h1{class_attr}>{text}</h1>")
            elif style_name.startswith("Heading 2"):
                blocks.append(f"<h2{class_attr}>{text}</h2>")
            elif style_name.startswith("Heading 3"):
                blocks.append(f"<h3{class_attr}>{text}</h3>")
            elif text:
                blocks.append(f"<p{class_attr}>{text}</p>")
        elif isinstance(child, CT_Tbl):
            table = Table(child, document._body)
            rows = []
            for row_index, row in enumerate(table.rows):
                cells = []
                for cell in row.cells:
                    cell_parts = []
                    for cell_paragraph in cell.paragraphs:
                        if cell_paragraph.text:
                            cell_parts.append(html_module.escape(cell_paragraph.text))
                        for blip in cell_paragraph._p.xpath(".//a:blip"):
                            rel_id = blip.get(qn("r:embed"))
                            if not rel_id:
                                continue
                            image_part = document.part.related_parts[rel_id]
                            mime = image_part.content_type
                            image_data = __import__("base64").b64encode(image_part.blob).decode("ascii")
                            extent = cell_paragraph._p.xpath(".//wp:extent")
                            width_attr = ""
                            if extent:
                                width_px = round(int(extent[0].get("cx")) / 9525)
                                width_attr = f" width='{width_px}'"
                            cell_parts.append(f"<img src='data:{mime};base64,{image_data}' alt='Imagen de la plantilla'{width_attr}>")
                    cell_text = "<br>".join(cell_parts)
                    tag = "th" if row_index == 0 else "td"
                    cells.append(f"<{tag}>{cell_text}</{tag}>")
                rows.append("<tr>" + "".join(cells) + "</tr>")
            table_class = " class='cover-logo'" if table._tbl.xpath(".//a:blip") and not blocks else ""
            blocks.append(f"<table{table_class}>" + "".join(rows) + "</table>")
    css = """
    @page { size: Letter; margin: 1in; @bottom-right { content: counter(page); font: 9pt Arial; color: #52616b; } }
    body { font-family: Arial, sans-serif; font-size: 12pt; line-height: 1.5; color: #202a35; }
    h1 { font-size: 17pt; color: #174b63; border-bottom: 1px solid #9db8c5; padding-bottom: 5px; page-break-before: always; }
    h2 { font-size: 13pt; color: #285d72; margin-top: 16px; }
    h3 { font-size: 11pt; color: #285d72; margin-top: 12px; }
    .page-break-before { break-before: page; page-break-before: always; }
    .keep-with-next { break-after: avoid; page-break-after: avoid; }
    p { text-align: justify; margin: 0 0 8px; }
    table { width: 100%; border-collapse: collapse; margin: 9px 0 15px; font-size: 8pt; page-break-inside: avoid; }
    table.cover-logo { margin: 0 0 8px; font-size: 12pt; }
    th { background: #d9eaf2; font-weight: bold; text-align: left; }
    th, td { border: 0.6px solid #8499a3; padding: 5px; vertical-align: top; }
    figure { text-align: center; margin: 10px 0 16px; page-break-inside: avoid; }
    img { max-width: 100%; height: auto; }
    """
    html_doc = "<!doctype html><html lang='es'><head><meta charset='utf-8'><style>" + css + "</style></head><body>" + "".join(blocks) + "</body></html>"
    html_path.write_text(html_doc, encoding="utf-8")


if __name__ == "__main__":
    main()
