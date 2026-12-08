# Design

## Context

El cliente solicita esquema para puntuación y organización; otras etapas JSON y la reparación no lo solicitan de forma uniforme. En una revisión operativa `auto` seleccionó un modelo identificable en registros de OmniRoute, pero no se comprobó si esa identidad llega de forma correlacionable en cada respuesta HTTP. Los intentos de puntuación y organización ya se registran; otras llamadas necesitan cobertura equivalente.

## Goals / Non-Goals

**Goals:** homogeneizar contratos JSON; medir resultados por llamada y atribuir solo metadatos verificables; permitir comparación administrativa sin contenido sensible.

**Non-Goals:** cambiar rúbricas, escoger o bloquear automáticamente modelos, leer logs privados para atribuir por proximidad temporal, volver a procesar históricos o desplegar.

## Decisions

1. Inventariar todas las operaciones JSON y definir esquemas explícitos, incluida reparación con el esquema correspondiente. Conservar la alternativa única ante rechazo explícito de soporte tanto en la llamada inicial como en reparación; errores de red o autenticación no activan alternativa. Los validadores locales y la comprobación determinista de preservación siguen siendo obligatorios. La alternativa de aceptar cualquier contenido debilitaría la integridad.
2. Antes de implementar la atribución, comprobar con entradas sintéticas y sin almacenar contenido qué campos y cabeceras devuelve la versión real de OmniRoute para `auto`, incluidos fallback y errores. Guardar únicamente campos permitidos y normalizados con procedencia verificable; un alias o un log cercano no prueba la identidad del modelo. Si no hay identidad verificable, dejar desconocido y documentar la limitación, sin bloquear el resto del cambio ni introducir cambios en OmniRoute.
3. Registrar cada solicitud HTTP real con vínculo a la operación lógica, tipo inicial, compatibilidad o reparación, resultado y metadatos disponibles. Ampliar o complementar la medición existente para operaciones que no tengan un análisis u organización asociados; evitar contabilizar dos veces una llamada y conservar duración y tokens cuando estén disponibles. El resultado HTTP y la validación de formato son hechos distintos; el éxito de proveedor no implica respuesta válida.
4. Presentar agregados en administración con periodo, etapa, denominador y muestra desconocida. Mantener diferenciados errores de transporte, formato y validación y los intentos de reparación. Los campos históricos nulos permanecen desconocidos; nunca completar por suposiciones.
5. No guardar cuerpos, prompts, cabeceras completas ni datos personales. Limitar longitud y valores de metadatos y sanitizar categorías y motivo de finalización. Conservar controles administrativos existentes y seguir políticas de retención existentes; definir índices y migración compatibles con registros históricos.

## Risks / Trade-offs

- [Proveedor acepta pero ignora el esquema] → validar localmente y medir cumplimiento real.
- [OmniRoute devuelve solo el alias o no correlaciona modelos en fallos] → atribución desconocida y cobertura visible; evaluar integración adicional en una propuesta separada.
- [La reparación estructurada no conserva los valores] → rechazarla y mantener recuperación existente.
- [El número de eventos y costo aumenta] → registrar cada llamada una vez y medir volumen y duración; no introducir reintentos ilimitados.
- [Fallo de instrumentación] → no debe descartar resultados válidos ni impedir el procesamiento; registrar el fallo de forma segura.

## Migration Plan

Agregar campos o registros compatibles hacia atrás y validar con datos sintéticos y la ruta autorizada. Desplegar y observar únicamente mediante el flujo aprobado y con autorización para producción; no se presume staging disponible. Revertir código de forma compatible con la migración sin borrar métricas ni datos de usuarios. No alterar colas ni registros históricos.

## Open Questions

- ¿Qué campos de identidad y finalización devuelve la versión desplegada para llamadas exitosas, fallidas y con modelos alternativos? La ausencia se representa como desconocida.

## Estado de implementación local

- Cierre con evidencia de staging: la versión 1.5.1 se ejecutó con la imagen `dc2ceca240228124e3c7374e9c0f21049f8f7f47`. El perfil sintético completó la extracción al primer intento con 278 tokens, frente a cuatro truncamientos previos a 256. Entre las llamadas iniciales de puntuación con `auto` se registraron 74 válidas, una truncada y una inválida por rúbrica; las 75 llamadas de organización registradas fueron válidas. La muestra es pequeña y usa varios modelos; no demuestra que la mejora provenga exclusivamente del cambio de presupuesto ni garantiza ausencia de truncamientos.
- Se comprobó con datos ficticios la identidad y el proveedor de `auto` y de una ruta alternativa explícita; una respuesta HTTP 400 no aportó identidad verificable. La conmutación automática real entre proveedores no se forzó: la separación de modelos por intento se cubrió con pruebas simuladas. Los casos no verificables se registran como desconocidos.
- En la prueba de staging del 7 de diciembre, las cuatro llamadas de extracción de evidencia se cortaron exactamente a 256 tokens con `finish_reason=length`; Ramper no enviaba `max_tokens` y el proveedor seleccionado documenta 256 como valor predeterminado. Una solicitud sintética equivalente con `max_tokens=1024` devolvió 320 tokens, terminó con `stop` y pasó la validación local. Otra solicitud sintética de puntuación consumió los 1024 tokens y terminó con `length`. Para evitar el límite implícito, solicitar presupuestos explícitos por etapa y conservarlos en la alternativa y la reparación. Los presupuestos son límites, no garantías de que un proveedor los acepte o de que toda respuesta quepa en ellos.
- Inventario: puntuación (`validate_analysis`), organización (`validate_organization`), evidencia y palabras clave (`validate_profile_artifacts` y `validate_search_keywords`) y preselección de títulos (conservadora ante datos incompletos). Los intentos históricos `AICallAttempt` cubren puntuación y organización; `AIHTTPCall` instrumenta por separado las solicitudes HTTP nuevas, sin sumar ambas series.
- La solicitud inicial incluye una instrucción explícita de JSON y ejemplos de puntuación con los tipos correctos: número para `score` y texto para `status`. Si la sintaxis se recupera de forma determinista con las reglas ya usadas para verificar reparaciones, se corrige localmente sin otra llamada; los casos ambiguos no se aceptan por esa vía. Una respuesta marcada `finish_reason=length` se identifica como truncada y no se envía a reparación.
- El 6 de diciembre de 2026 se enviaron tres solicitudes sintéticas acotadas a la ruta `auto` existente, sin guardar prompts ni cuerpos: un esquema mínimo produjo un objeto JSON válido con `finish_reason=stop`; una solicitud ficticia con el esquema de puntuación produjo un objeto incompleto con `finish_reason=length`; y la variante con `max_tokens=2048` excedió el límite de espera de 75 segundos de la sonda. Son observaciones aisladas, no una tasa de éxito ni evidencia de que aumentar el límite resuelva el problema. No se modifica el límite de salida basándose en esa muestra.
- En la misma fecha, los conteos agregados de 24 horas mostraron predominio de `omniroute.ambiguous_content` y `omniroute.invalid_json` como resultado final de reparaciones. Esos registros históricos no permiten atribuir por sí solos la causa de la respuesta inicial ni su modelo efectivo.
- Una respuesta sintética de la instancia real, servida desde su caché, incluyó la misma identidad de modelo en `model` y `x-omniroute-model`, y el proveedor en `x-omniroute-provider`. Se registran exclusivamente valores normalizados cuando ambas identidades coinciden y difieren del alias solicitado; si faltan, discrepan o parecen inseguros, permanecen desconocidos. En una respuesta en caché la identidad corresponde al modelo que generó el resultado almacenado. No se guardan identificadores de conexión, sesión ni trazas del gateway. El motivo se limita a una lista de valores conocidos.
- Una solicitud sintética con formato deliberadamente inválido recibió HTTP 400 sin modelo ni proveedor verificables; en errores así se mantienen desconocidos. No se forzó un cambio de proveedor en la instalación real: las alternativas y sus identidades separadas se verificaron con respuestas simuladas.
- Las métricas usan una conexión PostgreSQL independiente a la misma base cuando existe una transacción de negocio exterior; la extracción de evidencia, además, difiere los eventos hasta salir de su propia transacción. Una prueba con transacción exterior revertida verifica que sobreviven tanto el evento como la validación. Un proceso terminado antes de registrar el evento no puede ofrecer esa garantía; un fallo de escritura no interrumpe el procesamiento.
- Se prepararon PostgreSQL 18 y Redis 7.4 aislados en archivos temporales: 482 pruebas Django y 25 pruebas de scripts pasaron; CI usa PostgreSQL 17 y la validación de CI para el commit sigue pendiente.
- El 6 de diciembre se observó infraestructura parcial de staging, pero Ramper Job no estaba desplegado ni validado allí. Los manifiestos históricos por sí solos no prueban un entorno operativo.
