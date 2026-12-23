## ADDED Requirements

### Requirement: Reconciliar análisis pendientes al reactivar una cuenta
El sistema SHALL reconciliar los análisis incompletos de los perfiles de una cuenta al reactivarla, respetando el vencimiento individual, la elegibilidad actual y la protección contra ejecuciones duplicadas.

#### Scenario: Un análisis pendiente venció durante la inactividad
- **WHEN** la cuenta se reactiva y un análisis sin resultado completado alcanzó los días configurados desde el primer hallazgo
- **THEN** el sistema detiene sus reintentos, lo cierra en estado técnico reemplazado con causa de vencimiento y descarta su seguimiento personal si todavía estaba pendiente, sin borrar la vacante compartida

#### Scenario: Un análisis pendiente todavía está vigente
- **WHEN** la cuenta se reactiva y un análisis sin resultado completado aún no alcanzó los días configurados desde el primer hallazgo
- **THEN** el sistema lo vuelve a encolar inmediatamente de acuerdo con las reglas de lease, backoff y elegibilidad vigentes

#### Scenario: La reconciliación se entrega más de una vez
- **WHEN** la tarea de reactivación se repite o una entrega de análisis se duplica
- **THEN** el sistema no inicia llamadas simultáneas ni altera un análisis que ya se completó

### Requirement: Limitar la recuperación por cuenta
El sistema SHALL seleccionar por cuenta antes de paginar y respetar revisión, reserva de ejecución, espera y ubicación.

#### Scenario: Vacante compartida
- **WHEN** otra cuenta comparte la oferta y el lote supera el límite
- **THEN** continúa desde el cursor solo para la cuenta reactivada y conserva los registros de la otra

#### Scenario: Reserva vigente
- **WHEN** hay una ejecución activa o una espera de recuperación vigente
- **THEN** no duplica el trabajo ni evade la espera
