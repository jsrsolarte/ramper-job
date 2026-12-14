# Evidencia de validación en staging

Este registro resume pruebas anteriores con datos sintéticos. Vincula la [especificación](specs/compatibilidad-vacantes/spec.md) con las [decisiones técnicas](design.md). Los recuentos se refieren a cada experimento por separado. Una operación puede generar más de una solicitud HTTP.

## Punto de partida

- **1.6.2 y 1.7.0**. Mismo perfil, evidencia, configuración 2, rúbrica 3 y prompt 8. Computrabajo, El Empleo y Magneto recibieron el mismo texto y devolvieron 10/10 en ambas versiones. Se recuperaron un truncamiento en Computrabajo y un timeout en Magneto, respectivamente. Las tres copias solo permiten comprobar consistencia para ese texto.
- **1.7.1**. La imagen `e1717c3e6e3ef792781ca491e38feecb4cd09430` acortó el prompt y solicitó 4096 tokens para evidencia. El fallo de extracción impidió completar el lote. Las salidas mayores observadas en telemetría mezclada carecen de atribución suficiente a esa llamada.
- **Diagnóstico posterior**. En una prueba aislada de OpenRouter con Nemotron 3.5 Lightning, el razonamiento consumió 4096 de 4096 tokens de puntuación y 2048 de 2048 de organización. Ambas salidas terminaron con `length`. Esto demuestra un mecanismo de agotamiento posible. La causa exacta del intento inicial de CV sigue sin confirmarse. Los 502, 503, timeouts y rechazos del contrato se cuentan aparte. Las métricas compartidas de `auto` tampoco miden el éxito específico de Ramper Job.

## Extracción y tolerancia a fallos

| Versión | Resultado | Observación |
|---|---|---|
| 1.7.2 | 3/3 extracciones | Evidencia compacta con el extractor 3. |
| 1.8.0 | Control de ficha de 68 caracteres | La llamada directa recibió 5. El flujo normal asignó 3 provisionales por insuficiencia. |
| 1.8.1 | 1 fallo 503 simulado y 99 admisiones aplazadas | Prueba del freno compartido. Se probaron Groq y el respaldo anterior con `auto`. |
| [1.9.0](https://github.com/jsrsolarte/ramper-job/actions/runs/49200375672) | 11/11 operaciones, 13 HTTP | 3 CV guardados y reutilizados, 4 organizaciones y 4 puntuaciones. El respaldo recuperó dos fallos de Cloudflare, un CV inválido con HTTP 200 y `stop`, y un timeout de 180 s al puntuar. |
| 1.9.1 | 34/34, 35 HTTP | Una validación fallida se recuperó. |
| 1.9.2 | 34/34, 35 HTTP | Un HTTP 400 de Groq se recuperó. |
| [1.9.3](https://github.com/jsrsolarte/ramper-job/actions/runs/49276903231) | 34/34, 36 HTTP | 24 puntuaciones, 4 organizaciones y 6 CV. De las 8 llamadas al respaldo, 2 recuperaron salidas inválidas y 6 fueron directas al estar en pausa el único principal habilitado en esa prueba. |

### Mismo texto sintético de CV en 1.9.3

Se sustituyó la lectura de la revisión por texto fijo. La prueba cubre extracción de hechos, validación, guardado y reutilización. No mide el procesamiento de un PDF. Los nombres abreviados se corresponden con las rutas del [diseño](design.md).

| Ejecución | Modelo efectivo | Solicitados | Salida reportada | finish_reason | Errores / reintentos | Guardada y reutilizable |
|---|---|---:|---:|---|---|---|
| 1 | Groq GPT-OSS 120B | 4096 | 351 | stop | 0 / 0 | Sí |
| 2 | Gemini 3 Flash | 4096 | 93 | stop | 0 / 0 | Sí |
| 3 | OpenRouter Nemotron 3 Ultra | 4096 | 486 | stop | 0 / 0 | Sí |
| 4 | Groq GPT-OSS 120B | 4096 | 563 | stop | 0 / 0 | Sí |
| 5 | Gemini 3 Flash | 4096 | 93 | stop | 0 / 0 | Sí |
| 6 | OpenRouter Nemotron 3 Ultra | 4096 | 399 | stop | 0 / 0 | Sí |

Cloudflare apareció una vez en organización y ninguna en extracción o puntuación. La variación en tokens aconseja comparar también los hechos cubiertos y sus citas. Seis éxitos no permiten estimar la disponibilidad sostenida ni la cobertura de CV largos.

## Calibración con pesos constantes

### Intención y nivel de responsabilidad

En las comparaciones de 1.9.x se mantuvieron constantes los datos dentro de cada par salvo la variable bajo prueba. La aceptación explícita de asesor pasó de 4 a 5 incluso al invertir el orden de metas. Auxiliar logístico aceptado pasó de 3 a 5. Ambos quedaron en 2,5 al buscar exclusivamente liderazgo. El cargo de desarrollo júnior obtuvo 2,5 ante una meta de liderazgo y 5 ante una meta júnior explícita. Coordinación comercial obtuvo 5, comercio electrónico con brechas pasó de 3 a 3,5 y cirugía vascular obtuvo 0,5.

Las 40 evaluaciones diagnósticas en 20 pares incluyeron entradas directas y fichas construidas con `_vacancy_facts`. En dos casos farmacéuticos faltaban pruebas de venta de medicamentos y certificación. Con Codex, reforzar las instrucciones redujo 4 a 3,5. Persistía una nota alta frente a dos requisitos obligatorios sin acreditar. Se decidió limitar el resultado de forma verificable en la aplicación.

### 1.10.0 en staging

La [ejecución de CI](https://github.com/jsrsolarte/ramper-job/actions/runs/49294178630) pasó 541 pruebas. Se observó la imagen `7c3a9438f8ce856d7ee39446683fca239a7304fc` con web 1/1, worker 2/2 y beat 1/1. La configuración 8 de staging usó prompt 13, rúbrica 3 y los mismos pesos que las configuraciones 7 y 2.

**Respuestas previas congeladas.** Al recalcular diez desgloses, dos casos farmacéuticos bajaron de 4 a 3 y dos cargos con autoridad incierta de 4,5 a 4. Los otros seis conservaron su nota. Dos controles adicionales verificaron un requisito desconocido de 5 a 3,5 y una contradicción de 4 tras deducción a 2,5.

**Doce evaluaciones nuevas.** Se restringió temporalmente la prueba a Gemini 3 Flash con Codex de respaldo. Las doce respuestas fueron válidas al primer intento. Cada fila compara dos cálculos sobre el mismo desglose, usando las reglas asociadas a los prompts 12 y 13. Hubo una inferencia por caso. El experimento aisló el efecto de los máximos, sin repetir el flujo completo de persistencia.

| Vacante o condición | Casos | Regla anterior | Regla nueva | Motivo |
|---|---:|---:|---:|---|
| Farmacia A | 1 | 3,5 | 3 | Dos requisitos obligatorios sin acreditar |
| Farmacia B | 1 | 3 | 3 | Ya estaba en el máximo |
| Certificado obligatorio ausente de la evidencia | 1 | 4 | 3,5 | Falta de acreditación |
| Licencia B1 obligatoria y ausencia expresa | 1 | 3,5 | 2,5 | Contradicción demostrada |
| Requisito opcional | 1 | 5 | 5 | No activa un máximo obligatorio |
| CRM acreditado | 1 | 5 | 5 | Evidencia suficiente |
| Ejecutivo ambiguo y coordinador sin mando acreditado | 2 | 5 | 4 | El título no demuestra autoridad |
| Decisión sobre presupuesto | 1 | 5 | 5 | Autoridad explícita |
| Ejecutivo aceptado como meta | 1 | 5 | 5 | Existe una alternativa compatible |
| Equipo a cargo confirmado | 1 | 5 | 5 | Liderazgo acreditado |
| Cargo subordinado con meta exclusiva de liderazgo | 1 | 2,5 | 2,5 | Se conserva el límite anterior |

La huella de identificador, estrellas y estado de 393 filas históricas coincidió antes y después. El alcance de esa comprobación se limita a esas filas y columnas. No se ejecutó una recalificación masiva.

## Cómo repetir la evaluación

1. Usar staging aislado y anotar imagen, versiones, configuración, pesos, rutas disponibles y pausas. Preparar un perfil sintético con cuatro años coordinando doce asesores, tres años de venta en tienda y manejo de CRM.
2. Conservar el mismo texto del CV y crear revisiones independientes para medir extracciones nuevas. Releer cada revisión para comprobar que se reutiliza sin otra llamada. Añadir un control de varias partes y comprobar que un fallo final no deja evidencia parcial.
3. Preparar fichas distintas con funciones y requisitos suficientes. Variar solo la meta cuando se compare la aceptación de un cargo. Conservar la misma evidencia y ficha al probar dos reglas. Separar las fichas insuficientes del cálculo.
4. Registrar por intento etapa, ruta solicitada y efectiva si se conoce, presupuesto, consumo, terminación, error, tiempo, reintentos y resultado del guardado. Comparar por caso los cinco criterios, razones, citas, brechas, deducciones, máximos y estrellas.
5. Comprobar el orden de los casos y revisar también las excepciones. Una meta compatible elimina el conflicto de nivel, pero no acredita un certificado. Un requisito desconocido no prueba su incumplimiento.

Este resumen conserva resultados agregados y casos representativos. No incluye los textos completos ni todos los desgloses originales. Una repetición permite contrastar las reglas y tendencias, sin garantizar cifras idénticas de un modelo externo.
