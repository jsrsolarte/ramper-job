## ADDED Requirements

### Requirement: Reconciliar recomendaciones pendientes al reactivar una cuenta
El sistema SHALL actualizar durante la reconciliación de reactivación los seguimientos pendientes aplicando el umbral guardado solo en la primera decisión de un resultado vigente definitivo gestionable automáticamente y evaluando por separado el vencimiento.

#### Scenario: El análisis completado queda bajo el umbral guardado
- **WHEN** la cuenta se reactiva y una vacante sin intervención manual ni evaluación previa tiene un resultado definitivo vigente inferior al umbral guardado para su descubrimiento
- **THEN** el sistema la marca como descartada sin volver a analizarla

#### Scenario: La recomendación pendiente ya venció
- **WHEN** la cuenta se reactiva y una recomendación pendiente alcanzó el plazo configurado desde el primer hallazgo para una pendiente automática o desde la restauración para una pendiente restaurada
- **THEN** el sistema la marca como descartada y registra la transición durante la reconciliación

#### Scenario: La recomendación aún está vigente
- **WHEN** la cuenta se reactiva y un análisis completo alcanza el umbral guardado y la recomendación aún no venció
- **THEN** el sistema la conserva pendiente de decisión

#### Scenario: La persona ya avanzó o descartó el seguimiento
- **WHEN** la cuenta se reactiva y la persona ya aplicó, avanzó a proceso o entrevista, finalizó, archivó o descartó manualmente
- **THEN** la reconciliación conserva el estado vigente

### Requirement: Conservar decisiones y distinguir antigüedad de puntaje
El sistema SHALL separar la primera decisión por nota de la caducidad, respetando historial y acciones manuales.

#### Scenario: Provisional o umbral ya evaluado
- **WHEN** la nota es provisional, falta umbral histórico o ya se evaluó el descubrimiento
- **THEN** no aplica un descarte por nota ni altera la evidencia o el umbral

#### Scenario: Restauración reciente
- **WHEN** el hallazgo es antiguo y la persona restauró la recomendación dentro del plazo
- **THEN** la conserva hasta alcanzar el plazo propio de la restauración, aunque cambie el mínimo

#### Scenario: Decisión concurrente
- **WHEN** la persona aplica o archiva antes de adquirir el bloqueo
- **THEN** se vuelve a leer el seguimiento y se conserva la decisión
