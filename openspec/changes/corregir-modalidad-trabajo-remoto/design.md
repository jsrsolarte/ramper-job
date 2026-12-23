# Design

## Context

Ya se distingue la sede de la cobertura remota y se avisa cuando falta confirmación. Verificar los tres conectores y todas las consultas con perfiles históricos. Preservar la selección remota y exigir ubicación en nuevos guardados junto con minimos-criterios-perfil.

### Antecedentes previos a la 1.11.5

`profiles/locations.py` devuelve directamente `remote_ok` cuando `details.modality` normalizada es «remoto» o «teletrabajo», sin considerar restricciones de ubicación. Esa función se reutiliza para ingesta, análisis, recuperación, dashboard y notificaciones. Magneto guarda «Remoto» como ubicación de tarjeta y su ficha no devuelve modalidad. Las fuentes realizan consultas sin ciudad si se acepta remoto, pero eso no prueba que sus resultados sean remotos ni dónde se permite trabajar.

## Goals / Non-Goals

**Goals:** separar modalidad, sede y zona habilitada para el trabajador; determinar elegibilidad por perfil y conservar trazabilidad ante datos incompletos.

**Non-Goals:** añadir un selector nuevo de modalidad al perfil, tratar una sede como restricción automáticamente, inferir zonas de trabajo de la consulta, modificar seguimientos históricos o forzar reprocesamiento masivo y llamadas externas.

## Decisions

### Datos y procedencia

Normalizar señales explícitas de listado, detalle, datos estructurados y carga manual en modalidad, ubicación o sede y cobertura permitida para trabajo remoto, conservando origen. La presencia del literal «Remoto» en el campo de ubicación de una tarjeta es señal de modalidad, no de ciudad. No inferir modalidad a partir de menciones genéricas, negadas o ambiguas; tratar contradicciones explícitas de modalidad como modalidad desconocida y aplicar la regla de ubicación habitual, sin afirmar que la oferta es remota. Mantener salidas existentes compatibles durante transición y conservar los valores originales.

Una ciudad publicada sin etiqueta inequívoca de lugar permitido para el trabajador no prueba cobertura remota: puede referirse a sede. Considerar restricciones solo cuando el texto o campo fuente permita distinguirlas; cobertura nacional expresa requiere identificar la ubicación del perfil dentro del país mediante equivalencias verificables, sin inventar datos ni llamar servicios externos. Si no es posible, la cobertura queda sin confirmar.

### Matriz de elegibilidad

- Remota explícita, perfil sin remoto: incompatible.
- Remota explícita, perfil acepta remoto y cobertura explícita incluye al menos una ubicación efectiva: compatible. Una sede distinta no la excluye.
- Remota explícita, cobertura explícita comprobada excluye todas las ubicaciones efectivas: incompatible. Si alguna ubicación no puede compararse con certeza, la cobertura queda sin confirmar y no se considera excluida por suposiciones.
- Remota explícita, perfil acepta remoto y cobertura no informada, no interpretable o contradictoria: permitir análisis y recomendación con advertencia visible de cobertura sin confirmar. No tratar la ausencia de información como permiso geográfico confirmado.
- Presencial o híbrida: conservar la evaluación geográfica existente; no convertir híbrido en remoto total. Modalidad desconocida: no inferirla por consulta; conservar el comportamiento geográfico existente salvo conflicto explícito.
- Para perfiles históricos sin ubicación, no inventar una; si no es posible comparar cobertura, permitir la oportunidad remota con advertencia de cobertura sin confirmar si acepta remoto. La change `minimos-criterios-perfil` corrige futuros guardados, sin modificar perfiles existentes.

Usar un resultado explícito compatible/incompatible/compatible con cobertura sin confirmar o equivalente y revisar todos los consumidores antes de reemplazar el booleano. El tercer resultado admite análisis y presentación, pero lleva una advertencia visible y nunca se comunica como cobertura confirmada. Mantener una razón controlada sin datos personales.

Mostrar la advertencia junto a cada vacante afectada en el dashboard, incluidas las vistas donde se presente su análisis; debe ser legible, accesible por lector de pantalla y no depender solo del color. Si la cobertura está confirmada no se muestra la advertencia. Las notificaciones pueden seguir las reglas existentes y no deben asegurar cobertura confirmada cuando no exista evidencia.

### Integración y transición

Aplicar la decisión común por perfil y revisión en búsqueda compartida, carga manual, creación y recuperación de análisis, consultas y notificaciones. Una restricción explícita incompatible puede retirar resultados históricos de vistas de recomendaciones; no elimina registros, CV ni seguimientos y no reclasifica automáticamente su estado. Comprobar efectos en contadores y notificaciones para evitar presentaciones inconsistentes. Mantener disponibles los datos originales para una corrección posterior.

No asumir que el texto de todas las fuentes contiene límites verificables; usar fixtures sintéticos que reflejen estructuras comprobadas y no inventar selectores de producción. La estrategia de compatibilidad con datos ya guardados debe leer sus señales conservadas sin reconsultar fuentes masivamente. Si se agregan campos o almacenamiento, usar cambios aditivos y reversibles.

## Risks / Trade-offs

- Una vacante con cobertura sin confirmar puede no estar disponible para la ubicación de la persona; comunicarlo visiblemente para que pueda comprobarlo con la fuente.
- Aplicar la regla a vistas históricas puede cambiar conteos y visibilidad aunque se preserve el historial. Verificar con datos sintéticos y explicar el cambio antes de desplegar.
- Las señales de fuente pueden ser ambiguas o contradecirse; conservar procedencia y evitar inferencias de sede o búsqueda.

## Migration Plan

Preparar compatibilidad con registros antiguos sin reescribirlos ni iniciar consultas externas; probar despliegue y reversión con datos sintéticos y versiones coexistentes si cambia el esquema. Actualizar `VERSION` al implementar. Validar en staging conforme al flujo vigente; producción requiere autorización explícita.

## Dependencias y prioridad

Prioridad alta. Integrar primero esta change y luego `minimos-criterios-perfil`, que exige ubicación para nuevos guardados pero no soluciona cobertura remota. La validación de mínimos no es prerrequisito técnico: ambos cambios deben conservar contratos compartidos, reconciliar sus deltas sobre `preferencias-busqueda-perfil` y probarse juntos al integrarse.
