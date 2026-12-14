# Ramper Job

Asistente privado para reunir vacantes y organizarlas según el perfil de cada familiar.

[Evaluación de vacantes en 1.10.0](openspec/specs/compatibilidad-vacantes/spec.md) · [Pruebas de staging](openspec/changes/archive/2026-12-14-consolidar-evaluacion-vacantes/validacion.md)

## Inicio local

1. Ejecuta `make setup`; crea `.env` desde `.env.example` si hace falta e instala dependencias.
2. Agrega el valor local de `OMNIROUTE_API_KEY` en `.env`. No guardes secretos en Git.
3. Ejecuta `make dev`; inicia PostgreSQL y Redis, aplica migraciones y levanta Django, Celery Worker y Beat con las variables de `.env` cargadas.
4. Abre `http://127.0.0.1:8000/`. Detén los procesos con Ctrl+C y los servicios de datos con `make stop`.

Si el puerto 8000 ya está ocupado, inicia con otro, por ejemplo `make dev PORT=8001`, y abre `http://127.0.0.1:8001/`.

Si el servidor web ya está abierto y solo necesitas arrancar o reiniciar las tareas, ejecuta `make workers`. Este modo conserva el servidor web y arranca Celery Worker y Beat.

La cuenta administradora es única. Para aprovisionarla en una instalación nueva, ejecuta `make superuser`; la base rechaza un segundo superusuario. En una base ya existente se conserva la cuenta superusuario activa auditada antes de aplicar esta regla.

El centro de administración está en `/admin/operaciones/`; el acceso técnico de Django está en `/admin/`. El acceso de familiares está en `/accounts/login/`. No existe registro público.

En **Administración → Agregar desde una URL** se pega únicamente el enlace público de una vacante de El Empleo. El worker extrae los datos disponibles, guarda o actualiza la publicación global y programa evaluaciones independientes para perfiles elegibles. La página muestra el estado y resultado de los registros recientes; si permanecen en cola, revisa que Celery Worker esté activo.

La carga administrativa mediante URL admite fichas HTTPS de El Empleo bajo `/co/ofertas-trabajo/`. Las búsquedas automáticas de Computrabajo usan su conector separado y no amplían los hosts admitidos por esa carga manual. Las fichas se consultan con redirecciones limitadas a dominios públicos permitidos.

La administración puede generar un enlace de restablecimiento para una cuenta activa y compartirlo manualmente. El enlace se muestra una sola vez, es de un solo uso y vence según `PASSWORD_RESET_TIMEOUT` (3 días por defecto); el sistema no envía correos ni guarda el token en auditoría o logs. La administración nunca consulta ni establece la contraseña nueva.

El reconciliador recupera análisis pendientes o fallidos con una espera creciente limitada a una hora, hasta que venza el plazo de descarte configurado desde el primer hallazgo por perfil. Los valores locales se ajustan con `ANALYSIS_RECOVERY_INTERVAL_SECONDS` (60), `ANALYSIS_RECOVERY_STALE_SECONDS` (300), `ANALYSIS_RECOVERY_LEASE_SECONDS` (1200) y `ANALYSIS_RECOVERY_BATCH_SIZE` (50). El dashboard administrativo registra recuperaciones y vencimientos.

Cada vez que se guarda una versión nueva del perfil se encola una actualización de vacantes. Para iniciar manualmente una búsqueda de todos los perfiles activos, con el worker y Beat en ejecución, usa:

```sh
uv run celery -A config call jobs.tasks.refresh_sources
```

El worker deriva las palabras clave del CV y los criterios del perfil con la configuración activa de OmniRoute. Cuando varios perfiles activos generan los mismos términos, ubicaciones y modalidad para una fuente, comparte una sola consulta pública y reparte las vacantes encontradas entre ellos. Cada perfil conserva su propio análisis, puntaje y seguimiento en el dashboard. El prompt de búsqueda y los demás parámetros de coincidencia se pueden versionar desde `/admin/`.

Elempleo se consulta desde páginas públicas. Después de deduplicar resultados, el conector abre una vez la ficha de cada vacante para obtener sus condiciones y datos de ubicación; si la estructura cambia, actualiza los casos de referencia en `jobs/tests/test_elempleo.py` y ejecuta `.venv/bin/python manage.py test jobs.tests.test_elempleo`.

Computrabajo Colombia usa `COMPUTRABAJO_USER_AGENT` en las consultas públicas de listados y fichas. El valor inicial identifica Chrome 157 en Linux y se puede cambiar en `.env` local o en el ConfigMap del entorno; si la fuente responde 401, 403 o 429, la consulta a Computrabajo se detiene para esa ejecución y no se intenta evadir el bloqueo. La carga administrativa mediante URL continúa limitada a El Empleo.

## Puntaje y etapas de IA

La compatibilidad se califica de 0 a 10 con una rúbrica versionada: habilidades (4), experiencia (2), alineación del cargo/sector (2), educación requerida (1) y otros criterios explícitos del perfil (1). La ubicación y modalidad se validan antes del análisis y no suman puntos. La aplicación valida y suma los criterios devueltos por OmniRoute usando una cifra decimal. Cada requisito obligatorio de la vacante que contradiga evidencia explícita del CV descuenta el valor versionado de la configuración (inicialmente 2,0); la falta de evidencia no genera deducción. El detalle de criterios, evidencia y descuentos queda en la tarjeta.

El análisis ocurre en dos llamadas. La primera compara CV, criterios del perfil y publicación; guarda el puntaje antes de iniciar otra tarea. Si alcanza el mínimo persistido en el perfil, la segunda llamada organiza solo el contenido de la vacante y comparte el resultado entre perfiles que usan la misma configuración y versión del contenido. El dashboard puede mostrar el puntaje mientras esa organización está pendiente o falló. Bajar el mínimo del perfil programa la organización pendiente; subirlo o mover el filtro temporal del dashboard no genera llamadas nuevas.

Los intentos de ambas etapas registran duración, resultado y tokens cuando OmniRoute los informa. No se guardan los prompts, el CV ni las respuestas completas. La página **Administración → Observabilidad operativa** agrega estos datos por etapa; el detalle se puede consultar en `/admin/`.

El cambio de rúbrica no convierte ni recalcula resultados históricos. En la base local se limpiaron las vacantes existentes y sus datos dependientes antes de activar la nueva versión; cuentas, perfiles y configuraciones se conservaron.

## Configuración de IA

Configura `OMNIROUTE_BASE_URL`, `OMNIROUTE_API_KEY` y `OMNIROUTE_MODEL` en el entorno que ejecute Django y Celery. La aplicación usa el formato OpenAI-compatible `chat/completions` y no instala ni configura OmniRoute.

### Protección de OmniRoute

Con REDIS_URL y OMNIROUTE_BASE_URL definidos, web y workers comparten dos cupos de salida por Redis. OMNIROUTE_CONCURRENCY ajusta el límite. Usar un Redis independiente por entorno. Las reservas caducan después del timeout configurado más 60 segundos. Una caída de Redis aplaza las llamadas.

OMNIROUTE_SCORING_MODELS, OMNIROUTE_ORGANIZATION_MODELS y OMNIROUTE_PROFILE_EVIDENCE_MODELS admiten listas ordenadas de rutas separadas por comas. También se admiten OMNIROUTE_KEYWORDS_MODELS y OMNIROUTE_TITLE_PRESELECTION_MODELS. Si la lista está vacía se usa OMNIROUTE_MODEL. Solo incluir proveedores autorizados para los datos de cada etapa. Una ruta en pausa se omite al iniciar la siguiente operación. La pausa de un alias como auto abarca todo el alias. El modelo subyacente de openrouter/free puede seguir sin identificarse.

Las respuestas 429, 502, 503, 504, los fallos de conexión, los timeouts y los modelos incompatibles ponen la ruta en pausa. Se respeta Retry-After hasta 24 horas. Celery aplica espera creciente con variación aleatoria dentro de su presupuesto de reintentos. La recuperación periódica sigue comprobando la vigencia. Los errores de formato y los truncamientos se registran aparte. El esfuerzo mínimo de razonamiento es una solicitud al proveedor.

Una extracción fallida aplaza nuevos intentos de la misma revisión y versión del extractor durante 5, 10, 20, 40 y luego 60 minutos, o más si la ruta lo exige. La pausa no afecta una revisión nueva. Redis conserva identificadores, contadores y tiempos sin texto del CV. La extracción posterior empieza desde el primer fragmento y solo publica evidencia completa.

### Grupo de proveedores y respaldo único desde 1.9.0

Al definir conjuntamente `OMNIROUTE_PRIMARY_POOL` (rutas directas separadas por comas) y `OMNIROUTE_BACKUP_MODEL` (una ruta directa reservada), esta política tiene prioridad sobre las listas por etapa. Sin ambas variables configuradas se conserva la política anterior si las dos están vacías. Una configuración parcial se rechaza.

Cada operación de IA elige una sola ruta principal por rotación en Redis por etapa. Omite rutas en pausa y evita durante cinco minutos en esa etapa las que devolvieron contenido inválido. Si ninguna está disponible, intenta únicamente el respaldo. Un fallo de transporte, truncamiento o respuesta inválida activa el respaldo en la misma operación. Un 401, 403 o la falta de cupos locales no lo activa. Cada intento usa la entrada original. El límite de dos peticiones entre Ramper y OmniRoute incluye cualquier intento de reparación remota o compatibilidad, que se desactivan con esta política. Un fallo final termina la operación. La recuperación periódica puede iniciar otra más adelante. Cada parte de un CV largo y cada lote de títulos constituyen operaciones independientes.

Para auditar, agrupar AIHTTPCall por operation_id y consultar kind (initial o backup), requested_model, effective_model, finish_reason, error_category y validation_outcome. La rotación no mide los saldos en vivo. La política no controla los reintentos internos de un proveedor. Usar rutas explícitas y evitar combos en el grupo. El overlay de staging es el único que activa esta configuración.

Desde 1.9.1 la rotación descarta las rutas directas de Cloudflare para extraer evidencia del CV y puntuar. Cloudflare sigue disponible para organizar vacantes. Usar el grupo explícito de staging para garantizar esta exclusión, porque Ramper no controla qué proveedor hay detrás de un alias externo como `auto`.

El prompt 11 evalúa cada destino laboral como una alternativa independiente. Una trayectoria superior no supone una brecha si la persona busca el puesto ofrecido. El título exacto activa un recordatorio de esa preferencia, manteniendo la evaluación de funciones, competencias, experiencia y credenciales.

En 1.9.2 el prompt 12 recibe únicamente la meta coincidente si el título coincide exactamente al ignorar mayúsculas y espacios exteriores. El perfil original conserva todas sus metas. Para títulos sin señales de liderazgo, la validación del grupo de proveedores detecta expresiones de rechazo por jerarquía que contradicen esa meta. El respaldo vuelve a evaluar la vacante con el mismo límite de dos llamadas. Esta comprobación textual no concede puntos ni sustituye la rúbrica.

### Límites de compatibilidad desde 1.10.0

El prompt 13 conserva los pesos de la rúbrica 3. Después de las deducciones y antes del redondeo, el puntaje se acota por el máximo aplicable más bajo. Una contradicción obligatoria limita a 2,5 estrellas, dos o más requisitos obligatorios sin acreditar a 3 y uno sin acreditar a 3,5. Un deseable no cuenta. Si todas las metas requieren liderazgo y la ficha no acredita autoridad sobre decisiones o personas, el máximo es 4. Se mantiene el máximo de 2,5 por subordinación comprobada. Las fichas insuficientes siguen el flujo provisional.

El desglose conserva la puntuación previa y el motivo cuando el límite reduce el resultado. La clasificación de requisitos depende del modelo y la detección de autoridad usa expresiones en español. No se recalifica el historial por mostrar el desglose.
