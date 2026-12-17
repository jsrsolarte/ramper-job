# Validación de 1.11.1 en staging

El 17 de diciembre de 2026 se probó la imagen `0a4b90b4e232edc875be955c50cc8befdf520675` con rúbrica 4, prompt 21 y parámetros idénticos a la configuración con prompt 20. [CI](https://github.com/jsrsolarte/ramper-job/actions/runs/50160644948) ejecutó 590 pruebas. Flux aplicó `f916eab3adfa2ce1738bbae7487711f0fb3b0509`. La versión 1.11.0 de referencia usó la imagen `8f03d2d6`.

## Método

Se mantuvo un perfil sintético de coordinación logística con seis años, dirección de 15 personas, turnos y presupuestos, inventarios, SAP, Excel, ingeniería industrial e inglés B1. Se llamó al cliente de puntuación con la misma evidencia literal y rotación ordinaria. Se validó el resultado por operación. Las llamadas externas usaron fichas sintéticas, sin rastreo en vivo. Los guardados se probaron aparte en una transacción revertida.

| Oferta | Referencia, dos rondas | Final, tres rondas |
|---|---|---|
| Coordinación logística | 5 / 5 | 5 / 5 / 5 |
| Supervisión de inventarios con inglés C1 obligatorio | 2,5 / 2,5 | 2,5 / 2,5 / 2,5 |
| Auxiliar de bodega | 0,5 / 0,5 | 0,5 / 2 / 0,5 |
| Cirugía | 0,5 / 0,5 | 0,5 / 0,5 / 0 |
| Coordinación sin funciones | 3 / 3 | 3 / 3 / 3 |
| Coordinación con funciones nominales | Provisional ambas | 4 / 4 / 4 |
| Coordinación con detalle contaminado y resumen válido | Provisional ambas | 5 / 5 / 5 |
| Práctica | 1,5 / 1,5 | 1,5 / 1,5 / 0,5 |

El resumen recuperado tiene confianza media aunque alcance cinco estrellas. La mayor variación se dio en el auxiliar por diferencias en crédito parcial a capacidades transferibles. La falta de tareas mantuvo un máximo de tres y confianza baja. La confianza mide cobertura de evidencia, no ajuste.

## Controles y límites

- 180 combinaciones de calidad (tres fuentes, tres encabezados, cuatro marcadores, cinco variantes), 243 vectores de estados sin cambios de puntaje, cuatro guardados revertidos. En 60 tamaños se preservaron los identificadores y las citas. Entraron en 20 KiB 33 frente a 31.
- En la referencia hubo seis recuperaciones con Codex de doce operaciones con IA. El candidato intermedio 6a1f9c7 provocó rechazos HTTP 400 de esquema en Groq. Se retiró la enumeración numérica y se conservó la validación decimal.
- En la imagen final hubo 26 llamadas para 24 resultados. Gemini resolvió 14 y OpenRouter 8. Groq tuvo una cita de nivel inválida y un HTTP 429. Codex resolvió ambos. Sin truncamientos ni fallos finales. No se modificaron pausas ni rutas.
- Las cuotas, el reparto y el número de fichas aptas variaron entre versiones. El lote no estima ahorro en producción, recuperación real por portal ni tasa general de falsos negativos.
