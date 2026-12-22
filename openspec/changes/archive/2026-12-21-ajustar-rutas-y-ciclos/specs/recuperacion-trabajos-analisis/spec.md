## ADDED Requirements
### Requirement: Seleccionar por tamaño y privacidad
El sistema MUST medir los mensajes completos para Groq sin cortar evidencia, respetar las pausas por cuota y excluir la ruta gratuita de Nemotron de etapas con datos de perfil.
#### Scenario: Ruta no disponible
- **WHEN** una ruta OpenRouter devuelve 404
- **THEN** el sistema pausa la ruta, conserva la causa diferenciada de 429 y permite el respaldo
