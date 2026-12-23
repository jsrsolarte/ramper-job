## ADDED Requirements


### Requirement: Fallas del proveedor no generan resultados parciales
El sistema MUST distinguir respuestas truncadas, vacías, JSON inválido, errores de transporte y fallas de validación. Una respuesta no completa o no válida MUST NOT crear ni conservar puntuación parcial como análisis completado.

#### Scenario: Respuesta truncada
- **WHEN** el gateway devuelve `finish_reason=length`
- **THEN** Ramper registra el intento como truncado y no guarda un resultado de análisis completado

#### Scenario: Respuesta sin contenido
- **WHEN** la respuesta exitosa carece de contenido utilizable
- **THEN** Ramper clasifica el intento como formato inválido y no acepta un resultado

### Requirement: Reintentos transitorios acotados
El sistema MUST aplicar por operación a fallas transitorias una política de reintentos con límites finitos de intentos y duración. Debe respetar `Retry-After` válido sin exceder un máximo configurado. Errores permanentes MUST NOT volver a enviarse automáticamente.

#### Scenario: Límite agotado
- **WHEN** una operación agota su presupuesto
- **THEN** se registra el fallo y termina esa operación sin otra llamada inmediata, manteniendo la recuperación de análisis elegibles hasta su vencimiento
