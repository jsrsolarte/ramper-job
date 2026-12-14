# Spec Delta

## ADDED Requirements

### Requirement: Exigir criterios mínimos al guardar el perfil
El sistema SHALL permitir que cada aspirante agregue y quite frases independientes que describan cargos, áreas o condiciones de búsqueda. Antes de guardar, SHALL exigir al menos una frase y SHALL exigir que cada frase contenga dos o más palabras; SHALL mostrar errores junto al campo y conservar lo escrito sin guardar cambios cuando la validación falle.

#### Scenario: Agregar frases al perfil
- **WHEN** el aspirante guarda una o más frases de dos o más palabras
- **THEN** el sistema conserva cada frase por separado en la revisión vigente

#### Scenario: Quitar una frase
- **WHEN** el aspirante elimina una frase válida y guarda
- **THEN** el sistema conserva las frases restantes en la revisión vigente

#### Scenario: Falta una frase válida
- **WHEN** la lista está vacía o alguna frase contiene menos de dos palabras
- **THEN** el sistema rechaza el guardado, identifica el error de forma accesible y conserva el contenido enviado

### Requirement: Exigir una ubicación incluso para preferencias remotas
El sistema SHALL permitir registrar varias ubicaciones de interés y si el aspirante acepta vacantes remotas. SHALL exigir al menos una ubicación para guardar el perfil, incluso si acepta remoto; remoto describe una modalidad y no reemplaza la ubicación.

#### Scenario: Buscar en varias ubicaciones
- **WHEN** el perfil guarda varias ubicaciones válidas
- **THEN** el sistema las considera en las búsquedas y el análisis de compatibilidad

#### Scenario: Aceptar trabajo remoto
- **WHEN** el aspirante acepta vacantes remotas y guarda una ubicación
- **THEN** el análisis puede considerar vacantes remotas junto con la ubicación registrada

#### Scenario: No aceptar trabajo remoto
- **WHEN** el aspirante no acepta vacantes remotas
- **THEN** el sistema conserva esa preferencia y aplica las reglas de elegibilidad vigentes

#### Scenario: Guardar sin ubicación
- **WHEN** se intenta guardar un perfil sin ubicaciones y con cualquier preferencia de remoto
- **THEN** el sistema rechaza el guardado y explica que se debe agregar una ciudad o región

#### Scenario: Perfil histórico incompleto
- **WHEN** un perfil guardado antes de esta regla tiene frases o ubicaciones incompletas
- **THEN** el sistema conserva sus datos y búsquedas existentes hasta que la persona intente guardar cambios, momento en que exige corregir los campos
