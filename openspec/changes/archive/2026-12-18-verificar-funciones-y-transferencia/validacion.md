# Validación de la 1.11.3 en staging

El 18 de diciembre de 2026 se validó la imagen `3ec1f9a2e8989bb452a03b6373b247fa1d9fdf39`, con [607 pruebas en CI](https://github.com/jsrsolarte/ramper-job/actions/runs/50293189457). Flux aplicó `8779fc43c032e0932be37ee90b9daf729596a676`. Rúbrica 4 con los mismos parámetros que el prompt 22. Sin cambios en límites de transporte, selección de proveedores, rotación ni respaldo.

## Controles deterministas

- Se probaron 216 combinaciones de El Empleo con tres títulos, cuatro encabezados, tres bloques visibles y seis variantes de contenido. Se aceptaron 108 con texto atribuible, incluidas responsabilidades estructuradas. Se rechazaron 108 con título incompatible, varias ofertas indistinguibles o identificador de URL distinto.
- En 90 comparaciones con el mismo desglose, el máximo de 2,5 redujo nueve resultados frente al validador 22. Los 81 controles conservaron su nota. Se incluyeron alternativas elegidas, mando verificable, secciones truncadas y referencias a experiencia anterior. Un límite inferior sigue prevaleciendo.
- Se probaron 66 combinaciones sintéticas de 11 términos y seis clases de evidencia. Hubo 33 alertas y 33 controles sin alerta. No se modificaron los puntos. Es una revisión de menciones literales, sin inferir dominio profesional ni equivalencia semántica.
- En una transacción revertida se probaron seis fichas con respuestas HTTP simuladas. Tres aportaron evidencia y generaron un análisis nuevo. Las tres restantes no sustituyeron su provisional. Al guardar un desglose de cinco puntos con ejecución individual las tres recibieron 2,5. Hubo dos descartes automáticos y se mantuvo una postulación manual.

## Evaluación con proveedores reales y datos sintéticos

Se usó un coordinador logístico con seis años de experiencia, dirección de 15 personas, SAP, Excel, inglés B1 y formación en ingeniería industrial. Se mantuvieron tres citas, la misma configuración y el mismo objetivo salvo en la aceptación expresa. La primera comparación en la imagen anterior quedó incompleta por saturación y el reemplazo del pod. Para tener entradas comparables, las tres rondas completas usaron la imagen nueva, su extractor y su cliente. Se alternaron los textos de prompt y se validó la salida final con la versión correspondiente. La comparación no mide dos despliegues independientes.

| Caso | Prompt 22 | Prompt 23 A | Prompt 23 B |
|---|---:|---:|---:|
| Coordinación logística | 5 | 5 | 5 |
| Supervisor con C1 obligatorio | 2,5 | 2,5 | 2 |
| Analista con ejecución individual | 2 | 2 | 2 |
| Analista con mando incierto | 3,5 | 4 | 3,5 |
| Analista que dirige equipo | 5 | 5 | 5 |
| Analista individual aceptado expresamente | 5 | 4 | 4 |
| Asesor comercial | 1 | 0,5 | 1,5 |
| Coordinación de cirugía | 0 | 0,5 | 0 |
| Abastecimiento hospitalario con herramientas compartidas | 3,5 | 3 | 3 |
| Coordinación recuperada de JobPosting | 5 | 5 | 5 |
| Almacenista individual | 2 | 2 | 2 |
| Técnico de transporte sin personal | 1,5 | 1 | 2,5 |

En el caso de analista individual ya actuaba el máximo de apoyo de 2. El caso incierto conserva una alerta sin límite nuevo. El objetivo aceptado no recibió máximo por sobrecalificación. La evidencia de ajuste parcial varía entre proveedores.

El prompt 23 completó 24 de 24 operaciones con 29 llamadas. OpenRouter resolvió 10, Gemini 8, Groq 1 y Codex 5. Se recuperaron tres errores de validación de Gemini, un JSON inválido de OpenRouter y un HTTP 429 de Groq. La ronda del prompt 22 completó 12 de 12, con dos recuperaciones de Codex. El reparto de proveedores fue variable. No se estima la tasa de recuperación de las 41 provisionales ni de falsos negativos en las 66 notas reales. No se accedió a producción.

## Operación futura

La recuperación de fichas usa el comando recover_vacancy_details desde el worker con salida HTTPS. Comenzar por el modo de inspección sin --apply. En una promoción autorizada, identificar las fichas que mejoran, evitar duplicar evaluaciones y comparar los resultados por perfil con la misma revisión. No se habilitó una tarea periódica nueva.
