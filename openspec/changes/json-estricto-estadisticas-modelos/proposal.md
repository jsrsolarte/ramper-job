# Proposal

## Why

Las respuestas incompatibles con JSON provocan reintentos y retrasan el análisis de vacantes. El enrutamiento `auto` dificulta identificar qué modelos producen resultados válidos y cuáles convendría restringir.

## What Changes

- Solicitar JSON Schema estricto para cada llamada que espera un objeto JSON, incluidas las reparaciones, con compatibilidad acotada y validación local.
- Comprobar qué metadatos devuelve OmniRoute y registrar por llamada, cuando sea verificable, el modelo y proveedor efectivos, el motivo de finalización y el resultado.
- Mostrar estadísticas administrativas por modelo efectivo, etapa y resultado, con muestra, periodo y datos desconocidos claramente identificados.
- Mantener la privacidad, la validación de resultados y la recuperación existentes.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `compatibilidad-vacantes`: solicitud de JSON estricto en todas las etapas que esperan JSON, incluida la reparación.
- `observabilidad-operativa`: procedencia verificable y estadísticas de los modelos que responden.

## Impact

Afecta al cliente OmniRoute, sus llamadas y validadores, la persistencia de métricas y la administración. Depende de la información que OmniRoute realmente entregue y de la compatibilidad de los proveedores. No cambia rúbricas ni configura restricciones automáticas de modelos, ni autoriza despliegues o reintentos masivos.
