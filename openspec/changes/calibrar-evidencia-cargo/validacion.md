# Validación en staging del 14 de diciembre de 2026

Se comparó la imagen 4b3231ec6c0c18698000e07cd5fed67b1f1746b5 (1.10.1, configuración 9, prompt 14) con 55b4c3e1d4949cd022d23b8663a9ceb8551de126 (1.10.2, configuración 10, prompt 15). Rúbrica 3 y parámetros idénticos comprobados en base de datos. Flux aplicó d2fdeebd2ecf03883c9b0fb3efad60dcb4413d6e. CI 49449069781 pasó 560 pruebas. La ejecución anterior falló por omitir level_gap en un dato de prueba, corregido sin relajar el contrato.

## Diseño

Perfil sintético con cuatro años coordinando logística, quince personas, turnos y rutas, tres años en reparto y dos de docencia universitaria en logística. Metas de coordinación logística, dirección de distribución y docencia. Solo la variante voluntaria añade el título exacto de mensajero. Sin preferencias geográficas. Se usó evidencia fija, sin extraer un CV nuevo. Los ensayos con IA usan el formato de Computrabajo. Las matrices en memoria cubren también Magneto y El Empleo.

| Caso | 1.10.1 | 1.10.2 primera | 1.10.2 verificación |
|---|---:|---:|---:|
| Coordinación con equipo | 5 | 5 | 5 |
| Mensajero, funciones en requisitos | 4 | 3 | 3 |
| Coordinación, solo mínimos | 4 | 4 | 4 |
| Monitor logístico | 4 | 3 | 3 |
| Docencia universitaria | 5 | 5 | 5 |
| Mensajero aceptado | 5 | 5 | 5 |
| Dirección con tres requisitos ausentes | 1,5 | 1,5 | 3 |
| Cirugía cardiovascular | 0,5 | 0 | 0,5 |
| Mando más reparto en requisitos | 4 | 5 | 5 |
| Sin contenido, provisional sin IA | 3 | 3 | 3 |
| Docente sin tareas | — | 4 | 3,5 |
| Monitor remoto de oficina con rutas | — | 3 | 3 |
| Experiencia anterior en reparto | — | 3 | 3 |
| Inglés deseable | — | 5 | 5 |
| Certificación obligatoria ausente | — | 3,5 | 3 |

## Lectura de criterios

Los máximos siguen en 2 para habilidades, 1 para experiencia, 1 para alineación y 0,5 para educación y otros criterios respectivamente. El desglose refleja los puntos originales y el límite explica la diferencia con el total.

- En reparto la alineación osciló entre 0 y 1 con los demás criterios al máximo. En monitoreo llegó a 1. La regla de ejecución individual limitó ambos a 3. La alternativa explícita mantuvo los cinco criterios al máximo. Dirigir un equipo y asignar turnos en requisitos sí permitió reconocer mando.
- Para docencia sin tareas el primer resultado sumaba 5 y se limitó a 4. El segundo reconoció solo 0,5 de experiencia por no constar docencia en distribución de mercancías y se limitó a 3,5 por el requisito ausente.
- La dirección exigía inglés C2, licencia de piloto y diez años en aviación. Gemini dio 0 en habilidades y Codex 1,5 por competencias transferibles. Ambos dieron 0 en experiencia y educación, 1 en alineación y 0,5 en otros criterios. El límite de 3 no elimina la variación por debajo de ese máximo. Un único certificado faltante obtuvo incluso 3 en la repetición. El orden fino entre esos casos no está garantizado.
- En cirugía la diferencia fue el medio punto de otros criterios. Una ficha sin contenido es provisional y debe analizarse aparte del ajuste medio.

## Operación y límites

La referencia usó nueve operaciones con IA y un respaldo por HTTP 429. En la candidata hubo 28 operaciones en dos rondas, 26 éxitos principales y dos respaldos. Se perdió parte de la salida local de SSH al final de la segunda ronda. Para comprobar el guardado se repitieron los 13 casos sin confirmación, doce con IA y uno provisional. La última columna usa esas repeticiones salvo para coordinación y mensajero. Se comprobó la estrella generada después de guardar y se revirtió cada transacción sintética. Se conservó telemetría de llamadas.

En total, 40 operaciones con IA de la candidata y 45 solicitudes de hasta 4096 tokens. Hubo 21 éxitos de Gemini Flash, 13 de Nemotron por OpenRouter, uno de Groq GPT OSS y cinco de Codex. Dos HTTP 429 de Groq y tres respuestas con stop fuera de contrato activaron el respaldo. En las repeticiones se observó evidencia faltante en profile_criteria de Groq y una cita de nivel inválida de Gemini. No se recuperó el subcódigo del otro rechazo de Gemini. No hubo length, 502, 503 ni timeout de proveedor en esta muestra. Las proporciones dependen de cuotas, rotación y mezcla de casos. No prueban reducción sostenida en tráfico real.

En staging pasaron 630 combinaciones de la matriz anterior y 594 de matriz.py. Son pruebas deterministas, no llamadas externas. En una simulación con reloj y almacén ficticios se enviaron 60 operaciones cada cinco segundos con tres rutas. Tras tres rechazos iniciales y recuperación a los 15 segundos, los respaldos bajaron de 60 a 3. Con fallo permanente hubo 60 respaldos en ambos casos y aumentaron de 3 a 12 los intentos principales fallidos. La pausa gradual no resuelve cuotas ni caídas persistentes.

Las reglas lingüísticas cubren patrones concretos en español. No garantizan reconocer todas las paráfrasis. No se cambió la escala, no se recalificó historial y no se intervino producción.
