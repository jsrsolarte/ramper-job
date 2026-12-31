## ADDED Requirements
### Requirement: Recuperación geográfica por perfil
El sistema SHALL contrastar título, búsqueda y ubicación, proteger decisiones por perfil y simular el consumo sin despachar tareas.
#### Scenario: Ciudad contradictoria
- **WHEN** el título o el lugar de trabajo contradice la URL
- **THEN** la publicación queda pendiente de verificación
#### Scenario: Origen histórico
- **WHEN** faltan vínculos directos con la búsqueda
- **THEN** se distingue la atribución inferida de la comprobada y se apartan los casos ambiguos
#### Scenario: Vacante compartida
- **WHEN** un perfil ya tiene historial y otro cumple los requisitos
- **THEN** solo el segundo puede recuperar esa vacante
#### Scenario: Presupuesto previo
- **WHEN** se simula la recuperación
- **THEN** se informa por revisión la carga, solicitudes por proveedor y duración estimada indicando si faltan muestras
