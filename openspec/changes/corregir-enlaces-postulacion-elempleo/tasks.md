# Tasks

## Alcance pendiente en 1.11.5

La preparación del enlace tiene pruebas de parámetros, fragmentos y otros dominios. Sigue pendiente verificar retorno tras autenticación con una sesión autorizada. No enviar postulaciones.

Verificar primero las partes ya cubiertas en dashboard/tests/test_vacancy_links.py. Cerrar cada tarea con evidencia de todos sus casos.

## 1. Implementación

- [x] 1.1 Inventariar las vistas y plantillas que abren publicaciones originales y confirmar la compatibilidad con los cambios activos.
- [x] 1.2 Construir una URL de presentación para El Empleo con parámetro inocuo, preservando consulta y fragmento y sin alterar la identidad almacenada.
- [x] 1.3 Utilizar la misma regla en recomendaciones, pendientes y demás vistas pertinentes, manteniendo intactos los enlaces de otras fuentes.

## 2. Pruebas

- [x] 2.1 Probar enlaces con y sin consulta y fragmento, parámetros existentes, hosts inesperados y fuentes distintas.
- [x] 2.2 Verificar los enlaces renderizados y confirmar que las URLs guardadas y la deduplicación no cambian.
- [x] 2.3 Ejecutar las pruebas relevantes y actualizar `VERSION` con incremento PATCH por corrección compatible antes de entregar la implementación.

## 3. Validación del portal

- [ ] 3.1 Verificar que la ficha y la URL de retorno preparada por El Empleo son válidas sin usar credenciales reales en pruebas automatizadas.
- [ ] 3.2 Validar con una persona autorizada el inicio de sesión y el retorno a la misma oferta en una sesión real; registrar el resultado y cualquier límite.
- [ ] 3.3 Verificar que puede continuarse la postulación sin enviarla, salvo autorización específica para hacerlo.
- [ ] 3.4 Solicitar autorización explícita antes de cualquier promoción a producción y no marcar completa la validación de extremo a extremo sin evidencia.
