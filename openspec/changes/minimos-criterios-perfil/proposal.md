# Proposal

## Why

### Antecedente de la propuesta original

Las frases de una sola palabra y la ausencia de ubicación pueden producir búsquedas demasiado amplias. El perfil debe orientar las consultas con frases más concretas y al menos una ubicación.

## What Changes

- Exigir al menos una frase de búsqueda y que cada frase tenga al menos dos palabras.
- Exigir al menos una ubicación, incluso si se aceptan vacantes remotas; «remoto» expresa una modalidad de trabajo, no la distancia de la vacante.
- Validar en el servidor y mostrar instrucciones y errores claros en «Mi perfil», también durante el recorrido inicial.
- Conservar los perfiles existentes sin migraciones ni pausas automáticas; la persona usuaria se encargará de actualizarlos. Al guardar el formulario se aplicarán las reglas nuevas.
- No modificar la generación de términos adicionales desde el CV, las reglas existentes de elegibilidad de vacantes remotas ni las búsquedas ya en curso.

## Capabilities

### New Capabilities

### Modified Capabilities

- `preferencias-busqueda-perfil`: mínimos para las frases y ubicaciones guardadas y comunicación de errores.

## Impact

Formulario, interfaz y pruebas de «Mi perfil», incluido el recorrido inicial. No requiere dependencia nueva ni migración de datos. Los términos sugeridos por IA no se contabilizan como frases introducidas por la persona.

## Prioridad y dependencias

Prioridad propuesta: media, por calidad de las búsquedas. No tiene prerrequisito técnico de `corregir-modalidad-trabajo-remoto`, de prioridad alta. Integrar primero la corrección remota y después esta change; ambas modifican `preferencias-busqueda-perfil`, por lo que la segunda debe reconciliarse con la spec principal actualizada y no sobrescribir sus requisitos. Debe preservar recorrido, CV, remoto y pausa individual. La preparación de perfiles existentes queda a cargo de la persona usuaria; no automatizarla.

## Revisión de la 1.11.5 · P1

ProfileForm ya exige una frase de dos palabras y una ubicación incluso con remoto. Existen casos de accesibilidad y perfiles incompletos. Validar el recorrido, la pausa y la compatibilidad de históricos junto con la modalidad, sin volver a implantar los validadores.

Referencias en profiles/forms.py y profiles/tests/test_profiles.py.
