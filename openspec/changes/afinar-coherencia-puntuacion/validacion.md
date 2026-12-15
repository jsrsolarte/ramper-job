# Validación en staging el 15 de diciembre de 2026

La imagen de la 1.10.3 es ec00d9459e41e554fd7f976e2780c9b3e7692cb0. Flux reconcilió 3cd89a03019ae717951c7e8e77b1cc3489762b35. La [CI 49526307295](https://github.com/jsrsolarte/ramper-job/actions/runs/49526307295) ejecutó 568 pruebas. La configuración 13 usa el prompt 18, con la rúbrica 3 y parámetros idénticos a la configuración 10 de la 1.10.2 (prompt 15, imagen 55b4c3e).

## Método

Se preparó evidencia sintética de 26 hechos con identificadores y extractos. El perfil coordinó logística durante cuatro años, con 15 personas y asignación de turnos y rutas. También trabajó tres años en mensajería, impartió clases universitarias dos años y tiene disponibilidad exclusivamente diurna. Se incluyeron 22 logros distintos de operaciones para reproducir el volumen de las solicitudes. Las metas fueron coordinación logística, dirección de distribución y docencia universitaria. La alternativa voluntaria añade el título de mensajero. No se extrajo un CV nuevo.

Se usaron la selección de evidencia, extracción de campos de la vacante, cliente OmniRoute, validación y guardado de la aplicación. Se releyeron las estrellas generadas y los requisitos críticos del lote final dentro de transacciones revertidas. Solo queda telemetría normal de las llamadas. Los datos sintéticos no se enviaron a producción.

La ronda inicial de la 1.10.2 se interrumpió durante el caso 18 al reemplazar el pod. Se comparan 17 resultados confirmados. También se reemplazaron los pods de las versiones intermedias de los prompts 16 y 17. Se excluyen esos ensayos exploratorios de las métricas finales. En el prompt 16 se observaron contradicciones sin evidencia y en el 17 una restricción nocturna sin respaldo en la oferta. El prompt 18 exige verificar ambos textos y elimina el ejemplo que podía inducir esa respuesta.

## Dos rondas con el conjunto normal de proveedores

| Caso | 1.10.2 | 1.10.3 | Orden inverso |
|---|---:|---:|---:|
| Mando con equipo | 5 | 5 | 5 |
| Reparto sin mando | 3 | 2 | 3 |
| Mínimos sin tareas | 4 | 4 | 4 |
| Monitor logístico | 3 | 3 | 3 |
| Docencia | 5 | 5 | 5 |
| Reparto elegido | 5 | 5 | 5 |
| Aviación, tres mínimos sin respaldo | 3 | 2 | 2 |
| Cirugía cardiovascular | 0 | 1 | 0 |
| Mando con reparto | 5 | 5 | 5 |
| Sin contenido, provisional | 3 | 3 | 3 |
| Docente sin funciones | 4 | 4 | 4 |
| Monitor genérico | 3 | 3 | 3 |
| Experiencia anterior sin tareas actuales | 1 | 4 | 4 |
| Inglés deseable | 5 | 5 | 5 |
| Falta certificado obligatorio | 3,5 | 3,5 | 3,5 |
| Turno nocturno obligatorio | 2,5 | 2,5 | 2,5 |
| Sector textil y licencia sin acreditar | 3 | 3 | 3 |
| Auxiliar bajo supervisión | — | 2,5 | 2,5 |

Las dos rondas coincidieron en 16 de 18 casos. En reparto cambió el crédito por habilidades, con alineación cero en ambas rondas. En cirugía un proveedor asignó los dos medios puntos de educación y otros criterios, y otro no. El cambio de 1 a 4 en experiencia anterior merece revisión humana. La experiencia sí está documentada, pero siguen faltando tareas actuales y no se puede confirmar el alcance. El tope de 4 no garantiza un buen ajuste. La presencia de un límite nunca eleva una nota baja.

Solo hubo dos deducciones, una por cada repetición del turno nocturno. La ausencia de acreditación siguió afectando los topes de requisitos sin deducción por contradicción. La prueba del límite por brechas afirmativas empleó respuestas controladas para aislar la regla del proveedor.

## Tamaño y fiabilidad

Las entradas de 26 hechos pasaron de 27.361–27.993 bytes con el prompt 15 a 16.690–17.322 con el 18. Se mide el contenido de los mensajes UTF-8. Los 34 análisis con IA de las dos rondas finales entraron en el límite preventivo de 20 KiB de Groq. Gemini completó 28, Nemotron por OpenRouter 4 y Codex 2. Hubo un 429 de Groq y un timeout de OpenRouter. Ambos se recuperaron. Los dos casos provisionales no llamaron a IA.

El archivo intentos.csv contiene una fila por solicitud de las operaciones con guardado confirmado. Para las recuperaciones, las estrellas y criterios corresponden al resultado final de la operación. La columna limite identifica score_limit. La subordinación literal se controla aparte en level_limit. El tamaño preventivo no garantiza cuota ni aceptación del proveedor.

## Matrices sin llamadas de red

Se ejecutaron las 630 combinaciones de ajustar-evaluacion-por-funciones y las 594 de calibrar-evidencia-cargo, ajustando únicamente la comprobación de versión de la segunda matriz al prompt 18. La matriz local se ejecuta con manage.py shell en staging y añade 792 casos de puntuación, 81 de citas y 640 de transporte. Ninguno falló.

En las 792 combinaciones, 432 deducciones por ausencia se reclasificaron y 288 contradicciones explícitas conservaron su descuento al aislar la regla textual. Nueve máximos con brecha afirmativa bajaron a 4. Las 81 comprobaciones adicionales verifican las citas con evidencia presente. Para el transporte, con el mismo prompt 18, 113 entradas ya cabían, 203 nuevas pasaron el umbral y 324 siguieron fuera. No se quitó ningún extracto. Este barrido de tamaños no estima la frecuencia de uso real en otras poblaciones.

Las reglas conservadoras pueden descartar una incompatibilidad legítima si el modelo parafrasea la cita o si no se reconoce su formulación. No se cambió la escala ni se recalificó historial.

## Pruebas específicas de Groq

Se seleccionó solo Groq como principal dentro del proceso de prueba, manteniendo los controles de cuota, el límite de tamaño y el respaldo. Se respetaron las pausas y se detuvo cada serie ante una nueva pausa. De tres operaciones adicionales, dos tuvieron HTTP 429 y Codex las completó. Groq resolvió el caso de sector textil sin deducir por ausencia, con 3 estrellas, 17.240 bytes, 4.464 tokens de entrada y 1.481 de salida sobre 4.096 solicitados, con finish_reason stop. Estas pruebas se identifican mediante groq en la columna ronda. No se modificaron las rutas compartidas. La capacidad de admitir contenido y la disponibilidad por cuota son problemas distintos.
