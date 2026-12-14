# Spec Delta

## MODIFIED Requirements

### Requirement: Definir ubicaciones y trabajo remoto
El sistema SHALL permitir registrar varias ubicaciones de interés y si el aspirante acepta vacantes remotas. La preferencia remota expresa una modalidad de trabajo y SHALL NOT representar la distancia a la vacante.

#### Scenario: Buscar en varias ubicaciones
- **WHEN** el perfil incluye varias ubicaciones
- **THEN** el sistema las considera en las búsquedas y el análisis de compatibilidad

#### Scenario: Aceptar trabajo remoto
- **WHEN** el aspirante activa la preferencia de trabajo remoto
- **THEN** el sistema puede considerar vacantes explícitamente remotas, sujetas a la elegibilidad desde las ubicaciones del perfil

#### Scenario: No aceptar trabajo remoto
- **WHEN** el aspirante no acepta trabajo remoto y la vacante no coincide con sus ubicaciones
- **THEN** el sistema no crea un análisis para esa combinación ni presenta la vacante como recomendación

#### Scenario: Sede diferente y ubicación de trabajo permitida
- **WHEN** una vacante remota tiene sede en otra ciudad pero permite trabajar desde una ubicación del perfil que acepta remoto
- **THEN** la diferencia de sede por sí sola no excluye la vacante
