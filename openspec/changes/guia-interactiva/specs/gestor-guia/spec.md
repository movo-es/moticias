## ADDED Requirements

### Requirement: Guía interactiva en el gestor
El gestor SHALL cargar la guía común del ecosistema solo cuando hay sesión, con el rol de la cuenta.

#### Scenario: Con sesión
- **WHEN** una persona entra en el gestor
- **THEN** ve «Guía» con el onboarding, «¿Qué quieres hacer?» y el manual de su rol

#### Scenario: Sin sesión
- **WHEN** alguien abre el gestor sin entrar
- **THEN** la guía no se carga
