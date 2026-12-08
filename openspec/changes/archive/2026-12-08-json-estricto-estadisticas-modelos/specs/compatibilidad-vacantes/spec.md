# Spec Delta

## ADDED Requirements

### Requirement: Solicitar JSON estricto en todas las llamadas que esperan JSON
El sistema SHALL solicitar salida mediante JSON Schema estricto adecuado a la operación en toda llamada a OmniRoute cuyo resultado esperado sea un objeto JSON, incluidas puntuación, organización, evidencia, palabras clave, preselección de títulos y reparación. SHALL conservar las validaciones locales y las garantías existentes de integridad de la reparación.

#### Scenario: Solicitud inicial de una etapa JSON
- **WHEN** una etapa solicita un objeto JSON al modelo
- **THEN** la solicitud incluye el esquema estricto de esa etapa y el resultado se valida localmente antes de utilizarlo

#### Scenario: Reparación de JSON
- **WHEN** se realiza una reparación de formato permitida
- **THEN** la solicitud de reparación también pide el esquema estricto aplicable y solo se acepta el resultado si conserva los valores originales de forma demostrable

#### Scenario: Ruta incompatible
- **WHEN** la ruta rechaza explícitamente el formato estructurado por incompatibilidad
- **THEN** se permite como máximo una alternativa sin formato estructurado por llamada y se aplican las mismas validaciones locales

#### Scenario: Error no relacionado con compatibilidad
- **WHEN** se produce un timeout, error de autenticación u otro fallo que no demuestra incompatibilidad del formato
- **THEN** no se activa la alternativa por incompatibilidad y se aplica la política de error y recuperación vigente
