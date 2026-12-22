## MODIFIED Requirements
### Requirement: Evitar entradas grandes en la ruta de capacidad limitada

Con el grupo activo, el sistema SHALL excluir la ruta principal directa \`groq/openai/gpt-oss-120b\` de la rotación de puntuación cuando el contenido de ambos mensajes supere 27 KiB en UTF-8. SHALL conservar toda la evidencia, los controles de admisión y el único respaldo disponible.

#### Scenario: Entrada de puntuación extensa
- **WHEN** los mensajes de puntuación suman 30 207 bytes
- **THEN** se elige otro principal disponible o el respaldo y no se consume una petición de prueba

#### Scenario: Entrada dentro del umbral
- **WHEN** los mensajes suman 27 648 bytes o menos
- **THEN** se conserva la rotación habitual
