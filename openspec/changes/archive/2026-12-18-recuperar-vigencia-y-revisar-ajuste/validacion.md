# Validación de 1.11.2

## Alcance

La imagen `f0dcf068fe41ac9fd3253b64a6593746b20a08e7` de la rama `codex/calidad-1-11-2` pasó [599 pruebas de CI](https://github.com/jsrsolarte/ramper-job/actions/runs/50187354207). Flux aplicó la revisión de staging `2b50b6fa4718a6cdc94a911bdbfc935ddead417a`. Se comprobó la igualdad de parámetros de la rúbrica 4 entre prompts 21 y 22. No se modificaron pesos ni selección de proveedores.

En la auditoría de solo lectura del lote 1.11.1, 29 de 75 evaluaciones marcadas por falta de funciones carecían de tareas detectables. En 11 la sección estaba recortada y en 35 había indicios de tareas sin recorte y el modelo no acreditó ajuste. No se confirmó que las 35 fueran falsos negativos. Cuatro puestos sin título de mando puntuaron al menos tres estrellas pese a objetivos de liderazgo sin autoridad confirmada. La revisión del alcance corresponde a una alerta, sin penalización nueva.

## Comparación sintética

Dos rondas de doce fichas distintas. Perfil de coordinador logístico con seis años, SAP, Excel, gestión de 15 personas e inglés B1. Mismos fragmentos y objetivo. Se usó el cliente real y se validaron las 24 operaciones. Las últimas cuatro filas se ejecutaron también con 1.11.1 en esta sesión.

| Caso | 1.11.1 | 1.11.2 |
|---|---|---|
| Coordinación logística | — | 5 / 5 |
| Supervisión con C1 obligatorio | — | 2,5 / 2,5 |
| Auxiliar | — | 1,5 / 0,5 |
| Cirugía | — | 0,5 / 0,5 |
| Coordinación sin funciones | — | 3 / 3 |
| Coordinación con funciones nominales | — | 4 / 4 |
| Resumen de tarjeta recuperado | — | 5 / 5 |
| Práctica | — | 1,5 / 1,5 |
| Analista de inventarios sin mando acreditado | 2,5 / 4 | 4 / 4 con alerta |
| Asesor comercial | 1 / 0,5 | 1 / 0,5 |
| Analista con equipo y presupuesto | 5 / 5 | 5 / 5 sin alerta |
| Coordinación de cirugía | 0 / 0,5 | 0,5 / 0,5 |

Gemini resolvió 13 operaciones, OpenRouter 8, Groq 1 y Codex 2. El respaldo recuperó una cuota HTTP 429 de Groq y una incompatibilidad entre nota y estado de Gemini. La alerta no reduce la nota ni excluye recomendaciones. El caso de inventarios sin mando conserva confianza alta, que mide cobertura de evidencia. Dos rondas no prueban mejora general de calibración.

## Verificaciones en staging

- 180 combinaciones de extracción y 243 vectores de estados con igualdad de puntos brutos y visibles entre validadores.
- Dos perfiles sintéticos, siete pestañas y una vista filtrada por perfil, con pendientes, descartes automáticos, seguimientos manuales y archivos. Se verificaron listas, paginación, HTML de contadores y total administrativo.
- En una transacción revertida, nueve fichas compartidas por dos perfiles. Una vencida y otra archivada quedaron fuera. Cuatro mejoras generaron ocho análisis pendientes, dos respuestas insuficientes y una identidad distinta se rechazaron. Se mantuvieron los 18 análisis históricos y no se duplicaron pendientes al repetir.
- Otra transacción probó los tres conectores con HTTP simulado, un detalle recuperado por bolsa, incluido JobPosting en Computrabajo. No se consultaron las bolsas reales. Las colas y el historial se probaron por separado de las llamadas a IA.

## Operación

El comando se ejecuta bajo demanda. Primero inspeccionar sin consultas a las bolsas ni escrituras.

    python manage.py recover_vacancy_details --source computrabajo_co --limit 20

Para procesar un lote autorizado añadir `--apply`. El máximo es 200 fichas por ejecución. Usar `--after-id` con el último ID de la misma fuente para continuar. Si la fuente no está disponible, reintentar desde el inicio del lote tras restablecerse. Las fichas con análisis pendientes se excluyen. El comando requiere una URL pública válida y la misma identidad. No renueva el plazo de descubrimiento. La tasa recuperable real se conocerá al ejecutar un lote autorizado en producción.

El panel usa la fecha de descubrimiento por perfil y conserva los seguimientos manuales sin archivar. Los registros antiguos sin fecha de descubrimiento mantienen el comportamiento anterior. No se reescriben diagnósticos históricos.
