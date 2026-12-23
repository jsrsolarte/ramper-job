# Tasks

## 1. Contrato y almacenamiento

- [ ] 1.1 Validar denominadores, umbrales, privacidad, retención y versiones históricas. Acordar límites de carga.
- [x] 1.2 Añadir migraciones aditivas para cortes, revisiones, ventanas esperadas y muestras con permisos y eliminación vinculada.

## 2. Cálculo y publicación

- [x] 2.1 Implementar cierre, bloqueo, publicación atómica y recuperación acotada. Simular reloj de Bogotá, reinicio, solapamiento y llegada tardía.
- [x] 2.2 Contrastar cohortes, estados, histograma y percentiles con una consulta independiente. Probar cambios de versión, ciclos parciales y ausencia de datos.
- [x] 2.3 Probar telemetría con fallos de transporte y formato, llamadas sin vínculo, intentos duplicados y rescates válidos. Separar etapas.
- [x] 2.4 Implementar muestreo estable y revisión humana. Probar B2, Scrum, roles de distinta responsabilidad, falsos positivos y negativos e incertidumbre.

## 3. Administración y aceptación

- [ ] 3.1 Probar vista diaria y semanal desde móvil, acceso directo indebido, borrado de referencias, registros sin contenido sensible y reversión.
- [x] 3.2 Simular siete días en staging sintético con dos workers y sin dependencia del Mac. Conciliar totales, medir impacto en cola y verificar cero llamadas de IA y cero cambios de notas o seguimiento.
- [x] 3.3 Documentar límites y resultados, incrementar VERSION al implementar y solicitar aprobación independiente antes de promover.

- El punto 1.1 queda abierto para acordar retención y límites de carga sostenida. No se ejecutan purgas nuevas.
- El punto 3.1 cubre permisos, borrado, reversión documental y cliente HTTP con agente móvil. Falta la inspección visual en un teléfono y un ensayo de reversión de la versión completa.

## Validación en staging

[Resultados y límites de la 1.12.0](../../../docs/validacion-staging-1.12.0.md). El paso a producción requiere autorización independiente.
