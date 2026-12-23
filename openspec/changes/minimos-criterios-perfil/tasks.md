# Tasks

## Alcance pendiente en 1.11.5

ProfileForm ya exige una frase de dos palabras y una ubicación incluso con remoto. Existen casos de accesibilidad y perfiles incompletos. Validar el recorrido, la pausa y la compatibilidad de históricos junto con la modalidad, sin volver a implantar los validadores.

Verificar primero las partes ya cubiertas en profiles/forms.py y profiles/tests/test_profiles.py. Cerrar cada tarea con evidencia de todos sus casos.

## 1. Validación de criterios

- [ ] 1.0 Revisar la spec principal de `preferencias-busqueda-perfil` tras integrar `corregir-modalidad-trabajo-remoto`; reconciliar ambas deltas sin sobrescribir requisitos y comprobar su aplicación conjunta.
- [ ] 1.1 Validar al menos una frase y dos palabras por cada frase normalizada en `ProfileForm`; probar lista vacía, una palabra, mezcla válida e inválida, duplicados, espacios, signos, guiones, tildes, números y entradas JSON y por líneas.
- [ ] 1.2 Exigir al menos una ubicación normalizada aun con remoto activado; probar ubicación vacía, espacios, valores válidos y errores de formato existentes.
- [ ] 1.3 Verificar que sugerencias de IA no satisfacen el mínimo y que los límites existentes de longitud, CV y formato se conservan; cubrir los casos con pruebas sintéticas.

## 2. Interfaz y recorrido

- [ ] 2.1 Explicar ambos mínimos junto a los campos y asociar errores accesibles al editor; verificar teclado, marcado de errores y visualización móvil, sin depender de JavaScript para la validación del servidor. Comunicar remoto como modalidad de trabajo y no como distancia.
- [ ] 2.2 Verificar que un envío inválido conserva texto y opciones, no guarda cambios, revisiones ni trabajos y comunica cuándo es necesario seleccionar de nuevo el CV; probar ambos errores simultáneos y corrección.
- [ ] 2.3 Probar un envío inválido y su corrección durante el recorrido obligatorio; verificar paso conservado y restricciones de acceso sin avance automático.

## 3. Compatibilidad e integración

- [ ] 3.1 Probar un perfil existente incompleto: no se altera ni pausa al incorporar el cambio, pero cualquier guardado exige corregirlo; verificar también pausa y umbral sin alterar datos ante error.
- [ ] 3.2 Verificar que búsquedas en curso, sugerencias de IA, revisiones previas, CV y seguimientos no se modifican por introducir la validación; ejecutar pruebas pertinentes de perfil y recorrido con datos sintéticos.
- [ ] 3.3 Incrementar `VERSION` con el nivel SemVer que corresponda al cambio de comportamiento y ejecutar la validación de versión y las pruebas relevantes; registrar resultados para revisión.

## Workflow follow-up

- Revisar la propuesta antes de implementar y archivar solo después de completar la implementación y su validación.
