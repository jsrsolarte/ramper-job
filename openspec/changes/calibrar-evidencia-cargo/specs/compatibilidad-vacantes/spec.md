## ADDED Requirements

### Requirement: Verificación del alcance del cargo
El sistema SHALL limitar a cuatro estrellas una ficha evaluable sin funciones verificables y a tres la ejecución individual o brecha afirmativa de nivel ante metas exclusivas de mando sin autoridad confirmada. Se conservarán límites inferiores.
#### Scenario: Reparto en requisitos
- **WHEN** los requisitos asignan entregas al mensajero y solo se busca mando logístico
- **THEN** el máximo es tres y se conserva la procedencia.
#### Scenario: Meta aceptada
- **WHEN** se busca explícitamente ese cargo
- **THEN** no se penaliza la experiencia adicional.

### Requirement: Recuperación de rutas de puntuación
El sistema SHALL distinguir un rechazo aislado de fallos repetidos sin ampliar los intentos.
#### Scenario: Salida inválida
- **WHEN** una ruta falla la validación por primera vez
- **THEN** la pausa de puntuación es breve y se permite como máximo un respaldo.
