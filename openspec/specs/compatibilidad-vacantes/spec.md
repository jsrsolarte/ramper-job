# Compatibilidad de vacantes Specification

## Purpose

Evalúa qué tan bien se ajusta una vacante al CV y las preferencias de una persona, y prepara información legible para apoyar su búsqueda laboral.

## Requirements

### Requirement: Análisis por perfil mediante el servicio de IA
El sistema SHALL solicitar al modelo de IA configurado mediante OmniRoute un puntaje de compatibilidad por perfil separado de la organización de la publicación. Una vez guardado el puntaje, SHALL solicitar la organización de forma asíncrona cuando alcance el mínimo vigente del perfil.

#### Scenario: Vacante analizada para un perfil
- **WHEN** existe una vacante elegible y un perfil con CV y preferencias vigentes
- **THEN** el sistema solicita primero el puntaje de compatibilidad y conserva el resultado aunque la organización siga pendiente

#### Scenario: Puntaje alcanza el mínimo del perfil
- **WHEN** el puntaje guardado es igual o superior al mínimo vigente del perfil
- **THEN** el sistema encola la organización de la publicación sin retrasar la disponibilidad del puntaje

#### Scenario: Puntaje queda bajo el mínimo del perfil
- **WHEN** el puntaje guardado es inferior al mínimo vigente del perfil
- **THEN** el sistema conserva el puntaje y sus razones sin solicitar todavía la organización de la publicación

#### Scenario: El mínimo del perfil disminuye
- **WHEN** una persona reduce su mínimo y existen puntajes guardados que ahora lo alcanzan sin organización disponible
- **THEN** el sistema encola la organización pendiente de esos resultados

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
El sistema SHALL conservar para cada análisis un puntaje de 0.0 a 10.0 con una cifra decimal, el desglose y evidencia de la rúbrica, razones de coincidencia, requisitos críticos y deducciones aplicadas.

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
- **THEN** asigna precisión definida en la rúbrica dentro de los máximos de cada criterio: 2 para competencias y habilidades, 1 para experiencia, 1 para alineación, 0,5 para educación requerida y 0,5 para otros criterios explícitos, excluyendo ubicación y modalidad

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
El sistema SHALL calcular el puntaje final como la suma de los puntos por criterio menos las deducciones críticas configuradas, limitado al intervalo de 0 a 5, redondeado al medio punto más cercano, con empates hacia arriba.

#### Scenario: Suma válida
- **WHEN** el modelo devuelve puntajes válidos dentro de los límites de cada criterio
- **THEN** el puntaje guardado es la suma de los criterios menos las deducciones y se encuentra entre 0 y 5 en incrementos de 0,5

#### Scenario: Desglose inválido
- **WHEN** el modelo omite un criterio, devuelve puntos fuera de sus límites o un estado no admitido
- **THEN** el sistema rechaza el análisis como inválido y no guarda un puntaje parcial

#### Scenario: Puntaje o deducción inválidos
- **WHEN** un puntaje o deducción tiene una precisión no admitida o excede los límites versionados
- **THEN** el sistema rechaza el análisis y no guarda un puntaje parcial

### Requirement: Conservar la versión de rúbrica aplicada
El sistema SHALL conservar en cada análisis la versión de configuración y rúbrica, además del desglose de criterios, requisitos críticos, deducciones y evidencia, para explicar el resultado.

#### Scenario: Análisis guardado
- **WHEN** un análisis se completa correctamente
- **THEN** queda asociada la versión exacta utilizada junto a sus criterios, puntajes, estados, requisitos críticos, deducciones y evidencia

### Requirement: Aplicar deducciones solo por requisitos críticos explícitos
El sistema SHALL aplicar deducciones configuradas únicamente por requisitos laborales explícitos, críticos para el cargo y directamente contradichos por evidencia del perfil.

#### Scenario: Administrador configura la deducción crítica
- **WHEN** una persona administradora versiona la rúbrica con un peso de deducción
- **THEN** el sistema guarda ese peso en la configuración y calcula la deducción sin dejar que el modelo elija su magnitud

#### Scenario: Requisito crítico contradicho con evidencia
- **WHEN** la publicación establece explícitamente un requisito laboral obligatorio y la evidencia del perfil lo contradice
- **THEN** el sistema aplica la deducción configurada y conserva el requisito, la evidencia y los puntos restados

#### Scenario: Requisito obligatorio sin evidencia
- **WHEN** la publicación establece un requisito obligatorio pero el perfil no permite confirmarlo ni contradecirlo
- **THEN** el sistema lo marca como pendiente de verificar y no resta puntos

#### Scenario: Requisito no explícito o ajeno al cargo
- **WHEN** una condición no es explícitamente obligatoria o no se relaciona con las funciones del cargo
- **THEN** el sistema no la clasifica como requisito crítico ni aplica una deducción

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
El sistema SHALL solicitar al modelo solo las evidencias y razones principales necesarias para sustentar cada criterio, el puntaje y las deducciones, evitando explicaciones secundarias o repetidas sin imponer un límite de longitud.

#### Scenario: Evidencia breve sustenta un criterio
- **WHEN** una evidencia concreta basta para explicar el resultado de un criterio
- **THEN** la respuesta conserva esa evidencia de forma directa sin agregar contexto redundante ni una narración extensa

#### Scenario: Un criterio requiere varios elementos de evidencia
- **WHEN** más de un elemento es necesario para justificar el puntaje o una deducción
- **THEN** la respuesta conserva todos los elementos relevantes y omite detalles que no cambian la justificación

#### Scenario: No hay evidencia suficiente
- **WHEN** el CV no permite confirmar o contradecir un requisito
- **THEN** la respuesta conserva el estado de falta de evidencia sin inventar detalles para completar la explicación

#### Scenario: Se verifica el consumo de salida
- **WHEN** se compara la nueva instrucción con la versión anterior en una muestra representativa de análisis
- **THEN** el formato requerido sigue siendo válido y el consumo medio de tokens de salida disminuye sin pérdida de evidencia necesaria para puntuar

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
- **WHEN** la ruta rechaza explícitamente el formato estructurado por incompatibilidad
- **THEN** el sistema puede solicitar el formato compatible una sola vez y conserva el control de errores y validación

### Requirement: Reparar sintaxis sin reevaluar
Si el contenido directo o el interior de un único bloque Markdown inequívoco sigue siendo sintácticamente inválido después de la normalización local, el sistema SHALL realizar una única llamada de reparación por respuesta original, con instrucciones de conservar los datos y sin volver a evaluar el perfil o la vacante. La salida SHALL superar las validaciones existentes antes de guardarse.

#### Scenario: El bloque sigue teniendo JSON inválido
- **WHEN** se retiran localmente los delimitadores de un único bloque y el contenido sigue siendo sintácticamente inválido
- **THEN** el sistema solicita una sola reparación de formato a la IA sin repetir la evaluación

#### Scenario: Reparación exitosa
- **WHEN** la reparación devuelve un objeto válido y verificablemente preserva los valores y evidencia de la respuesta original
- **THEN** el sistema valida la rúbrica o la organización y guarda el resultado solo si cumple sus reglas

#### Scenario: Reparación no verificable o fallida
- **WHEN** la reparación falla, altera o inventa contenido, o no es posible verificar que preserva la evaluación original
- **THEN** el sistema rechaza el resultado y conserva la política de recuperación y vencimiento existente

#### Scenario: JSON válido pero rúbrica inválida
- **WHEN** el JSON se interpreta correctamente pero incumple la rúbrica o el esquema de organización
- **THEN** el sistema rechaza el resultado sin invocar la reparación sintáctica

#### Scenario: Error de transporte
- **WHEN** la llamada original falla por timeout, conexión o error HTTP
- **THEN** el sistema aplica la recuperación existente sin solicitar reparación de una respuesta inexistente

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
- **THEN** solicita la rúbrica vigente de 0 a 5 puntos en incrementos de medio punto y rechaza respuestas identificadas con otra versión

#### Scenario: Se consulta un análisis histórico
- **WHEN** la persona consulta un análisis creado con una versión anterior de la rúbrica
- **THEN** el sistema presenta los valores y el desglose almacenados sin reevaluarlos ni usar esa versión para análisis nuevos

### Requirement: Conservar análisis completados por perfil
El sistema SHALL reutilizar el análisis completado de una vacante para un perfil sin reevaluarlo por cambios posteriores del perfil, configuración o ficha. Un perfil sin resultado completado SHALL usar su revisión vigente.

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
