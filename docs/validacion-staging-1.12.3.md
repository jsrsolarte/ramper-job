# Recuperación por perfil en Ramper Job 1.12.3

[Workflow de staging](https://github.com/jsrsolarte/ramper-job/actions/runs/53055823474) · [Código probado](https://github.com/jsrsolarte/ramper-job/commit/d1f737a88ac485c1832a5e611b7ef4c4d1b9a070)

Este PATCH corrige la atribución y selección de vacantes de Computrabajo. No hay migraciones. Se mantienen pesos, rúbrica, prompt y estrategia de proveedores.

## Consulta sin escrituras

```sh
python manage.py recover_geography --workers 2
python manage.py recover_geography --revision 1 --list-pairs --workers 2
```

La segunda línea ilustra una revisión sintética. El comando considera revisiones vigentes habilitadas con CV y fichas activas confirmadas dentro del plazo de descarte. La simulación es el modo predeterminado. La aplicación sigue requiriendo autorización aparte, una revisión concreta e identificadores explícitos de hasta 50 vacantes por lote. Cada ejecución vuelve a comprobar el historial y las restricciones.

- Cada consulta nueva de Computrabajo conserva en sus diagnósticos los identificadores observados por revisión antes del filtro de ciudad. El título debe coincidir con palabras de esa consulta. La comparación léxica puede omitir sinónimos o admitir títulos genéricos. No evalúa seniority ni sustituye la calificación.
- Si el histórico carece del vínculo directo, se buscan consultas que registraron novedades y cuya ventana incluye la primera observación. Solo se infiere origen cuando todas las ventanas candidatas incluyen la revisión y el título coincide con al menos una consulta. Revisar especialmente los pares de `inferred_pairs`, que son un subconjunto de `pairs` en formato [vacante, revisión]. La simultaneidad no prueba el origen. Los casos sin atribución suficiente quedan en `unverified_origin`.
- El título y las menciones explícitas de lugar de trabajo en la descripción pueden contradecir la URL, tarjeta o ficha. Se exige una ubicación verificable y se conserva la regla de municipios ambiguos. La cobertura depende del catálogo y de expresiones en español.
- Los seguimientos, descubrimientos y análisis existentes protegen al perfil correspondiente incluso si cambia la revisión. `unique_vacancies` cuenta publicaciones y `queue_jobs` cuenta pares. Los duplicados por identificador externo se apartan para todos.

## Lectura del presupuesto

`estimated_scoring_requests` cuenta pares con contenido suficiente. Las provisionales cuentan como tareas sin solicitud de puntuación. Por revisión y configuración vigente se usan siete días de intentos de puntuación de análisis completados de Computrabajo sin marca provisional. La vinculación se hace por identificador de operación. Se cuentan las solicitudes HTTP registradas, incluidos reintentos y respaldos, usando el proveedor informado o el prefijo del modelo solicitado si falta. Los promedios pueden ser fraccionarios. Las muestras pequeñas, los fallos definitivos y los intentos sin enlace limitan la estimación.

`ideal_seconds` multiplica las tandas de trabajo redondeadas hacia arriba por el promedio de procesamiento observado en los intentos exitosos con tiempo disponible. Se excluyen espera en cola, saturación, organización y otras etapas. El parámetro workers solo afecta al cálculo. Un valor nulo indica falta de muestra. Los tiempos por perfil presuponen disponibilidad de todos los workers para ese perfil.

## Resultados con datos sintéticos

GitHub Actions ejecutó 669 pruebas. Flux aplicó la revisión de staging `0a6d3944b85378648a657f69444814027c496677`. Web, dos workers y beat quedaron listos con la imagen probada. En el contenedor web se ejecutaron 248 pruebas en 37,932 segundos sobre PostgreSQL temporal con caché y broker en memoria. Pasaron las pruebas de concurrencia que habían encontrado bloqueos de tablas en SQLite. Se comprobó la eliminación de la base temporal y HTTP 200 en healthz y readyz.

| Inventario sintético | Perfil | Candidatas | Con IA | Provisionales | Protegidas | Pendientes de ubicación |
|---|---|---:|---:|---:|---:|---:|
| 84 | Software | 39 | 37 | 2 | 11 | 5 |
| 84 | Diseño | 30 | 28 | 2 | 0 | 5 |
| 1.243 | Software | 400 | 380 | 20 | 100 | 200 |
| 1.243 | Diseño | 400 | 380 | 20 | 0 | 200 |

La primera matriz, incluida en jobs/tests/test_recovery_profiles.py, arroja 60 publicaciones únicas con nueve compartidas. Se excluyeron cinco títulos contradictorios por perfil. Con diez muestras sintéticas de tres segundos y dos respaldos, el plan de software estima 37 solicitudes a Groq, 7,4 a Codex y 57 segundos ideales con dos workers. Para diseño se dejó la muestra vacía a propósito.

En la prueba adicional de carga se crearon 1.100 filas activas y 143 inactivas. Había 300 de software, 200 de diseño, 100 compartidas, 100 ajenas, 100 contradictorias, 100 fuera de zona, 100 ambiguas y 100 compartidas protegidas solo para software. Se omitió la descripción de una de cada veinte candidatas. Las tres simulaciones completas coincidieron entre sí y con los planes separados. Se contaron 700 publicaciones únicas y 800 pares. Una simulación tomó 1,497 segundos y 15 consultas sin escrituras. Se conservaron 60 seguimientos y 40 análisis. Con 40 muestras artificiales de cuatro segundos, mitad Groq y mitad Gemini, más cuatro respaldos Codex, el plan de software estima 190 solicitudes a Groq, 190 a Gemini y 38 a Codex en 760 segundos ideales. Diseño quedó sin estimación por falta de datos.

También se comprobó la precedencia del origen directo sobre ventanas históricas solapadas, la exclusión de perfiles deshabilitados y el despacho simulado una sola vez por perfil al repetir lotes. Las cifras no predicen el inventario real ni miden latencias de los proveedores. No hubo recuperación real ni recalificación.
