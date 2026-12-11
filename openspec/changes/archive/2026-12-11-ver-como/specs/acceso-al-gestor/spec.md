## ADDED Requirements

### Requirement: Ver como…

El editor jefe SHALL poder usar el gestor como Editor, Comercial u Oficina, nunca como superadministrador. Mientras dura, el servidor SHALL darle exactamente los permisos de ese perfil, y lo que guarde SHALL quedar a su nombre con «viendo como». Una franja SHALL decirlo en el gestor, con «Salir». Se SHALL acabar sola a las dos horas y SHALL valer solo para su sesión. Inicio y salida SHALL quedar en el registro del gestor.

#### Scenario: Mirar como editor

- **WHEN** el editor jefe elige «Ver como Editor»
- **THEN** el gestor le enseña y le deja hacer lo mismo que a un editor, y pedir el equipo le contesta que no

#### Scenario: Otro perfil no puede

- **WHEN** la oficina intenta empezar una vista
- **THEN** el servidor contesta 403
