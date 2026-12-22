# Ramper Job 1.11.5 · Validación del 21 de diciembre de 2026 en staging

[CI de la imagen final](https://github.com/jsrsolarte/ramper-job/actions/runs/50943958200) pasó 621 pruebas Django. Flux aplicó staging@a6b480e2e5c5d1bda3dd48c097862cb7994044a0 con imagen 4ced1ddf96f0c6f923568f1f2ab579c506de7efd. Dos workers, web y Beat sin reinicios durante la verificación. Sin cambios pendientes de migración. Producción fuera del alcance.

## Comparación con llamadas reales y datos sintéticos

En ambas versiones se usaron la misma revisión de perfil sintético, 35 hechos trazables de logística y la configuración 18, con rúbrica 4, prompt 23 y umbral de tres estrellas. Se verificó igualdad de descripción, datos de origen y revisión para cada pareja. Se probaron ocho cargos en tres sedes con URL distintas para evitar reutilización de la ficha. Los tiempos en segundos van desde la creación del análisis hasta la puntuación o hasta terminar la organización. Se excluyen rastreo y extracción inicial. Se identificaron las llamadas por operación, sin incluir otros lotes ni preselección.

| Medida | 1.11.4 · 604fcf8 | 1.11.5 · ronda A | 1.11.5 · ronda B |
|---|---:|---:|---:|
| Puntuaciones con IA | 24 | 24 | 24 |
| Mediana hasta puntuación | 36,96 | 20,44 | 20,24 |
| P90 hasta puntuación | 55,40 | 31,94 | 31,85 |
| Mediana hasta ficha completa | 69,11 | 50,64 | 49,55 |
| Lote con las 12 fichas listas | 83,19 | 59,76 | 58,00 |
| Puntuaciones válidas Gemini / Groq / Codex | 17 / 0 / 7 | 22 / 1 / 1 | 22 / 1 / 1 |
| Fichas organizadas Gemini / Groq / OpenRouter / Cloudflare / Codex | 3 / 6 / 0 / 3 / 0 | 6 / 0 / 3 / 3 / 0 | 6 / 0 / 3 / 3 / 0 |

Las dos rondas finales tuvieron las mismas 12 recomendaciones que la referencia, aunque cambiaron algunas notas. Medianas combinadas de 20,24 s hasta puntuación y 50,03 s hasta organización. Gemini resolvió 44 de 48 y Groq dos de cuatro intentos. Codex resolvió los dos 429 de Groq. En la referencia Codex atendió tres errores de validación de Gemini, un 404 de OpenRouter y tres operaciones sin primario. La muestra es pequeña y las cuotas, disponibilidad y validación cambian con el tiempo. No se atribuye toda la diferencia a Groq.

## Rutas

- Con las instrucciones vigentes, Groq validó entradas sintéticas de 23.071 y 27.561 bytes (6.541 y 7.495 tokens de entrada). Una de 29.050 bytes agotó los 25 s. Un timeout no demuestra un límite duro. Se pasó de 20 a 27 KiB de mensajes UTF-8, sin cortar evidencia. Solo se omiten dos listas vacías de metadatos de limpieza. El umbral no garantiza cuota. Las dos puntuaciones de Groq en la imagen final consumieron 6.422 tokens de entrada cada una.
- El [catálogo de OpenRouter](https://openrouter.ai/nvidia/nemotron-3-ultra-550b-a55b:free) lista el modelo y advierte sobre el envío de datos personales o confidenciales. El endpoint gratuito queda limitado a organización de fichas públicas. No recibe términos de perfil, CV, palabras clave ni puntuación. Dos consultas de diagnóstico devolvieron 404 con indicación de reintento de 120 s. El mensaje de proveedor no identifica el origen exacto. En las rondas finales sí organizó seis fichas. Se pausa la ruta 30 minutos ante 404, separadamente del 429, respetando esperas mayores de Retry-After.
- No se alteraron pesos, rúbrica, prompt de puntuación ni validadores. Sin restablecer artificialmente pausas o cuotas.

## Estado y horarios

- En transacciones revertidas se cubrieron 120 combinaciones de una a cuatro consultas en distinto orden, con 112 lotes parciales, cuatro fallidos y cuatro exitosos. Se comprobó la advertencia de interfaz y que la reconciliación previa a la planificación no cierre el lote.
- Se probaron 216 combinaciones de reinicio, vencimiento e intervalo, 24 horas de ventana y reclamo único. En cinco horas de reloj simulado con el planificador Celery de la imagen final se ejecutaron 300 recuperaciones, 60 tareas de cinco minutos y una sola búsqueda prevista a las 20:00:51. En vivo se verificó la continuidad por minuto.
- En las imágenes intermedias se observó el inicio de las 18:00:51 con una diferencia de 94 ms frente al panel. Una carrera permitió cerrar antes de crear las consultas. Se corrigió exigiendo planificación confirmada y registrando todos los perfiles antes de despachar. Tras otro despliegue el ciclo de las 20:00:51 se reclamó 116 ms después de la estimación y cerró parcial al finalizar las 36 consultas, dos fallidas de El Empleo. La imagen final se desplegó después de ese ciclo. La siguiente estimación respetó la pausa hasta las 07:00.

## Incidencias y límites

La primera referencia se solapó con un sondeo y tuvo reintentos de admisión. Se repitió sin ese tráfico. En cuatro rondas de desarrollo de 1.11.5, distintas de las dos finales, se completaron 96 puntuaciones, 70 por Gemini, dos por Groq y 24 por Codex. Las primeras tres rondas tardaron 125, 73 y 71 s. En la cuarta, un 429 de Groq seguido de una respuesta inválida de Codex retrasó una puntuación hasta 3.517 s. Beat no reordenaba las tareas al cambiar la fecha de la siguiente búsqueda. El planificador final reordena los vencimientos dinámicos y tiene cobertura de regresión con Celery 5.6. Verificar esa integración al actualizar Celery. En las dos rondas finales no hubo recuperaciones tardías. Continúa el riesgo de variación entre proveedores.
