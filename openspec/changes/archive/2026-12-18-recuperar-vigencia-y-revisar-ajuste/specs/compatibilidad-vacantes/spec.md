## ADDED Requirements
### Requirement: Recuperación selectiva y revisión del ajuste
El sistema SHALL recuperar solo fichas vigentes incompletas y señalar la incertidumbre sin cambiar pesos.
#### Scenario: Mejora de ficha provisional
- **WHEN** el detalle público de la misma vacante aporta contenido suficiente
- **THEN** conservar la tarjeta y el historial y encolar una nueva evaluación
#### Scenario: Información insuficiente
- **WHEN** la fuente no aporta evidencia nueva o cambia de vacante
- **THEN** no reemplazar el contenido ni gastar una evaluación
#### Scenario: Alcance incierto
- **WHEN** un puesto individual puntúa alto para metas de mando sin autoridad verificable
- **THEN** indicar que se debe revisar la responsabilidad
