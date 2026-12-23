# Design

## Context

La vista administrativa de reactivación cambia `is_active` y reinicia la actividad de la cuenta, pero no inicia una reconciliación. `reconcile_pending_analyses` busca solo perfiles de cuentas activas y aplica el vencimiento desde el primer hallazgo. `discard_stale_recommendations` también omite dueños inactivos y descarta recomendaciones según el plazo operativo, cuyo valor inicial es de siete días.

## Goals / Non-Goals

**Goals:**
- Aplicar al reactivar los plazos que transcurrieron mientras la cuenta estaba inactiva.
- Reencolar análisis incompletos que aún estén vigentes y cerrar los que vencieron.
- Llevar recomendaciones completadas al estado que corresponda sin cambiar decisiones humanas.
- Mantener la operación idempotente y limitarla a perfiles de la cuenta reactivada.

**Non-Goals:**
- Ejecutar llamadas a OmniRoute dentro de la petición administrativa.
- Volver a analizar vacantes que ya tienen un resultado completo.
- Borrar físicamente vacantes, análisis o seguimientos.
- Cambiar los plazos administrativos ni reiniciar la antigüedad de las vacantes.

## Decisions

### La reactivación despacha una reconciliación por cuenta

Después de confirmar la transición de inactiva a activa, el sistema publicará una tarea asíncrona por cuenta mediante `transaction.on_commit`. La tarea procesará únicamente los perfiles de esa cuenta. Una activación repetida no debe duplicar ejecuciones ni resetear la fecha original de descubrimiento o la fecha de entrada al estado pendiente.

El cambio de acceso no dependerá de que Celery esté disponible. Si el despacho falla después del commit, la cuenta permanecerá activa, el fallo quedará registrado sin datos personales y la reconciliación periódica podrá recuperar el trabajo.

### Los análisis incompletos respetan su fecha original de vencimiento

La reconciliación usará el vencimiento ya definido desde `first_found_at` y los días operativos vigentes. Un análisis pendiente o fallido que ya venció dejará de reintentarse y se cerrará en estado técnico reemplazado con causa de vencimiento; su seguimiento personal se marcará como descartado cuando todavía esté pendiente. Si aún está vigente, se volverá a encolar aplicando las protecciones existentes de lease, backoff, revisión, ubicación y deduplicación.

### Los análisis completos se clasifican sin volver a llamar al modelo

Solo para resultados vigentes definitivos aún sin primera decisión automática, con seguimiento implícito o gestionado automáticamente y pendiente, se respetará el umbral capturado al descubrir la vacante. Un puntaje inferior se descarta; un puntaje igual o superior permanece como recomendación mientras no venza su plazo. Una recomendación pendiente que ya alcanzó el plazo configurado se descarta durante esta misma reconciliación. No se recalcula el puntaje ni se usa retroactivamente el umbral actual del perfil.

Seguimientos aplicados, en proceso, en entrevista, finalizados o descartados manualmente no se modifican. Los descartes se registran como transiciones de seguimiento para que la vacante salga de recomendaciones y conserve su historial; no se elimina la fila ni la vacante compartida.

### El reconciliador es idempotente y acotado

Cada rama vuelve a comprobar el estado bajo transacción antes de cambiarlo. La tarea puede repetirse después de un despacho ambiguo sin duplicar llamadas al modelo, descartar una recomendación dos veces ni sobrescribir un estado avanzado. El resultado registra conteos agregados por tipo de acción y no contiene CV, prompts ni respuestas del modelo.

## Risks / Trade-offs

- [Una cuenta puede reactivarse con muchas vacantes acumuladas] → Procesar por lotes con límites existentes y continuar por medio del reconciliador hasta completar la cuenta.
- [Celery puede no aceptar la tarea inmediata] → Mantener activa la cuenta, registrar el error y conservar la recuperación periódica como respaldo.
- [Un cambio de estado humano puede competir con la reconciliación] → Bloquear y volver a leer cada seguimiento antes de la transición; preservar todo estado que ya no sea pendiente.

## Migration Plan

1. Añadir una tarea por cuenta que reutilice las reglas vigentes de vencimiento, recuperación y descarte.
2. Despachar la tarea después del commit de una reactivación real, no al guardar una cuenta que ya estaba activa.
3. Verificar vencimientos, reencolado, idempotencia, aislamiento por cuenta y conservación de estados avanzados.
4. Para revertir, retirar el despacho al reactivar; las tareas periódicas existentes continúan operando y los datos procesados permanecen intactos.

## Integración con la 1.11.5

La transacción de administración registra una intención durable por cuenta y transición. Después del commit se encola su identificador. La recuperación periódica recoge intenciones sin completar, incluso cuando el broker estaba caído. Consumir lotes con cursor estable y generación de activación. Invalidar una intención antigua si se desactiva la cuenta o cambia la generación. Un rollback no deja intención. La migración es aditiva y no crea trabajos para cuentas ya activas.

Reutilizar la selección y los bloqueos de matching/recovery.py con filtro por cuenta aplicado antes del límite. Separar expiración de reencolado. Respetar revisión, configuración, elegibilidad geográfica, actividad, exclusión de completados, reserva de ejecución y espera entre intentos. Confirmar el estado de la cuenta y del perfil en cada lote. La tarea solo agenda el trabajo normal permitido.

Compartir la política de dashboard/services.py y dashboard/tasks.py. Una reactivación no constituye una recalificación. Si auto_discard_evaluated_at existe, no volver a aplicar un umbral. Excluir provisionales del descarte por nota y conservar decision_threshold. Si falta un descubrimiento histórico, omitir la clasificación por nota y registrar el caso, sin fabricar un umbral. Para antigüedad usar first_found_at en seguimientos implícitos o automáticos y state_changed_at en restauraciones expresas. Conservar el respaldo temporal de la tarea periódica cuando falta el hallazgo. Al alcanzar el plazo exacto aplicar una única transición lógica. Una restauración manual inicia su propio plazo y nunca se descarta por el puntaje original.

Verificar en staging aislado dos cuentas sintéticas que compartan vacante. Comparar estados, transiciones, llamadas y contadores antes y después de duplicar la entrega. Para revertir detener el despacho y el consumo de intenciones, conservando registros e historial.
