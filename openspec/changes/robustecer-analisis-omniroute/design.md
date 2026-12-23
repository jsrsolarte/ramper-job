# Design: Robustecer análisis ante fallas de OmniRoute

## Context

Existe telemetría HTTP y recuperación hasta vencimiento. Acotar cada operación y verificar atribución y Retry-After. No retirar el reintento durable ni habilitar rutas nuevas. Los ensayos internos del gateway requieren su propio repositorio.

### Antecedentes previos a la 1.11.5

Ramper separa las llamadas HTTP de la validación JSON y guarda telemetría sin contenido del prompt. Las tareas Celery reintentan fallas del gateway cada 60 segundos y un reconciliador durable vuelve a despachar análisis antiguos con espera exponencial limitada a una hora. La retención de pendientes observada es de siete días. La respuesta truncada no se repara y se trata como error; la copia inicial usaba 2048 tokens por scoring y evidencia. Estas son características del código local, no una afirmación sobre la configuración desplegada.

La carpeta local `omniroute` no contiene código fuente, suite de pruebas ni contrato detallado de la implementación ejecutada. Contiene documentación y overlays históricos. Los tests de OmniRoute requieren su repositorio de aplicación o fixtures del contrato acordado; los tests de Ramper pueden simular sus respuestas.

## Goals / Non-Goals

### Goals

- Hacer finito y observable el costo temporal de los reintentos por análisis.
- Distinguir transporte, límite de proveedor, respuesta vacía, truncamiento, parseo y validación semántica.
- Identificar la ruta efectiva por petición con evidencia emitida por el gateway.
- Evitar duplicados al recuperar trabajos demorados o entregados más de una vez.

### Non-Goals

- Ejecutar inferencias reales, reencolar la cola actual o acceder de nuevo a producción.
- Cambiar límites, proveedores, alias, despliegues o recursos de OmniRoute.
- Aumentar tokens sin validar límites de contexto, costo y soporte de proveedores.

## Decisions

1. Diseñar una política de retry en Ramper con presupuesto total por análisis y categorías transitorias/permanentes; cubrirla con reloj y HTTP simulados. Los valores concretos deben acordarse tras revisar tasas, vencimiento y capacidad.
2. Mantener salidas truncadas y vacías como fallidas. No volver a enviar el mismo prompt sin cambiar presupuesto o estrategia; cualquier estrategia adaptativa debe identificar la etapa y preservar el esquema.
3. El contrato de telemetría deberá representar modelo solicitado, efectivo, proveedor y ruta/fallback por intento. Campos no confirmados quedan vacíos/desconocidos, nunca derivados de aliases.
4. Preservar leases, locks y estado terminal existentes; ampliar pruebas de concurrencia/recuperación antes de alterar la lógica.
5. Tests del lado OmniRoute se escriben junto a su implementación, usando proveedores falsos/transportes stub. Ramper mantiene tests de contrato con respuestas sintéticas, sin importar el código del gateway.

## Risks / Trade-offs

- Un límite estricto de reintentos puede dejar vacantes sin analizar antes de vencer; ofrecer estado visible y recuperación manual posterior requiere una decisión de producto.
- Incrementar tokens puede subir costos o exceder ventanas de contexto; medir por etapa y modelo efectivo antes de escoger valores.
- Algunos proveedores/gateways no reportan metadatos consistentes; la atribución será incompleta hasta acordar el contrato.
- Idempotencia de la cola no evita facturación duplicada si el worker pierde su lease durante una llamada larga; revisar timeout, lease y duración de llamada juntos.

## Open Questions

- ¿Cuál es el presupuesto máximo aceptable de intentos y tiempo por vacante/perfil?
- ¿OmniRoute puede retornar `Retry-After`, ID de request, ruta/fallback, modelo y proveedor de forma correlacionada?
- ¿Qué versión exacta del servicio estaba desplegada durante los eventos y dónde vive su repositorio de aplicación?
- ¿Se desea un estado terminal reintentable manualmente una vez agotado el presupuesto?
