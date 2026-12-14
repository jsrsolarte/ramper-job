## ADDED Requirements

### Requirement: Puntuación concisa con presupuesto de salida ampliado
El sistema SHALL solicitar hasta 4.096 tokens de salida en la puntuación de vacantes y SHALL instruir al modelo a sintetizar razones y brechas sin omitir los requisitos obligatorios ni el soporte necesario de criterios y deducciones.

#### Scenario: Puntuación con varios requisitos obligatorios
- **WHEN** se analiza una vacante con varios requisitos explícitos y obligatorios
- **THEN** la solicitud conserva la rúbrica y exige incluir cada requisito obligatorio con su estado y evidencia, incluso al pedir una respuesta concisa

#### Scenario: Otras etapas de IA
- **WHEN** se solicitan preselección de títulos, organización, extracción de evidencia o palabras clave
- **THEN** la ampliación de puntuación no modifica el presupuesto de salida de esas etapas

#### Scenario: Configuración histórica
- **WHEN** se activa la nueva instrucción de puntuación
- **THEN** el sistema conserva los resultados completados y versiona la configuración para los análisis siguientes
