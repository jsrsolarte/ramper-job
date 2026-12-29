# Validación de Ramper Job 1.12.2

[Rama y pruebas en GitHub Actions](https://github.com/jsrsolarte/ramper-job/actions/runs/52418515091). El código probado corresponde a `ae2172a5be7f946a171bd8ea964efb186fe1fe76`. El PATCH corrige la cobertura previa al análisis sin migraciones ni cambios de pesos, rúbrica, prompt o selección de proveedores.

## Interpretación del panel

Administración → Salud y calidad muestra decisiones por par de perfil y publicación en cada consulta procesada. Las repeticiones entre búsquedas cuentan varias veces. Las recuperaciones potenciales son un subconjunto de las compatibles donde se rechazó una señal inválida o se usó la ciudad de la URL. Los informes anteriores no se rellenan retrospectivamente.

En Computrabajo la ficha almacena en `raw_data.geography` la fuente, las señales aceptadas y el estado. Solo se usa un JobPosting único cuyo título corresponde a la ficha. Se reconocen ciudades del catálogo al final de la URL pública de detalle. La ciudad de la búsqueda no interviene. Si hay conflicto, falta la localidad o es ambigua, se conserva la publicación pendiente de verificación sin encolarla para perfiles con restricciones geográficas. Rionegro, Caldas y Barbosa necesitan evidencia de Antioquia para resolver la ambigüedad. Una nueva tarjeta o ficha puede aportar información adicional. Se mantiene el tratamiento previo de teletrabajo y perfiles sin preferencias.

En El Empleo se contabilizan eventos por fase y ubicación. `empty` requiere una señal de ausencia de resultados. `structure` indica contenido no reconocido. Una respuesta HTTP 404 se registra aunque incluya enlaces sugeridos. Se distingue timeout, red, códigos HTTP y verificación del portal. Los bloqueos detienen la unidad y las tarjetas útiles se conservan. No se deduce retrospectivamente la causa de errores previos.

## Simulación y recuperación

Ejecutar `python manage.py recover_geography` para estimar sin escrituras. Con `--revision ID` se limita a una revisión vigente. Con `--list-pairs` se listan solo identificadores para revisión autorizada. Exige cuentas y búsquedas activas y CV registrado. Se usan publicaciones de Computrabajo activas y confirmadas dentro de la ventana de descarte configurada según primera detección, última observación y publicación si se conoce. No se visita el portal para confirmar vigencia. Se omiten identificadores externos repetidos y publicaciones con cualquier descubrimiento, seguimiento o análisis previo.

La simulación mide compatibilidad geográfica. Puede incluir perfiles que nunca buscaron el cargo. Los pares son un límite superior. Dos perfiles compatibles con la misma publicación cuentan como dos trabajos posibles. La aplicación queda desactivada por defecto. Requiere `--apply`, una revisión explícita y entre 1 y 50 identificadores `--vacancy ID` revisados por lote. Opera en una transacción, revalida los criterios y utiliza el mecanismo existente de encolado tras confirmar. Una publicación ya recuperada queda protegida en pasadas posteriores, incluso para otra revisión. Revisar la pertinencia antes de elegir el perfil. No hay aplicación masiva automática.

La estimación representa una petición inicial de calificación por par con contenido suficiente. Excluye reintentos, llamadas de respaldo, extracción de evidencia y organización. Los pares sin contenido suficiente quedarían provisionales. No se modifica la estrategia de IA.

## Ensayos del 28 de diciembre de 2026

| Prueba | Resultado |
| --- | --- |
| Local aislado | 172 pruebas correctas. 41 elementos de OpenSpec válidos en modo estricto |
| CI con PostgreSQL | 664 pruebas en 78,422 s |
| Staging | Flux aplicó `8023173b76765fb12abf4ac42d0048b0020d84dc`. Web, Beat y dos workers listos sin reinicios. Monitor habilitado y sondas HTTP 200 |
| Contenedor web de staging | 242 pruebas en 37,583 s, incluida una matriz adicional de 1.243 filas. Hay solapamiento con CI |
| Computrabajo | 345 tarjetas sintéticas con rótulo de empresa y cinco ciudades repartidas por igual. 207 compatibles, 69 externas y 69 pendientes por Rionegro sin departamento |
| El Empleo | 10 escenarios aislados y los mismos 10 combinados con tarjetas válidas. Dos vacíos, estructura desconocida, timeout, verificación del portal y HTTP 403, 404, 429, 502 y 503. No se incorporaron tarjetas sugeridas tras un vacío ni se continuó tras bloqueo |
| Simulación de carga | 9 consultas SQL y 2,627 s para la primera ejecución en staging. Mismo resultado al repetir. Sin sentencias de escritura, mensajes de análisis ni llamadas a IA en la simulación |

### Composición de la simulación

Se generaron tres perfiles de prueba, dos de Medellín y uno de Cali. De 1.243 publicaciones, 50 estaban inactivas y 44 vencidas. De las 1.149 restantes, 62 ya tenían puntuación y 62 estaban aplicadas. Quedaron 1.025 publicaciones sin protección previa. El conjunto incluía 300 de Medellín, 45 de Itagüí, 100 de Cali, 80 de Rionegro sin departamento y 500 de Bogotá. A 25 de Medellín les faltaba descripción suficiente.

De los 3.075 pares posibles, 2.045 quedaron fuera de zona y 240 pendientes de verificación. Las 445 publicaciones con coincidencia geográfica dieron 790 pares candidatos, con 740 solicitudes iniciales estimadas y 50 resultados provisionales previstos. Se conservaron las 62 notas y las 62 decisiones manuales. Otra prueba aislada cubrió la aplicación idempotente con envío simulado.

El ensayo usó una base PostgreSQL temporal, medios temporales, cola en memoria y OmniRoute deshabilitado. Se comprobó la eliminación de la base temporal. No se ejecutó recuperación sobre el inventario compartido ni se accedió a producción. Los casos son artificiales y no permiten inferir la cantidad de vacantes reales recuperables, el rendimiento de los proveedores ni la estructura actual de los portales.
