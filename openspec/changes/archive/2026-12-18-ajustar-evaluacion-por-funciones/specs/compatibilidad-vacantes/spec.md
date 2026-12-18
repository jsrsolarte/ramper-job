## MODIFIED Requirements

### Requirement: Ficha suficiente antes de solicitar una evaluación

El sistema SHALL construir una ficha con campos laborales permitidos, procedencia, versión, señales de conflicto y truncamiento. SHALL excluir HTML y datos crudos de la entrada de evaluación. El extractor 2 SHALL aceptar también una descripción laboral de al menos 80 caracteres con señales concretas de tareas o exigencias si funciones y requisitos no suman 80.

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

## ADDED Requirements

### Requirement: Evitar entradas grandes en la ruta de capacidad limitada

Con el grupo activo, el sistema SHALL excluir la ruta principal directa \`groq/openai/gpt-oss-120b\` de la rotación de puntuación cuando el contenido de ambos mensajes supere 20 KiB en UTF-8. SHALL conservar toda la evidencia, los controles de admisión y el único respaldo disponible.

#### Scenario: Entrada de puntuación extensa
- **WHEN** los mensajes de puntuación suman 30 207 bytes
- **THEN** se elige otro principal disponible o el respaldo y no se consume una petición de prueba

#### Scenario: Entrada dentro del umbral
- **WHEN** los mensajes suman 20 480 bytes o menos
- **THEN** se conserva la rotación habitual
