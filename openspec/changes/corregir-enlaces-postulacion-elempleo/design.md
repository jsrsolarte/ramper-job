# Design

## Context

La preparación del enlace tiene pruebas de parámetros, fragmentos y otros dominios. Sigue pendiente verificar retorno tras autenticación con una sesión autorizada. No enviar postulaciones.

### Antecedentes previos a la 1.11.5

En la captura recibida, la URL de retorno terminaba en `1886807960&auxParams...` antes del primer `?`, lo que produjo HTTP 404. La URL canónica sola respondió HTTP 200. Una consulta sintética al formulario de inicio de sesión mostró que, cuando la URL previa incluye `?origen=ramper`, los parámetros auxiliares quedan en la consulta. Esto demuestra la construcción del retorno, pero no prueba el inicio de sesión ni la postulación de extremo a extremo.

## Goals / Non-Goals

**Goals:** entregar enlaces compatibles en todas las vistas, mantener la identidad existente y verificar el comportamiento en la interfaz real.

**Non-Goals:** automatizar acceso o postulación, alterar los registros de vacantes, cambiar la deduplicación o asumir control del portal externo.

## Decisions

1. Derivar una URL de presentación mediante un componente compartido con parsing de URL y añadir un parámetro fijo e inocuo, por ejemplo `origen=ramper`, exclusivamente para la fuente y dominios HTTPS permitidos de El Empleo. Conservar parámetros y fragmentos existentes; evitar parámetros duplicados. No interpolar cadenas sin tener en cuenta `?`, `&` y `#`. Mantener controles de URL existentes.
2. No cambiar `original_url`, la normalización ni los hashes de identidad. La transformación ocurre al presentar el enlace y cubre datos existentes. Aplicarla a todas las plantillas que ofrecen abrir la publicación, tanto recomendaciones como pendientes y cualquier otra vista identificada durante el inventario.
3. Probar con datos sintéticos enlaces sin consulta, con consulta, con fragmento, parámetro existente, fuente distinta y URL inesperada; verificar que el atributo `href` sea correcto y que la identidad almacenada permanezca sin cambios. Si la URL no corresponde a un dominio permitido, no añadir el parámetro ni ampliar los destinos autorizados.
4. Validar primero la ficha y la construcción del retorno en el formulario sin credenciales. La validación completa requiere que una persona autorizada inicie sesión en El Empleo y compruebe el retorno y la disponibilidad del paso de postulación. Detenerse antes de enviar una postulación real salvo autorización específica de la persona afectada. Registrar resultado y limitaciones sin guardar credenciales ni datos del candidato.

## Risks / Trade-offs

- [El portal ignora o elimina el parámetro, o cambia su implementación] → comprobar el flujo real y mantener explícita la validación pendiente si no es posible completarla.
- [El enlace con parámetro funciona en HTTP pero falla tras autenticación] → una respuesta HTTP 200 no basta; probar retorno y continuación del flujo.
- [Las variantes de URL afectan identidad] → derivar solo en presentación y probar ausencia de cambios en persistencia y deduplicación.
- [Se envía una postulación no deseada] → detener la validación antes del envío salvo autorización específica.

## Migration Plan

No se prevé migración de datos. Implementar y probar offline; validar en un entorno de prueba disponible y con una persona autorizada. La promoción a producción requiere autorización expresa. Para revertir, retirar el ajuste de presentación mediante el flujo de despliegue aprobado.
