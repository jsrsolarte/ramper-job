# Design

## Context

El extractor v3 ya fragmenta, valida y vincula evidencia a la revisión. Hay pruebas de tablas, límites y hechos tardíos. Falta medir cobertura y coste con corpus sintético etiquetado y verificar los casos incompletos. Una contradicción con un hecho presente exige revisar la puntuación, no repetir por defecto la extracción.

### Antecedentes previos a la 1.11.5

La extracción actual limita el texto a 30.000 caracteres y acepta hasta 80 hechos por respuesta. El selector ordena por solapamiento léxico, toma hasta ocho hechos por criterio y amplía solo si encuentra menos de dos. Los validadores comprueban trazabilidad, pero no demuestran que todos los hechos laborales fueron extraídos. La representación y términos se vinculan a revisión y versión, y análisis completados se reutilizan.

## Goals / Non-Goals

**Goals:** reducir omisiones en extracción y selección, visibilizar límites y evitar decisiones automáticas basadas en información no revisada.

**Non-Goals:** garantizar exhaustividad semántica perfecta, OCR, reanalizar resultados históricos, alterar rúbrica, filtros geográficos o enviar siempre el CV completo por vacante.

## Decisions

- Procesar texto extraíble por partes con identidad y cobertura verificable; detectar explícitamente truncamientos, fallos de partes, límites de respuesta y validación parcial. Cobertura técnica completa exige que se conozca el conjunto de texto extraíble y todas sus partes se hayan procesado y validado sin truncamientos; no garantiza que se hayan reconocido todos los hechos ni que un PDF escaneado sea legible. No declarar cobertura completa solo porque una llamada devolvió JSON válido.
- Conservar trazabilidad de hechos a fragmentos de su propia revisión, identidad de versión y aislamiento de perfil; no registrar CV o fragmentos personales en logs. Distinguir cobertura técnica de certeza semántica: ninguna prueba automática garantiza que el modelo capture todo.
- Para cada vacante, revisar toda la representación compacta antes de concluir ausencia. Si excede presupuesto de contexto, dividir por partes y consolidar resultados de forma trazable; preservar evidencia contradictoria y requisitos críticos. No tratar el umbral actual de dos coincidencias como prueba de suficiencia.
- Si falta cobertura técnica necesaria o falla una parte, mantener el análisis pendiente y reintentar con límites existentes; no guardar puntaje ni efectuar descarte por puntaje derivado de una cobertura incompleta. Al vencer el plazo de recuperación, se conserva la política vigente de descarte por vencimiento, que es independiente del puntaje y no afirma incompatibilidad. Probar y comunicar la distinción; no modificar silenciosamente `recuperacion-trabajos-analisis`.
- Preparar corpus sintético con evidencia crítica tardía, sinónimos, coincidencias superficiales, CV largo, negaciones, fechas y credenciales; comparar cobertura de hechos conocidos frente al comportamiento previo y medir tokens y llamadas. Los resultados son evidencia de mejora, no garantía universal.
- Las versiones coexistentes y los reintentos no deben mezclar resultados de revisiones o extractores diferentes. No reconstruir ni borrar resultados históricos; generar evidencia mejorada de forma diferida al necesitarla. Las versiones previas no demuestran cobertura técnica completa solo por existir: revisar su cobertura o regenerar bajo demanda sin alterar el historial.

## Dependencias y orden de integración

La implementación se apoya en `evidencia-cv-reutilizable`, `compatibilidad-vacantes` y `recuperacion-trabajos-analisis`; mantener la rúbrica y el vencimiento actuales. Las changes activas `minimos-criterios-perfil` y `corregir-modalidad-trabajo-remoto` no son prerrequisitos técnicos, pero comparten el flujo de análisis y su elegibilidad. Reconciliar contra la versión integrada más reciente y comprobar las tres en conjunto antes de archivarlas. La validación de OpenSpec no demuestra que sus deltas estén integradas en el código.

## Risks / Trade-offs

- Revisar más información aumenta tokens y latencia; medirlo junto con cobertura y fijar límites explícitos sin truncar silenciosamente.
- PDF escaneado o tablas DOCX pueden no producir texto completo: comunicar cobertura no verificable y no afirmar análisis integral; OCR queda fuera.
- El reuso de análisis completados evita reevaluación inmediata de vacantes históricas; documentarlo para que la mejora no se confunda con un reprocesamiento.

## Migration Plan

Usar cambios aditivos y versionados si se requieren; preservar evidencia anterior y análisis existentes. Probar concurrencia, reintentos y reversión con datos sintéticos. No ejecutar reanálisis masivo. `VERSION` se incrementa al implementar y producción requiere autorización explícita.
