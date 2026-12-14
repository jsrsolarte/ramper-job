# Spec Delta

## Purpose

Permitir que las personas reporten evaluaciones de vacantes que consideren incorrectas y que administración revise esos casos para mejorar la calidad del sistema.

## ADDED Requirements

### Requirement: Reportar un análisis propio
El sistema SHALL permitir a una persona reportar un análisis visible de su propio perfil indicando un motivo y, opcionalmente, una explicación breve. SHALL ofrecer al menos los motivos puntuación demasiado alta, puntuación demasiado baja, datos de la oferta incorrectos y explicación o evidencia incorrecta, además de otro motivo.

#### Scenario: Enviar un reporte
- **WHEN** la persona selecciona un motivo y envía el reporte de su análisis
- **THEN** el sistema lo guarda, confirma su recepción y conserva la relación con la evaluación concreta

#### Scenario: Describir el problema
- **WHEN** la persona añade una explicación opcional
- **THEN** el sistema valida un límite razonable, conserva el texto como contenido no confiable y lo presenta de forma segura a administración

#### Scenario: Intento de reportar un análisis ajeno
- **WHEN** una persona intenta reportar un análisis que no pertenece a su perfil
- **THEN** el sistema rechaza la solicitud sin revelar su contenido

### Requirement: Evitar duplicados y conservar contexto del análisis
El sistema SHALL admitir como máximo un reporte activo por persona y análisis, permitir consultar y editar su motivo y explicación mientras esté pendiente, y conservar el puntaje visible, condición provisional cuando corresponda, versión de rúbrica y fecha del análisis reportado. Un análisis nuevo SHALL poder recibir un reporte independiente.

#### Scenario: Repetir el envío
- **WHEN** la persona intenta reportar nuevamente un análisis que ya tiene un reporte activo
- **THEN** el sistema muestra el reporte existente y permite editarlo mientras esté pendiente sin crear un duplicado

#### Scenario: Análisis con puntuación provisional
- **WHEN** se reporta un análisis de tres estrellas provisionales por información insuficiente
- **THEN** el reporte conserva que la puntuación era provisional y no la presenta como definitiva

#### Scenario: Cambia el análisis posteriormente
- **WHEN** existe un análisis distinto o cambia la configuración después del reporte
- **THEN** el reporte sigue identificando la evaluación que originó el desacuerdo y conserva su contexto

### Requirement: Revisar reportes en administración
El sistema SHALL ofrecer a administración una bandeja con reportes ordenados por fecha, filtros por estado y motivo, contexto de la evaluación y estados pendiente, en revisión, atendido y cerrado sin cambios. SHALL registrar quién y cuándo modificó el estado y permitir una nota interna opcional.

#### Scenario: Revisar un caso
- **WHEN** una persona administradora abre un reporte
- **THEN** ve la vacante y el análisis reportados, su versión, puntuación, motivo y explicación disponible, y puede registrar el estado de revisión

#### Scenario: Consultar tendencias
- **WHEN** administración consulta el resumen de reportes
- **THEN** ve conteos por estado y motivo para un periodo explícito, sin considerar varios envíos duplicados como casos independientes

#### Scenario: Persona sin privilegios administrativos
- **WHEN** una persona no administradora intenta consultar o modificar la bandeja
- **THEN** el sistema deniega el acceso y no muestra reportes ajenos

### Requirement: Aislar el reporte de decisiones automáticas
El sistema SHALL NOT modificar automáticamente estrellas, estado de seguimiento, umbral ni resultados históricos al recibir o revisar un reporte, y SHALL NOT enviar el texto o datos personales a modelos o servicios externos automáticamente.

#### Scenario: Reportar una calificación
- **WHEN** se envía o cambia el estado de un reporte
- **THEN** el análisis y el seguimiento permanecen sin cambios y no se inicia una nueva evaluación por ese hecho

#### Scenario: Utilizar casos para calibración
- **WHEN** administración selecciona ejemplos para una evaluación posterior
- **THEN** los casos se revisan y minimizan antes de su uso, y una etiqueta propuesta por IA no sustituye la revisión humana

### Requirement: Eliminar datos del reporte junto con su titular o análisis
El sistema SHALL restringir el acceso a reportes y eliminar el texto y vínculos personales cuando se elimine la cuenta o el análisis asociado, sin dejar copias de comentarios en registros operativos o telemetría.

#### Scenario: Se elimina el análisis o la cuenta
- **WHEN** se elimina el análisis reportado o la cuenta titular mediante sus flujos autorizados
- **THEN** se eliminan los reportes asociados y sus notas personales
