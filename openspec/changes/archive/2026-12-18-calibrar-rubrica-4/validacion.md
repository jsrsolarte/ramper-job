# Validación sintética de la 1.11.0

## Alcance

Staging ejecutó la imagen `8f03d2d667df1900e0b25227c8b3776aff7877d0`, configuración 15, rúbrica 4 y prompt 20. Flux aplicó `da75ec01218d9db1ae0371a16caf8fe2f4bc6787`. [CI](https://github.com/jsrsolarte/ramper-job/actions/runs/50078078294) ejecutó 583 pruebas. Se verificaron web, dos workers y beat sin reinicios y la ausencia de migraciones pendientes de generar. Se preservan las rutas, rotación, cupos, cuotas y respaldo de IA.

La comparación utilizó dos perfiles inventados, uno de dirección logística y otro de desarrollo sénior. La referencia fue 1.10.4, configuración 14, rúbrica 3 y prompt 19. Cada caso empleó la misma evidencia, el mismo puesto y las mismas metas entre versiones. Solo en el control de aceptación se incluyó explícitamente el puesto auxiliar. Los escenarios no representan una muestra aleatoria de ofertas reales.

## Resultados por caso

| Caso | 1.10.4 | 1.11.0 ronda 1 | Ronda 2 inversa | Ronda 3 |
|---|---:|---:|---:|---:|
| Dirección logística con mando | 5 | 5 | 5 | 5 |
| Auxiliar frente a dirección | 2,5 | 2 | 2 | 2 |
| Auxiliar solicitado | 5 | 5 | 5 | 5 |
| Práctica frente a perfil sénior | 2,5 | 1,5 | 1,5 | 1,5 |
| Java y Angular acreditados | 5 | 5 | 5 | 5 |
| Posgrado mínimo sin acreditar | 3,5 | 3,5 | 3,5 | 3,5 |
| Liderazgo de centro de llamadas | 1 | 0 | 0 | 0 |
| Liderazgo de ciberseguridad | 1 | 1,5 | 0 | 0 |
| Inglés C1 obligatorio frente a B1 | 2,5 | 2,5 | 2,5 | 2,5 |
| Turno nocturno incompatible | 2,5 | 2,5 | 2,5 | 2,5 |
| Supervisor con WMS y sin SAP acreditado | 3,5 | 3,5 | 3,5 | 3,5 |
| Solo mensajes del portal | 4 | 3 provisional | 3 provisional | 3 provisional |
| Mínimos sin tareas verificables | 4 | 3 | 3 | 3 |

Se guardaron y releyeron 39 resultados de la imagen final. Se revirtieron las transacciones de perfiles y ofertas sintéticas. Las tres provisionales sin IA se mantienen fuera de las listas con desglose. La falta de tareas limita la puntuación a 3 y produce confianza baja. Con un umbral de 3 una ficha con mínimos suficientes y tareas ausentes aún puede aparecer en recomendaciones.

En el primer candidato `f773660` hubo otras 39 evaluaciones. Una de las tres pruebas de inglés dio 3,5 por falta de evidencia. Se añadió una verificación del mínimo explícito contra la cita del perfil que también funciona si el modelo omite el requisito. En total se observaron 91 resultados entre referencia, candidato y versión final.

## Transporte de la imagen final

| Ruta | Solicitudes | Válidas | Incidencias |
|---|---:|---:|---|
| Gemini | 28 | 25 | Dos estados incompatibles con los puntos de preferencias y una precisión inválida en funciones |
| OpenRouter | 6 | 4 | Dos tiempos de espera agotados |
| Groq | 2 | 1 | Un HTTP 429 |
| Codex | 6 | 6 | Solo respaldo |

Se hicieron 42 solicitudes para 36 evaluaciones con IA. Cada fallo primario tuvo un respaldo válido. Sin truncamientos finales. En el primer candidato se observó un truncamiento de OpenRouter. La selección de rutas fue natural, sin forzar modelos. Las diferencias entre proveedores no son estimaciones causales.

## Reproducción y controles

Desde la imagen de staging, ejecutar los archivos con `manage.py shell` por entrada estándar. Los scripts de integración y proveedores requieren `RAMPER_SYNTHETIC_STAGING=1` en el proceso de prueba. No lanzar procesos concurrentes en el contenedor web. La comparación envía contenido ficticio al gateway real y deja telemetría de llamadas.

- `matriz.py` ejecutó 2.791 comprobaciones independientes del gateway. Incluyen 1.177 combinaciones de puntaje y umbral, 288 escenarios de responsabilidad y limpieza en tres bolsas, 1.296 casos de inglés y 30 verificaciones de menciones técnicas.
- `panel.py` verificó la migración aplicada, desgloses de cinco y siete criterios en la misma pantalla, confianza, conservación de diez evaluaciones, recuperación automática, restauración manual, descarte manual y las etapas de una postulación hasta finalizar.
- `contadores.py` contrastó el predicado de procedencia en 96 combinaciones y los siete contadores en ocho vistas en una transacción revertida.
- `comparar.py` permite repetir el lote real de IA sobre ofertas ficticias. Se utilizó el orden directo, inverso y directo en la imagen final.

## Límites y operación

Los pesos de funciones, habilidades, experiencia, responsabilidad, objetivos, educación y preferencias son 25, 20, 20, 15, 10, 5 y 5 por ciento. La confianza es una indicación de cobertura, sin peso adicional. Las verificaciones de ausencias y mínimos identifican patrones concretos y no prueban dominio profesional. Hay variación entre desgloses incluso cuando se mantienen las estrellas. El caso SOC varió 1,5 estrellas.

El cambio no crea recalificaciones masivas. Al guardar una evaluación nueva se reevalúa el mínimo para decisiones automáticas. En el primer resultado rige el umbral capturado en el descubrimiento. En sucesivos resultados rige el vigente. La migración reconoce descartes históricos únicamente si el instante de descarte coincide exactamente con la primera evaluación automática del umbral positivo, desde pendiente y sin archivo. Las decisiones de origen incierto se conservan. Los resultados históricos permanecen asociados a sus versiones. No se han probado CV reales, producción ni una recalificación completa de la base.
