# Tasks

## Alcance pendiente en 1.11.5

El extractor v3 ya fragmenta, valida y vincula evidencia a la revisión. Hay pruebas de tablas, límites y hechos tardíos. Falta medir cobertura y coste con corpus sintético etiquetado y verificar los casos incompletos. Una contradicción con un hecho presente exige revisar la puntuación, no repetir por defecto la extracción.

Verificar primero las partes ya cubiertas en matching/evidence.py y matching/tests/test_evidence.py. Cerrar cada tarea con evidencia de todos sus casos.

## 1. Cobertura de extracción

- [ ] 1.1 Preparar corpus sintético con CV largo, información al final, tablas, credenciales, fechas y extracción vacía; medir y documentar los límites actuales sin usar CV reales.
- [ ] 1.2 Implementar lectura por partes y detección explícita de límites y fallos, conservando revisión y trazabilidad; probar truncamiento, límites de respuestas, texto no extraíble, concurrencia y reintentos, sin declarar cobertura técnica completa cuando no pueda verificarse.
- [ ] 1.3 Versionar evidencia y cobertura de forma compatible, sin eliminar registros existentes; probar privacidad, aislamiento entre perfiles, rollback y recuperación parcial.

## 2. Evaluación de evidencia

- [ ] 2.1 Revisar la representación completa o sus partes antes de declarar ausencia; probar sinónimos, dos coincidencias superficiales y evidencia crítica tardía, sin exceder límites silenciosamente.
- [ ] 2.2 Conservar análisis pendiente cuando la cobertura requerida no se pueda completar; probar reintentos y deduplicación, ausencia de puntaje o descarte por puntaje y aplicación del vencimiento ordinario sin atribuirlo a incompatibilidad.
- [ ] 2.3 Comparar en corpus sintético la cobertura de hechos conocidos, tokens y llamadas frente al flujo anterior; documentar resultados, límites y pruebas de rúbrica y privacidad.

## 3. Integración

- [ ] 3.1 Reconciliar con el estado integrado más reciente de `minimos-criterios-perfil` y `corregir-modalidad-trabajo-remoto`; verificar historial, seguimientos, análisis completados y elegibilidad, y ejecutar pruebas relevantes con datos sintéticos.
- [ ] 3.2 Actualizar `VERSION` según el cambio de comportamiento y validar la versión y las pruebas pertinentes; registrar resultados para revisión.
