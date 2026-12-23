# Proposal

## Why

### Antecedente de la propuesta original

La modalidad remota describe cómo se realiza el trabajo, pero actualmente puede confundirse con una ubicación o no reconocerse. En Magneto se conserva «Remoto» como ubicación del listado y el extractor de la ficha no devuelve modalidad; el filtro solo reconoce la modalidad en el detalle. Además, cuando reconoce remoto, el filtro actual omite la comparación geográfica.

## What Changes

- Separar modalidad laboral y ubicación de la vacante, conservando la información y su procedencia sin inventar datos.
- Identificar señales explícitas y confiables de modalidad en los conectores y el flujo de carga manual, con tratamiento de valores ausentes y contradictorios.
- Una vacante remota de otra ciudad es elegible si la persona acepta remoto y la publicación permite trabajar desde alguna ubicación del perfil; no inferir que remoto significa lejos ni que la sede de la empresa sea una restricción.
- Cubrir efectos en búsqueda compartida, análisis, recuperación y presentación, sin modificar perfiles o seguimientos históricos de forma automática.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ingesta-vacantes`: normalización y elegibilidad de ubicación y modalidad.
- `preferencias-busqueda-perfil`: semántica de la preferencia de trabajo remoto.
- `busqueda-por-perfil`: interacción de modalidad con las consultas por ubicación.

## Impact

Conectores, normalización, filtros compartidos de elegibilidad, búsqueda y presentación. Las reglas acordadas pueden afectar resultados visibles y análisis futuros; deben evaluarse sin alterar datos históricos. No se autorizan acciones de despliegue.

## Prioridad y dependencias

Prioridad propuesta: alta, porque la interpretación puede excluir vacantes compatibles o incluir vacantes fuera de las ubicaciones esperadas. Integrar esta change antes de `minimos-criterios-perfil`, de prioridad media: no hay dependencia técnica, pero ambas modifican `preferencias-busqueda-perfil` y la segunda deberá reconciliarse con la spec principal resultante sin sobrescribir sus requisitos.

## Criterio de planificación

Si no se informa desde dónde se puede trabajar, conservar la oportunidad: para perfiles que aceptan remoto, permitir el análisis y la recomendación y señalar que la cobertura geográfica no está confirmada. No afirmar que la vacante permite trabajar desde cualquier lugar. Una restricción explícita incompatible sigue excluyendo la vacante.

## Revisión de la 1.11.5 · P1

Ya se distingue la sede de la cobertura remota y se avisa cuando falta confirmación. Verificar los tres conectores y todas las consultas con perfiles históricos. Preservar la selección remota y exigir ubicación en nuevos guardados junto con minimos-criterios-perfil.

Referencias en profiles/locations.py, profiles/tests/test_locations.py y dashboard/tests/test_dashboard.py.
