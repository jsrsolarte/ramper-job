# Proposal: Robustecer análisis ante fallas de OmniRoute

## Why

### Antecedente de la propuesta original

El diagnóstico del 13 de diciembre de 2026 encontró respuestas truncadas por límite de salida, errores 429/502/503 y tareas de análisis que vuelven a intentar durante horas. Los aliases como `openrouter/free` no identifican por sí solos el modelo que respondió. La copia revisada entonces configuraba 2048 tokens para puntuación; esa configuración no acredita cuál era la efectiva en producción.

## What Changes

- Definir un comportamiento explícito para errores transitorios y permanentes, con reintentos acotados y espera que respete `Retry-After` cuando esté disponible.
- Evitar que una salida truncada o vacía se considere resultado válido y registrar su causa sin guardar prompts, CV ni secretos.
- Acordar un presupuesto de tokens suficiente por etapa o una estrategia de segmentación que no dependa de reintentos idénticos.
- Registrar modelo efectivo, proveedor y ruta/fallback por intento solo cuando OmniRoute los entregue de forma verificable; exponer «desconocido» cuando no haya evidencia.
- Mantener la recuperación durable idempotente, sin análisis completados duplicados ni tormentas de reencolado.

## Capabilities

### New Capabilities

### Modified Capabilities

- `compatibilidad-vacantes` y `recuperacion-trabajos-analisis`: resultados utilizables, clasificación de fallas y recuperación limitada.
- `observabilidad-operativa`: atribución verificable de modelo/ruta y métricas de reintentos.

## Impact

Ramper: `matching/client.py`, `matching/tasks.py`, `matching/recovery.py`, parámetros operativos, modelos/migraciones de telemetría y pruebas. OmniRoute: contrato API de errores, límites, fallback/routing y metadatos por respuesta. No cambiar configuración ni desplegar en ningún entorno dentro de esta propuesta.

## Prioridad y dependencias

Prioridad alta por el volumen de pendientes y reintentos. Acordar primero el contrato de errores y metadatos con OmniRoute; la política de Ramper debe degradar de forma segura si esos metadatos faltan. Revisar con cambios activos que afecten `compatibilidad-vacantes` y `recuperacion-trabajos-analisis` y `observabilidad-operativa` antes de implementar.

## Criterios de aceptación

- Salidas `finish_reason=length`, sin contenido, JSON inválido y errores HTTP conservan categorías diferenciadas; nunca producen un análisis parcial/completado.
- 429/502/503/timeouts reciben una política de reintento acotada, comprobable con reloj y transporte simulados; 4xx permanentes no se reintentan automáticamente.
- `Retry-After`, cuando válido, no se excede por abajo; el máximo local y el número total de intentos tienen límites configurables.
- Alias, modelo efectivo, proveedor, ruta/fallback y etapa se atribuyen por intento sin inferirlos del alias solicitado ni persistir datos sensibles.
- Entregas duplicadas y recuperación concurrente no repiten análisis ya completados ni producen más de un despacho vigente por análisis.
- Pruebas sintéticas no acceden a proveedores, credenciales, datos reales ni servicios productivos.

## Revisión de la 1.11.5 · P2

Existe telemetría HTTP y recuperación hasta vencimiento. Acotar cada operación y verificar atribución y Retry-After. No retirar el reintento durable ni habilitar rutas nuevas. Los ensayos internos del gateway requieren su propio repositorio.

Referencias en matching/client.py, matching/recovery.py y matching/tests/test_retry_until_expiry.py.
