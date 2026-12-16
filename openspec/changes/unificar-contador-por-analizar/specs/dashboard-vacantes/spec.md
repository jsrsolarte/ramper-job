## ADDED Requirements

### Requirement: Excluir recalificaciones de la espera inicial
La cabecera y la lista SHALL excluir de «Por analizar» las vacantes con análisis ya completado para el mismo perfil.
#### Scenario: Recalificación en curso
- **WHEN** existe una evaluación completada y una posterior pendiente o fallida
- **THEN** ninguna pestaña cuenta la vacante como pendiente de primer análisis
- **AND** se conserva el historial.
