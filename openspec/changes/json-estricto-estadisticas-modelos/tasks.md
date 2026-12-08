# Tasks

## 1. Contratos y capacidad real

- [x] 1.1 Inventariar llamadas que esperan JSON, sus validadores y la instrumentación actual.
- [ ] 1.2 Comprobar con datos sintéticos qué metadatos de modelo, proveedor y finalización ofrece OmniRoute para `auto`, errores y alternativas, sin registrar contenido privado.
- [x] 1.3 Definir esquemas estrictos por etapa y reparación, y documentar los límites de compatibilidad y atribución encontrados.

## 2. Solicitudes JSON

- [x] 2.1 Solicitar esquema estricto en todas las llamadas JSON y reparaciones, incluyendo la alternativa acotada por incompatibilidad explícita.
- [x] 2.2 Preservar validadores de negocio, comparación de valores, límites de reparación y recuperación existente.
- [x] 2.3 Probar todas las etapas, ruta incompatible, errores de transporte y reparaciones alteradas o ambiguas.
- [ ] 2.4 Solicitar límites explícitos de salida por etapa, conservarlos en la alternativa y reparación y verificar el truncamiento con datos sintéticos en staging.

## 3. Métricas y administración

- [x] 3.1 Ampliar la persistencia para registrar cada llamada y procedencia verificable con migración compatible e históricos desconocidos.
- [x] 3.2 Cubrir llamadas sin análisis asociado y distinguir inicial, compatibilidad y reparación sin doble conteo ni contenido privado.
- [x] 3.3 Mostrar agregados administrativos por periodo, etapa, modelo efectivo y resultado, con denominadores y grupo desconocido.
- [x] 3.4 Probar atribución ausente, fallback entre modelos, errores, privacidad, permisos e históricos.

## 4. Validación

- [x] 4.1 Ejecutar pruebas relevantes y verificar que un fallo de métricas no bloquea el procesamiento.
- [x] 4.2 Comprobar con entradas sintéticas una ruta OmniRoute autorizada y documentar cobertura de metadatos y compatibilidad real.
- [x] 4.3 Actualizar VERSION según el cambio de comportamiento antes de entregar la implementación y documentar resultados; cualquier promoción requiere autorización expresa.
