# Spec Delta

## MODIFIED Requirements

### Requirement: Evaluación con una rúbrica fija y versionada
El sistema SHALL enviar al modelo una rúbrica común y versionada, y exigir una evaluación por criterio con puntaje de precisión definida en la rúbrica, estado de evidencia y soporte basado en el CV y la vacante. La rúbrica SHALL dar mayor peso al ajuste del cargo y nivel buscados que al criterio individual de competencias.

#### Scenario: Se evalúa una vacante elegible
- **WHEN** el sistema solicita un análisis de compatibilidad
- **THEN** envía la misma versión vigente de la rúbrica para todos los perfiles y vacantes analizados con esa configuración

#### Scenario: Se evalúa una habilidad o experiencia requerida
- **WHEN** el modelo evalúa los criterios de la rúbrica
- **THEN** asigna puntos con precisión de 0,05 dentro de estos máximos: 2 para afinidad del cargo y nivel, 1,5 para competencias y habilidades, 0,75 para experiencia relevante, 0,5 para educación requerida y 0,25 para otros criterios explícitos, excluyendo ubicación y modalidad

#### Scenario: Criterio no requerido o no aplicable
- **WHEN** la vacante no establece un requisito educativo ni existe otro criterio explícito del perfil que corresponda evaluar
- **THEN** el criterio aplicable recibe su máximo de puntos y queda marcado como `no_aplica`

#### Scenario: Falta evidencia en el CV
- **WHEN** el CV revisado proporciona evidencia suficiente para concluir que no aporta soporte para un criterio aplicable
- **THEN** el criterio recibe cero puntos, queda marcado como `sin_evidencia` y el sistema distingue esa ausencia de una contradicción explícita

#### Scenario: Evidencia contradice un requisito
- **WHEN** la evidencia disponible contradice un criterio aplicable
- **THEN** el criterio recibe cero puntos y queda marcado como `contradicho` con evidencia que sustente la contradicción

#### Scenario: Ubicación ya validada
- **WHEN** el sistema calcula compatibilidad para una vacante que superó la elegibilidad de ubicación o modalidad
- **THEN** no añade ni resta puntos por ubicación o modalidad en la rúbrica

### Requirement: Puntaje final calculado por el sistema
El sistema SHALL calcular el puntaje final como la suma de los puntos por criterio menos las deducciones críticas configuradas, limitado al intervalo de 0 a 5, redondeado al medio punto más cercano, con empates hacia arriba. Si la información esencial es insuficiente para valorar funciones y afinidad, SHALL asignar en cambio 3 estrellas provisionales con la explicación correspondiente.

#### Scenario: Suma válida
- **WHEN** el modelo devuelve puntajes válidos dentro de los límites de cada criterio y hay información esencial suficiente
- **THEN** el puntaje guardado es la suma de los criterios menos las deducciones y se encuentra entre 0 y 5 en incrementos de 0,5

#### Scenario: Desglose inválido
- **WHEN** el modelo omite un criterio, devuelve puntos fuera de sus límites o un estado no admitido
- **THEN** el sistema rechaza el análisis como inválido y no guarda un puntaje parcial

#### Scenario: Puntaje o deducción inválidos
- **WHEN** un puntaje o deducción tiene una precisión no admitida o excede los límites versionados
- **THEN** el sistema rechaza el análisis y no guarda un puntaje parcial

## ADDED Requirements

### Requirement: Enviar al modelo solo datos pertinentes de la oferta
El sistema SHALL construir para puntuación y organización una entrada explícita de datos laborales normalizados, limitada a los campos pertinentes para cada operación y fuente y a sus señales de calidad; SHALL NOT enviar la página completa, HTML, reseñas, publicidad, navegación o contenido ajeno a la oferta. SHALL conservar los límites y el aislamiento de la evidencia de perfil existentes.

#### Scenario: Ficha con contenido ajeno
- **WHEN** una ficha incluye requisitos junto con valoraciones, reseñas o navegación
- **THEN** la entrada al modelo contiene únicamente campos laborales pertinentes y no incluye esos bloques ajenos

#### Scenario: Dato incompleto o contradictorio
- **WHEN** una condición necesaria está ausente, truncada o en conflicto
- **THEN** la entrada comunica esa incertidumbre y el modelo no recibe una afirmación inventada o una representación de datos inciertos como confirmados

### Requirement: Valorar cargo y nivel buscados sin penalizar automáticamente sobrecualificación
El sistema SHALL evaluar familia del cargo y responsabilidad frente a las preferencias explícitas de la persona y separar esta afinidad de su capacidad para cumplir requisitos. SHALL NOT deducir que una persona rechaza un puesto solo porque su trayectoria supera los mínimos, ni inferir un nivel deseado que contradiga sus preferencias explícitas.

#### Scenario: Cargo auxiliar frente a preferencias directivas
- **WHEN** la oferta describe un cargo auxiliar y la persona busca expresamente dirección, gerencia y coordinación, sin indicar interés en cargos auxiliares
- **THEN** el análisis identifica la diferencia de familia o responsabilidad con evidencia y la refleja en afinidad, aunque la persona cumpla los mínimos de experiencia y educación

#### Scenario: Persona busca expresamente un cambio de nivel
- **WHEN** la persona expresa interés en un cargo de menor responsabilidad que sus puestos anteriores
- **THEN** el sistema evalúa la oferta según esa preferencia y no reduce el puntaje solo por superar los mínimos

#### Scenario: Preferencia o responsabilidad incierta
- **WHEN** las preferencias o la publicación no permiten determinar el nivel buscado o el de la vacante
- **THEN** el sistema declara la incertidumbre, no inventa una incompatibilidad y aplica el tratamiento de calidad establecido para la ficha

### Requirement: Calibrar penalización por desajuste de nivel sin doble castigo
El sistema SHALL evaluar en calibración una penalización limitada por diferencias sustanciales y sustentadas entre la responsabilidad del cargo y las preferencias explícitas, incluyendo casos de puestos auxiliares o de asesoría. Antes de usarla SHALL fijar sus límites y evitar duplicar el castigo que ya figure en afinidad; SHALL NOT aplicarla únicamente por tener más estudios o experiencia, por el título aislado o cuando exista interés explícito en ese nivel.

#### Scenario: Puesto auxiliar frente a nivel directivo buscado
- **WHEN** una oferta con funciones auxiliares verificadas se compara con preferencias explícitas de dirección o coordinación sin interés declarado en nivel auxiliar
- **THEN** la calibración considera una penalización por desajuste de nivel, con evidencia del perfil y de las funciones y un tope conjunto con la pérdida por afinidad

#### Scenario: Asesoría de alcance desconocido
- **WHEN** una oferta se denomina «asesor» pero sus funciones o nivel de responsabilidad no están claros
- **THEN** el sistema no infiere automáticamente que sea un cargo inferior y declara la incertidumbre

#### Scenario: Interés explícito en cambiar de nivel
- **WHEN** la persona busca expresamente una posición de menor responsabilidad
- **THEN** el sistema no penaliza la posición por el nivel de sus cargos anteriores

### Requirement: Evaluar requisitos de idioma con evidencia y sin duplicar deducciones
El sistema SHALL comparar los requisitos lingüísticos obligatorios de la oferta con evidencia trazable y comparable del perfil. SHALL aplicar la deducción crítica configurada solo cuando se demuestre una contradicción explícita y vigente; SHALL señalar para verificación la ausencia o insuficiencia de evidencia y SHALL NOT deducir ni reducir puntos de ningún criterio únicamente por desconocer el nivel de idioma, ni deducir dos veces por el mismo requisito.

#### Scenario: Idioma requerido satisfecho
- **WHEN** una oferta exige inglés B1+ y el perfil acredita inglés B2 comparable y vigente
- **THEN** el sistema considera satisfecho el requisito y no aplica una deducción por idioma

#### Scenario: Nivel documentado insuficiente
- **WHEN** la oferta exige inglés C1 de forma obligatoria y existe evidencia comparable, vigente y explícita de que el nivel actual es B2
- **THEN** el sistema registra la contradicción y la deducción configurada, con ambas evidencias y sin deducir de nuevo por la misma exigencia

#### Scenario: Idioma desconocido o evidencia no concluyente
- **WHEN** el perfil no indica nivel de idioma o la evidencia está incompleta o desactualizada
- **THEN** el sistema conserva evidencia de que el idioma debe verificarse, no afirma que la persona incumpla y no reduce la puntuación ni aplica deducción por ese dato desconocido

### Requirement: Calibrar con ejemplos revisados de César y casos diversos
El sistema SHALL permitir evaluar los pesos propuestos con una muestra autorizada y minimizada de vacantes reales de César, complementada con ejemplos sintéticos o de otros perfiles autorizados, etiquetas revisadas por una persona y una muestra de evaluación separada.

#### Scenario: Una IA propone etiquetas de calibración
- **WHEN** un modelo propone la afinidad o penalización esperadas de un ejemplo
- **THEN** conserva su justificación y la etiqueta queda provisional hasta su revisión humana; no se presume correcta por la capacidad del modelo

### Requirement: Asignar tres estrellas cuando la información esencial sea insuficiente
El sistema SHALL distinguir la ausencia demostrada de evidencia de la imposibilidad de evaluar por ficha o extracción incompleta. Si falta información esencial para valorar funciones y afinidad, SHALL asignar exactamente 3 estrellas provisionales, registrar que la información es insuficiente y explicar qué falta. SHALL aplicar los filtros y el umbral de descarte habituales a esa puntuación y SHALL NOT inventar evidencia para justificarla.

#### Scenario: La ficha carece de funciones verificables
- **WHEN** la descripción no aporta información suficiente para valorar las funciones y no puede recuperarse de la fuente con confianza
- **THEN** el sistema asigna 3 estrellas provisionales y explica la insuficiencia

#### Scenario: Filtrar o descartar una puntuación provisional
- **WHEN** una vacante tiene 3 estrellas provisionales
- **THEN** participa en el filtro exacto de 3 estrellas y en el umbral de descarte como cualquier otra vacante de 3 estrellas

#### Scenario: Solo se desconoce un idioma
- **WHEN** el nivel de idioma es desconocido pero existe suficiente información para evaluar los demás criterios
- **THEN** el sistema calcula la puntuación habitual sin penalizar el idioma desconocido y registra que debe verificarse, sin sustituirla automáticamente por 3 estrellas

### Requirement: Evaluar una segunda revisión selectiva antes de adoptarla
El sistema SHALL evaluar con un conjunto representativo y etiquetado una segunda revisión para casos dudosos, comparando contra una única evaluación y registrando calidad, errores, latencia y consumo. SHALL NOT activar automáticamente una segunda revisión en todas las vacantes ni asumir que dos llamadas al mismo modelo constituyen evidencia independiente.

#### Scenario: Puntaje alto y afinidad contradictoria
- **WHEN** el resultado inicial asigna puntaje alto pero su evidencia describe una diferencia sustancial de cargo o nivel
- **THEN** el caso se incluye entre los candidatos de la evaluación comparativa de segunda revisión

#### Scenario: Evaluar beneficios y costos
- **WHEN** se compara una segunda revisión con el análisis único
- **THEN** se miden falsos positivos, falsos negativos, desacuerdos, latencia y consumo sobre los mismos ejemplos y se documentan criterios de aceptación antes de decidir su adopción

#### Scenario: La revisión adicional falla o discrepa
- **WHEN** un experimento de segunda revisión falla, es inválido o discrepa del primero
- **THEN** se registra el resultado como incierto para el experimento y no se sobrescribe automáticamente el análisis histórico ni se fabrica un consenso
