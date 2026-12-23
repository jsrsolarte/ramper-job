# Tasks

## Antecedentes de 1.11.5

La recuperación y el descarte periódicos ya existen. Falta el disparo tras reactivación, el alcance por cuenta y la recuperación verificable del despacho. No depende del informe diario.

Verificar primero las partes ya cubiertas en operations/views.py, matching/recovery.py, dashboard/services.py y dashboard/tasks.py. Cerrar cada tarea con evidencia de todos sus casos.

## 1. Reconciliación al reactivar

- [x] 1.1 Añadir una tarea idempotente y acotada por cuenta para reconciliar los perfiles y sus vacantes.
- [x] 1.2 Despachar la tarea tras el commit de una transición de cuenta inactiva a activa, sin bloquear la reactivación ni llamar a OmniRoute en la petición.
- [x] 1.3 Registrar fallos de despacho y conteos agregados de análisis vencidos, análisis reencolados y recomendaciones descartadas, sin datos sensibles.

## 2. Vencimientos y estados

- [x] 2.1 Cerrar análisis incompletos vencidos y descartar su seguimiento pendiente; reencolar los análisis vigentes respetando leases, backoff, revisión, ubicación e idempotencia.
- [x] 2.2 Aplicar a resultados completos pendientes el umbral capturado al descubrir y el plazo vigente de descarte de recomendaciones, sin repetir el análisis.
- [x] 2.3 Preservar los estados avanzados, descartes manuales y vacantes compartidas; no borrar físicamente registros.

## 3. Verificación

- [x] 3.1 Añadir pruebas para cada plazo vencido y vigente, incluyendo reactivaciones repetidas y despacho fallido.
- [x] 3.2 Añadir pruebas que comprueben aislamiento por cuenta, conservación de estados avanzados y ausencia de llamadas duplicadas a OmniRoute.
- [x] 3.3 Verificar integración con las tareas periódicas y la recuperación posterior de lotes pendientes.

## 4. Pruebas de aceptación de la 1.12.0

- [x] 4.1 Implementar intención transaccional y recuperación periódica. Simular rollback, broker caído, doble entrega y dos activaciones separadas por una baja.
- [x] 4.2 Probar plazo justo antes, en y después del corte, restauración, umbral cero y cambiado, falta de descubrimiento, provisionales e históricos.
- [x] 4.3 Verificar paginación, revisión sustituida, reserva activa y acción manual concurrente. Comparar contadores de todas las vistas y comprobar cero inferencias para completados.
- [x] 4.4 Validar con datos sintéticos, documentar reversión y actualizar VERSION al implementar. No reactivar cuentas reales.

## Validación en staging

[Resultados y límites de la 1.12.0](../../../docs/validacion-staging-1.12.0.md). El paso a producción requiere autorización independiente.
