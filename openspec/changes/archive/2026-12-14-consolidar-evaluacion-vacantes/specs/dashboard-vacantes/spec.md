## MODIFIED Requirements

### Requirement: Ajustar el filtro temporal seleccionando estrellas
El dashboard SHALL mostrar las notas del listado, filtros y distribución mediante estrellas sin texto numérico visible, con etiquetas accesibles exactas. El filtro temporal SHALL ofrecer solo valores disponibles de 0 a 5 en pasos de media estrella. Cada opción SHALL comunicar de forma accesible que filtra por igualdad exacta y aplicarse al seleccionarla sin confirmación.

#### Scenario: Aplicar el filtro eligiendo estrellas
- **WHEN** la persona selecciona una opción de estrellas
- **THEN** el dashboard aplica el filtro de inmediato y muestra vacantes con puntaje exactamente igual al valor elegido

#### Scenario: Mantener visible el mínimo del perfil
- **WHEN** la persona abre las recomendaciones sin haber seleccionado un filtro temporal
- **THEN** la opción seleccionada representa «Todas» y las opciones adicionales permiten filtrar por puntaje sin depender del umbral guardado en el perfil

#### Scenario: Abrir recomendaciones sin filtro temporal
- **WHEN** la persona abre las recomendaciones sin haber seleccionado un filtro temporal
- **THEN** el dashboard selecciona «Todas» y muestra las recomendaciones sin estrecharlas por puntaje

#### Scenario: Usar las opciones con teclado o lector de pantalla
- **WHEN** la persona recorre las opciones del filtro con teclado o lector de pantalla
- **THEN** cada opción comunica la puntuación exacta en estrellas y cuál está seleccionada
