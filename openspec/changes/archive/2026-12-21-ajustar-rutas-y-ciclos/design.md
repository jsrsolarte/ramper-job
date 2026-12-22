## Context
Staging dispone de dos consumidores y dos permisos. La primera prueba de Groq aceptó 23.071 bytes con 6.541 tokens de entrada. El tamaño es una heurística.
## Decisions
Medir el JSON enviado, sin recortar textos. Mantener las cuotas y un único respaldo. Reservar Nemotron gratuito para datos públicos. Agregar por estado terminal en lugar de usar el último resultado. Beat consulta la misma estimación que el panel y el worker conserva la decisión atómica.
## Risks / Trade-offs
Los límites externos y el tráfico varían. Evitar duplicados si el worker aún no ha tomado una búsqueda programada. No reescribir lotes pasados.
