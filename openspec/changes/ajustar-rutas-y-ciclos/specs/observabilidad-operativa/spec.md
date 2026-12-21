## ADDED Requirements
### Requirement: Distinguir resultados mixtos de fallos totales
El sistema MUST presentar un lote parcialmente exitoso como parcial, aunque todos los perfiles tengan alguna consulta con error.
#### Scenario: Consultas mixtas
- **WHEN** una bolsa responde a unas consultas y falla en otras
- **THEN** la advertencia informa del resultado parcial independientemente del orden de finalización
