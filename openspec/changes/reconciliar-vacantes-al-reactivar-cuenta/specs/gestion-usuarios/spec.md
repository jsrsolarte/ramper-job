## ADDED Requirements

### Requirement: Reconciliar vacantes después de reactivar una cuenta
El sistema SHALL iniciar una reconciliación de vacantes para los perfiles de la cuenta después de confirmar una transición de inactiva a activa.

#### Scenario: Administración reactiva una cuenta inactiva
- **WHEN** la persona administradora reactiva una cuenta que estaba inactiva
- **THEN** el sistema confirma el acceso y despacha una reconciliación asíncrona para sus perfiles sin esperar a la siguiente tarea periódica

#### Scenario: El despacho de reconciliación falla
- **WHEN** la cuenta ya quedó reactivada y el sistema no puede despachar la reconciliación inmediata
- **THEN** el acceso permanece activo, el fallo queda registrado de forma segura y las tareas periódicas pueden recuperar el trabajo

#### Scenario: Se guarda una cuenta ya activa
- **WHEN** una operación guarda una cuenta que ya estaba activa
- **THEN** el sistema no inicia otra reconciliación por esa operación

### Requirement: Recuperar el despacho confirmado
El sistema SHALL vincular cada intención durable a una activación confirmada y comprobar su vigencia antes de actuar.

#### Scenario: Transacción revertida
- **WHEN** la reactivación se revierte
- **THEN** no queda intención ni se publica tarea

#### Scenario: Interrupción del broker
- **WHEN** la publicación falla tras confirmar el acceso
- **THEN** el ciclo periódico recoge la intención y la completa una sola vez aunque llegue el mensaje original

#### Scenario: Desactivación posterior
- **WHEN** la cuenta vuelve a quedar inactiva o la activación ya fue sustituida
- **THEN** el consumidor abandona la intención obsoleta sin tocar vacantes
