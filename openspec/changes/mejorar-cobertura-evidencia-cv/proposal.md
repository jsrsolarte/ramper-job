# Proposal

## Why

### Antecedente de la propuesta original

La selección actual usa coincidencias de palabras y puede omitir hechos relevantes incluso cuando encuentra dos coincidencias superficiales. La extracción compacta también puede perder hechos; el texto del CV se limita a 30.000 caracteres. Repetir la selección no demuestra que un requisito esté ausente del CV.

## What Changes

- Mejorar la cobertura verificable de extracción y selección para habilidades, experiencia, formación, credenciales, fechas y requisitos de la vacante.
- Revisar la evidencia compacta completa antes de concluir que falta soporte; evitar que un corte por coincidencias descarte hechos potencialmente relevantes.
- Detectar límites de lectura, truncamiento y evidencia insuficiente; no presentar una ausencia como comprobada si no se pudo revisar el material necesario.
- Mantener aislamiento, trazabilidad y protección de datos; no prometer detección perfecta ni enviar automáticamente el CV íntegro en cada análisis.
- Medir calidad y consumo con datos sintéticos; no modificar automáticamente análisis o seguimientos completados.

## Capabilities

### New Capabilities

### Modified Capabilities

- `evidencia-cv-reutilizable`: cobertura de extracción, recuperación y límites verificables.
- `compatibilidad-vacantes`: interpretación prudente de evidencia insuficiente en el análisis.

## Impact

Lectura del CV, extracción y selección de evidencia, análisis y pruebas. Podría requerir almacenamiento o versión del extractor; preservar datos e historial. No incluye OCR ni reanálisis masivo.

## Prioridad y dependencias

Prioridad alta: afecta la calidad de cada evaluación. No tiene prerrequisitos entre las changes activas de perfil y remoto; debe integrarse respetando sus reglas de elegibilidad. Depende de los contratos vigentes de `evidencia-cv-reutilizable`, `compatibilidad-vacantes` y `recuperacion-trabajos-analisis`, incluida su política de vencimiento. No se propone una actualización diaria del CV.

## Revisión de la 1.11.5 · P1

El extractor v3 ya fragmenta, valida y vincula evidencia a la revisión. Hay pruebas de tablas, límites y hechos tardíos. Falta medir cobertura y coste con corpus sintético etiquetado y verificar los casos incompletos. Una contradicción con un hecho presente exige revisar la puntuación, no repetir por defecto la extracción.

Referencias en matching/evidence.py y matching/tests/test_evidence.py.
