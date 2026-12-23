# Tasks

## Alcance pendiente en 1.11.5

Puntuación y extracción tienen presupuestos independientes de 4096. Conservarlos. Para cerrar 2.3 localizar una comparación sintética reproducible de truncamiento, validación y calidad por etapa e imagen. La presencia del límite no acredita esa prueba.

Verificar primero las partes ya cubiertas en matching/client.py y matching/tests/test_client.py. Cerrar cada tarea con evidencia de todos sus casos.

## 1. Puntuación y configuración

- [x] 1.1 Solicitar 4.096 tokens solo para puntuación, incluidas sus reparaciones y fallback.
- [x] 1.2 Versionar instrucciones concisas preservando todos los requisitos y evidencias críticas.
- [x] 1.3 Actualizar la versión semántica y verificar la interacción con la corrección previa de clasificación de truncamientos.

## 2. Validación

- [x] 2.1 Probar el presupuesto por etapa, la preservación de configuraciones y resultados históricos, y escenarios sintéticos con varios requisitos.
- [x] 2.2 Validar los artefactos OpenSpec y ejecutar las pruebas pertinentes sin usar datos reales.
- [ ] 2.3 Comparar comportamiento y calidad en staging con datos sintéticos antes de cualquier promoción productiva.
