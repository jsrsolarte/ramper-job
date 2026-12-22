# recuperacion-trabajos-analisis Specification

## Purpose
Recupera análisis de vacantes pendientes sin progreso, mantiene ejecuciones idempotentes y los reintenta hasta el vencimiento configurado para cada perfil.

## Requirements

### Requirement: Reconciliar análisis pendientes sin progreso
El sistema SHALL detectar periódicamente los análisis pendientes vigentes que no tengan un despacho o una ejecución activa reciente y SHALL volver a encolarlos.

#### Scenario: La tarea desapareció de la cola
- **WHEN** un análisis elegible permanece pendiente más allá del umbral de recuperación y no tiene una ejecución activa
- **THEN** el sistema lo vuelve a encolar y registra que fue recuperado

#### Scenario: El perfil cambia antes de completar
- **WHEN** la revisión del perfil cambia mientras no existe un resultado completado
- **THEN** el sistema recupera el trabajo con la revisión vigente sin duplicar ejecuciones

#### Scenario: El análisis dejó de ser vigente
- **WHEN** la vacante se desactivó o la ubicación ya no es elegible
- **THEN** el sistema no vuelve a encolar ese análisis

### Requirement: Evitar ejecuciones simultáneas duplicadas
El sistema SHALL permitir como máximo una ejecución activa por análisis, incluso si Celery entrega más de una vez una tarea o una tarea anterior reaparece después de una recuperación.

#### Scenario: Dos entregas compiten por el mismo análisis
- **WHEN** dos workers intentan iniciar el mismo análisis al mismo tiempo
- **THEN** solo uno obtiene el derecho de ejecutarlo y el otro termina sin llamar al modelo

#### Scenario: Se recibe una entrega repetida después de completar
- **WHEN** una tarea duplicada llega para un análisis ya completado o reemplazado
- **THEN** el worker termina sin volver a solicitar un análisis al modelo

### Requirement: Reintentar análisis hasta su vencimiento
El sistema SHALL reintentar con espera creciente limitada los análisis sin resultado hasta que transcurran los días de descarte configurados desde el primer hallazgo para ese perfil, conservando esa fecha entre revisiones. El sistema SHALL mostrar en la tarjeta el número de intentos fallidos.

#### Scenario: El servicio sigue fallando
- **WHEN** un análisis vigente falla y no ha vencido
- **THEN** el sistema lo conserva pendiente, muestra sus intentos y lo vuelve a encolar tras la espera

#### Scenario: El plazo vence
- **WHEN** transcurren los días configurados desde el primer hallazgo sin completar el análisis
- **THEN** el sistema deja de reintentarlo y lo descarta solo para ese perfil sin borrar la vacante compartida

#### Scenario: Un análisis se recupera con éxito
- **WHEN** un análisis recuperado se completa correctamente
- **THEN** el sistema cierra su ciclo de recuperación y no lo vuelve a encolar

### Requirement: Procesamiento medible y acotado
El sistema MUST limitar a 25 segundos por defecto la espera de lectura de puntuación primaria, conservar el respaldo, pausar rutas con fallos consecutivos, respetar las cuotas entre procesos y priorizar análisis nuevos sobre recalificaciones pendientes.
#### Scenario: Falla repetida
- **WHEN** una ruta primaria de puntuación acumula dos timeouts recientes
- **THEN** se omite temporalmente en puntuación sin acortar las pausas del proveedor
#### Scenario: Lote y alta simultánea
- **WHEN** una nueva vacante espera junto con recalificaciones aún sin reservar
- **THEN** el consumidor Redis atiende primero el alta y mantiene el límite global

### Requirement: Contención y trazabilidad
El sistema MUST evitar bloqueos innecesarios de perfiles al leer evidencia guardada, reintentar de forma limitada interbloqueos transitorios y registrar espera, procesamiento y transporte por etapa sin guardar textos en la telemetría.
#### Scenario: Organización tras respaldo
- **WHEN** una puntuación recuperada necesita organización
- **THEN** los tiempos de primario y respaldo quedan separados de la espera y el proceso de organización

### Requirement: Seleccionar por tamaño y privacidad
El sistema MUST medir los mensajes completos para Groq sin cortar evidencia, respetar las pausas por cuota y excluir la ruta gratuita de Nemotron de etapas con datos de perfil.
#### Scenario: Ruta no disponible
- **WHEN** una ruta OpenRouter devuelve 404
- **THEN** el sistema pausa la ruta, conserva la causa diferenciada de 429 y permite el respaldo
