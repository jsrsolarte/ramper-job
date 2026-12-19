## ADDED Requirements
### Requirement: Procesamiento medible y acotado
El sistema MUST limitar a 25 segundos por defecto la espera de lectura de puntuación primaria, conservar el respaldo, pausar rutas con fallos consecutivos, respetar las cuotas entre procesos y priorizar análisis nuevos sobre recalificaciones pendientes.
#### Scenario: Falla repetida
- **WHEN** una ruta primaria de puntuación acumula dos timeouts recientes
- **THEN** se omite temporalmente en puntuación sin acortar las pausas del proveedor
#### Scenario: Lote y alta simultánea
- **WHEN** una nueva vacante espera junto con recalificaciones aún sin reservar
- **THEN** el consumidor Redis atiende primero el alta y mantiene el límite global
### Requirement: Contención y trazabilidad
El sistema MUST evitar bloqueos innecesarios de perfiles al leer evidencia guardada, reintentar de forma limitada interbloqueos transitorios y registrar espera, procesamiento y transporte por etapa sin guardar textos en la telemetría.
#### Scenario: Organización tras respaldo
- **WHEN** una puntuación recuperada necesita organización
- **THEN** los tiempos de primario y respaldo quedan separados de la espera y el proceso de organización
