# Design

## Context

En 1.11.5 RefreshBatch representa la búsqueda y los análisis pueden terminar después. Una llamada HTTP no equivale a una puntuación. Los informes se consultarán en Ramper Job desde cualquier dispositivo con acceso y permisos. La entrega en el chat y los avisos externos quedan fuera.

## Goals / Non-Goals

Medir sin modificar las fuentes. Conservar agregados y referencias internas mínimas con acceso restringido. No abrir CV, exportar fichas, recalificar ni convertir señales automáticas en dictámenes. La revisión humana sigue siendo necesaria.

## Decisions

### Cierre recuperable

Beat encola el cierre a las 08:00 America/Bogota. Un barrido periódico detecta fechas omitidas desde la habilitación y cortes incompletos. Procesar primero el más antiguo, con límites por ejecución y cesión entre lotes. Distinguir cero ciclos previstos, ciclos ausentes y programación histórica desconocida. Registrar las ventanas previstas al programar, con pausas y cambios de intervalo. No reconstruirlas a partir de la configuración de hoy.

Clave única por fecha local y versión de cálculo. Usar bloqueo por corte, lectura consistente y publicación atómica. Guardar hora de cálculo, cobertura, revisiones y estado completo, parcial o fallido. Recalcular desde las fuentes, sin sumar sobre el corte previo. Una llegada tardía provoca una revisión trazable. Mostrar el último corte válido y su antigüedad si falla el siguiente. No simular continuidad durante una caída del nodo.

### Cohorte y denominadores

- Día local semiabierto de 00:00 a 00:00 por inicio de RefreshBatch de origen automatic. Mostrar aparte pendientes sin inicio. Para cada ciclo distinguir duración de búsqueda y duración hasta el último análisis atribuible. Sin nuevas altas, usar fin de búsqueda. Si queda trabajo, marcar parcial.
- Vincular AnalysisSourceQuery con refresh_work_items y enqueued_by_query. Atribuir cada VacancyAnalysis una sola vez al primer ciclo que lo encoló, con desempate por clave. Separar referencias reutilizadas, estados técnicos y resultados provisionales. Conciliar totales por estado. Separar intentos manuales y recuperaciones ajenas al ciclo.
- Solo completos definitivos con nota para el histograma de 0 a 5 por medias estrellas y el porcentaje que alcanza decision_threshold. Sin umbral, excluir solo del porcentaje y mostrar cobertura. No equiparar ese porcentaje al contador actual del panel. Informar provisionales sobre completados.
- Latencia individual desde creación hasta finalización. Cola y proceso desde timing de la entrega final cuando estén disponibles. Mostrar n, media, mediana, p95 por rango superior y máximo. Omitir valores ausentes o negativos y contarlos. Para periodos reconstruir la población deduplicada, nunca promediar percentiles. Si ya no hay datos suficientes indicar indisponibilidad.
- Unir AICallAttempt de scoring por timing.operation_id con AIHTTPCall y deduplicar por identificador HTTP. Separar títulos, extracción y organización. Desglosar por modelo solicitado, efectivo y proveedor. Medir válidas sobre intentos, tokens reportados y proveedor final sobre definitivos. Distinguir timeout, HTTP 413, 429, 502, 503, longitud, JSON y validación. Contar un rescate solo al enlazar un fallo principal previo y respaldo válido en la misma operación. Sin vínculo fiable mostrar desconocido.
- Capturar en origen versión, imagen si consta, configuración, rúbrica y prompt. No asignar la versión del worker de cierre a filas antiguas. Separar grupos y marcar cambios de mezcla o muestras pequeñas.

### Calidad y privacidad

Seleccionar hasta seis definitivos distintos por día, dos por estrato (bajas, resto bajo el umbral y recomendaciones). Clasificar primero por umbral alcanzado, después bajas hasta 1,5. Redistribuir cupos vacíos, alternar casos afines y controles por orden determinista con semilla de fecha. Si falta umbral, separar del juicio de decisión. Enlazar solo identificadores internos protegidos a la revisión exacta, con borrado en cascada de referencias al eliminar su origen.

Registrar por separado posible contradicción, sobrecalificación, diferencias entre fichas equivalentes y dictamen humano. Una justificación incorrecta no implica cruzar el umbral. Mostrar errores de recomendación entre recomendadas revisadas y omisiones entre descartadas revisadas con dictamen concluyente. Excluir inciertas, indicar tamaño y sesgo de selección. Si la ficha cambió y no hay versión original, señalar evidencia insuficiente. No replicar texto sensible en agregados, logs o exportaciones.

## Risks / Trade-offs

El Lenovo sigue siendo un único punto de fallo. Un informe local puede recuperar el atraso si sobreviven los datos. No detecta en tiempo real su propia caída. Evitar bloquear búsquedas con lecturas paginadas, límites de tiempo y reintentos acotados. Proponer retención de 90 días para agregados y 30 para referencias de muestra, pendiente de aprobación antes de habilitar purgas.

## Migration Plan

Crear tablas e índices aditivos, probar con flag apagado y habilitar primero en staging sintético. Comparar el corte con consultas independientes. Comprobar una semana simulada sin Mac. Si se aprueba desplegar, mantener la automatización anterior hasta verificar el primer cierre. Para revertir desactivar programación y vista, preservar los cortes y dejar intactos los datos de negocio.
