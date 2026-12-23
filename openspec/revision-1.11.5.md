# Revisión de propuestas frente a Ramper Job 1.11.5

Base de código de origin/main en c8a1ed6. Se integran también los borradores locales de reconciliación y OmniRoute. Para los borradores coincidentes prevalece el avance de la rama de liberación. Las prioridades se proponen para revisión. P0 son las dos propuestas solicitadas, P1 son verificaciones de calidad y P2 requiere evidencia de integración o dependencias externas.

Las casillas pendientes que mezclaban desarrollo con pruebas se mantienen abiertas hasta acreditar todos sus criterios. El código o los tests encontrados por inspección no prueban ejecución en staging. Las propuestas abiertas no sustituyen los contratos de openspec/specs. No se cambia VERSION por esta revisión documental.

## P1 · [corregir-modalidad-trabajo-remoto](changes/corregir-modalidad-trabajo-remoto/proposal.md)

Ya se distingue la sede de la cobertura remota y se avisa cuando falta confirmación. Verificar los tres conectores y todas las consultas con perfiles históricos. Preservar la selección remota y exigir ubicación en nuevos guardados junto con minimos-criterios-perfil.

## P1 · [minimos-criterios-perfil](changes/minimos-criterios-perfil/proposal.md)

ProfileForm ya exige una frase de dos palabras y una ubicación incluso con remoto. Existen casos de accesibilidad y perfiles incompletos. Validar el recorrido, la pausa y la compatibilidad de históricos junto con la modalidad, sin volver a implantar los validadores.

## P2 · [corregir-enlaces-postulacion-elempleo](changes/corregir-enlaces-postulacion-elempleo/proposal.md)

La preparación del enlace tiene pruebas de parámetros, fragmentos y otros dominios. Sigue pendiente verificar retorno tras autenticación con una sesión autorizada. No enviar postulaciones.

## P1 · [mejorar-cobertura-evidencia-cv](changes/mejorar-cobertura-evidencia-cv/proposal.md)

El extractor v3 ya fragmenta, valida y vincula evidencia a la revisión. Hay pruebas de tablas, límites y hechos tardíos. Falta medir cobertura y coste con corpus sintético etiquetado y verificar los casos incompletos. Una contradicción con un hecho presente exige revisar la puntuación, no repetir por defecto la extracción.

## P2 · [optimizar-salida-puntuacion](changes/optimizar-salida-puntuacion/proposal.md)

Puntuación y extracción tienen presupuestos independientes de 4096. Conservarlos. Para cerrar 2.3 localizar una comparación sintética reproducible de truncamiento, validación y calidad por etapa e imagen. La presencia del límite no acredita esa prueba.

## P1 · [calidad-fichas-alineacion-cargo](changes/calidad-fichas-alineacion-cargo/proposal.md)

La rúbrica 4 ya distingue siete criterios y aplica límites. Conservar pesos, escala, prompt y rutas. Verificar contradicciones de idioma y competencias, brechas repetidas y cobertura de campos por fuente. Cualquier segunda evaluación será un experimento sintético independiente del seguimiento.

## P1 · [reportar-calificacion-vacantes](changes/reportar-calificacion-vacantes/proposal.md)

Ya existen reporte, formulario y eventos de revisión. Pendientes privacidad, concurrencia, eliminación y revisión humana documentada. Conservar la referencia al análisis original y separar reportes voluntarios de muestras del seguimiento.

## P2 · [robustecer-analisis-omniroute](changes/robustecer-analisis-omniroute/proposal.md)

Existe telemetría HTTP y recuperación hasta vencimiento. Acotar cada operación y verificar atribución y Retry-After. No retirar el reintento durable ni habilitar rutas nuevas. Los ensayos internos del gateway requieren su propio repositorio.

## P0 · [reconciliar-vacantes-al-reactivar-cuenta](changes/reconciliar-vacantes-al-reactivar-cuenta/proposal.md)

La recuperación y el descarte periódicos ya existen. Falta el disparo tras reactivación, el alcance por cuenta y la recuperación verificable del despacho. No depende del informe diario.

## P0 · [seguimiento-automatico-calidad](changes/seguimiento-automatico-calidad/proposal.md)

Cierre diario independiente en el Lenovo. Depende de la telemetría de 1.11.5. No habilita IA ni modifica la automatización del Mac. Puede revisarse en paralelo con la reconciliación.

## Seguimiento en la 1.12.0

Las dos propuestas P0 ya tienen implementación y [validación en staging](../docs/validacion-staging-1.12.0.md). El inventario anterior describe el punto de partida. No se han archivado ni promovido.
