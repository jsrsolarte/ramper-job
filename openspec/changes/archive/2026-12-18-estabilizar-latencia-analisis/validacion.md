# 1.11.4 en staging · 18 de diciembre de 2026 (Bogotá)

[CI y publicación](https://github.com/jsrsolarte/ramper-job/actions/runs/50425219671) pasó 613 pruebas Django. Imagen 604fcf8785630a1c761ab8843a70a85944330f87. Flux aplicó staging@619edb667128eb76b65528e43c89707379106581. Web, beat y dos workers listos. Migración aditiva matching.0022 y comprobación de modelos sin cambios pendientes. No se modificaron los pesos, la rúbrica 4, el prompt 23 ni el conjunto de rutas.

## Comparación real

Dos despliegues, una ronda por imagen, sin tráfico de puntuación ajeno en la ventana medida. Se reutilizaron el perfil, la revisión, la evidencia y la configuración 18. Perfil sintético de coordinación logística con seis años de experiencia, 15 personas, SAP, Excel y WMS. Tres sedes de cada uno de ocho cargos en Bogotá (coordinación logística, inventarios, dirección médica, supervisión de transporte, asesor comercial, jefe de bodega, sistemas y compras). Identidades distintas para evitar reutilización. Sin rastreo ni extracción inicial. Tiempos en segundos desde creación del análisis. P90 por rango más próximo.

| Medida | 1.11.3 (3ec1f9a2) | 1.11.4 |
|---|---:|---:|
| Puntuaciones completas | 24 | 24 |
| Fichas que superan o igualan 3 estrellas | 12 | 12 |
| Mediana hasta puntuación | 85,85 | 59,04 |
| P90 hasta puntuación | 250,47 | 78,14 |
| Mediana hasta ficha organizada | 232,22 | 99,03 |
| P90 hasta ficha organizada | 259,12 | 109,55 |
| Lote con fichas listas | 304,24 | 116,78 |
| HTTP de puntuación por operación, media con respaldo | 20,06 | 6,60 |
| HTTP de puntuación por operación, mediana con respaldo | 2,72 | 2,59 |
| Respuestas finales Gemini / Groq / OpenRouter / Codex | 14 / 1 / 7 / 2 | 15 / 2 / 0 / 7 |

Los 24 resultados conservaron su lado del umbral. La nota exacta varió. La 1.11.3 recibió seis respuestas válidas de OpenRouter por encima de 25 s, una válida por debajo y una truncada. En 1.11.4 hubo dos timeouts a 25 s, dos respuestas inválidas de Gemini y un 429 de Groq. Codex resolvió los cinco y atendió dos operaciones sin primario. La rotación, las pausas y la latencia externa varían. No se puede atribuir toda la diferencia al código.

## Lote mixto con proveedores reales

Se despacharon primero 48 recalificaciones y después 52 altas sintéticas. Tras dos trabajos ya tomados, entraron las 52 altas antes de las otras 46 recalificaciones. El lote terminó en 299,70 s. Hubo 100 puntuaciones válidas, 26 organizaciones nuevas y 24 reutilizadas. Las medianas hasta puntuar fueron 85,29 s para altas y 250,28 s para recalificaciones. Las altas recomendadas quedaron organizadas en 178,07 s de mediana. Gemini resolvió 75 y Codex 25. Hubo 12 errores de validación de Gemini y dos timeouts de OpenRouter. El lote verifica capacidad y prioridad con dos consumidores, sin predecir el tiempo con otra capacidad.

## Controles aislados en staging

- Una cola temporal Redis entregó 10 mensajes normales antes de los 100 en prioridad 9 ya publicados. Se mantiene la cola de la aplicación. El tráfico continuo de altas puede retrasar el trabajo de fondo.
- Con 100 operaciones de 30 ms simulados por ronda y permisos Redis aislados, 1, 2 y 3 hilos tardaron 3,171, 1,560 y 1,545 s. El tercero encontró 142 permisos ocupados al reintentar cada 10 ms. Pico de dos. No equivale a una tercera réplica en el clúster.
- En 160 simulaciones por límite, con respaldo fijo de 13 s, una espera primaria de 190 s pasó de 193 a 38 s totales, mientras que una de 26 s pasó de 26 a 38 s. El límite es de conexión y lectura HTTP, no un plazo total. Se conserva el límite general para organización y respaldo.
- Se verificó la pausa de 300 s al segundo fallo de transporte y la independencia de organización. El tercer fallo reciente extiende la pausa a 900 s. La cuota global y Retry-After prevalecen.
- Cuatro hilos completaron 80 lecturas de la misma evidencia en 1,41 s mientras otra transacción retenía el perfil y la revisión. La inyección de SQLSTATE 40P01 en transacciones de prueba confirmó uno, dos y tres intentos y propagación al tercer fallo, sin transacciones abiertas. No se provocó un bloqueo mutuo real.
- El campo opcional AICallAttempt.timing registra milisegundos desde el último despacho hasta la toma, procesamiento hasta registrar el intento y HTTP primario/respaldo incluido en el procesamiento. El identificador de operación permite contrastar AIHTTPCall. Las filas históricas sin datos permanecen nulas. No sumar HTTP de nuevo al procesamiento.

## Una vacante a la vez

Se despacharon seis altas con espera hasta organización completa antes de enviar la siguiente. Desde el despacho hasta puntuar, mediana de 3,70 s. Hasta la ficha, 6,61 s. Los tiempos completos fueron 35,26, 9,36, 3,85, 18,38, 3,43 y 3,33 s. El primer caso requirió respaldo tras timeout. Cinco de seis quedaron debajo de 30 s.

## Cierre

130 de 130 análisis de la 1.11.4 finalizados con IA y 130 operaciones trazables. Se registraron 151 peticiones HTTP de puntuación. Gemini resolvió 93, Groq 3 y Codex 34. Se recuperaron 14 errores de validación de Gemini, 5 timeouts de OpenRouter y 2 respuestas 429 de Groq. Las otras 13 operaciones con respaldo no registraron intento primario. Hubo 44 organizaciones nuevas y 24 reutilizadas. Las seis pendientes de perfiles sintéticos anteriores al experimento quedaron fuera de alcance. Sin cambios en producción.
