# Proposal

## Why

### Antecedente de la propuesta original

Se observó un caso en que una oferta de auxiliar administrativo recibió una puntuación alta frente a preferencias expresas por cargos directivos y de logística. La ficha extraída mezcló requisitos con reseñas y una valoración como ubicación; además, la rúbrica vigente puede premiar el cumplimiento de mínimos sin reflejar suficientemente la diferencia de cargo y responsabilidad.

## What Changes

- Revisar la extracción de El Empleo, Computrabajo y Magneto; conservar únicamente información pertinente y atribuible a la oferta en una ficha normalizada con calidad y procedencia explícitas.
- Limitar lo enviado al modelo de puntuación y organización a campos seleccionados por fuente y operación, sin enviar páginas completas ni bloques ajenos a la oferta.
- Conservar por ahora la rúbrica y las deducciones críticas vigentes; calibrar con casos sintéticos antes de decidir cualquier cambio de pesos o penalización adicional.
- Evaluar una segunda revisión selectiva para casos dudosos mediante una comparación controlada de calidad, latencia y consumo antes de decidir si incorporarla al flujo operativo.
- Usar casos sintéticos para la calibración inicial, con revisión humana y un conjunto de evaluación separado. No usar perfiles ni CV reales en esta implementación.
- Mantener incertidumbre, evidencias y resultados históricos visibles sin reanalizarlos automáticamente.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `ingesta-vacantes`: extracción y control de calidad por fuente, con procedencia y tratamiento de datos insuficientes.
- `compatibilidad-vacantes`: entrada pertinente, rúbrica versionada centrada en el cargo y evaluación controlada de revisión adicional.
- `dashboard-vacantes`: presentar las estrellas como resultado principal con una explicación breve de afinidad, requisitos y límites de información.

## Impact

Conectores, datos normalizados, cliente de IA, rúbrica, validadores, seguimiento de calidad, panel y pruebas. Puede requerir migración compatible y versionado de extracción. No autoriza reanalizar históricos, cambiar despliegues ni enviar CV completos indiscriminadamente.

## Prioridad y dependencias

Prioridad alta: afecta la confianza en recomendaciones. Coordinar con `corregir-modalidad-trabajo-remoto`, que define precedencia y elegibilidad de modalidad y ubicación; conservar sus reglas y no sustituirlas por una puntuación. Coordinar con `mejorar-cobertura-evidencia-cv` para no inferir ausencia por evidencia incompleta y con `minimos-criterios-perfil` para no inventar preferencias. La revisión de enlaces de El Empleo es independiente. Verificar estado de estas changes antes de aplicar y reconciliar deltas compartidas.

## Revisión de la 1.11.5 · P1

La rúbrica 4 ya distingue siete criterios y aplica límites. Conservar pesos, escala, prompt y rutas. Verificar contradicciones de idioma y competencias, brechas repetidas y cobertura de campos por fuente. Cualquier segunda evaluación será un experimento sintético independiente del seguimiento.

Referencias en matching/role_scope.py, matching/calibration.py y matching/tests/test_review_1113.py.
