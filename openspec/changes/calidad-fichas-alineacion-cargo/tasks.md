# Tasks

## Alcance pendiente en 1.11.5

La rúbrica 4 ya distingue siete criterios y aplica límites. Conservar pesos, escala, prompt y rutas. Verificar contradicciones de idioma y competencias, brechas repetidas y cobertura de campos por fuente. Cualquier segunda evaluación será un experimento sintético independiente del seguimiento.

Verificar primero las partes ya cubiertas en matching/role_scope.py, matching/calibration.py y matching/tests/test_review_1113.py. Cerrar cada tarea con evidencia de todos sus casos.

## 1. Investigación y contratos

- [ ] 1.1 Revisar estado de las propuestas de modalidad remota, evidencia de CV y mínimos del perfil; reconciliar sus requisitos y dependencias antes de implementar.
- [ ] 1.2 Inventariar selectores, campos y fallbacks de El Empleo, Computrabajo y Magneto; elaborar ejemplos sintéticos de oferta, reseñas, anuncios y datos contradictorios para cada fuente.
- [x] 1.3 Definir el contrato común versionado de ficha, procedencia, calidad, truncamiento y datos mínimos; documentar selección de campos por fuente y operación.
- [ ] 1.4 Mantener los pesos actuales; dejar cualquier cambio de rúbrica pendiente de calibración comparativa aprobada.
- [ ] 1.5 Preparar exclusivamente casos sintéticos para una calibración futura; no usar perfiles ni CV reales en esta entrega.
- [ ] 1.6 No añadir penalizaciones; definir una comparación sintética antes de decidir cambios a las deducciones vigentes.

## 2. Extracción y entrada de IA

- [x] 2.1 Implementar extracción delimitada para cada bolsa, evitando que texto ajeno se interprete como campos de oferta.
- [x] 2.2 Conservar señales de calidad, conflictos y procedencia con migración compatible; evitar reutilizar automáticamente fichas antiguas contaminadas como si fueran verificadas.
- [x] 2.3 Construir entradas permitidas por operación sin HTML, `raw_data` ni bloques completos de detalles, preservando los límites de evidencia del CV.
- [ ] 2.4 Probar extracción por fuente, datos faltantes, contradicciones, límites, seguridad de entrada e identidad de la vacante.

## 3. Rúbrica y presentación

- [ ] 3.1 Verificar los siete criterios de la rúbrica 4, el puntaje previo al redondeo y las estrellas visibles sin reemplazar el cálculo vigente.
- [x] 3.2 Incorporar la puntuación provisional de 3 estrellas para fichas esencialmente insuficientes, su explicación y su diferenciación en filtros sin descarte automático por nota, sin perder recuperación durable.
- [ ] 3.3 Presentar las estrellas como resultado principal con explicación breve de afinidad y cumplimiento; comunicar incertidumbre y conservar los análisis históricos con su versión original, sin exigir etiquetas visuales de calibración.
- [ ] 3.4 Probar cargos auxiliares frente a preferencias directivas, cambios voluntarios de nivel, ocupaciones afines, requisitos desconocidos, deducciones críticas y modalidad según la spec aprobada.
- [ ] 3.5 Probar idioma obligatorio satisfecho, nivel insuficiente documentado y nivel desconocido, y comprobar que no se penaliza dos veces el mismo requisito o desajuste.

## 4. Evaluación de segunda revisión

- [ ] 4.1 Preparar una muestra representativa etiquetada, exclusivamente sintética, con separación de calibración y evaluación; definir métricas y criterios de aceptación antes del experimento.
- [ ] 4.2 Comparar análisis único y revisión selectiva en los mismos casos, incluyendo errores, desacuerdos, latencia y consumo; proteger los datos de perfil.
- [ ] 4.3 Documentar resultados y decidir si justifica una propuesta de integración posterior; no activar dobles llamadas de forma general ni sobrescribir históricos.

## 5. Validación y entrega

- [ ] 5.1 Ejecutar pruebas de conectores, rúbrica, recuperación, interfaz, migración y coexistencia de versiones.
- [x] 5.2 Actualizar `VERSION` con incremento MINOR por funcionalidad compatible antes de entregar implementación.
- [ ] 5.3 Registrar limitaciones y validar en entorno aislado autorizado; solicitar autorización explícita para cualquier promoción a producción.
