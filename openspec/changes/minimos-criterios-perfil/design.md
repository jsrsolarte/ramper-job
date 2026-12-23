# Design

## Context

ProfileForm ya exige una frase de dos palabras y una ubicación incluso con remoto. Existen casos de accesibilidad y perfiles incompletos. Validar el recorrido, la pausa y la compatibilidad de históricos junto con la modalidad, sin volver a implantar los validadores.

### Antecedentes previos a la 1.11.5

`ProfileForm` normaliza listas de frases y ubicaciones, elimina vacíos y duplicados sin distinguir mayúsculas, y actualmente permite ambas listas vacías. El guardado válido crea una revisión cuando cambian preferencias o CV y encola trabajo tras la transacción. El recorrido obligatorio permite guardar y mostrar errores sin avanzar el paso.

## Goals / Non-Goals

**Goals:** validar frases y ubicación en cada guardado, comunicar errores accesibles y mantener intactos los datos existentes hasta que cada persona los actualice.

**Non-Goals:** cambiar perfiles por lote, pausar búsquedas automáticamente, alterar resultados históricos, imponer mínimos a términos sugeridos por IA o cambiar la ejecución de búsquedas existentes.

## Decisions

- Exigir una o más frases independientes. Una frase de dos palabras basta; no se exige un número mínimo de frases superior a uno. Esta es una interpretación para evitar que una lista vacía eluda la regla.
- Tras la normalización existente, contar como palabra cada secuencia separada por espacios que contenga al menos una letra o número Unicode. Los signos solos no cuentan; «analista / datos» tiene dos palabras, mientras «analista /» tiene una. Mantener aceptables tildes, siglas y cifras sin imponer diccionarios ni descomponer términos unidos por guion.
- Validar cada frase y la lista de ubicaciones en el servidor después de limpiar y deduplicar. Ubicaciones expandidas y términos generados por IA no cuentan para cumplir el mínimo. Conservar los límites y errores de formato actuales.
- Explicar los mínimos junto a los campos y asociar errores accesibles al editor de listas; conservar entradas de texto y opciones enviadas cuando el formulario falle. No prometer conservar la selección del archivo: los navegadores pueden requerir seleccionar nuevamente un CV; comunicarlo cuando corresponda.
- Una solicitud inválida no guarda ningún campo ni crea revisión ni encola búsquedas o análisis, también cuando cambia CV u opciones. Mantener la regla existente del CV obligatorio para perfiles sin archivo.
- Los perfiles ya guardados no se alteran ni pausan por el cambio; la persona usuaria se encargará de ellos. Al guardar cualquier modificación, todos los criterios deben cumplir las reglas, incluso si solo se cambia pausa o umbral. La validación no afecta al trabajo previamente encolado ni añade filtros de elegibilidad a tareas automáticas.
- Mantener una ubicación obligatoria incluso con remoto habilitado. La ubicación expresa las zonas de interés y «remoto» indica que la persona acepta esa modalidad; no describe la distancia ni significa que la vacante esté lejos. Esta change no modifica las reglas de búsqueda o elegibilidad remota vigentes al integrarla, incluidas las de `corregir-modalidad-trabajo-remoto` si se integra primero. No validar si la ubicación existe o está soportada por cada fuente: esa es una preocupación separada.

## Risks / Trade-offs

- Un perfil antiguo incompleto no podrá guardar otros cambios sin completar los criterios; mostrar los errores claramente y conservar sus valores previos.
- La definición de palabra es deliberadamente mecánica y no garantiza relevancia semántica. Ejemplos y pruebas deben cubrir Unicode y puntuación.
- La persona deberá volver a elegir un CV tras un envío fallido si el navegador limpia el campo de archivo.

## Migration Plan

No se crea migración ni se modifica ningún perfil guardado. Probar con datos sintéticos antes de integrar; el usuario administra los existentes. Revertir la versión de aplicación restaura la validación anterior sin revertir datos.
