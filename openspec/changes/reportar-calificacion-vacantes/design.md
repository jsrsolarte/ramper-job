# Design

## Context

Ya existen reporte, formulario y eventos de revisión. Pendientes privacidad, concurrencia, eliminación y revisión humana documentada. Conservar la referencia al análisis original y separar reportes voluntarios de muestras del seguimiento.

### Antecedentes previos a la 1.11.5

La puntuación y la ficha pueden no reflejar correctamente el cargo o el perfil, como ocurrió en el ejemplo de César. `calidad-fichas-alineacion-cargo` propone mejorar extracción y rúbrica; este cambio recopila desacuerdos y permite revisarlos sin depender de una versión concreta de esa mejora.

## Goals / Non-Goals

**Goals:** reducir fricción al reportar; conservar trazabilidad al análisis; facilitar revisión y conteos útiles; aislar datos de usuario.

**Non-Goals:** reanalizar o cambiar puntuación automáticamente, enviar mensajes o notificaciones, entrenar modelos con comentarios, crear una clasificación pública o decidir automáticamente quién tiene razón.

## Decisions

1. Crear un reporte asociado a la persona y al análisis exacto, con motivo enumerado, comentario opcional acotado, puntuación y versión presentadas al enviar, fecha y estado. El análisis sigue siendo la fuente del desglose; guardar solo una instantánea mínima para que los conteos e identificación sean coherentes. Un reporte activo es uno pendiente o en revisión; una restricción de base de datos evita duplicados concurrentes, y un formulario válido permite editarlo solo mientras está pendiente. Si se cierra, puede recibirse un reporte nuevo del mismo análisis.
2. Colocar la acción cerca del análisis y mostrar confirmación y estado; no solicitar una estrella alternativa obligatoria. No enviar información a otras personas o servicios por el hecho de reportar.
3. Administración usa una bandeja con filtro por estado, motivo y periodo, fecha, perfil, vacante, análisis y nota interna. Los estados se cambian manualmente y se registra actor y fecha; estos cambios no alteran el análisis. Las métricas cuentan reportes, no vacantes únicas, y deben indicar periodo y denominador. No incluir texto de comentarios ni datos del CV en logs.
4. Aplicar controles de acceso tanto al recurso como a los datos, protección CSRF, validación y escape de texto y límites de tamaño. Borrar reportes y notas si se elimina el titular o análisis; no replicar contenido en auditoría general, telemetría o ficheros. Preservar la información histórica de rúbricas mientras exista el análisis.
5. Para calibración, usar solo selección deliberada y minimizada bajo autorización apropiada; un reporte no es evidencia de error por sí mismo. La etiqueta de referencia requiere revisión humana. Las puntuaciones provisionales de 3 estrellas se identifican explícitamente si el cambio de calidad de fichas está activo; antes de esa integración no se presupone que ese campo exista.

## Risks / Trade-offs

- [Reportes contienen información personal] → acceso restringido, límites de texto, eliminación vinculada y no transmitir automáticamente.
- [La misma persona envía varias veces] → restricción transaccional por análisis y estado activo; permitir nuevo caso solo tras cierre.
- [Los reportes se toman como verdad o castigan modelos automáticamente] → revisión humana y separación completa del cálculo de estrellas.
- [El análisis desaparece por políticas de retención] → eliminar el reporte vinculado y no prometer conservación más larga que el dato de origen.
- [Cambios simultáneos de interfaz o rúbrica] → reconciliar con `calidad-fichas-alineacion-cargo` y preservar compatibilidad de versiones.

## Migration Plan

Crear migración aditiva sin modificar análisis ni perfiles existentes. Probar con datos sintéticos, permisos y concurrencia en un entorno local aislado. Actualizar versión de producto antes de entregar implementación; la promoción a producción requiere autorización explícita. Reversión sin eliminación automática de reportes salvo decisión autorizada.
