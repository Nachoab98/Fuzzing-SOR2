# Revisión final del informe A5 — Fase 1

**Fecha de revisión:** 28 de noviembre de 2026  
**Archivos finales:** `TPFinal_SOR2_2026_2s_Ignacio_Aranda_Bao.pdf` y `.docx`.

## Resultado de la auditoría

El informe se amplió y volvió a generar a partir de la plantilla académica. La versión PDF contiene 31 páginas; el DOCX tiene ocho tablas numeradas y tres figuras distintas. La portada, el resumen, el índice, las secciones numeradas del desarrollo, las referencias y los anexos están incluidos. Los campos dinámicos de página están presentes en el DOCX. La exportación final se produjo después de verificar la ubicación y numeración de las figuras.

Se incorporaron dos modalidades experimentales: presupuesto fijo de 1.000 ejecuciones por brazo y presupuesto temporal nominal de 30 segundos por estrategia. La modalidad temporal usa cinco parejas nuevas, semillas 1050000–1170000 y la curva acumulada en `experiment/time_budget/time_budget_curve.png`. Los pilotos temporales con semillas 900000–1020000 se conservan como historial, pero se marcaron como supersedidos tras corregir el control del límite de tiempo.

## Cambios realizados

- Se expandieron el marco teórico, la metodología, la arquitectura, las características, el entrenamiento y validación, el análisis del sistema operativo, las pruebas, las limitaciones y las conclusiones.
- Se revisaron los promedios, medianas, desviaciones estándar, throughput, reportes ASan reproducibles, firmas, causa raíz y cobertura contra los archivos experimentales conservados.
- Se agregaron matrices de confusión y métricas de precisión, recall y F1, además de tablas y gráficos con rótulos numerados y fuentes.
- Se informó por separado el costo medido de generación, extracción, inferencia, ordenamiento, ejecución y tiempo total. Se aclaró que en la campaña de 1.000 ejecuciones no se registraron por separado extracción y ordenamiento.
- Se sustituyó la ilustración ajena de la estación meteorológica por un diagrama de los flujos experimentales B0/M1. Se ordenaron el resumen, el índice y las secciones finales; el resumen y el índice comienzan en páginas independientes y el índice refleja la paginación final.
- Se incorporó en el PDF el logotipo de la portada de la plantilla; la portada indica Segundo Semestre 2026 y la fecha de entrega 28/11/2026. Se activó mantener los títulos junto al contenido y se verificó su paginación final.
- Se añadió el balance de candidatos M1 para el presupuesto de 30 s y se documentó el residual aritmético entre el tiempo total y las etapas medidas (3,388 s en B0; 0,298 s en M1), aclarando que su composición no se midió por separado. Se mantuvo el límite nominal de 30 s separado del cierre efectivo, incluido el sobrepaso máximo observado de 0,027576 s.
- Se describieron el defecto original en `sprintf`, la corrección mediante validación y `snprintf`, ASan, GDB, ASLR, NX, canarios y el entorno efectivo Ubuntu 22.04 sobre WSL2/Docker. Se corrigió el cálculo: 58 bytes de entrada requieren 89 bytes, y se agregó una prueba reproducible de los límites 19/20/58 en `experiment/activity6/fixed_results.json`.
- Se normalizó la numeración del informe en 14 secciones; el resumen comienza en 1, el índice queda sin número de sección y la tabla de contenidos se actualizó contra la paginación final.
- Se retiraron textos de plantilla, se ubicó la tabla de herramientas en metodología y las tablas experimentales en resultados, y se corrigió la secuencia de las figuras.
- Se actualizaron `README.md` y `informe/secciones/11_conclusiones.md` para reflejar los resultados y el estado final de cobertura y campañas temporales.

## Requisitos cumplidos con evidencia disponible

- Dos modalidades de comparación, con cinco campañas pareadas en cada una y semillas controladas.
- Tabla y gráfica de ASan acumulado según tiempo transcurrido; el contador incluye solo eventos dentro del límite nominal.
- Métricas experimentales contrastadas con los CSV/JSON y reportes de cobertura; las diez campañas por ejecuciones alcanzaron 80 % de líneas y 100 % de funciones.
- Distinción entre ejecuciones con reporte, firmas diagnósticas y la causa raíz única observada.
- Evaluación agrupada del modelo con matrices de confusión y métricas; Random Forest y regresión logística se presentan sin extrapolar el resultado a programas externos.
- Corrección funcional del desbordamiento y documentación de las trazas ASan/GDB disponibles.
- Revisión de la estructura local, scripts, modelo, campañas, cobertura e instrucciones de reproducción. No se afirma que el repositorio esté publicado.

## Pendientes que requieren información externa

- Contrastar reglas institucionales de extensión, estilo y bibliografía con la consigna general original, que no está entre los archivos disponibles para esta revisión.
- Añadir una URL del repositorio solo si se proporciona o se verifica una dirección pública. No había remoto configurado en el checkout revisado.
- Si se requiere el desglose de extracción de características y ordenamiento para la modalidad de 1.000 ejecuciones, repetir esa modalidad con instrumentación por etapa; los registros existentes no permiten reconstruir esos tiempos.

## Control final

Se regeneraron PDF y DOCX con `scripts/fill_report_template.py` y se comprobaron el número de páginas, número y orden de figuras, presencia de las ocho tablas numeradas, semillas de las campañas finales, datos de identificación y campo de página del DOCX. Se renderizaron y revisaron visualmente las 31 páginas; se verificaron con atención la portada y su imagen, el resumen y el índice, la unión de los títulos con su contenido, el diagrama de arquitectura, el desglose de candidatos y costos, la numeración final, las referencias y el anexo. La auditoría no sustituye la revisión del docente respecto de requisitos institucionales que dependan de la consigna faltante.
