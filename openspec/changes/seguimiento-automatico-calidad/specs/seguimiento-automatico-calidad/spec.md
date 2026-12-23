## ADDED Requirements

### Requirement: Cerrar días sin depender del Mac
El sistema SHALL calcular en el Lenovo el día local anterior a las 08:00 y recuperar cortes omitidos de forma idempotente.

#### Scenario: Mac apagado
- **WHEN** llega el horario en Bogotá con el servidor operativo
- **THEN** publica el informe sin conexión al Mac ni invocaciones de IA

#### Scenario: Reinicio y doble entrega
- **WHEN** faltan dos fechas y coinciden dos workers
- **THEN** recupera ambas en orden y deja un único corte vigente por fecha y versión de cálculo

#### Scenario: Resultado tardío
- **WHEN** un análisis termina después del cierre parcial
- **THEN** actualiza la fecha original con revisión trazable sin duplicados

### Requirement: Medir el ciclo y las calificaciones
El sistema SHALL separar ciclos automáticos, referencias reutilizadas, altas únicas, provisionales, pendientes, fallos y notas definitivas.

#### Scenario: Oferta repetida
- **WHEN** dos consultas encolan el mismo análisis y otra reutiliza uno anterior
- **THEN** cuenta una alta y separa la reutilización

#### Scenario: Falta de datos
- **WHEN** no hay notas definitivas o falta el umbral histórico
- **THEN** muestra el tamaño disponible y deja sin calcular las tasas sin denominador

#### Scenario: Cambio de día
- **WHEN** un análisis termina pasada la medianoche
- **THEN** atribuye su latencia al ciclo de origen y distingue el fin de búsqueda del fin del análisis

### Requirement: Atribuir fallos y rescates
El sistema SHALL separar intentos por etapa y resultado final verificable.

#### Scenario: Respaldo eficaz
- **WHEN** Groq agota el tiempo y Codex valida en la misma operación de puntuación
- **THEN** registra dos intentos, un timeout, un rescate y una nota

#### Scenario: Atribución incompleta
- **WHEN** hay éxito de títulos o falta la correlación del fallo
- **THEN** no atribuye ese éxito ni un rescate a puntuación

### Requirement: Distinguir señales de decisiones revisadas
El sistema SHALL seleccionar hasta seis casos distintos por día y registrar por separado motivo, revisión humana y efecto sobre el umbral.

#### Scenario: Contradicción sin cambio de decisión
- **WHEN** se omite Scrum o se rechaza B2 dentro de B2 a C1 y la revisión mantiene la decisión
- **THEN** contabiliza el error explicativo sin marcar falso negativo

#### Scenario: Falso negativo verificado
- **WHEN** la revisión sustentada concluye que una nota inferior debió alcanzar el umbral registrado
- **THEN** cuenta una omisión entre casos concluyentes revisados bajo el umbral y conserva la nota original

#### Scenario: Evidencia insuficiente
- **WHEN** cambió la ficha sin conservar el original
- **THEN** excluye el caso incierto del denominador de precisión
