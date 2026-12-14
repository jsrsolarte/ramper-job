# Spec Delta

## ADDED Requirements

### Requirement: Explicar afinidad del cargo y límites de la ficha
El dashboard SHALL presentar las estrellas como resultado principal y acompañarlas con una explicación breve y concreta de los factores que determinaron la puntuación. La explicación SHALL permitir distinguir la afinidad del cargo y nivel buscados de la evidencia de cumplimiento de requisitos, sin exigir una etiqueta visual adicional de afinidad. SHALL comunicar cuándo una puntuación de 3 estrellas es provisional por información esencial insuficiente o contradictoria.

#### Scenario: Resultado concluyente con explicación breve
- **WHEN** el análisis tiene una puntuación concluyente
- **THEN** la persona ve las estrellas como resultado principal y una explicación breve, sustentada en la oferta y el perfil, de los factores que más influyeron en la puntuación

#### Scenario: Puesto de nivel distinto al buscado
- **WHEN** el análisis identifica una diferencia sustentada entre el nivel de la oferta y el buscado
- **THEN** la explicación breve comunica esa diferencia y su fundamento junto a las estrellas, sin sustituirlas por una etiqueta

#### Scenario: Información esencial insuficiente
- **WHEN** la ficha carece de datos esenciales para puntuar con confianza
- **THEN** el dashboard muestra 3 estrellas provisionales y explica brevemente qué información falta o no es clara

#### Scenario: Resultado histórico
- **WHEN** la persona consulta un análisis completado con una rúbrica anterior
- **THEN** el dashboard conserva su puntuación y desglose originales y no lo presenta como recalculado con la nueva rúbrica
