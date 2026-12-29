## ADDED Requirements

### Requirement: Medir el filtro previo
El monitor SHALL separar exclusiones, pendientes y recuperaciones potenciales sin datos personales.

#### Scenario: Trabajo reanudado
- **WHEN** se procesan varios fragmentos de una consulta
- **THEN** consolida eventos por fuente al cierre y mantiene el informe idempotente
