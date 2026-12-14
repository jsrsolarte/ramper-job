# Spec Delta

## ADDED Requirements

### Requirement: Abrir fichas de El Empleo compatibles con el retorno de inicio de sesión
El sistema SHALL presentar en todas las vistas de vacantes un enlace de apertura de El Empleo que permita que el portal construya una URL de retorno sintácticamente válida al solicitar inicio de sesión para postularse. SHALL conservar la identidad y URL canónica almacenadas y aplicar la corrección también a las vacantes existentes.

#### Scenario: Abrir una vacante de El Empleo sin sesión
- **WHEN** una persona abre desde Ramper una ficha de El Empleo y el portal solicita inicio de sesión al intentar postularse
- **THEN** el enlace entregado incluye un parámetro inocuo que permite que los parámetros de retorno se agreguen a la consulta y no a la ruta de la ficha

#### Scenario: Volver después del inicio de sesión
- **WHEN** la persona completa el inicio de sesión requerido por El Empleo para una ficha abierta desde Ramper
- **THEN** el retorno llega a la misma publicación sin el 404 causado por parámetros concatenados a la ruta y permite continuar el proceso en el portal

#### Scenario: Vacante ya registrada
- **WHEN** se muestra una vacante de El Empleo registrada antes de este cambio
- **THEN** su enlace de apertura recibe el mismo tratamiento sin modificar la URL canónica ni duplicar la vacante

#### Scenario: Preservar consulta y fragmento
- **WHEN** una URL válida de apertura de El Empleo ya contiene parámetros o fragmento
- **THEN** se conservan y se agrega el parámetro de forma válida y sin duplicarlo

#### Scenario: Vacante de otra fuente
- **WHEN** se muestra una vacante de una fuente diferente a El Empleo
- **THEN** su enlace se mantiene sin el parámetro específico de El Empleo

#### Scenario: La persona decide postularse
- **WHEN** la ficha permite continuar con la postulación
- **THEN** la persona conserva el control de la autenticación y de cualquier envío de postulación; Ramper no la envía automáticamente
