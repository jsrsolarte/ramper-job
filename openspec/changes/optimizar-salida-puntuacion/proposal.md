# Proposal

## Why

### Antecedente de la propuesta original

Las respuestas de puntuación llegan con frecuencia al límite de salida y se truncan. La rúbrica requiere evidencias suficientes, pero razones y brechas pueden repetir información y alargar innecesariamente el resultado.

## What Changes

- Verificar el límite ya integrado de 4.096 tokens el máximo solicitado para puntuación, manteniendo los límites de las demás etapas.
- Versionar instrucciones para sintetizar razones y brechas y evitar repetir evidencias, preservando criterios, requisitos obligatorios y justificaciones de deducciones.
- Conservar validaciones, resultados históricos y trazabilidad; comprobar con datos sintéticos y mediciones antes de promover.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `compatibilidad-vacantes`: respuestas de puntuación concisas y presupuesto de salida específico, sin pérdida de requisitos críticos ni de evidencia.

## Impact

Afecta al cliente OmniRoute, instrucciones versionadas, configuración de análisis y pruebas. Depende de la corrección de clasificación de truncamientos ya probada en staging. No modifica cuotas, selección de modelos ni autoriza promoción productiva. La nueva versión de prompt puede reemplazar análisis pendientes según el comportamiento existente; no altera resultados completados.

## Revisión de la 1.11.5 · P2

Puntuación y extracción tienen presupuestos independientes de 4096. Conservarlos. Para cerrar 2.3 localizar una comparación sintética reproducible de truncamiento, validación y calidad por etapa e imagen. La presencia del límite no acredita esa prueba.

Referencias en matching/client.py y matching/tests/test_client.py.
