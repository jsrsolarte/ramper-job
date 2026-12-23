# Verificación de Ramper Job 1.12.0

## Alcance

La rama `codex/seguimiento-reactivacion-1120` parte de la revisión documental de 1.11.5. El cambio es MINOR porque añade dos funciones compatibles. La imagen probada corresponde al código `b79752985e8c08d317f76524d4c6d6b73b0a4103`. Los cambios posteriores de documentación no requieren reconstruirla.

- [Ejecución de CI y publicación](https://github.com/jsrsolarte/ramper-job/actions/runs/51375499649)
- [Reconciliación](../openspec/changes/reconciliar-vacantes-al-reactivar-cuenta/proposal.md)
- [Seguimiento automático](../openspec/changes/seguimiento-automatico-calidad/proposal.md)

## Operación

En Administración → Salud y calidad, seleccionar la fecha final y uno o siete días. Se necesita una cuenta de superusuario. El panel se controla con `QUALITY_ENABLED` y está desactivado por defecto. El overlay de staging lo activa. El observador registra la próxima ventana estimada a los minutos 05, 15, 25, 35, 45 y 55. A las 08:00 de Bogotá procesa el día anterior. Si Beat o el nodo estuvieron detenidos se recuperan hasta dos días omitidos y dos cortes parciales o fallidos por pasada. La recuperación comienza en la primera observación registrada. Un día sin cobertura completa se identifica como tal. Una ventana observada sin arranque cercano requiere verificación, especialmente si cambió la programación. Sin marca de imagen o umbral no se infieren los valores históricos.

La latencia se mide desde la creación hasta completar. Cola y proceso corresponden al último intento exitoso registrado. Para el p95 se usa el rango superior. Se unen intentos HTTP de puntuación por operación. Un éxito de respaldo solo cuenta como rescate con fallo principal previo comprobable. Los tokens reflejan datos disponibles. Los totales del periodo se recalculan sobre las series de cada corte.

Los ejemplos se revisan explícitamente. La selección de hasta seis por día es dirigida. La evidencia mostrada procede de la ficha y del análisis guardado. Las tasas se calculan entre revisiones concluyentes de cada grupo. Un error explicativo no implica cruce del umbral. Una ficha reconfirmada después de puntuar se trata conservadoramente como incierta. La herramienta no abre archivos de CV, no pide dictámenes a modelos y no aplica la revisión al puntaje.

La reactivación confirma el acceso y registra el trabajo en una misma transacción. El envío ocurre tras el commit. La recuperación periódica revisa hasta 20 intenciones cada cinco minutos. Cada entrega procesa hasta 40 análisis de la cuenta. El vencimiento, la elegibilidad, la espera y los bloqueos se comparten con la recuperación normal. Un nuevo análisis pendiente elegible puede usar la cola ordinaria después del commit. Los completados no se recalifican.

## Reproducción y reversión

Usar PostgreSQL y Redis aislados, sin credenciales de IA ni envío de correo. Ejecutar `python manage.py test operations.test_quality`, la suite completa y `python manage.py makemigrations --check --dry-run`. La prueba de carga incluye 210 resultados generados, siete cortes y una simulación de acceso móvil por cliente Django. Los tiempos asignados a las ofertas comprueban la aritmética y no predicen la latencia de proveedores reales.

Para detener el seguimiento, desactivar el indicador por GitOps en el entorno autorizado. Para revertir ambas funciones, dejar finalizar las entregas en curso, detener la programación nueva y restaurar la imagen anterior por el flujo de liberación. Conservar las tablas aditivas de operations. Revisar intenciones pendientes antes de reactivar la versión nueva. No revertir descartes ni restaurar decisiones automáticamente. La migración no reescribe análisis históricos. No se habilitan purgas sin una decisión sobre retención. El historial depende del almacenamiento del nodo.

## Evidencia del 23 de diciembre de 2026

| Verificación | Resultado |
| --- | --- |
| Suite local aislada | 641 pruebas correctas con PostgreSQL y Redis. Sin cambios pendientes de migración. |
| OpenSpec | 39 elementos válidos en modo estricto. |
| CI y Flux | Imagen publicada, pin de staging 415dc18 y web, Beat y los dos workers listos. Migración operations.0020 aplicada. |
| Suite dentro de la imagen en staging | 190 pruebas de 17 módulos en 44,45 s. Se incluyen las 20 nuevas, sin sumar dos veces las suites. |
| Semana simulada en el Lenovo | Dos consumidores Celery aislados y PostgreSQL temporal. 210 notas, siete cortes con una revisión cada uno, 42 muestras y 63 notas sobre el umbral o iguales a él. |
| Tiempos sintéticos conocidos | Media y mediana 15,5 s, p95 de 29 s y máximo de 30 s. Las siete jornadas se generaron en 3,56 s incluyendo la espera entre rondas. La vista semanal respondió HTTP 200 en 127 ms con el cliente de pruebas. Una ejecución, sin garantías de rendimiento. |
| Reactivación duplicada | Una intención, 147 descartes por nota bajo el umbral guardado y ningún cambio en notas o desgloses. Cero registros de llamadas HTTP de IA en el ensayo aislado. |
| Revisión humana simulada | Cinco conclusiones, una incierta y un error explicativo. Tasas de control de 1/2 y 1/3 para falsos positivos y negativos. Verifican denominadores y no miden calidad real. |
| Carrera de seguimiento | La acción de postularse mientras el reconciliador esperaba el bloqueo permaneció aplicada. Se descartaron solo tres de las otras cinco ofertas. |

Los ensayos de carga y revisión utilizaron bases temporales desechables, sin acceso al broker de staging ni a OmniRoute. Se verificó que no quedaran bases de ensayo. La actividad normal de staging continuó por separado. La vista se probó por HTTP con agente móvil, sin validación visual en un dispositivo físico. El primer informe diario operativo se espera a las 08:00 del día siguiente a la habilitación, sujeto a disponibilidad de cola. Todavía no se presupone una semana de operación real.

## Comprobación del programador

El 23 de diciembre Beat publicó la recuperación de reactivaciones a las 11:10 y el observador de calidad a las 11:15, hora de Bogotá. Un worker completó la observación automática en 24 ms. Una observación solicitada manualmente durante la actividad de búsqueda tomó 72 ms de ejecución, con varios minutos de espera en la cola compartida. Las 08:00 indican la hora de programación, no una garantía de entrega. La prueba automática confirma el registro de ventanas. El cierre con datos del día completo se probó mediante simulación.
