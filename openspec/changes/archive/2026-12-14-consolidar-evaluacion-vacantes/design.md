# Design

## Context

El contrato de referencia es la [spec consolidada](specs/compatibilidad-vacantes/spec.md). Describe la imagen [7c3a943](https://github.com/jsrsolarte/ramper-job/commit/7c3a9438f8ce856d7ee39446683fca239a7304fc) probada en staging. La versión de aplicación, el SHA de imagen, la revisión de Flux, el identificador de configuración en base de datos y las versiones de rúbrica, prompt y extractores identifican cosas distintas.

| Versión | Cambio observado | Referencia de código |
|---|---|---|
| 1.7.0 | Ficha laboral, calidad, resultado provisional y reportes | `45881e9` |
| 1.7.1 | Prompt de CV más corto y presupuesto de 4096 tokens | `e1717c3` |
| 1.7.2 | Referencias a fragmentos del CV y métricas de razonamiento | `86cef4c` |
| 1.8.0 | Escala única, migraciones y preferencias de nivel con citas | `4b8ea92` a `9490fa8` |
| 1.8.1 | Cupos, pausas, recuperación de CV y rutas por etapa | `59dc634` |
| 1.9.0 | Selección de una ruta y respaldo único con validación de negocio | `f8d8b9a`, imagen `cbf46ac` |
| 1.9.1 a 1.9.3 | Exclusión selectiva de Cloudflare y metas explícitas, incluidos cargos junior | `ea018d2`, `f7ce3b0`, `309e843` |
| 1.10.0 | Prompt 13, máximos por requisitos y autoridad, desglose visible | `7c3a943` |

## Goals / Non-Goals

El objetivo es que el resultado refleje lo que busca la persona y lo acreditado en ambas fuentes. La publicación, el modelo y el cálculo de la aplicación aportan evidencia distinta. Quedan fuera la selección automatizada de candidatos por un empleador, el cambio de pesos, una segunda opinión permanente, la modificación global de OmniRoute y la publicación en producción.

## Decisions

### 1. Separar la información insuficiente del perfil incompatible

`jobs/quality.py` construye una ficha versionada con campos permitidos, procedencia, conflictos, truncamientos y huella del contenido. Incluye datos laborales relevantes como título, descripción, funciones, requisitos, educación, experiencia y condiciones. Los campos de detalle tienen preferencia si están disponibles. `matching/tasks.py` comprueba la suficiencia antes de llamar al extractor del perfil. El mínimo de 80 es la suma de longitudes de funciones y requisitos después de limpiar el texto, no el tamaño del HTML ni del anuncio completo. Las 3 estrellas provisionales no son un rechazo del perfil.

### 2. Reconstruir la evidencia a partir del documento

`profiles/extract.py` admite texto de PDF y DOCX, incluidas tablas de DOCX. El límite verificable es de 100 000 caracteres. Se rechazan las fuentes vacías, ilegibles o fuera de límite. El código no realiza OCR.

`matching/evidence.py` divide por bloques de hasta 3200 caracteres y fragmentos de hasta 320, filtra señales de contacto y numera hasta 24 fragmentos por solicitud. Admite hasta 64 grupos iniciales y 240 hechos únicos. El modelo devuelve una categoría y un `source_id` por hecho, más hasta cinco términos. El servidor verifica los índices, reconstruye extractos literales y conserva la huella SHA-256 del texto. La cobertura tiene límites explícitos y el modelo puede omitir hechos aun con JSON válido.

La transacción bloquea la revisión y reutiliza `ProfileEvidence` por revisión y versión del extractor. `ProfileSearchTerms` depende además de la configuración. Las partes validadas se consolidan al final. Tras un fallo sin evidencia guardada, el siguiente ciclo parte del principio. Las métricas HTTP diferidas sobreviven a la reversión del trabajo. El modo anterior admite subdividir una vez una parte truncada. Un respaldo agotado en el grupo acotado impide subdividir para eludir el límite.

### 3. Elegir y verificar las rutas en Ramper Job

La aplicación conoce las referencias válidas del CV, las metas y los estados de rúbrica. Por ello `matching/client.py` decide si una respuesta es utilizable, incluso ante HTTP 200. Una reparación local inequívoca es posible. El respaldo recibe la entrada original. No se hace una segunda evaluación para desempatar respuestas válidas.

| Ruta directa de staging | CV y puntuación | Organización |
|---|---|---|
| `groq/openai/gpt-oss-120b` | Principal | Principal |
| `agy/gemini-3-flash` | Principal | Principal |
| `cf/@cf/mistral/mistral-7b-instruct-v0.2-lora` | Excluida | Principal |
| `openrouter/nvidia/nemotron-3-ultra-550b-a55b:free` | Principal | Principal |
| `cx/gpt-6.1-terra` | Respaldo | Respaldo |

El [overlay de staging](../../../../deploy/overlays/staging/kustomization.yaml) configura `OMNIROUTE_PRIMARY_POOL` y `OMNIROUTE_BACKUP_MODEL`. Ambos deben configurarse juntos. Sin ellos opera la selección anterior por etapa o `OMNIROUTE_MODEL`. Una ruta opaca como `auto` puede elegir proveedores internamente y no garantiza las exclusiones. El orden rota por etapa con Redis y omite rutas en pausa. Sin los controles de Redis se selecciona al azar. No hay sondeo de saldo en tiempo real. Las exclusiones de Cloudflare corresponden a `scoring` y `profile_evidence`.

| Etapa | Máximo de salida solicitado | Esfuerzo mínimo solicitado |
|---|---:|---|
| Evidencia del CV | 4096 | Sí |
| Puntuación | 4096 | Sí |
| Organización | 2048 | Sí |
| Términos | 512 | No |
| Preselección de títulos | 2048 | No |

El valor solicitado no garantiza texto útil. El razonamiento puede consumir la salida entera. Las cifras de distintos proveedores, operaciones o versiones no permiten inferir un único límite efectivo. No sumar otra vez los tokens de razonamiento a una salida que ya los incluye.

### 4. Controlar fallos y presión sobre las cuotas

`matching/gateway.py` comparte por Redis dos cupos predeterminados entre procesos. Las reservas caducan tras el timeout configurado más 60 segundos. Redis debe estar aislado por entorno. Si los controles están habilitados y Redis falla, se aplaza la admisión. Una denegación local no cuenta como llamada HTTP. Los modelos pueden hacer reintentos internos que Ramper no observa.

| Resultado | Tratamiento de la ruta principal |
|---|---|
| `length` | Truncamiento, incluso con contenido vacío. No guardar una respuesta parcial. |
| JSON, estructura o referencias inválidas | Distinguir formato de validación de negocio. Pausa de calidad de 300 s por ruta y etapa si se activa el respaldo. |
| HTTP 429 | Cuota o límite de solicitudes. Pausa base de 120 s. |
| HTTP 502 | Error de pasarela. Pausa base de 30 s. |
| HTTP 503 o 504 | Servicio no disponible o tiempo agotado en pasarela. Pausa base de 60 s. |
| Timeout del cliente | Sin respuesta completa en el plazo. Pausa base de 45 s. |
| Conexión fallida o modelo incompatible | Pausa base de 30 o 900 s respectivamente. |
| HTTP 401 o 403, falta de cupo o configuración incorrecta | No gastar el respaldo en esa condición. |

Para errores con pausa de transporte se usa el mayor valor entre la pausa base y `Retry-After` válido, con hasta 24 horas para este encabezado. En los reintentos admisibles Celery aplica espera creciente con variación. Las extracciones fallidas de la misma revisión y versión esperan 5, 10, 20, 40 y luego 60 minutos, o más si lo exige la ruta. La falta momentánea de cupo, una ruta ya en pausa o un fallo del control no incrementan esa cuenta. `matching/recovery.py` comprueba vencimiento y no despacha de nuevo la revisión pausada. Una nueva revisión tiene otra clave.

`AIHTTPCall` registra intentos reales. Agrupar por `operation_id` y separar `kind`, etapa, modelo solicitado y efectivo, proveedor, presupuesto, entrada, salida, razonamiento, duración, `finish_reason`, resultado HTTP, validación y categoría. Solo se atribuye el modelo efectivo con metadatos concordantes y verificables. No confundir una operación válida con una fila persistida ni mezclar estos conteos con `AICallAttempt`.

### 5. Calcular y explicar una sola nota

`matching/services.py` versiona la configuración y conserva los parámetros de la rúbrica vigente. Los identificadores 2, 4, 6, 7 y 8 observados en pruebas son locales de staging. La configuración 8 corresponde al prompt 13 y la rúbrica 3. El cambio de versión de prompt permite separar los análisis previos.

`matching/schemas.py` valida criterios, citas y condiciones. La [tabla de máximos](specs/compatibilidad-vacantes/spec.md) se aplica sobre el resultado ya deducido. Por ejemplo, 5 menos 1 por contradicción da 4 y luego se limita a 2,5. Dos requisitos sin acreditar limitan 4 a 3 sin agregar deducciones. Si el resultado era 2, no se eleva. La regla anterior de subordinación se conserva en `level_limit`. Otros máximos nuevos se registran en `score_limit` con `before`, `maximum`, `code` y `explanation` solo si redujeron la nota. El [panel](../../../../dashboard/templates/dashboard/home.html) expone el motivo.

La detección distingue funciones, título, alternativas explícitas y contradicciones. La coincidencia exacta no resuelve sinónimos. Las expresiones de autoridad en español y los filtros de deseables son heurísticos. La lista de exigencias depende de que el modelo las identifique y separe. Un requisito omitido o parafraseado dos veces puede alterar el conteo. La comprobación de autoridad incierta se usa si la alineación es positiva y todas las metas requieren liderazgo. El mecanismo de doble señal puede recuperar una cita omitida cuando hay evidencia próxima de supervisión y ausencia de autoridad.

### 6. Preservar historia y privacidad

| Migración | Datos convertidos de puntos a estrellas |
|---|---|
| `matching/0021_star_units` | Nota sin redondear y umbral del descubrimiento. Regenera la columna visible. |
| `profiles/0010_star_units` | Mínimo del perfil. |
| `dashboard/0009_star_units` | Nota numérica capturada en reportes. |

La conversión divide por dos los campos antiguos y no vuelve a convertir instantáneas ya expresadas en estrellas. El código conserva la lectura de desgloses históricos. `score_stars` es el resultado visible y se compara con el umbral guardado en el descubrimiento. La organización se reutiliza por vacante, configuración y huella de contenido.

`VacancyAnalysisReport` conserva perfil, análisis, motivo, explicación opcional, nota, estrellas, carácter provisional, versión de rúbrica y fecha del análisis. El reporte pendiente se puede editar. En revisión queda bloqueado. Los estados terminales son atendido y cerrado sin cambios. Se registran eventos de estado y notas administrativas. La revisión para calibración debe limitarse a casos autorizados y minimizados, sin copiar comentarios o CV a staging.

## Risks / Trade-offs

- La [propuesta de calidad de fichas](../../calidad-fichas-alineacion-cargo/proposal.md) contempla otra distribución de pesos. Se conserva 2 / 1 / 1 / 0,5 / 0,5. No se da por implementada una regla lingüística especial ni la segunda revisión general.
- [Reportes](../../reportar-calificacion-vacantes/proposal.md), [evidencia](../../mejorar-cobertura-evidencia-cv/proposal.md) y [salida de puntuación](../../optimizar-salida-puntuacion/proposal.md) mantienen su historial. Al archivar esta consolidación se actualizaron las reglas de la [spec base](../../../specs/compatibilidad-vacantes/spec.md) sobre reparación remota, cálculo y requisitos sin evidencia. Las propuestas abiertas deben revisarse contra esas reglas antes de su integración.
- La muestra sintética permite verificar casos concretos. No mide estabilidad prolongada, exactitud poblacional ni diferencias entre bolsas.

## Migration Plan

1. Mantener staging con datos sintéticos. Identificar por separado el SHA de código y la revisión de Flux.
2. Antes de cualquier promoción, confirmar autorización, estado vivo, rutas autorizadas y riesgo por falta de backups automáticos. Recomendar una copia recuperable y un plan de retorno compatible con los cambios de escala.
3. Si se aprueba, seguir el flujo de PR y GitOps del repositorio. No asumir que el grupo exclusivo de staging existe en producción. No reconstruir silenciosamente una imagen distinta.
4. Comprobar migraciones, muestras históricas, umbrales y reportes. Una recalificación de vacantes vigentes en producción es una operación separada, cuyo alcance debe confirmarse antes de ejecutarla.

## Open Questions

- ¿Qué rutas y cuotas se autorizarán para tratar datos reales si se promueve la versión?
- ¿Qué conjunto exacto de vacantes vigentes se incluiría en una recalificación futura y qué resguardo habrá antes de la operación?
