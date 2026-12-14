# Proposal

## Why

En 1.7.1 una salida de 4096 tokens todavía podía agotarse antes de recibir evidencia utilizable. Un HTTP 200 tampoco garantizaba una evaluación válida. A la vez, la mezcla de puntos y estrellas dificultaba interpretar los umbrales y el modelo podía penalizar un cambio de cargo que la persona había solicitado.

Esta propuesta retrospectiva reúne el comportamiento probado hasta **1.10.0 en staging**. Permite revisar el cambio completo y conservar el contexto de las decisiones antes de una eventual promoción.

## What Changes

- Delimitar la ficha, vincular hechos del CV a fragmentos verificables y conservar evidencia completa por revisión.
- Rotar proveedores, reservar Codex para recuperación y separar fallas de transporte, formato y contenido.
- Usar estrellas de extremo a extremo con la rúbrica 3, el prompt 13 y los pesos conservados.
- Distinguir preferencias explícitas, autoridad incierta, subordinación demostrada, requisitos no acreditados y contradicciones.
- Mostrar el cálculo, permitir reportes privados y distinguir conversión histórica de recalificación.

## Capabilities

### Modified Capabilities

- `compatibilidad-vacantes` — Contrato transversal del análisis, desde la selección de evidencia hasta el resultado que ve la persona. Consultar la [especificación consolidada](specs/compatibilidad-vacantes/spec.md).

- `dashboard-vacantes` — Presentación accesible y filtro por estrellas exactas.

## Impact

Abarca `profiles`, `jobs`, `matching`, `dashboard`, Redis, Celery y el cliente de OmniRoute. La [decisión técnica](design.md) identifica código, migraciones, dependencias y divergencias. El [registro de validación](validacion.md) separa experimentos y controles. La [lista de trabajo](tasks.md) distingue lo comprobado de lo pendiente.

Este cambio es documental. No altera la aplicación, los pesos, el historial, los proveedores compartidos ni los entornos. La revisión de esta spec no autoriza un despliegue o una recalificación.
