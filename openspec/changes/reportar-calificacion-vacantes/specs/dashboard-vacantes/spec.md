# Spec Delta

## ADDED Requirements

### Requirement: Reportar una calificación desde la vacante
El dashboard SHALL ofrecer en los detalles de cada análisis propio una acción para reportar la puntuación o su explicación, incluyendo los análisis provisionales, y SHALL confirmar el envío sin alterar el seguimiento de la vacante.

#### Scenario: Abrir el formulario de reporte
- **WHEN** la persona selecciona la acción para reportar un análisis
- **THEN** puede elegir un motivo y añadir una explicación opcional sin salir del contexto de la vacante

#### Scenario: Reporte enviado
- **WHEN** el reporte se guarda correctamente
- **THEN** el dashboard confirma que fue recibido y muestra el estado del reporte existente

#### Scenario: Error al guardar
- **WHEN** el envío falla o la validación impide guardarlo
- **THEN** el dashboard informa del problema y conserva los datos introducidos para corregirlos o reintentar
