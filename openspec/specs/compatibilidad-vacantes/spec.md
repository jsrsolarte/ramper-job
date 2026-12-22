# Compatibilidad de vacantes Specification

## Purpose

Evalúa qué tan bien se ajusta una vacante al CV y las preferencias de una persona, y prepara información legible para apoyar su búsqueda laboral.

## Requirements

### Requirement: Análisis por perfil mediante el servicio de IA
El sistema SHALL solicitar mediante OmniRoute un desglose por perfil para calcular la compatibilidad por separado de la organización de la publicación. Para fichas suficientes SHALL reutilizar o encolar la organización si la nota visible alcanza el umbral guardado al descubrir la vacante.

#### Scenario: Vacante analizada para un perfil
- **WHEN** existe una vacante elegible con ficha suficiente y un perfil con CV y preferencias vigentes
- **THEN** el sistema calcula primero el puntaje de compatibilidad y conserva el resultado aunque la organización siga pendiente

#### Scenario: Puntaje alcanza el mínimo del perfil
- **WHEN** el puntaje guardado es igual o superior al umbral del descubrimiento
- **THEN** el sistema reutiliza o encola la organización de la publicación sin retrasar la disponibilidad del puntaje

#### Scenario: Puntaje queda bajo el mínimo del perfil
- **WHEN** el puntaje guardado es inferior al umbral del descubrimiento
- **THEN** el sistema conserva el puntaje y sus razones sin solicitar todavía la organización de la publicación

#### Scenario: El mínimo del perfil disminuye
- **WHEN** una persona reduce su mínimo después del descubrimiento
- **THEN** el nuevo mínimo por sí solo no sustituye el umbral registrado para esa vacante

#### Scenario: Servicio de IA no disponible
- **WHEN** OmniRoute o el modelo configurado no devuelve un análisis utilizable
- **THEN** el sistema conserva el análisis pendiente y lo vuelve a encolar con espera creciente limitada hasta el vencimiento configurado

#### Scenario: Organización falla después de puntuar
- **WHEN** OmniRoute o el modelo configurado no devuelve una organización utilizable
- **THEN** el sistema conserva el puntaje y deja pendiente para reintento solo la etapa de organización

#### Scenario: Cambia la configuración activa antes de reintentar una organización fallida
- **WHEN** una organización falló con una configuración que ya no está activa
- **THEN** el reintento automático no vuelve a invocar el prompt reemplazado y conserva el registro histórico del fallo

#### Scenario: Vence el plazo de análisis
- **WHEN** el análisis no puede completarse dentro de los días configurados desde el primer hallazgo para el perfil
- **THEN** el sistema deja de reencolarlo y descarta la vacante para ese perfil sin borrar la publicación compartida

### Requirement: Resultado explicable de compatibilidad
El sistema SHALL conservar para cada evaluación con rúbrica una nota de 0 a 5 estrellas antes del redondeo y su valor visible en pasos de media estrella, el desglose y evidencia de la rúbrica, razones de coincidencia, requisitos críticos y deducciones aplicadas.

#### Scenario: Análisis completo
- **WHEN** el modelo devuelve un desglose válido para todos los criterios
- **THEN** el resultado incluye el puntaje calculado por el sistema, el desglose por criterios, razones y requisitos no coincidentes o no evidenciados aunque la organización siga pendiente o se haya omitido por el mínimo

### Requirement: Descripción organizada por IA
El sistema SHALL generar información organizada de la vacante basada en la publicación original y diferenciada de ella.

#### Scenario: Descripción organizada disponible
- **WHEN** la etapa asíncrona de organización termina correctamente
- **THEN** el sistema conserva el contenido organizado por IA junto con la referencia a la publicación original

### Requirement: Configuración ajustable y versionada
El sistema SHALL permitir a una persona administradora ajustar y versionar los prompts y parámetros usados para generar búsquedas y evaluar compatibilidad.

#### Scenario: Administrador modifica la configuración
- **WHEN** una persona administradora guarda cambios en un prompt o parámetro
- **THEN** el sistema crea una nueva versión para los procesos siguientes sin alterar los resultados ya generados

#### Scenario: Se reprocesa una vacante
- **WHEN** una persona administradora solicita procesar una vacante con análisis completado para ese perfil
- **THEN** el sistema conserva el resultado y no solicita un nuevo análisis

### Requirement: Evaluación con una rúbrica fija y versionada
El sistema SHALL enviar al modelo una rúbrica común y versionada, y exigir una evaluación por criterio con puntaje de precisión definida en la rúbrica, estado de evidencia y soporte basado en el CV y la vacante.

#### Scenario: Se evalúa una vacante elegible
- **WHEN** el sistema solicita un análisis de compatibilidad
- **THEN** envía la misma versión vigente de la rúbrica para todos los perfiles y vacantes analizados con esa configuración

#### Scenario: Se evalúa una habilidad o experiencia requerida
- **WHEN** el modelo evalúa los criterios de la rúbrica
- **THEN** asigna precisión definida en la rúbrica dentro de los máximos de cada criterio: 1,25 para funciones, 1 para competencias, 1 para experiencia, 0,75 para responsabilidad, 0,5 para objetivos, 0,25 para formación y 0,25 para preferencias, excluyendo ubicación y modalidad

#### Scenario: Criterio no requerido o no aplicable
- **WHEN** la vacante no establece un requisito educativo ni existe otro criterio explícito del perfil que corresponda evaluar
- **THEN** el criterio aplicable recibe su máximo de puntos y queda marcado como `no_aplica`

#### Scenario: Falta evidencia en el CV
- **WHEN** el CV no aporta evidencia suficiente para un criterio aplicable
- **THEN** el criterio recibe cero puntos, queda marcado como `sin_evidencia` y el sistema distingue esa ausencia de una contradicción explícita

#### Scenario: Evidencia contradice un requisito
- **WHEN** la evidencia disponible contradice un criterio aplicable
- **THEN** el criterio recibe cero puntos y queda marcado como `contradicho` con evidencia que sustente la contradicción

#### Scenario: Ubicación ya validada
- **WHEN** el sistema calcula compatibilidad para una vacante que superó la elegibilidad de ubicación o modalidad
- **THEN** no añade ni resta puntos por ubicación o modalidad en la rúbrica

### Requirement: Puntaje final calculado por el sistema

El sistema SHALL calcular el resultado en estrellas. El modelo aporta los criterios y la evidencia. La aplicación valida, suma, resta deducciones, acota entre 0 y 5, aplica los máximos correspondientes y redondea una sola vez a la media estrella más próxima, con empates hacia arriba. SHALL conservar el resultado previo al redondeo y el valor visible.

#### Scenario: Suma válida
- **WHEN** la suma después de deducciones y máximos es 3,25
- **THEN** el sistema conserva 3,25 y usa 3,5 estrellas para la presentación y las decisiones por umbral

#### Scenario: Desglose inválido
- **WHEN** falta uno de los siete criterios, su estado no corresponde al puntaje o falta evidencia exigida
- **THEN** el sistema rechaza el intento sin guardar un análisis parcial

#### Scenario: Puntaje o deducción inválidos
- **WHEN** un criterio excede su máximo o incumple su precisión
- **THEN** la respuesta se rechaza y el modelo no puede fijar ni el total ni la magnitud de las deducciones

### Requirement: Conservar la versión de rúbrica aplicada
El sistema SHALL conservar en cada análisis la versión de configuración y rúbrica, además del desglose de criterios, requisitos críticos, deducciones y evidencia, para explicar el resultado.

#### Scenario: Análisis guardado
- **WHEN** un análisis se completa correctamente
- **THEN** queda asociada la versión exacta utilizada junto a sus criterios, puntajes, estados, requisitos críticos, deducciones y evidencia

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
| Todas las metas pertinentes exigen liderazgo y la oferta afín no acredita autoridad | 4 |
| Ejecución individual documentada frente a metas pertinentes de liderazgo desde el prompt 14 | 3 |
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

### Requirement: Excluir atributos personales de la compatibilidad
El sistema SHALL NOT otorgar ni restar puntos por discapacidad u otros atributos personales que no constituyan competencias o requisitos laborales relevantes para el cargo.

#### Scenario: El perfil o la publicación mencionan discapacidad
- **WHEN** el CV, el perfil o la publicación incluye información sobre discapacidad
- **THEN** el análisis la ignora al evaluar criterios, requisitos críticos y puntaje

#### Scenario: Se evalúa una competencia laboral
- **WHEN** la publicación exige una competencia relevante para las funciones
- **THEN** el sistema puede evaluarla con evidencia del perfil y solo deduce si la contradicción es explícita

### Requirement: Reutilizar la organización para una vacante y configuración
El sistema SHALL reutilizar una organización válida para la misma vacante, configuración y versión del contenido, evitando repetir esa etapa por cada perfil.

#### Scenario: Varios perfiles alcanzan su mínimo
- **WHEN** más de un perfil requiere organizar una misma vacante con la misma configuración y contenido
- **THEN** el sistema realiza una sola organización reutilizable para esos análisis

#### Scenario: Cambia la configuración o el contenido
- **WHEN** cambia la configuración de organización o el contenido relevante de la vacante
- **THEN** el sistema genera una nueva organización versionada sin reemplazar resultados históricos

### Requirement: Registrar consumo y duración de las etapas de IA
El sistema SHALL conservar por llamada de puntuación u organización la etapa, duración, resultado y tokens reportados por el proveedor, sin guardar prompts, CV ni respuestas completas.

#### Scenario: El proveedor informa tokens
- **WHEN** una llamada de IA informa tokens de entrada y salida
- **THEN** el sistema los conserva junto con la etapa, duración y resultado

#### Scenario: El proveedor no informa tokens
- **WHEN** una llamada termina sin datos de uso utilizables
- **THEN** el sistema registra los tokens como no disponibles

#### Scenario: Agregar telemetría
- **WHEN** se consultan métricas operativas de llamadas
- **THEN** pueden agruparse por etapa y resultado sin acceder a datos personales, prompts o respuestas completas

### Requirement: Reanalizar resultados vigentes con una nueva rúbrica
El sistema SHALL convertir los análisis vigentes al introducir la escala de cinco estrellas sin solicitar un nuevo análisis, conservando los análisis anteriores para trazabilidad.

#### Scenario: Reprocesamiento de resultados existentes
- **WHEN** se activa el cambio a la nueva rúbrica
- **THEN** cada resultado existente se convierte sin reanálisis y conserva su versión, evidencia y trazabilidad original

#### Scenario: Reprocesamiento aún pendiente
- **WHEN** la conversión de una combinación todavía no termina
- **THEN** el sistema conserva el resultado previo y no lo presenta como si hubiera sido calculado con la nueva rúbrica

### Requirement: Solicitar evidencia principal en la explicación del puntaje
El sistema SHALL solicitar al modelo solo las evidencias y razones principales necesarias para sustentar cada criterio, el puntaje y las deducciones, evitando explicaciones secundarias o repetidas y respetando el máximo de 240 caracteres de evidencia por criterio.

#### Scenario: Evidencia breve sustenta un criterio
- **WHEN** una evidencia concreta basta para explicar el resultado de un criterio
- **THEN** la respuesta conserva esa evidencia de forma directa sin agregar contexto redundante ni una narración extensa

#### Scenario: Un criterio requiere varios elementos de evidencia
- **WHEN** más de un elemento es necesario para justificar el puntaje o una deducción
- **THEN** la respuesta conserva los elementos decisivos dentro del límite y omite detalles que no cambian la justificación

#### Scenario: No hay evidencia suficiente
- **WHEN** el CV no permite confirmar o contradecir un requisito
- **THEN** la respuesta conserva el estado de falta de evidencia sin inventar detalles para completar la explicación

#### Scenario: Se verifica el consumo de salida
- **WHEN** se compara la nueva instrucción con la versión anterior en una muestra representativa de análisis
- **THEN** se comparan el consumo de salida, la validez y la cobertura de la evidencia necesaria para puntuar

### Requirement: Convertir resultados históricos a la escala de estrellas
El sistema SHALL convertir cada resultado histórico de 0–10 dividiendo su valor entre dos y redondeando al medio punto más cercano, con empates hacia arriba, sin solicitar nuevos análisis ni perder trazabilidad.

#### Scenario: Convertir un resultado entre dos medias estrellas
- **WHEN** un resultado antiguo equivale a 3,25 estrellas
- **THEN** el resultado convertido es 3,5 estrellas y conserva su origen, desglose y evidencia

#### Scenario: Repetir o interrumpir la conversión
- **WHEN** la migración se reintenta o se interrumpe
- **THEN** cada resultado se convierte como máximo una vez y puede recuperarse sin mezclar escalas

#### Scenario: Activar la nueva escala
- **WHEN** se activa la nueva rúbrica
- **THEN** no se generan nuevos análisis de IA solo por la conversión y los resultados existentes siguen accesibles con su versión de origen

### Requirement: Interpretar respuestas JSON delimitadas
El sistema SHALL aceptar para puntuación y organización un objeto JSON válido directamente o contenido íntegramente en un único bloque Markdown de código sin texto externo, y SHALL aplicar la validación vigente antes de guardar resultados.

#### Scenario: JSON delimitado
- **WHEN** el modelo devuelve un único bloque completo etiquetado como JSON o sin etiqueta que contiene un objeto JSON válido
- **THEN** el sistema interpreta el objeto y ejecuta las validaciones habituales sin otra llamada de IA

#### Scenario: Contenido ambiguo
- **WHEN** hay varios bloques, texto adicional, delimitadores incompletos o contenido que no es un objeto
- **THEN** el sistema no selecciona fragmentos arbitrarios ni guarda un resultado sin validación

### Requirement: Solicitar salida estructurada compatible
El sistema SHALL solicitar el esquema JSON de la etapa cuando la ruta configurada lo admita, con una alternativa explícita para rutas incompatibles que conserve las mismas validaciones.

#### Scenario: Ruta incompatible con el esquema
- **WHEN** sin grupo de proveedores la ruta rechaza explícitamente el formato estructurado por incompatibilidad
- **THEN** el sistema puede solicitar el formato compatible una sola vez y conserva el control de errores y validación

#### Scenario: Incompatibilidad con el grupo de proveedores activo
- **WHEN** la ruta principal rechaza el formato requerido
- **THEN** el sistema pasa al respaldo disponible sin repetir la petición en la ruta principal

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

### Requirement: Ajustar la salida de requisitos críticos al formato validado
Las instrucciones de análisis SHALL exigir requisitos críticos y evidencia dentro de los límites de texto que acepta el validador, y el sistema SHALL rechazar de forma segura cualquier salida que los exceda.

#### Scenario: El modelo devuelve un requisito crítico válido
- **WHEN** el modelo describe un requisito crítico
- **THEN** el texto del requisito tiene como máximo 180 caracteres, el estado usa un valor admitido y la evidencia tiene como máximo 240 caracteres

#### Scenario: La salida supera el límite de texto
- **WHEN** el requisito crítico o su evidencia exceden el límite
- **THEN** el sistema no guarda un análisis parcial, registra solo la categoría segura de validación y mantiene genérico el mensaje visible a la persona usuaria

### Requirement: Preservar literales durante la comprobación de reparaciones
El sistema SHALL verificar que una reparación JSON conserva las claves y los valores originales sin alterar el contenido de cadenas, incluso en estructuras anidadas. Si no puede demostrarlo, SHALL rechazar la reparación.

#### Scenario: Puntuación dentro de una cadena
- **WHEN** la respuesta original contiene `{"evidence": "texto, } y más",}` y la reparación cambia la evidencia a `texto} y más`
- **THEN** el sistema rechaza la reparación y no guarda el resultado

#### Scenario: Solo se corrige una coma fuera de la cadena
- **WHEN** la respuesta anterior se repara conservando exactamente el valor `texto, } y más`
- **THEN** el sistema puede aceptar la reparación tras comprobar equivalencia y aplicar las validaciones existentes

#### Scenario: Cadenas y escapes ambiguos
- **WHEN** la respuesta contiene comillas escapadas, barras inversas, secuencias Unicode, delimitadores o estructuras anidadas y la equivalencia no puede demostrarse
- **THEN** el sistema rechaza la reparación sin alterar ni inferir valores

#### Scenario: Se altera una clave o valor anidado
- **WHEN** la reparación añade, elimina o modifica una clave o un valor en cualquier nivel
- **THEN** el sistema rechaza la reparación y conserva la recuperación existente

### Requirement: Usar solo la rúbrica vigente en análisis nuevos
El sistema SHALL usar exclusivamente la rúbrica vigente de cinco estrellas para todo análisis nuevo y SHALL conservar los resultados anteriores solo como historial, sin recalcularlos ni modificarlos.

#### Scenario: Se crea un análisis nuevo
- **WHEN** el sistema solicita una evaluación de compatibilidad
- **THEN** solicita criterios de la rúbrica vigente en pasos de 0,05 estrellas y rechaza respuestas identificadas con otra versión

#### Scenario: Se consulta un análisis histórico
- **WHEN** la persona consulta un análisis creado con una versión anterior de la rúbrica
- **THEN** el sistema presenta los valores y el desglose almacenados sin reevaluarlos ni usar esa versión para análisis nuevos

### Requirement: Conservar análisis completados por perfil
El sistema SHALL reutilizar el análisis completado de una vacante para un perfil sin reevaluarlo por cambios posteriores del perfil, configuración o ficha. La recuperación de evidencia útil para una provisional o una reevaluación explícita SHALL crear un análisis nuevo sin sobrescribir el anterior. Un perfil sin resultado completado SHALL usar su revisión vigente.

#### Scenario: Cambia el perfil después del análisis
- **WHEN** una persona modifica su perfil tras completarse un análisis
- **THEN** el resultado previo sigue visible con su revisión original y no se reanaliza

#### Scenario: Una vacante conocida corresponde a otro perfil
- **WHEN** otro perfil elegible aún no tiene un análisis completado para la vacante
- **THEN** el sistema evalúa ese perfil con su revisión vigente usando la ficha guardada

#### Scenario: Varias tareas coinciden
- **WHEN** varias búsquedas encuentran la misma URL para el mismo perfil al mismo tiempo
- **THEN** el sistema evita crear o ejecutar análisis duplicados

### Requirement: Solicitar JSON estricto en todas las llamadas que esperan JSON
El sistema SHALL solicitar salida mediante JSON Schema estricto adecuado a la operación en toda llamada a OmniRoute cuyo resultado esperado sea un objeto JSON, incluidas puntuación, organización, evidencia, palabras clave, preselección de títulos y reparación. SHALL conservar las validaciones locales y las garantías existentes de integridad de la reparación.

#### Scenario: Solicitud inicial de una etapa JSON
- **WHEN** una etapa solicita un objeto JSON al modelo
- **THEN** la solicitud incluye el esquema estricto de esa etapa y el resultado se valida localmente antes de utilizarlo

#### Scenario: Reparación de JSON
- **WHEN** se realiza una reparación de formato permitida
- **THEN** la solicitud de reparación también pide el esquema estricto aplicable y solo se acepta el resultado si conserva los valores originales de forma demostrable

#### Scenario: Ruta incompatible
- **WHEN** la ruta rechaza explícitamente el formato estructurado por incompatibilidad
- **THEN** se permite como máximo una alternativa sin formato estructurado por llamada y se aplican las mismas validaciones locales

#### Scenario: Error no relacionado con compatibilidad
- **WHEN** se produce un timeout, error de autenticación u otro fallo que no demuestra incompatibilidad del formato
- **THEN** no se activa la alternativa por incompatibilidad y se aplica la política de error y recuperación vigente

### Requirement: Pesos de la rúbrica 3 y aplicación de máximos

El sistema SHALL conservar la distribución de la rúbrica 3 para interpretar el historial y aplicar el máximo más restrictivo cuando coincidan varias condiciones. SHALL separar los criterios de idoneidad de los filtros de elegibilidad.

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

#### Scenario: Coinciden varios máximos
- **WHEN** el resultado tras deducciones es 4,5, falta acreditar una condición obligatoria y el liderazgo es incierto
- **THEN** se aplica el máximo más estricto de 3,5 y se explica en el desglose
- **AND** si el resultado ya era 3, permanece en 3 sin un descuento adicional

### Requirement: Ficha suficiente antes de solicitar una evaluación

El sistema SHALL construir una ficha con campos laborales permitidos, procedencia, versión, señales de conflicto y truncamiento. SHALL excluir HTML y datos crudos de la entrada de evaluación. El extractor vigente SHALL aceptar también una descripción laboral de al menos 80 caracteres con señales concretas de tareas o exigencias si funciones y requisitos no suman 80.

#### Scenario: Ficha breve
- **WHEN** funciones y requisitos suman 68 caracteres y la descripción general solo contiene publicidad
- **THEN** se guardan 3 estrellas provisionales, se explica la insuficiencia y se difiere la organización
- **AND** no se invoca el modelo de puntuación ni se inventa un desglose, y el umbral habitual sigue vigente

#### Scenario: Ficha suficiente pero autoridad incierta
- **WHEN** el contenido alcanza el mínimo pero no confirma mando
- **THEN** se evalúa normalmente y se distingue la incertidumbre de una subordinación demostrada

#### Scenario: Descripción laboral suficiente
- **WHEN** una descripción acredita funciones concretas y supera el mínimo sin secciones separadas
- **THEN** se evalúa conservando la fuente de la descripción sin inventar secciones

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

El sistema SHALL considerar las búsquedas como alternativas sin prioridad por orden. Cuando el título coincide exactamente con una meta, ignorando mayúsculas y espacios exteriores, el modelo recibe esa meta para el análisis. Desde el prompt 14 SHALL comparar metas pertinentes y evaluar las credenciales por separado.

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

#### Scenario: Alternativa no relacionada
- **WHEN** se busca liderar logística o ejercer docencia y la ficha describe reparto individual sin mando acreditado
- **THEN** la docencia no elimina la restricción y el resultado no supera 3 estrellas

#### Scenario: No hay cita verificable de subordinación
- **WHEN** la ficha carece de una frase admisible en descripción o funciones
- **THEN** el esquema solicita cadenas vacías para meta y cita de nivel y se mantiene la validación local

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
- **THEN** se divide por dos la nota original, se regenera la nota visible redondeada a media estrella y se convierten también mínimos, umbrales de descubrimiento y capturas numéricas de reportes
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

### Requirement: Evitar entradas grandes en la ruta de capacidad limitada

Con el grupo activo, el sistema SHALL excluir la ruta principal directa \`groq/openai/gpt-oss-120b\` de la rotación de puntuación cuando el contenido de ambos mensajes supere 27 KiB en UTF-8. SHALL conservar toda la evidencia, los controles de admisión y el único respaldo disponible.

#### Scenario: Entrada de puntuación extensa
- **WHEN** los mensajes de puntuación suman 30 207 bytes
- **THEN** se elige otro principal disponible o el respaldo y no se consume una petición de prueba

#### Scenario: Entrada dentro del umbral
- **WHEN** los mensajes suman 27 648 bytes o menos
- **THEN** se conserva la rotación habitual

### Requirement: Verificación del alcance del cargo
El sistema SHALL limitar a cuatro estrellas una ficha evaluable sin funciones verificables y a tres la ejecución individual o brecha afirmativa de nivel ante metas exclusivas de mando sin autoridad confirmada. Se conservarán límites inferiores.
#### Scenario: Reparto en requisitos
- **WHEN** los requisitos asignan entregas al mensajero y solo se busca mando logístico
- **THEN** el máximo es tres y se conserva la procedencia.
#### Scenario: Meta aceptada
- **WHEN** se busca explícitamente ese cargo
- **THEN** no se penaliza la experiencia adicional.

### Requirement: Recuperación de rutas de puntuación
El sistema SHALL distinguir un rechazo aislado de fallos repetidos sin ampliar los intentos.
#### Scenario: Salida inválida
- **WHEN** una ruta falla la validación por primera vez
- **THEN** la pausa de puntuación es breve y se permite como máximo un respaldo.

### Requirement: Coherencia de evidencia y máximos
El sistema SHALL evitar deducciones por ausencia declarada de evidencia y máximos ante brechas afirmativas de nivel sin cambiar pesos.
#### Scenario: Ausencia de certificado
- **WHEN** la justificación solo indica que el certificado no figura
- **THEN** se registra sin_evidencia sin deducir por contradicción.
#### Scenario: Alcance inferior
- **WHEN** hay una brecha de nivel afirmada aunque el cargo incluya mando y no se aceptó explícitamente ese nivel
- **THEN** se aplica como máximo cuatro sin elevar un límite previo.

### Requirement: Transporte compacto de evidencia
El sistema SHALL preservar las fuentes, identificadores y criterios de los hechos y medir el tamaño final para seleccionar la ruta.
#### Scenario: Exceso de tamaño
- **WHEN** la entrada compacta aún supera el límite de Groq
- **THEN** se elige otra ruta sin recortar citas.

### Requirement: Cita para una deducción
Al evaluar el perfil, el sistema SHALL comprobar que la incompatibilidad esté sustentada por una cita de la evidencia seleccionada.
#### Scenario: Evidencia ajena al requisito
- **WHEN** la incompatibilidad para una licencia se atribuye a una restricción horaria
- **THEN** se conserva la explicación para auditoría y no se aplica la deducción.

### Requirement: Distinguir presentación y trabajo
El sistema SHALL excluir presentaciones corporativas de la evidencia laboral y conservar las funciones contiguas.
#### Scenario: Solo presentación
- **WHEN** no queda contenido laboral suficiente
- **THEN** se obtiene un resultado provisional sin IA.

### Requirement: Verificar conflictos entre fuentes
El sistema SHALL admitir formulaciones equivalentes si ambas fuentes prueban una incompatibilidad inequívoca.
#### Scenario: Nivel de inglés
- **WHEN** el mínimo obligatorio supera el nivel documentado y el modelo declara la contradicción
- **THEN** se deduce una vez con trazabilidad al perfil y a la oferta.

### Requirement: Recuperación tras un acierto
El sistema SHALL limitar la escalada de pausas a fallos consecutivos de calidad por ruta de puntuación.
#### Scenario: Fallos intermitentes
- **WHEN** un acierto separa dos fallos de puntuación
- **THEN** el segundo recibe la pausa inicial y se respetan las cuotas.

### Requirement: Calibrar siete criterios
La aplicación SHALL ponderar funciones, competencias, experiencia comparable, responsabilidad, objetivos, educación y preferencias con 25, 20, 20, 15, 10, 5 y 5 por ciento y mostrar confianza separada.

#### Scenario: Práctica incompatible
- **WHEN** un profesional sénior recibe una práctica sin solicitar ese nivel
- **THEN** el máximo es 1,5 estrellas, conservando la evidencia.

### Requirement: Recuperar y auditar evidencia
Ramper Job SHALL conservar procedencia, distinguir ausencia de contradicción en notas bajas y validar decimales sin redondear la salida del proveedor.
#### Scenario: Ficha vacía con resumen laboral
- **WHEN** el detalle solo contiene ruido y la tarjeta identifica tareas suficientes
- **THEN** usar el resumen con confianza limitada y preservar el original
#### Scenario: Nota baja sin funciones
- **WHEN** falta evidencia funcional y el resultado es de media estrella
- **THEN** señalar incertidumbre sin cambiar los puntos

### Requirement: Recuperación selectiva y revisión del ajuste
El sistema SHALL recuperar solo fichas vigentes incompletas y señalar la incertidumbre sin cambiar pesos.
#### Scenario: Mejora de ficha provisional
- **WHEN** el detalle público de la misma vacante aporta contenido suficiente
- **THEN** conservar la tarjeta y el historial y encolar una nueva evaluación
#### Scenario: Información insuficiente
- **WHEN** la fuente no aporta evidencia nueva o cambia de vacante
- **THEN** no reemplazar el contenido ni gastar una evaluación
#### Scenario: Alcance incierto
- **WHEN** un puesto individual puntúa alto para metas de mando sin autoridad verificable
- **THEN** indicar que se debe revisar la responsabilidad

### Requirement: Comprobar trabajo individual y competencias transferibles
El sistema SHALL limitar a 2,5 estrellas el trabajo individual demostrado para metas exclusivamente de mando y preservar máximos inferiores. SHALL señalar coincidencias literales relevantes en notas bajas sin inventar experiencia ni sumar puntos.
#### Scenario: Trabajo operativo
- **WHEN** hay una tarea concreta y ejecución individual explícita, sin evidencia de autoridad ni alternativa pertinente aceptada
- **THEN** se muestra el límite si modifica la puntuación y se conserva el desglose
#### Scenario: Autoridad desconocida
- **WHEN** solo falta la mención de equipo o existe una alternativa individual aceptada
- **THEN** el máximo nuevo no se aplica
#### Scenario: Posible falso negativo
- **WHEN** una evaluación de hasta media estrella no acredita funciones y la tarea comparte una herramienta con la evidencia literal del perfil
- **THEN** se señala la coincidencia para revisión sin acreditar requisitos por semejanza
