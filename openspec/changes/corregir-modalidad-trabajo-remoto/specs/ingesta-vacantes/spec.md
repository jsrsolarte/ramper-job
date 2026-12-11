# Spec Delta

## ADDED Requirements

### Requirement: Conservar modalidad remota y cobertura por separado
El sistema SHALL conservar por separado la ubicación publicada de una vacante, su modalidad explícita y, cuando la fuente la informe, las ubicaciones desde las que se permite trabajar. SHALL registrar la procedencia de señales que provienen del listado y SHALL NOT interpretar la sede de la empresa ni la ciudad de consulta como una restricción para trabajo remoto.

#### Scenario: La tarjeta de Magneto indica remoto
- **WHEN** una tarjeta publica «Remoto» como ubicación
- **THEN** el sistema conserva esa señal como modalidad remota con procedencia de tarjeta y conserva aparte la sede si está disponible

#### Scenario: La ficha declara cobertura geográfica
- **WHEN** una fuente publica zonas permitidas para trabajar a distancia
- **THEN** el sistema guarda esas zonas como cobertura explícita sin mezclarlas con la sede de la empresa

#### Scenario: La ficha omite o contradice una señal
- **WHEN** falta la modalidad o hay señales incompatibles entre tarjeta y ficha
- **THEN** el sistema conserva los valores observados y no inventa una modalidad o cobertura confirmada

### Requirement: Clasificar elegibilidad geográfica sin inferir cobertura remota
El sistema SHALL clasificar una vacante como compatible, incompatible o con cobertura sin confirmar antes de crear o recuperar un análisis. Una vacante explícitamente remota SHALL ser elegible para perfiles que aceptan remoto cuando la cobertura no esté informada, y la interfaz SHALL advertir que la cobertura debe verificarse. Una restricción explícita incompatible SHALL excluirla.

#### Scenario: Vacante remota sin cobertura publicada
- **WHEN** el perfil acepta remoto y la publicación no indica desde dónde se puede trabajar
- **THEN** el sistema permite analizar y recomendar la oportunidad e informa que la cobertura geográfica no está confirmada

#### Scenario: Cobertura remota compatible o incompatible
- **WHEN** la publicación declara ubicaciones permitidas
- **THEN** el sistema compara esas ubicaciones con las del perfil y permite solo una coincidencia o una cobertura nacional explícita

#### Scenario: El perfil no acepta remoto
- **WHEN** la vacante es explícitamente remota y el perfil no acepta remoto
- **THEN** el sistema no crea ni recupera un análisis para esa combinación

#### Scenario: Modalidad híbrida o presencial
- **WHEN** la vacante es híbrida o presencial
- **THEN** el sistema comprueba las ubicaciones publicadas con las ubicaciones del perfil sin aplicar la regla de trabajo remoto
