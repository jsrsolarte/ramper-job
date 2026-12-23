# Proposal

## Why

La revisión diaria depende del Mac y del acceso a la red del Lenovo. Las estadísticas actuales no conservan un cierre diario comparable que distinga el resultado de cada análisis de los intentos de transporte y de la valoración humana.

## What Changes

- Programar con Celery Beat en el Lenovo el cierre del día anterior a las 08:00 de Bogotá, con recuperación de días omitidos.
- Mostrar en administración «Salud y calidad» con día, últimos siete días y comparación entre versiones, cobertura y muestra revisable.
- Separar estabilidad, tiempos, resultados, uso de proveedores y errores de evaluación sustentados. No inferir calidad por la distribución de estrellas.
- Preservar resultados, decisiones, rutas, prompts, pesos y rúbrica. No invocar modelos, publicar mensajes ni requerir acceso SSH desde el Mac.

## Capabilities

### New Capabilities

- `seguimiento-automatico-calidad`: cierres diarios reproducibles, tendencias y muestreo para revisión humana.

### Modified Capabilities

- `observabilidad-operativa`: consulta administrativa de cortes, cobertura y procedencia.

## Impact

Cambio aditivo en operations, PostgreSQL, programación Celery, vistas, permisos y pruebas. Usar los workers actuales con lotes acotados. Sin servicios nuevos ni cambios de infraestructura. No depende de reconciliación ni de la bandeja de reportes. Propuesta P0 para revisar antes de implementar.
