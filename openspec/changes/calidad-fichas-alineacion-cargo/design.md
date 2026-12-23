# Design

## Context

La rúbrica 4 ya distingue siete criterios y aplica límites. Conservar pesos, escala, prompt y rutas. Verificar contradicciones de idioma y competencias, brechas repetidas y cobertura de campos por fuente. Cualquier segunda evaluación será un experimento sintético independiente del seguimiento.

### Antecedentes previos a la 1.11.5

La puntuación actual recibe `vacancy.details` y `listing_facts`; organización recibe una estructura similar. No se envía necesariamente el HTML completo, pero los extractores pueden haber incluido fragmentos ajenos en esos campos: el ejemplo observado de Computrabajo mezcló requisitos con reseñas y usó una valoración como ubicación. La rúbrica vigente asigna a afinidad 1 de 5 puntos y preserva los análisis completados al cambiar el perfil o la rúbrica.

## Goals / Non-Goals

**Goals:** evaluar datos laborales delimitados por fuente, expresar su calidad y trazabilidad, priorizar el cargo buscado y medir con evidencia el valor de una revisión selectiva.

**Non-Goals:** inferir preferencias personales por edad o sobrecualificación, descargar o enviar indiscriminadamente páginas completas, aplicar una nueva rúbrica a históricos, cambiar automáticamente el estado de seguimiento, o activar por defecto doble llamada para todo análisis.

## Decisions

1. Inventariar por fuente fichas de estructura representativa y capturas sintéticas que reproduzcan encabezados, requisitos, reseñas y anuncios. Definir selectores y campos admitidos por El Empleo, Computrabajo y Magneto; preferir secciones delimitadas o datos estructurados verificados frente al texto global. No asumir que un dato estructurado es correcto sin contrastarlo. No conservar ni volcar HTML completo ni información personal de postulantes en las pruebas.
2. Crear una representación común de oferta con procedencia por campo, versión del extractor, calidad, truncamiento y conflictos. Separar ubicación física de modalidad según `corregir-modalidad-trabajo-remoto`, respetando su prioridad y compatibilidad. Cuando la extracción no sustente un campo, usar desconocido; no mapear calificaciones de empresa a ubicación ni opiniones a requisitos. Revisar el hash de organización y cachés para que los cambios de extractor invaliden representaciones derivadas sin alterar la identidad de la vacante.
3. Construir una lista permitida por operación desde la representación normalizada: título, funciones, requisitos y condiciones laborales pertinentes; empresa, ubicación, modalidad y salario solo si la operación los necesita y con procedencia y estado. No pasar `raw_data` ni `details` en bloque. La selección de evidencia de CV mantiene las garantías de `mejorar-cobertura-evidencia-cv`; el contenido de la ficha es dato no confiable, no instrucciones.
4. Mantener la rúbrica v4, sus pesos actuales y las deducciones críticas. Antes de cambiar pesos o añadir una penalización por desajuste de nivel, calibrar variantes con casos sintéticos etiquetados por una persona y conservar el resultado actual hasta que esa comparación justifique un cambio. Ubicación/modalidad siguen siendo elegibilidad, no suman ni restan en la rúbrica. No usar el título aislado como prueba suficiente cuando no describe el alcance.
   Evaluar además un ajuste negativo explícito por desajuste importante de nivel respecto a lo que la persona busca, no por poseer más formación o experiencia. Calibrar variantes con y sin penalización adicional y límites de −0,5 o −1 estrella: son valores experimentales, no decisión aprobada. Evitar duplicar el castigo por la misma evidencia ya reflejada en afinidad mediante una regla conjunta y tope documentado; si no mejora la calidad, conservar solo el criterio de afinidad. No usar el título aislado como prueba suficiente cuando no describe el alcance.
   Para idioma, conservar la deducción de requisito crítico cuando la exigencia obligatoria y la insuficiencia del nivel estén explícitamente sustentadas. Diferenciar nivel desconocido, evidencia incompleta o antigua y contradicción verificable; no inferir dominio ni ausencia. Un idioma desconocido no reduce ningún criterio ni activa deducción: se registra únicamente como pendiente de verificar. Evaluar el caso de requisito B1+ frente a evidencia B2 y el de C1 frente a B2 vigente comparable, con advertencia de que la capacidad puede cambiar y debe poder actualizarse. Mantener el límite de 0–5 y evitar deducciones repetidas por una sola exigencia.
5. Distinguir `sin_evidencia` del perfil revisado frente a imposibilidad de evaluar por información incompleta. Si faltan funciones y no se puede valorar afinidad con evidencia suficiente, asignar 3 estrellas provisionales y explicar la limitación sin inventar evidencias. Distinguir estas notas en los filtros y excluirlas del descarte automático por puntuación. El idioma desconocido por sí solo no activa esta puntuación y nunca reduce el puntaje. Definir representación y transiciones compatibles con la interfaz, recuperación durable y estadísticas antes de implementar.
6. Evaluar segunda revisión fuera del camino productivo solo con casos sintéticos en esta implementación. El conjunto etiquetado incluirá cargos afines, auxiliar frente a directivo, cambio voluntario de nivel, homónimos, fichas insuficientes, extracción contaminada, ubicación/modalidad ambigua y casos limítrofes. Comparar la misma muestra entre una llamada y revisión selectiva; definir por adelantado exactitud por clase, falsos positivos/negativos, desacuerdos entre evaluadores, latencia, tokens y costos; reservar casos de evaluación y no ajustar usando el conjunto final. No usar perfiles, CV ni ejemplos reales como parte de esta entrega. Si no se demuestra mejora suficiente, no integrar la segunda llamada al flujo operativo.
7. Aplicar extracción y rúbrica nuevas a análisis futuros y mantener legibles los históricos con sus versiones. No hacer reanálisis masivo ni cambiar seguimiento existente; planificar la coexistencia de versiones y migraciones aditivas. Revisar qué datos antiguos de ficha contaminados pueden reutilizarse con seguridad: no marcarlos limpios solo por cambiar el extractor.
8. Conservar las estrellas como elemento principal y acompañarlas con una explicación breve de los factores más determinantes, distinguiendo cuando corresponda el ajuste al cargo del cumplimiento de requisitos. Las etiquetas de afinidad usadas para calibración son internas y no constituyen una segunda clasificación visual obligatoria. Si no hay información esencial suficiente, mostrar 3 estrellas provisionales y explicar qué falta.

## Risks / Trade-offs

- [Cambios de estructura del portal] → pruebas por fuente y estado de calidad; no usar el texto global como alternativa silenciosa.
- [Mayor peso sobrecastiga cambios voluntarios de carrera] → respetar preferencias explícitas y medir falsos negativos por grupo de casos.
- [Texto laboral incompleto genera puntuaciones provisionales] → presentar incertidumbre y medir cuántos resultados reciben 3 estrellas por información insuficiente.
- [Segunda llamada repite sesgos o añade latencia y costo] → medición comparativa y decisión separada; no considerar consenso como verdad.
- [Contradicción con cambios activos] → integrar la semántica aprobada de remoto, evidencia y preferencias antes de modificar requisitos compartidos.

## Migration Plan

Preparar migraciones aditivas y versión de rúbrica y extractor con compatibilidad histórica. Validar extracción con fixtures sintéticos por bolsa, rúbrica y estados de recuperación, y experimento reproducible antes de cualquier adopción de segunda revisión. Confirmar el entorno de prueba disponible; no ejecutar crawlers ni llamadas externas como parte de una recuperación documental. Cualquier promoción a producción requiere autorización explícita y rollback compatible sin borrar datos.
