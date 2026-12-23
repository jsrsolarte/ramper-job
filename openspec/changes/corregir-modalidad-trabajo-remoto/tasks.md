# Tasks

## Alcance pendiente en 1.11.5

Ya se distingue la sede de la cobertura remota y se avisa cuando falta confirmación. Verificar los tres conectores y todas las consultas con perfiles históricos. Preservar la selección remota y exigir ubicación en nuevos guardados junto con minimos-criterios-perfil.

Verificar primero las partes ya cubiertas en profiles/locations.py, profiles/tests/test_locations.py y dashboard/tests/test_dashboard.py. Cerrar cada tarea con evidencia de todos sus casos.

## 1. Señales de modalidad y cobertura

- [ ] 1.1 Identificar y documentar en fixtures sintéticos señales comprobables de modalidad, sede y zonas permitidas por fuente y carga manual; verificar que no se infiera cobertura desde la ciudad de consulta o una sede ambigua.
- [ ] 1.2 Normalizar las señales disponibles conservando su origen y valores históricos; probar «Remoto» en tarjeta Magneto, teletrabajo, modalidad explícita, híbrido, texto negado, ausencias y contradicciones.
- [ ] 1.3 Determinar representación compatible y aditiva para restricciones y resultado indeterminado; probar lectura de datos antiguos, consistencia entre versiones y reversión sin reconsultas masivas ni pérdida de datos.

## 2. Elegibilidad por perfil

- [ ] 2.1 Implementar la matriz de modalidad y cobertura; probar sede distinta con cobertura compatible, cobertura excluyente, cobertura nacional explícita, país desconocido, cobertura ausente o contradictoria y aceptación remota desactivada.
- [ ] 2.2 Mantener evaluación presencial e híbrida y áreas cercanas existentes; probar perfil sin ubicación histórica, múltiples ubicaciones y que sede o consulta no se utilicen como prueba de cobertura.
- [ ] 2.3 Adaptar todos los consumidores a compatible, incompatible y cobertura sin confirmar; probar búsqueda compartida, carga manual, creación y recuperación de análisis, dashboard, contadores y notificaciones, permitiendo oportunidades sin afirmar cobertura confirmada.
- [ ] 2.4 Mostrar junto a las vacantes afectadas una advertencia accesible de cobertura sin confirmar; verificar vistas del dashboard, lector de pantalla y que desaparece cuando la cobertura se confirma.

## 3. Integración y protección del historial

- [ ] 3.1 Verificar con datos sintéticos que la incorporación de la regla no elimina ni reescribe perfiles, análisis, CV o seguimientos y que los resultados históricos sin cobertura confirmada pueden mostrarse con advertencia.
- [ ] 3.2 Probar consultas sin ciudad con vacantes remotas y presenciales, registros existentes y datos de las tres fuentes; comprobar que no se infiere cobertura y que no se pierden resultados parciales.
- [ ] 3.3 Coordinar e integrar con `minimos-criterios-perfil` sin asumir que los perfiles históricos cumplen los mínimos; ejecutar pruebas de regresión de perfil, ingesta, análisis y dashboard con datos sintéticos.
- [ ] 3.4 Actualizar `VERSION` según el impacto del comportamiento y validar versión y pruebas relevantes; registrar resultados y limitaciones para revisión.

## Workflow follow-up

- Revisar la propuesta antes de implementar y validar el resultado en staging conforme al flujo autorizado.
