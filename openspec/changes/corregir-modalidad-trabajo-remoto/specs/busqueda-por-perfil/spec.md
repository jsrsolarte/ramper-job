# Spec Delta

## MODIFIED Requirements

### Requirement: Buscar en Magneto por preferencias efectivas
El sistema SHALL consultar Magneto con los términos y ubicaciones efectivos de cada grupo de búsqueda y procesar sus resultados por el flujo compartido.

#### Scenario: Perfiles con búsqueda equivalente
- **WHEN** varios perfiles tienen términos, ubicaciones y modalidad efectivos equivalentes
- **THEN** el sistema comparte la consulta a Magneto y evalúa cada resultado por separado para cada perfil elegible

#### Scenario: Primera página de resultados
- **WHEN** se consulta una combinación de término y ubicación
- **THEN** el sistema procesa como máximo la primera página de resultados de esa combinación

#### Scenario: Modalidad remota aceptada
- **WHEN** el grupo acepta vacantes remotas
- **THEN** el sistema incluye una consulta sin restricción de ciudad y aplica la elegibilidad por modalidad y zonas desde las que se permite trabajar, sin inferirlas del filtro de la consulta

#### Scenario: Publicación ya conocida
- **WHEN** una búsqueda devuelve una publicación de Magneto ya registrada
- **THEN** el sistema reutiliza o actualiza su registro conforme a la identidad existente sin alterar seguimientos de los perfiles

## ADDED Requirements

### Requirement: Separar consulta amplia y elegibilidad remota
Una consulta sin ciudad SHALL NOT demostrar que una vacante sea remota ni que permita trabajar desde una ubicación determinada. La elegibilidad SHALL depender de la información de la publicación y de cada perfil.

#### Scenario: Consulta amplia devuelve vacante presencial
- **WHEN** una consulta sin ciudad devuelve una vacante presencial
- **THEN** el sistema aplica las reglas de ubicación presencial y no la clasifica como remota por la consulta

#### Scenario: Consulta amplia devuelve remota sin cobertura
- **WHEN** una consulta sin ciudad devuelve una vacante remota sin información de zonas permitidas
- **THEN** el sistema no deduce que permite trabajar desde cualquier ubicación
