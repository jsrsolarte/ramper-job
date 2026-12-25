# Verificación de Ramper Job 1.12.1

La rama `codex/calidad-magneto-1121` parte de `main` en a741779. La [ejecución de CI](https://github.com/jsrsolarte/ramper-job/actions/runs/51839908177) construye la imagen `3cd311081f924989054ace807eda6c97b383bfd1`. El incremento PATCH corrige cobertura y trazabilidad. Las tres migraciones agregan campos compatibles. Las calificaciones existentes no se reconstruyen.

## Operación

En Administración → Salud y calidad, las incidencias de Magneto se agrupan por fase, ubicación y categoría. Se cuentan eventos, por lo que varias incidencias pueden pertenecer a la misma unidad. Una ubicación sin ruta aparece por posición desde 1 para evitar guardar texto libre en el diagnóstico. Una tarjeta con varias ciudades puede quedar asociada a la primera reconocida o a una ubicación desconocida. Una incidencia recuperable mantiene la unidad parcial y deja consultar fichas útiles. Un HTTP 401, 403 o 429 detiene las peticiones de la unidad incluso entre lotes. Las fichas ya confirmadas se pueden reutilizar.

La [ruta pública de Rionegro](https://www.magneto365.com/co/trabajos/buscar/loc-rionegro-antioquia/logistica-ultimos-3-dias?order=desc_relevance) respondió HTTP 200. El conector identificó cinco tarjetas que incluían Rionegro. La verificación fue independiente del ensayo sintético y no guardó vacantes en la aplicación.

Para una nueva calificación definitiva, la muestra usa los campos de la ficha entregados a puntuación. Incluye una huella SHA-256 de la evidencia seleccionada y otra del conjunto guardado. Sirven para contrastar contenido y detectar cambios accidentales. No se guarda otra copia del CV. Si cambia la ficha pública se sigue revisando la versión evaluada. Para registros anteriores permanece la regla conservadora de reconfirmación.

Las posibles contradicciones son coincidencias de competencias en un vocabulario limitado con expresiones de ausencia en brechas. Pueden confundirse un requisito avanzado y un dominio básico. Las decisiones dispares cuentan las calificaciones del día que tienen una equivalente del lado opuesto del umbral en el día o los seis días anteriores. Deben coincidir revisión del perfil, configuración, evidencia seleccionada, umbral y campos sustantivos de la ficha normalizada. Se priorizan señales dentro de los estratos de la muestra. Solo una persona administradora emite el dictamen.

## Límites

Los datos sintéticos verifican el comportamiento esperado. No estiman la frecuencia real de errores, el número de vacantes que se recuperarían ni la precisión de la calificación. No se modificaron pesos, rúbrica, prompt ni enrutamiento de IA. El alcance termina en staging.

## Resultados del 25 de diciembre de 2026

| Control | Resultado |
| --- | --- |
| CI con PostgreSQL | 648 pruebas en 80,957 s, incluidas concurrencia y migración histórica que SQLite local no pudo reproducir |
| OpenSpec | 40 elementos válidos en modo estricto |
| Staging | Flux aplicó `36dc3e95a6182be1b2888dff2061225f0583645f`. Web, Beat y dos workers listos sin reinicios. Sondas HTTP 200 con el Host del overlay. Monitor habilitado |
| Esquema | Aplicadas matching.0023 y operations.0021 y 0022 |
| Pruebas dentro del contenedor web | 215 pruebas en 43,946 s. Incluyen 19 módulos y seis simulaciones adicionales de reanudación. Hay solapamiento con CI |
| Magneto | 858 unidades simuladas. 817 completas, incluidas las 176 con Rionegro. Se inyectaron 20 fallos recuperables y 21 bloqueos. Las seis reanudaciones simularon tres lotes con conectores nuevos, HTTP 401, 403, 429, 502, 503 y timeout |
| Control del monitor | 228 calificaciones sintéticas, 114 pares con decisiones opuestas, 228 señales de decisión dispar, 76 contradicciones sembradas detectadas, 114 sobre el umbral o iguales a él. Seis muestras, revisión única al repetir el cierre y cero llamadas HTTP de IA registradas en el caso |
| Semana sintética | 210 notas, 63 sobre el umbral o iguales, 42 muestras, revisión administrativa y protección CSRF |

La suite de staging utilizó PostgreSQL temporal, medios temporales y una cola en memoria sin OmniRoute. Se comprobó la eliminación de la base temporal. La matriz separada usó respuestas simuladas dentro de la imagen. Los tipos de los 41 errores inyectados son supuestos de ensayo y no constituyen un diagnóstico de fallos históricos.
