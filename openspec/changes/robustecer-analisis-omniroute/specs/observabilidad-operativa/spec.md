# Observabilidad operativa

## ADDED Requirements

### Requirement: Atribución verificable de llamadas a modelos
El sistema MUST registrar por llamada el alias/modelo solicitado y, cuando el gateway lo confirme con metadatos correlacionados, el modelo efectivo, proveedor y ruta/fallback. MUST marcar como desconocido cualquier campo no verificable y MUST NOT inferir el modelo efectivo a partir del alias solicitado.

#### Scenario: Alias con metadatos concordantes
- **WHEN** los metadatos de cabecera y cuerpo identifican el mismo modelo efectivo
- **THEN** la telemetría registra el modelo, proveedor y ruta confirmados para ese intento

#### Scenario: Metadatos ausentes o discordantes
- **WHEN** el gateway omite o contradice la identidad del modelo/ruta
- **THEN** la telemetría mantiene esos campos desconocidos sin inventar atribución

### Requirement: Telemetría sin datos de entrada sensibles
Las métricas MUST NOT almacenar CV, prompts, descripciones privadas ni credenciales.

#### Scenario: Error con mensaje sensible del proveedor
- **WHEN** el gateway responde con un mensaje que contiene texto arbitrario
- **THEN** Ramper conserva solo una categoría segura y el código HTTP permitido
