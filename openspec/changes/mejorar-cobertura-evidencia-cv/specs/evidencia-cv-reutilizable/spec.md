# Spec Delta

## ADDED Requirements

### Requirement: Procesar toda la evidencia extraíble del CV
El sistema SHALL dividir el texto completo de una revisión del CV en partes acotadas y conservar el contenido de tablas DOCX en el orden del documento. SHALL validar cada respuesta y persistir evidencia únicamente cuando todas las partes hayan sido leídas. Un límite que impida completar la lectura SHALL producir un error explícito, sin guardar evidencia parcial como completa.

#### Scenario: Revisión nueva
- **WHEN** una revisión nueva del perfil requiere extracción
- **THEN** el sistema procesa el texto completo y conserva una representación reutilizable vinculada a esa revisión

#### Scenario: Reutilizar extracción
- **WHEN** se solicita de nuevo una revisión ya procesada por la versión vigente del extractor
- **THEN** el sistema reutiliza la evidencia conservada sin volver a enviar el CV completo

#### Scenario: Cambiar CV
- **WHEN** la persona guarda una revisión nueva del CV
- **THEN** las próximas búsquedas usan evidencia de esa revisión y no la de una anterior

#### Scenario: CV supera el tamaño de una solicitud
- **WHEN** el texto extraído excede el tamaño de una petición al modelo
- **THEN** el sistema lo divide en partes que preservan el texto, procesa y valida cada parte y combina los hechos de la misma revisión

#### Scenario: Una parte no puede validarse
- **WHEN** una parte devuelve datos inválidos o truncados
- **THEN** el sistema no guarda una representación parcial como completa y conserva el trabajo para recuperación conforme al vencimiento vigente

#### Scenario: CV excede el límite verificable
- **WHEN** el documento excede el límite máximo de lectura admitido
- **THEN** el sistema informa que no pudo completar su lectura y no guarda evidencia como si cubriera el documento entero

#### Scenario: CV DOCX con tablas
- **WHEN** un DOCX contiene hechos laborales en párrafos y tablas
- **THEN** el texto de ambos tipos de contenido se incluye en la extracción manteniendo el orden del documento
