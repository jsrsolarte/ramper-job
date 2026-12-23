# Tasks

## Alcance pendiente en 1.11.5

Ya existen reporte, formulario y eventos de revisión. Pendientes privacidad, concurrencia, eliminación y revisión humana documentada. Conservar la referencia al análisis original y separar reportes voluntarios de muestras del seguimiento.

Verificar primero las partes ya cubiertas en dashboard/models.py y dashboard/forms.py. Cerrar cada tarea con evidencia de todos sus casos.

## 1. Datos y permisos

- [ ] 1.1 Revisar dependencias con calidad de fichas y versiones de rúbrica; definir representación compatible con puntuaciones provisionales.
- [x] 1.2 Añadir modelo y migración aditiva para reporte, contexto mínimo y estados, con unicidad concurrente de reportes activos y eliminación vinculada.
- [x] 1.3 Aplicar permisos de propietario y administración, validación, límites de longitud, protección CSRF y escape; excluir contenido de logs y servicios externos.

## 2. Flujo de aspirante

- [x] 2.1 Agregar acción y formulario de reporte con motivos y comentario opcional junto al análisis.
- [x] 2.2 Confirmar recepción, mostrar estado y permitir editar el reporte pendiente sin crear duplicados; conservar entrada ante errores.
- [x] 2.3 Mantener inalterados análisis, estrellas y seguimiento al enviar o editar.

## 3. Revisión administrativa

- [x] 3.1 Crear bandeja restringida con filtros, contexto del análisis, historial de estados y nota interna opcional.
- [x] 3.2 Mostrar conteos de reportes por estado y motivo con periodo y significado explícitos.
- [ ] 3.3 Documentar selección minimizada y revisión humana de ejemplos para calibración, sin transmisión automática a IA.

## 4. Validación y entrega

- [ ] 4.1 Probar permisos, reportes duplicados concurrentes, edición, errores, puntuación provisional y casos históricos.
- [ ] 4.2 Probar eliminación de cuenta o análisis, protección de comentarios y ausencia de cambios en puntuación o seguimiento.
- [x] 4.3 Actualizar `VERSION` con incremento MINOR por funcionalidad compatible; las pruebas siguen pendientes.
- [ ] 4.4 Validar en entorno aislado autorizado; toda promoción productiva requiere autorización explícita.
