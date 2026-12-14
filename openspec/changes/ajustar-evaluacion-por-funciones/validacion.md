# Validación sintética de 1.10.1 en staging

Se contrastó [1.10.0](https://github.com/jsrsolarte/ramper-job/commit/9abef5160db553a74d70156e9e82f7313fa74dd5) con la primera versión completa de puntuación de [1.10.1](https://github.com/jsrsolarte/ramper-job/commit/589dcc91c05285bf8c024dfbfaeb7b3989d921b8). Flux aplicó la revisión de staging `13ecd7d5f9ba0a3ac73c960c358ad0d0bd90b6dc`. Los cuatro pods quedaron disponibles. [CI ejecutó 553 pruebas](https://github.com/jsrsolarte/ramper-job/actions/runs/49387456353). La configuración pasó de 8 a 9, el prompt de 13 a 14 y la rúbrica se mantuvo en 3. Se comprobó igualdad de los parámetros completos antes de cada serie.

## Comparación con el mismo perfil y la misma evidencia

Perfil ficticio con cuatro años de coordinación logística, tres años de entregas, manejo de WMS y Excel, formación en ingeniería industrial y docencia universitaria. Busca coordinación logística, dirección de distribución o docencia. La variante voluntaria añade auxiliar de transporte. Las comparaciones usan el mismo texto dentro de cada par. Las pruebas de descripción conservan las funciones pero cambian el campo que las aporta.

| Caso | Prompt 13 | Prompt 14, vuelta 1 | Prompt 14, vuelta 2 | Prompt 14, rotación normal |
|---|---:|---:|---:|---:|
| Coordinación con autoridad | 5 | 5 | 5 | 5 |
| Mensajero logístico | 5 | 3 | 3 | 3 |
| Mensajero con metas en orden inverso | 5 | 3 | 3 | 3 |
| Auxiliar bajo supervisión | 2,5 | 1 | 2,5 | 2,5 |
| Mismo auxiliar como meta voluntaria | 5 | 5 | 5 | 5 |
| Docencia solicitada | 5 | 5 | 4,5 | 5 |
| Coordinación sin mando acreditado | 5 | 4 | 4 | 4 |
| Título auxiliar con mando real | 5 | 5 | 5 | 5 |
| Dos requisitos obligatorios sin acreditar | 3 | 3 | 3 | 3 |
| Cirugía vascular | 0 | 0 | 0 | 0 |
| El Empleo, solo descripción con mando | Provisional | 5 | 5 | 5 |
| Magneto, solo descripción subordinada | Provisional | 2,5 | 2,5 | 2,5 |
| Publicidad o descripción breve | Provisional | Provisional | Provisional | Sin repetir |

El control de suficiencia se comprobó antes de enviar cada ficha. Provisional identifica la rama que asigna 3 estrellas sin inferencia. En la imagen 589dcc9 se guardó y releyó cada evaluación válida con Django en una transacción aislada que se revirtió después de comprobar la nota generada y el contexto. No se usaron perfiles reales ni se activaron búsquedas. Los datos de [intentos y criterios](intentos.csv) son sintéticos. En el CSV cada fila HTTP corresponde a un intento. Los criterios están antes de máximos y deducciones. Las llamadas pidieron 4096 tokens de salida.

## Fiabilidad y límites

- La serie controlada habilitó Gemini 3 Flash con respaldo Codex. En 1.10.0, 10 de 10 puntuaciones salieron directamente. En 1.10.1, 24 de 24 terminaron correctamente en dos vueltas. Hubo 14 éxitos primarios, un rechazo de validación recuperado y 9 llamadas directas al respaldo por pausa del único primario habilitado.
- En rotación normal, los seis casos comunes pasaron de dos respaldos a uno. En los doce casos finales hubo 11 éxitos primarios y una recuperación de un rechazo de validación. Ninguna operación superó dos llamadas. Esta muestra corta y la variación entre modelos impiden afirmar una mejora sostenida de cuotas o disponibilidad.
- Con el mismo mensajero y Gemini, la entrada reportada se redujo de 2711 a 2491 tokens. El ajuste de nivel es más consistente que el desglose. Gemini asignó cero en habilidades y experiencia al auxiliar supervisado en una vuelta pese a la experiencia en entregas. Codex conservó ambos criterios y aplicó el máximo de 2,5. Conviene vigilar ese doble castigo antes de extrapolar.
- La [matriz sin inferencia](matriz.py) combina cinco cargos, seis órdenes de metas, tres bolsas y siete situaciones. Con la primera imagen fallaron 48 de 630 por no reconocer tareas de bodega. En la imagen 589dcc9 pasaron las 630, incluida la equivalencia entre validación de solicitud y guardado. Son combinaciones controladas de reglas, no 630 ofertas independientes.
- El filtro léxico reconoce logística, comercio, software y docencia. Si la actividad no se identifica conserva las alternativas desconocidas. Las descripciones necesitan 80 caracteres, variedad léxica y señales laborales. Una descripción extensa no garantiza cobertura. El máximo de 3 para ejecución individual exige título operativo y tareas concretas, y cede ante autoridad acreditada o una meta compatible.

## Evidencia de CV

El mismo texto sintético de 385 caracteres produjo 6 hechos con Gemini y 5 con OpenRouter. Se recibieron 112 y 569 tokens. El control de 5021 caracteres usó cinco partes con 1283, 631, 407, 1005 y 167 tokens respectivamente, por Groq, Gemini, OpenRouter, Groq y Gemini. Se consolidaron 18 hechos. Las siete llamadas pidieron 4096 cada una, terminaron con `stop` y pasaron la validación al primer intento. Se comprobó el texto de origen, el guardado y la reutilización en las tres extracciones. Se sustituyó la lectura del archivo por texto sintético. No se midió OCR ni la lectura de PDF en estas llamadas.

## Entradas extensas y corrección posterior

En el CSV, oldrun y oldpool corresponden al prompt 13. finalrun1, finalrun2, finalpool, longtest25, longtest70 y groq70 corresponden a la imagen 589dcc9 previa al ajuste de selección por tamaño. En longtest se probó cada proveedor por separado con respaldo. Las siete evaluaciones con 25 o 70 hechos terminaron con 3 estrellas. Una respuesta inválida de Groq activó el respaldo, en otra ejecución la ruta estaba en pausa y al repetir con Groq disponible se reprodujo HTTP 413. El [diseño](design.md) documenta la medida preventiva posterior.
