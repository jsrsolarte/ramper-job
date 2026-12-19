## Context
Dos consumidores en staging, dos permisos Redis y un respaldo. El tiempo HTTP final por sí solo omite intentos anteriores.
## Goals / Non-Goals
Comparar el mismo corpus antes y después. Excluir cambios de calibración o de producción.
## Decisions
Prioridad Redis por mensaje en la cola existente, sin reservas anticipadas. Mantener el límite global. Restringir bloqueos a la entidad modificada y consultar primero evidencia inmutable. Registrar tiempos por intento sin textos. Respetar Retry-After.
## Risks / Trade-offs
El tráfico continuo puede demorar lotes. La espera de lectura HTTP no es un plazo absoluto. Los proveedores varían. Las métricas históricas sin desglose siguen vacías.
## Migration Plan
Añadir telemetría opcional antes del arranque. La imagen anterior ignora la columna nullable.
