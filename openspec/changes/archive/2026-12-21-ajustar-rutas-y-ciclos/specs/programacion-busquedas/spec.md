## ADDED Requirements
### Requirement: Recuperar el vencimiento después de reiniciar Beat
Beat MUST respetar el próximo ciclo persistido, la pausa y la ventana de silencio que consulta el tablero.
#### Scenario: Reinicio dentro del intervalo
- **WHEN** Beat se inicia con un ciclo anterior registrado
- **THEN** espera solo el tiempo restante y el worker reclama una sola ejecución por intervalo
#### Scenario: Vencimiento dinámico con otras tareas pendientes
- **WHEN** Beat revisa la búsqueda antes de su vencimiento o durante una pausa
- **THEN** mantiene activas las tareas de recuperación y los demás vencimientos independientes
