## ADDED Requirements

### Requirement: Reconciliar recalificaciones
La aplicación SHALL actualizar solo decisiones automáticas de puntuación al recalificar y preservar acciones manuales, archivadas y postulaciones.

#### Scenario: Recuperación por umbral
- **WHEN** una descartada automáticamente alcanza el mínimo
- **THEN** vuelve a recomendaciones sin duplicar el historial.
