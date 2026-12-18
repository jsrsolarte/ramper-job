## ADDED Requirements

### Requirement: Distinguir presentación y trabajo
El sistema SHALL excluir presentaciones corporativas de la evidencia laboral y conservar las funciones contiguas.
#### Scenario: Solo presentación
- **WHEN** no queda contenido laboral suficiente
- **THEN** se obtiene un resultado provisional sin IA.

### Requirement: Verificar conflictos entre fuentes
El sistema SHALL admitir formulaciones equivalentes si ambas fuentes prueban una incompatibilidad inequívoca.
#### Scenario: Nivel de inglés
- **WHEN** el mínimo obligatorio supera el nivel documentado y el modelo declara la contradicción
- **THEN** se deduce una vez con trazabilidad al perfil y a la oferta.

### Requirement: Recuperación tras un acierto
El sistema SHALL limitar la escalada de pausas a fallos consecutivos de calidad por ruta de puntuación.
#### Scenario: Fallos intermitentes
- **WHEN** un acierto separa dos fallos de puntuación
- **THEN** el segundo recibe la pausa inicial y se respetan las cuotas.
