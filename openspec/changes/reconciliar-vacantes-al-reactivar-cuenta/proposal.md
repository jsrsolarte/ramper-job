# Proposal

## Why

La recuperación de análisis y el descarte de recomendaciones omiten cuentas inactivas. Cuando administración reactiva una cuenta, las vacantes vencidas pueden permanecer en estados pendientes hasta la siguiente tarea periódica, aunque su plazo ya haya transcurrido.

## What Changes

- Iniciar una reconciliación específica para la cuenta inmediatamente después de confirmar su reactivación.
- Cerrar los análisis incompletos cuyo plazo por perfil ya venció y reencolar los que aún sean vigentes.
- Clasificar solo resultados definitivos vigentes pendientes de su primera decisión automática usando el umbral guardado al descubrir la vacante y aplicar de inmediato el plazo de descarte de recomendaciones.
- Conservar estados que la persona ya avanzó y conservar trazabilidad mediante descartes lógicos, sin eliminar vacantes compartidas ni análisis completados.

## Capabilities

### Modified Capabilities
- `gestion-usuarios`: iniciar reconciliación de vacantes tras reactivar una cuenta.
- `recuperacion-trabajos-analisis`: aplicar vencimiento y recuperación al reactivar, sin esperar al ciclo periódico.
- `seguimiento-postulaciones`: actualizar de inmediato recomendaciones pendientes vencidas al reactivar.

## Impact

La reactivación confirma primero el cambio de acceso y después despacha un trabajo acotado por cuenta. El análisis de modelos y el procesamiento de vacantes se mantienen asíncronos. Las tareas periódicas siguen siendo una vía de recuperación si el despacho inmediato falla.

## Revisión de la 1.11.5 · P0

La recuperación y el descarte periódicos ya existen. Falta el disparo tras reactivación, el alcance por cuenta y la recuperación verificable del despacho. No depende del informe diario.

Referencias en operations/views.py, matching/recovery.py, dashboard/services.py y dashboard/tasks.py.
