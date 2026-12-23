## ADDED Requirements

### Requirement: Recuperación idempotente de análisis
El sistema MUST garantizar que tareas duplicadas o la recuperación concurrente no vuelvan a procesar un análisis ya completado ni creen más de un despacho vigente por análisis.

#### Scenario: Entrega duplicada tras completar
- **WHEN** Celery entrega de nuevo el identificador de un análisis completado
- **THEN** Ramper no vuelve a solicitar una inferencia ni altera el resultado guardado
