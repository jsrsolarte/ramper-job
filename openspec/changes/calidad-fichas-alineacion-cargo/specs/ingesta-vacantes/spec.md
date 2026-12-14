# Spec Delta

## ADDED Requirements

### Requirement: Extraer información laboral delimitada por fuente
El sistema SHALL definir para El Empleo, Computrabajo y Magneto una extracción específica que identifique datos de la publicación laboral y su procedencia, incluyendo cuando estén disponibles título, empresa, funciones, requisitos, condiciones, ubicación y modalidad. SHALL NOT tratar como requisitos o ubicación las reseñas de empleados, puntuaciones de empresa, navegación, publicidad u otros contenidos ajenos a la oferta.

#### Scenario: La página mezcla oferta y reseñas
- **WHEN** una ficha de Computrabajo contiene requisitos junto a reseñas y valoraciones de la empresa
- **THEN** la ficha normalizada conserva los requisitos atribuibles a la oferta y excluye reseñas, calificaciones y comentarios de la lista de requisitos y de ubicación

#### Scenario: Cada bolsa utiliza una estructura diferente
- **WHEN** el sistema procesa una ficha de El Empleo, Computrabajo o Magneto
- **THEN** aplica las reglas correspondientes a esa fuente y conserva el origen de los datos extraídos, sin atribuir contenido ajeno a la oferta

#### Scenario: Información no identificable
- **WHEN** no puede identificarse de forma confiable una descripción, ubicación o modalidad
- **THEN** el campo queda como desconocido o no confirmado, sin inventar su valor a partir de texto ajeno

### Requirement: Declarar calidad y conflictos de la ficha
El sistema SHALL identificar ausencia, contradicción, truncamiento y procedencia de información necesaria para analizar una ficha; SHALL conservar las señales relevantes con acceso apropiado y no presentar como confirmado un valor contradictorio o no respaldado.

#### Scenario: Modalidad y ubicación contradictorias o insuficientes
- **WHEN** las señales extraídas sobre modalidad o alcance geográfico son contradictorias o insuficientes
- **THEN** la ficha señala la incertidumbre y aplica la política vigente de elegibilidad y modalidad sin inventar una ubicación o cobertura

#### Scenario: Descripción y funciones insuficientes
- **WHEN** faltan funciones o requisitos necesarios para valorar el cargo
- **THEN** la ficha registra la insuficiencia y la comunica al análisis sin sustituirla por reseñas u otro contenido ajeno
