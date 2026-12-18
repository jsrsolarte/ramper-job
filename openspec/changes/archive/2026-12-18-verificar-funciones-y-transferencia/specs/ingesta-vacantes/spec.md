## ADDED Requirements
### Requirement: Recuperar el contenido laboral de El Empleo
La ingesta SHALL contrastar las secciones visibles con datos JobPosting atribuibles a la ficha y conservar el origen del contenido recuperado.
#### Scenario: Bloque vacío o publicitario
- **WHEN** existe una descripción estructurada suficiente atribuible a la misma publicación
- **THEN** se utiliza el texto laboral sin HTML y se registra su procedencia
#### Scenario: Varias ofertas
- **WHEN** no se puede identificar una única ficha estructurada
- **THEN** no se mezclan datos de otras vacantes
