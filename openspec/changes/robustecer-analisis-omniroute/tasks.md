# Tasks

## Alcance pendiente en 1.11.5

Existe telemetría HTTP y recuperación hasta vencimiento. Acotar cada operación y verificar atribución y Retry-After. No retirar el reintento durable ni habilitar rutas nuevas. Los ensayos internos del gateway requieren su propio repositorio.

Verificar primero las partes ya cubiertas en matching/client.py, matching/recovery.py y matching/tests/test_retry_until_expiry.py. Cerrar cada tarea con evidencia de todos sus casos.

## 1. Contrato de fallas y observabilidad

- [ ] 1.1 Acordar con OmniRoute categorías, `Retry-After`, request ID y campos correlacionados para modelo/proveedor/ruta efectiva.
- [ ] 1.2 Confirmar la versión y obtener el repositorio de aplicación OmniRoute para proponer cambios y pruebas propias del gateway.
- [ ] 1.3 Definir retención y consulta de métricas por etapa, modelo y ruta sin persistir prompts, CV, claves o mensajes sensibles.

## 2. Política de reintentos en Ramper

- [ ] 2.1 Proponer presupuesto máximo de intentos/tiempo y matriz de errores transitorios/permanentes con producto/operaciones.
- [ ] 2.2 Implementar política solo tras revisar esta propuesta; simular 429/502/503/timeouts, jitter, límites y `Retry-After` con reloj falso.
- [ ] 2.3 Probar finish_reason de longitud, ausencia de contenido, JSON incompleto/inválido y que ningún caso persiste puntuación parcial.
- [ ] 2.4 Probar expiración, retención, lote de recuperación, reencolado repetido, entrega duplicada y concurrencia con datos sintéticos.
- [ ] 2.5 Evaluar límites de salida por etapa con muestras sintéticas extensas y validar costo/contexto antes de modificar presupuestos.

## 3. Pruebas de OmniRoute (repositorio pendiente)

- [ ] 3.1 Crear pruebas de integración local con proveedores y transporte simulados para fallback, 429/5xx/timeouts y `Retry-After`.
- [ ] 3.2 Probar salida JSON estricta, respuestas vacías/truncadas y preservación de finish reason.
- [ ] 3.3 Probar que modelo, proveedor, ruta/fallback y request ID corresponden a cada respuesta y fallback.
- [ ] 3.4 Confirmar que todas las pruebas corren sin credenciales ni solicitudes a proveedores.

## 4. Revisión

- [ ] 4.1 Revisar conflictos y dependencias con cambios activos de análisis y observabilidad antes de implementar.
- [ ] 4.2 Actualizar `VERSION` según el cambio de comportamiento aprobado y ejecutar pruebas sintéticas focalizadas.
- [ ] 4.3 Mantener cualquier prueba/deployment de entorno detrás de autorización separada conforme al flujo de staging.
