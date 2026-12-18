## ADDED Requirements
### Requirement: Comprobar trabajo individual y competencias transferibles
El sistema SHALL limitar a 2,5 estrellas el trabajo individual demostrado para metas exclusivamente de mando y preservar máximos inferiores. SHALL señalar coincidencias literales relevantes en notas bajas sin inventar experiencia ni sumar puntos.
#### Scenario: Trabajo operativo
- **WHEN** hay una tarea concreta y ejecución individual explícita, sin evidencia de autoridad ni alternativa pertinente aceptada
- **THEN** se muestra el límite si modifica la puntuación y se conserva el desglose
#### Scenario: Autoridad desconocida
- **WHEN** solo falta la mención de equipo o existe una alternativa individual aceptada
- **THEN** el máximo nuevo no se aplica
#### Scenario: Posible falso negativo
- **WHEN** una evaluación de hasta media estrella no acredita funciones y la tarea comparte una herramienta con la evidencia literal del perfil
- **THEN** se señala la coincidencia para revisión sin acreditar requisitos por semejanza
