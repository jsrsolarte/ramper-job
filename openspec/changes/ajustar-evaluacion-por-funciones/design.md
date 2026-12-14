## Context
La prueba de referencia en staging otorgó cinco estrellas al reparto individual con metas de coordinación y docencia. Las ofertas con solo descripción se quedaron en tres provisionales.

## Goals / Non-Goals
Mejorar la selección de metas y el formato sin alterar rúbrica ni pesos.

## Decisions
Conservar el cambio voluntario y el mando acreditado. Separar ejecución individual documentada (máximo 3), autoridad incierta (4) y subordinación probada (2,5). Usar la misma selección al construir la solicitud y al guardar. Si no existen citas admisibles, restringir ambos campos de nivel a cadenas vacías. Conservar el texto laboral, su origen y las referencias al CV.

## Risks / Trade-offs
Las reglas léxicas no cubren todos los sinónimos. No inferir subordinación desde el título. Los proveedores pueden ignorar el esquema, por lo que sigue siendo obligatoria la validación local.

## Migration Plan
Versionar prompt y extractor. La lectura de notas previas se conserva. Probar en staging sin modificar producción.
