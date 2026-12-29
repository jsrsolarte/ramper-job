## ADDED Requirements

### Requirement: Contrastar ubicaciones de Computrabajo
El sistema SHALL rechazar empresas y valoraciones como ciudades y comparar ficha, JobPosting de identidad coincidente, tarjeta y URL canónica de detalle.

#### Scenario: Empresa en el primer párrafo
- **WHEN** existe una ciudad válida en otro nodo o una ruta inequívoca
- **THEN** recupera la ubicación y su procedencia incluso al reutilizar la ficha

#### Scenario: Señales incompatibles
- **WHEN** falta evidencia o las localidades se contradicen
- **THEN** conserva el caso pendiente sin inventar una ciudad ni alterar reglas de teletrabajo

### Requirement: Distinguir resultados de El Empleo
El sistema SHALL distinguir vacío explícito, bloqueo, HTTP, espera agotada, red y estructura desconocida.

#### Scenario: Respuesta parcial
- **WHEN** una ruta falla y otra entrega tarjetas
- **THEN** conserva tarjetas útiles y registra el fallo sin exponer palabras clave y sin continuar tras bloqueo

### Requirement: Recuperación selectiva
El comando SHALL simular por defecto y limitar la aplicación a pares revisados de publicación vigente y revisión activa.

#### Scenario: Exclusión histórica
- **WHEN** la ubicación corregida habilita una publicación sin seguimiento ni análisis
- **THEN** estima la carga y permite solicitar su recuperación explícita sin duplicar trabajo
