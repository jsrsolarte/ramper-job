## ADDED Requirements

### Requirement: Consultar Salud y calidad en administración
El sistema SHALL restringir a administración la vista diaria y semanal y mostrar periodo, cobertura, procedencia y vigencia.

#### Scenario: Comparación semanal
- **WHEN** hay distintas versiones, rúbricas o tamaños de muestra
- **THEN** separa grupos desconocidos, recalcula percentiles individuales y muestra denominadores

#### Scenario: Acceso directo
- **WHEN** un usuario sin permiso solicita el informe o una muestra
- **THEN** deniega acceso sin revelar datos ni identificadores

#### Scenario: Cierre fallido
- **WHEN** no se puede publicar el nuevo corte
- **THEN** muestra el último válido con aviso de antigüedad sin sustituir los datos por ceros
