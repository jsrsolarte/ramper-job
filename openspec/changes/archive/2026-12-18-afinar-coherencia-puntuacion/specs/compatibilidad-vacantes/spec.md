## ADDED Requirements

### Requirement: Coherencia de evidencia y máximos
El sistema SHALL evitar deducciones por ausencia declarada de evidencia y máximos ante brechas afirmativas de nivel sin cambiar pesos.
#### Scenario: Ausencia de certificado
- **WHEN** la justificación solo indica que el certificado no figura
- **THEN** se registra sin_evidencia sin deducir por contradicción.
#### Scenario: Alcance inferior
- **WHEN** hay una brecha de nivel afirmada aunque el cargo incluya mando y no se aceptó explícitamente ese nivel
- **THEN** se aplica como máximo cuatro sin elevar un límite previo.

### Requirement: Transporte compacto de evidencia
El sistema SHALL preservar las fuentes, identificadores y criterios de los hechos y medir el tamaño final para seleccionar la ruta.
#### Scenario: Exceso de tamaño
- **WHEN** la entrada compacta aún supera el límite de Groq
- **THEN** se elige otra ruta sin recortar citas.

### Requirement: Cita para una deducción
Al evaluar el perfil, el sistema SHALL comprobar que la incompatibilidad esté sustentada por una cita de la evidencia seleccionada.
#### Scenario: Evidencia ajena al requisito
- **WHEN** la incompatibilidad para una licencia se atribuye a una restricción horaria
- **THEN** se conserva la explicación para auditoría y no se aplica la deducción.
