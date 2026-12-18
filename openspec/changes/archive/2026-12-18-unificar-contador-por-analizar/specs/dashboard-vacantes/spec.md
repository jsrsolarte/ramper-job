## ADDED Requirements

### Requirement: Excluir recalificaciones de la espera inicial
La cabecera y la lista SHALL excluir de «Por analizar» las vacantes con análisis ya completado para el mismo perfil.
#### Scenario: Recalificación en curso
- **WHEN** existe una evaluación completada y una posterior pendiente o fallida
- **THEN** ninguna pestaña cuenta la vacante como pendiente de primer análisis
- **AND** se conserva el historial.

### Requirement: Mantener coherencia en todas las pestañas
Cada pestaña SHALL usar los mismos totales por perfil para primeros análisis y los seis estados de seguimiento, antes del filtro de estrellas y la paginación.
#### Scenario: Navegación con filtros
- **WHEN** se cambia de estado, filtro o página sin modificar los datos
- **THEN** cada contador conserva el total de vacantes únicas visibles en su pestaña sin filtros
- **AND** no se cuentan archivadas, duplicados ni vacantes de otras personas.
