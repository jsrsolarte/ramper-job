# Proposal

## Why

### Antecedente de la propuesta original

Una persona recibió un error 404 al regresar de iniciar sesión para postularse en El Empleo. La ficha original abre correctamente, pero el portal construye una URL de retorno incorrecta cuando el enlace no contiene parámetros.

## What Changes

- Ajustar los enlaces visibles de vacantes de El Empleo para facilitar un retorno válido tras el inicio de sesión y la postulación.
- Conservar la URL canónica y las reglas existentes de identidad y deduplicación de vacantes.
- Cubrir todas las vistas de Ramper que ofrecen el enlace original y preservar el comportamiento de las demás fuentes.
- Validar con pruebas automatizadas y una comprobación controlada del flujo real de El Empleo, sin efectuar una postulación real sin autorización de la persona.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `dashboard-vacantes`: apertura de enlaces de El Empleo compatibles con su flujo de inicio de sesión y postulación.

## Impact

Afecta la presentación de enlaces en el dashboard y vistas de vacantes pendientes, y sus pruebas. El flujo de autenticación y postulación pertenece a El Empleo; la solución depende de su comportamiento y requiere validación real. No modifica fichas guardadas, identidades, historiales ni autoriza despliegues o postulaciones.

## Prioridad y dependencias

Prioridad alta: el error bloquea la postulación de personas afectadas. Es independiente de los cambios activos de criterios de perfil, modalidad remota y evidencia de CV; coordinar cualquier edición concurrente de plantillas. No requiere modificar infraestructura ni otra aplicación.

## Revisión de la 1.11.5 · P2

La preparación del enlace tiene pruebas de parámetros, fragmentos y otros dominios. Sigue pendiente verificar retorno tras autenticación con una sesión autorizada. No enviar postulaciones.

Referencias en dashboard/tests/test_vacancy_links.py.
