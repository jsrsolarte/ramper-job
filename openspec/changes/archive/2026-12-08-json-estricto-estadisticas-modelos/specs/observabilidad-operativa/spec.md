# Spec Delta

## ADDED Requirements

### Requirement: Registrar procedencia verificable de cada llamada JSON
El sistema SHALL registrar para cada llamada JSON inicial, alternativa y de reparación su etapa, modelo solicitado, resultado y categoría segura de error, y SHALL guardar el modelo efectivo, proveedor y motivo de finalización solo cuando la respuesta o metadatos verificables de OmniRoute los proporcionen. SHALL identificar por separado los intentos de una misma operación y no atribuir un modelo por inferencia temporal o por el alias `auto`.

#### Scenario: OmniRoute identifica el modelo efectivo
- **WHEN** una respuesta de `auto` identifica de forma verificable el modelo que respondió
- **THEN** el intento conserva el modelo solicitado y el modelo efectivo por separado, junto con el proveedor y motivo de finalización si están disponibles

#### Scenario: Metadatos ausentes o no verificables
- **WHEN** un modelo, proveedor o motivo no está disponible o no se puede asociar con certeza a la llamada
- **THEN** se registra como desconocido y no se inventa ni se atribuye a un modelo específico

#### Scenario: Reintento o reparación usa otro modelo
- **WHEN** una operación realiza varias llamadas y cada una tiene metadatos propios
- **THEN** cada llamada conserva sus propios metadatos y resultado, sin asignar el modelo de una a otra

#### Scenario: Protección de contenido privado
- **WHEN** se registran métricas o se muestran estadísticas
- **THEN** no se guardan ni exponen prompts, respuestas, CV, datos de perfil, contenido de vacantes, credenciales ni tokens de acceso

### Requirement: Consultar estadísticas administrativas por modelo
El sistema SHALL ofrecer a administración estadísticas agregadas de llamadas por modelo efectivo, proveedor cuando se conozca, etapa y resultado, incluyendo éxitos, errores por categoría, reintentos, reparaciones y cantidad de muestras, con periodo explícito y grupo de procedencia desconocida. SHALL permitir comparar tasas con denominadores claros y distinguir las llamadas de reparación de las iniciales.

#### Scenario: Comparar modelos que respondieron mediante auto
- **WHEN** administración consulta un periodo con llamadas atribuibles a diferentes modelos efectivos
- **THEN** observa el número de llamadas y éxitos o errores por modelo y etapa, junto con el total y la tasa correspondiente

#### Scenario: Parte de la muestra carece de atribución
- **WHEN** algunas llamadas no informan modelo efectivo
- **THEN** el panel presenta su conteo como desconocido y no las incluye en el denominador de otro modelo

#### Scenario: Histórico anterior sin metadatos
- **WHEN** se consultan intentos anteriores al registro de procedencia
- **THEN** se muestran como desconocidos o se indica claramente que no forman parte de la muestra, sin reconstruir su modelo
