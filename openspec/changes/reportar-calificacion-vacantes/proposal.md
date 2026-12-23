# Proposal

## Why

### Antecedente de la propuesta original

Las personas pueden detectar calificaciones poco útiles o errores en las fichas que no se reflejan en las estadísticas de análisis. Un mecanismo de reporte permite revisar ejemplos reales y afinar la evaluación con evidencia.

## What Changes

- Permitir reportar una calificación desde la vacante, elegir el motivo y añadir una explicación opcional.
- Conservar una referencia a la evaluación exacta, su puntuación y versión, y evitar reportes duplicados de la misma persona sobre el mismo análisis.
- Ofrecer a administración una bandeja con estados de revisión y conteos por motivo, sin modificar la puntuación automáticamente.
- Facilitar que los casos revisados sirvan de insumo para calibración, respetando privacidad y la revisión humana.

## Capabilities

### New Capabilities

- `reportes-calificacion-vacantes`: envío, trazabilidad y revisión administrativa de reportes sobre análisis.

### Modified Capabilities

- `dashboard-vacantes`: acceso al reporte desde el análisis y confirmación de su recepción.

## Impact

Afecta dashboard, permisos, persistencia, migraciones, administración y pruebas. Los reportes pueden incluir información personal: no se envían automáticamente a modelos ni servicios externos. No implica recalificación automática, mensajería, cambios de seguimiento ni despliegue.

## Prioridad y dependencias

Prioridad alta para recopilar ejemplos; coordinar con `calidad-fichas-alineacion-cargo` para soportar tanto puntuaciones normales como provisionales y conservar la versión de rúbrica. No depende de completar su implementación para empezar a registrar reportes de análisis existentes. Revisar también las changes de evidencia de CV y de enlaces si modifican las vistas afectadas.

## Revisión de la 1.11.5 · P1

Ya existen reporte, formulario y eventos de revisión. Pendientes privacidad, concurrencia, eliminación y revisión humana documentada. Conservar la referencia al análisis original y separar reportes voluntarios de muestras del seguimiento.

Referencias en dashboard/models.py y dashboard/forms.py.
