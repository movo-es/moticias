# Capacidad: gestor-guia

Lo que el sistema hace hoy. Cada bloque dice de qué cambio viene.

<!-- Del cambio `guia-interactiva`, archivado el 2026-12-07 -->

### Requisito: Guía interactiva en el gestor
El gestor SHALL cargar la guía común del ecosistema solo cuando hay sesión, con el rol de la cuenta.

#### Escenario: Con sesión
- **WHEN** una persona entra en el gestor
- **THEN** ve «Guía» con el onboarding, «¿Qué quieres hacer?» y el manual de su rol

#### Escenario: Sin sesión
- **WHEN** alguien abre el gestor sin entrar
- **THEN** la guía no se carga
