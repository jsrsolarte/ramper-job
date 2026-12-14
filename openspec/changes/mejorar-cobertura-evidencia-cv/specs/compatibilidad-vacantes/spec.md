# Spec Delta

## ADDED Requirements

### Requirement: No inferir ausencia desde cobertura insuficiente
El sistema SHALL distinguir falta de evidencia disponible de cobertura técnica insuficiente y SHALL NOT afirmar ausencia ni aplicar descarte por puntuación basado en esa insuficiencia.

#### Scenario: Cobertura insuficiente para un requisito crítico
- **WHEN** no hay evidencia de un requisito obligatorio y la extracción o revisión necesaria está incompleta
- **THEN** el análisis permanece pendiente de recuperación y no se descarta automáticamente por ese requisito

#### Scenario: Vencimiento de análisis con cobertura insuficiente
- **WHEN** un análisis sin resultado vence conforme al plazo ordinario de recuperación
- **THEN** el sistema aplica la política vigente de vencimiento para ese perfil sin atribuir el descarte a una incompatibilidad o puntuación del CV

#### Scenario: Cobertura disponible sin soporte
- **WHEN** se ha revisado la evidencia disponible con cobertura suficiente y no hay respaldo para un requisito
- **THEN** el análisis puede comunicar «sin evidencia» sin afirmar que la persona carece de la capacidad
