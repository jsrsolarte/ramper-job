## MODIFIED Requirements

### Requirement: Puntaje final calculado por el sistema

El sistema SHALL calcular el resultado en estrellas. El modelo aporta los criterios y la evidencia. La aplicación valida, suma, resta deducciones, acota entre 0 y 5, aplica los máximos correspondientes y redondea una sola vez a la media estrella más próxima, con empates hacia arriba. SHALL conservar el resultado previo al redondeo y el valor visible.

#### Scenario: Pesos y precisión de los criterios
- **WHEN** se valida un desglose de la rúbrica 3
- **THEN** se aplican estos máximos por criterio

| Criterio de la rúbrica 3 | Máximo |
|---|---:|
| Competencias y habilidades | 2 |
| Experiencia y responsabilidades | 1 |
| Alineación del cargo | 1 |
| Educación o certificaciones | 0,5 |
| Otros criterios explícitos del perfil | 0,5 |

- **AND** los criterios admiten pasos de 0,05 y solo educación y otros criterios del perfil admiten `no_aplica`, que recibe el máximo

#### Scenario: Exclusión de información ajena al cálculo
- **WHEN** se prepara la puntuación
- **THEN** la ubicación y la modalidad se resuelven fuera del puntaje y se excluyen atributos personales ajenos a la idoneidad laboral

#### Scenario: Suma válida
- **WHEN** la suma después de deducciones y máximos es 3,25
- **THEN** el sistema conserva 3,25 y usa 3,5 estrellas para la presentación y las decisiones por umbral

#### Scenario: Desglose inválido
- **WHEN** falta uno de los cinco criterios, su estado no corresponde al puntaje o falta evidencia exigida
- **THEN** el sistema rechaza el intento sin guardar un análisis parcial

#### Scenario: Puntaje o deducción inválidos
- **WHEN** un criterio excede su máximo o incumple su precisión
- **THEN** la respuesta se rechaza y el modelo no puede fijar ni el total ni la magnitud de las deducciones

#### Scenario: Coinciden varios máximos
- **WHEN** el resultado tras deducciones es 4,5, falta acreditar una condición obligatoria y el liderazgo es incierto
- **THEN** se aplica el máximo más estricto de 3,5 y se explica en el desglose
- **AND** si el resultado ya era 3, permanece en 3 sin un descuento adicional

### Requirement: Aplicar deducciones solo por requisitos críticos explícitos

El sistema SHALL distinguir `cumple`, `sin_evidencia` y `contradicho`. Solo una contradicción explícita con evidencia genera una deducción crítica. Desde el prompt 13 los máximos siguientes se aplican al resultado después de las deducciones. Un máximo nunca incrementa la nota ni se resta como una cantidad fija.

#### Scenario: Selección del máximo aplicable
- **WHEN** se evalúan los requisitos y el nivel de responsabilidad con el prompt 13
- **THEN** se elige el menor de los límites aplicables según esta tabla

| Condición | Máximo en estrellas |
|---|---:|
| Al menos una contradicción obligatoria sustentada | 2,5 |
| Dos o más requisitos obligatorios distintos sin acreditar | 3 |
| Un requisito obligatorio sin acreditar | 3,5 |
| Todas las metas exigen liderazgo y la oferta afín no acredita autoridad | 4 |
| Desajuste de nivel comprobado por subordinación | 2,5 |
| Solo requisitos satisfechos o deseables | Sin máximo adicional por requisitos |

#### Scenario: Administrador configura la deducción crítica
- **WHEN** se versionan los parámetros de la rúbrica
- **THEN** el sistema conserva la deducción configurada, de 1 estrella en las pruebas, sin delegar ese valor al modelo

#### Scenario: Requisito crítico contradicho con evidencia
- **WHEN** la vacante exige una licencia y el perfil declara expresamente que no la tiene
- **THEN** se registra la evidencia y la deducción correspondiente
- **AND** el resultado queda como máximo en 2,5

#### Scenario: Requisito obligatorio sin evidencia
- **WHEN** faltan pruebas de cinco años en venta de medicamentos y de una certificación farmacéutica obligatoria
- **THEN** se cuentan dos condiciones pendientes, sin afirmar incumplimiento ni crear deducciones por ausencia
- **AND** el resultado es como máximo 3, aunque el perfil tenga experiencia comercial transferible

#### Scenario: Requisito no explícito o ajeno al cargo
- **WHEN** una condición es opcional o deseable
- **THEN** no se usa como requisito crítico para limitar o descontar el puntaje

#### Scenario: Repetición de una condición
- **WHEN** una misma exigencia se repite con cambios de mayúsculas o espacios
- **THEN** cuenta una sola vez

### Requirement: Reparar sintaxis sin reevaluar

El sistema SHALL intentar una corrección local inequívoca si es posible. Sin grupo de proveedores puede solicitar una reparación remota de sintaxis que preserve los valores. Con grupo activo SHALL reservar la segunda llamada para el respaldo con la entrada original y omitir las llamadas remotas de reparación y compatibilidad.

#### Scenario: El bloque sigue teniendo JSON inválido
- **WHEN** el análisis usa el grupo de staging y el JSON primario sigue siendo inválido
- **THEN** el respaldo recibe la entrada original y no el texto roto para repararlo

#### Scenario: Reparación exitosa
- **WHEN** se admite una reparación de formato y se comprueba que conserva los valores
- **THEN** el sistema valida el contenido de la etapa antes de aceptarlo

#### Scenario: Reparación no verificable o fallida
- **WHEN** la reparación cambia valores o no se puede verificar
- **THEN** se rechaza y sigue vigente la política de recuperación

#### Scenario: JSON válido pero rúbrica inválida
- **WHEN** el contenido se interpreta pero incumple el contrato de la etapa
- **THEN** se marca inválido sin reparación de sintaxis y, si procede, se usa el único respaldo

#### Scenario: Error de transporte
- **WHEN** el intento falla sin contenido utilizable
- **THEN** el sistema conserva la categoría de transporte y no solicita reparación sintáctica

## ADDED Requirements

### Requirement: Ficha suficiente antes de solicitar una evaluación

El sistema SHALL construir una ficha con campos laborales permitidos, procedencia, versión, señales de conflicto y truncamiento. SHALL excluir HTML y datos crudos de la entrada de evaluación. En el extractor de ficha 1 se requieren al menos 80 caracteres en total entre funciones y requisitos normalizados.

#### Scenario: Ficha breve
- **WHEN** funciones y requisitos suman 68 caracteres aunque la descripción general sea extensa
- **THEN** se guardan 3 estrellas provisionales, se explica la insuficiencia y se difiere la organización
- **AND** no se invoca el modelo de puntuación ni se inventa un desglose, y el umbral habitual sigue vigente

#### Scenario: Ficha suficiente pero autoridad incierta
- **WHEN** el contenido alcanza el mínimo pero no confirma mando
- **THEN** se evalúa normalmente y se distingue la incertidumbre de una subordinación demostrada

### Requirement: Evidencia completa y trazable por revisión

El sistema SHALL resolver localmente las referencias del modelo sobre fragmentos del CV y conservar el texto fuente asociado, su categoría, la revisión y la versión del extractor. SHALL evitar publicar una extracción parcial o reutilizarla en otra revisión.

#### Scenario: CV largo
- **WHEN** el texto requiere varias partes
- **THEN** se procesan todas dentro de los límites documentados y se consolidan los hechos válidos sin duplicados de categoría y extracto
- **AND** una referencia inexistente, repetida o inválida invalida ese intento

#### Scenario: Reutilización
- **WHEN** varias vacantes utilizan la misma revisión con evidencia vigente
- **THEN** se reutiliza la extracción, aunque los términos de búsqueda dependan de la configuración

#### Scenario: Falla de extracción
- **WHEN** falla definitivamente una parte o se supera el límite verificable
- **THEN** no se publica evidencia incompleta, se conserva la telemetría y se aplazan nuevos intentos de esa revisión cuando corresponda

### Requirement: Nivel de responsabilidad frente a metas alternativas

El sistema SHALL considerar las búsquedas como alternativas sin prioridad por orden. Cuando el título coincide exactamente con una meta, ignorando mayúsculas y espacios exteriores, el modelo recibe esa meta para el análisis. SHALL conservar las demás preferencias del perfil y evaluar por separado las competencias, experiencia y credenciales.

#### Scenario: Cambio de nivel voluntario
- **WHEN** una coordinadora también solicita expresamente el cargo de asesora en tienda y la actividad coincide
- **THEN** el rango previo por sí solo no justifica penalizar el nivel y una objeción de jerarquía detectada puede activar el respaldo
- **AND** la coincidencia del título no garantiza 5 estrellas si faltan requisitos

#### Scenario: Solo se busca liderazgo
- **WHEN** las metas exigen liderazgo y una cita verificable demuestra ejecución bajo supervisión sin autoridad
- **THEN** se conserva la meta y la evidencia del desajuste, y se limita el resultado a 2,5 sin crear por ello otra deducción crítica

#### Scenario: Mando sin confirmar
- **WHEN** todas las metas requieren liderazgo y la oferta afín solo indica atención de cuentas o uso de CRM
- **THEN** se pide confirmar decisiones y equipo, con máximo de 4 desde el prompt 13 aunque el título diga coordinador

#### Scenario: Autoridad respaldada
- **WHEN** las funciones acreditan dirección de equipo o decisiones sobre presupuesto y metas
- **THEN** no se aplica el máximo por autoridad incierta, incluso si el título dice asesor

### Requirement: Un proveedor principal y un respaldo por operación

Con el grupo explícito activo, el sistema SHALL elegir una ruta principal habilitada por etapa y reservar Codex como único respaldo. SHALL limitar a dos las llamadas HTTP de Ramper a OmniRoute por operación. Cada parte del CV o lote de títulos constituye una operación distinta.

#### Scenario: Selección por etapa
- **WHEN** se extrae evidencia del CV o se puntúa una vacante
- **THEN** se excluyen las rutas directas de Cloudflare antes de rotar
- **AND** Cloudflare sigue disponible para organizar la ficha

#### Scenario: Éxito al primer intento
- **WHEN** la respuesta primaria pasa la validación de su etapa
- **THEN** se acepta con una sola llamada y no se consume el respaldo

#### Scenario: Falla recuperable o ruta en pausa
- **WHEN** la ruta seleccionada falla por cuota, transporte, truncamiento, formato o validación
- **THEN** se intenta una vez el respaldo disponible sin recorrer los demás proveedores
- **AND** si todas las rutas primarias estaban en pausa puede iniciarse directamente con el respaldo

#### Scenario: Acceso denegado o falta de capacidad local
- **WHEN** hay un 401, 403, configuración inválida, falta de cupo o control de tráfico inaccesible
- **THEN** esa condición no activa el respaldo

#### Scenario: Se agota el respaldo
- **WHEN** el respaldo también falla
- **THEN** finaliza la operación sin una tercera petición y sin guardar una respuesta inválida
- **AND** la recuperación periódica puede iniciar otra operación mientras el trabajo siga vigente

### Requirement: Trazabilidad de intentos y privacidad

El sistema SHALL distinguir operación, intento HTTP, validación de negocio y resultado guardado. SHALL registrar métricas sin incluir el CV, prompts, respuestas completas, secretos ni comentarios de reportes.

#### Scenario: Truncamiento con HTTP 200
- **WHEN** la respuesta informa `finish_reason=length`, incluso sin contenido
- **THEN** se registra truncamiento y no se considera una evaluación válida

#### Scenario: Respaldo verificable
- **WHEN** hay dos peticiones de una operación
- **THEN** se vinculan por identificador, se distinguen ruta solicitada y modelo comprobado, y lo no informado queda desconocido

### Requirement: Escala visible, seguimiento y revisión humana

El sistema SHALL presentar estrellas, criterios, razones, brechas, deducciones y el motivo de un máximo que haya reducido la nota. SHALL conservar el puntaje aunque la organización esté pendiente y mantener los reportes vinculados al análisis original.

#### Scenario: Conversión sin inferencia
- **WHEN** se migran resultados de la escala 0–10
- **THEN** se divide por dos el valor sin redondear y se convierten también mínimos, umbrales de descubrimiento y capturas numéricas de reportes
- **AND** la conversión no llama a IA ni simula una nueva evaluación con el prompt actual

#### Scenario: Umbral y organización
- **WHEN** la nota visible queda por debajo del umbral positivo guardado en el descubrimiento
- **THEN** se difiere la organización y se aplica la regla de descarte correspondiente
- **AND** la igualdad con el umbral no se considera inferior

#### Scenario: Reporte de un análisis propio
- **WHEN** la persona reporta una nota alta, baja, datos incorrectos, evidencia errónea u otro motivo
- **THEN** se conserva el contexto del análisis y un único reporte activo por perfil y análisis
- **AND** puede editarlo mientras esté pendiente, sin cambiar estrellas ni seguimiento

#### Scenario: Revisión administrativa
- **WHEN** administración revisa el caso
- **THEN** puede consultar el contexto y el historial de estados y marcarlo atendido o cerrado sin cambios sin recalificar automáticamente
