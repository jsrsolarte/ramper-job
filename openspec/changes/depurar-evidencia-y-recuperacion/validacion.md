# Validación de 1.10.4 en staging

Imagen `82b6ffbe8189ee26bb7069a27608bfef59097ab3`, [CI](https://github.com/jsrsolarte/ramper-job/actions/runs/49808373346) con 576 pruebas. Flux aplicó `c1e9028cfc7e121e8307f58ff96283af602428a2`. Se verificaron web, dos workers y beat.

## Comparación sintética

Se repitieron once escenarios con el mismo perfil, evidencia y objetivos por escenario. Solo en el control de aceptación se agregó el título de mensajero a los objetivos. La referencia fue 1.10.3 (configuración 13, prompt 18). Las tres rondas con 1.10.4 (configuración 14, prompt 19) conservaron la rúbrica 3 y los parámetros de la 13. Segunda ronda en orden inverso. Cada puntuación se guardó y releyó en una transacción revertida. Persistió la telemetría de llamadas.

| Caso | Referencia | Ronda 1 | Ronda 2 | Ronda 3 |
|---|---:|---:|---:|---:|
| Solo presentación comercial | 1 | 3 provisional | 3 provisional | 3 provisional |
| Mensajero, presentación y mínimos | 4 | 3 | 3 | 3 |
| Reparto frente a objetivos de mando | 3 | 2,5 | 1 | 3 |
| Reparto aceptado expresamente | 5 | 5 | 5 | 5 |
| Coordinación con mando | 5 | 5 | 5 | 5 |
| Noche obligatoria, solo disponible de día | 2,5 | 2,5 | 2 | 2,5 |
| Viajes al exterior incompatibles | 2 | 2,5 | 2,5 | 2,5 |
| Inglés C1 obligatorio frente a B1 | 3,5 | 2,5 | 2,5 | 2,5 |
| Licencia sin evidencia | 3,5 | 3,5 | 3,5 | 3,5 |
| Inglés C1 deseable | 5 | 5 | 5 | 5 |
| Jornada diurna | 5 | 5 | 5 | 5 |

La presentación sola no justifica IA. Las tres estrellas provisionales indican contenido insuficiente. Los mínimos no acreditan mando. El reparto quedó por debajo del puesto aceptado en las tres rondas, con una dispersión de dos estrellas que requiere seguimiento. Las nueve incompatibilidades de noche, viajes e inglés tuvieron una deducción por caso. El requisito de licencia ausente quedó sin evidencia. El verificador depende de que el modelo declare la contradicción y reconozca el tema. Las expresiones y títulos no cubiertos pueden requerir revisión.

## Rutas

Referencia con 11 evaluaciones por IA, dos respaldos de Codex por timeout de OpenRouter y error de validación de Groq. En las tres rondas hubo 30 evaluaciones por IA y tres provisionales sin llamadas. De las 30 primeras llamadas, 24 fueron a Gemini Flash, cinco a OpenRouter y una a Groq. Codex recuperó los tres errores, uno por validación de Gemini, otro por timeout de OpenRouter y otro por HTTP 429 de Groq. Ningún truncamiento ni llamada directa a Codex en ambos lotes. Las rutas disponibles variaron. No se puede atribuir al cambio una reducción de llamadas directas ni extrapolar porcentajes a producción.

## Controles

- Se repitieron 630 controles de funciones, 594 de evidencia, 792 de coherencia, 81 de citas históricas y 640 de transporte de datos. Se adaptaron las aserciones de versión activa, conservando las validaciones históricas con sus versiones explícitas.
- 324 combinaciones de niveles de inglés A1 a C2, tres bolsas y tres grados de exigencia, con el mismo requisito duplicado. Hubo 45 deducciones únicas, solo para mínimos obligatorios superiores al nivel acreditado.
- En una clave sintética de Redis se midieron pausas de 8, 8 y 30 segundos. Un acierto durante la pausa no la liberó. Tras expirar, un acierto reinició la racha. Las cuotas mantienen su tratamiento independiente.
- El primer intento en paralelo agotó los 384 MiB del contenedor web de staging y provocó un reinicio. Se descartaron los resultados parciales y se ejecutaron las pruebas en serie. Sin cambios de recursos ni de producción.
