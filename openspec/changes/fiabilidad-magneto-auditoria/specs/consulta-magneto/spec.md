## ADDED Requirements

### Requirement: Aislar errores de ubicación
El conector SHALL admitir Rionegro en Antioquia y registrar fase, ubicación y categoría sin texto de búsqueda.

#### Scenario: Fallo local o transitorio
- **WHEN** una ubicación falla y otra aporta tarjetas
- **THEN** conserva la parcial y permite recuperar sus fichas

#### Scenario: Bloqueo
- **WHEN** recibe 401, 403 o 429
- **THEN** detiene las peticiones de la unidad incluso si quedan lotes
