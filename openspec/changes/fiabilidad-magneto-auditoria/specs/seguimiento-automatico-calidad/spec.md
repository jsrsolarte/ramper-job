## ADDED Requirements

### Requirement: Auditar entradas estables
El monitor SHALL mantener una referencia verificable a la ficha evaluada y detectar señales sin modificar las decisiones.

#### Scenario: Reconfirmación
- **WHEN** cambia una vacante después de calificar
- **THEN** usa la copia histórica verificada o mantiene la cautela para datos previos

#### Scenario: Contradicción o cruce
- **WHEN** se niega una competencia documentada o resultados equivalentes cruzan el umbral
- **THEN** presenta la señal para revisión administrativa sin dictamen automático
