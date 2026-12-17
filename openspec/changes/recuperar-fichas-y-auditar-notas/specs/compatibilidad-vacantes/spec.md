## ADDED Requirements
### Requirement: Recuperar y auditar evidencia
Ramper Job SHALL conservar procedencia, distinguir ausencia de contradicción en notas bajas y validar decimales sin redondear la salida del proveedor.
#### Scenario: Ficha vacía con resumen laboral
- **WHEN** el detalle solo contiene ruido y la tarjeta identifica tareas suficientes
- **THEN** usar el resumen con confianza limitada y preservar el original
#### Scenario: Nota baja sin funciones
- **WHEN** falta evidencia funcional y el resultado es de media estrella
- **THEN** señalar incertidumbre sin cambiar los puntos
