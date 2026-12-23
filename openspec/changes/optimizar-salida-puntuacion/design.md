# Design

## Context

Puntuación y extracción tienen presupuestos independientes de 4096. Conservarlos. Para cerrar 2.3 localizar una comparación sintética reproducible de truncamiento, validación y calidad por etapa e imagen. La presencia del límite no acredita esa prueba.

### Antecedentes previos a la 1.11.5

La puntuación recibía originalmente una rúbrica de cinco criterios y debe preservar todos los requisitos explícitos obligatorios. El modelo puede emplear tokens de salida en razonamiento y la longitud final no se conoce cuando ocurre un truncamiento.

## Goals / Non-Goals

**Goals:** solicitar 4.096 tokens para puntuación, reducir repeticiones mediante una instrucción versionada y conservar la validación y evidencias de la rúbrica.

**Non-Goals:** modificar límites de otras etapas, selección de modelos o proveedores, cuotas, cálculos de puntuación, privacidad o resultados completados.

## Decisions

1. Mantener el esquema y sus campos; solicitar hasta tres razones y tres brechas breves, sin imponer un límite rígido que oculte requisitos obligatorios o rechace evidencia necesaria.
2. Incrementar la versión de prompt y añadir la instrucción al prompt configurado mediante el mecanismo existente, preservando cambios administrativos. Los análisis pendientes con configuración anterior pueden reemplazarse y los completados permanecen históricos.
3. Solicitar 4.096 tokens solo a `scoring`; conservar el límite en fallbacks y reparaciones de esa misma etapa. Un techo mayor no garantiza una respuesta completa y puede aumentar la duración y el consumo.

## Risks / Trade-offs

La concisión puede omitir matices; las pruebas deben cubrir la preservación de evidencias y todos los requisitos críticos. Los modelos no necesariamente obedecen el límite sugerido de razones y brechas. La comparación de calidad requiere evaluaciones representativas con datos sintéticos y no se infiere solo del éxito del esquema.

## Observación inicial en staging

El 10 de diciembre se desplegó la imagen del commit `c88a3019ddd132b76f10d996c65d12de157df93d`, con web y Beat 1/1 y workers 2/2. Una comparación de dos solicitudes con los mismos datos ficticios usó el prompt anterior y 2.048 tokens, y después el prompt nuevo y 4.096; ambas terminaron como `omniroute.truncated` (6,6 y 11,8 segundos, respectivamente). Cada variante solo se ejecutó una vez y `auto` puede elegir modelos distintos, por lo que no permite atribuir una diferencia ni evaluar calidad. La prueba no escribió telemetría y no incluyó datos reales. Queda pendiente una comparación representativa y controlada antes de promover.

Esa imagen inicial mostró 1.5.3, versión que correspondía a la corrección previa de truncamiento. El incremento de esta mejora se corrigió a 1.5.4; antes de una liberación se debe reconciliar con la rama paralela que declara 1.6.1 si se integra primero.

Tras la decisión de integrar primero la rama 1.6.1, el candidato combinado se preparó sobre esa rama con versión 1.6.2. La validación previa del candidato 1.5.x no sustituye la prueba de la nueva combinación.

En una segunda comparación sintética se solicitó el mismo modelo `openrouter/particle-ai/particle-1:free` para ambas variantes, con transporte real y sin guardar telemetría. Las dos solicitudes recibieron `omniroute.http_429` de inmediato, por lo que no hubo respuestas para comparar. No se continuaron las solicitudes para evitar presión adicional sobre el servicio compartido. Resolver o esperar la disponibilidad de cuota antes de repetir la prueba; no inferir que subir el presupuesto resuelve el truncamiento.
