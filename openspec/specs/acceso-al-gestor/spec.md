# Capacidad: acceso-al-gestor

Lo que el sistema hace hoy. Cada bloque dice de qué cambio viene.

<!-- Del cambio `recuperar-contrasena`, archivado el 2026-12-07 -->

### Requisito: Recuperar la contraseña por correo
El gestor SHALL ofrecer en «Entrar» el enlace «¿Has olvidado tu contraseña?», que manda a la propia persona un enlace de un solo uso válido una hora, con la misma respuesta exista o no la cuenta.

#### Escenario: Correo con cuenta
- **WHEN** una persona activa escribe su correo
- **THEN** recibe el enlace, su contraseña de antes sigue valiendo y sus sesiones no se cierran hasta que lo usa

#### Escenario: Correo sin cuenta o suspendida
- **WHEN** se escribe un correo sin cuenta o de una cuenta suspendida
- **THEN** la pantalla dice lo mismo y no sale ningún correo

#### Escenario: Usar el enlace
- **WHEN** la persona abre el enlace y pone una contraseña de 10 caracteres o más
- **THEN** entra, el enlace deja de valer y se cierran sus otras sesiones

### Requisito: Ojo en las contraseñas
Todo campo de contraseña del gestor SHALL llevar el botón «Mostrar» / «Ocultar» con `aria-pressed`.

#### Escenario: Ver lo escrito
- **WHEN** se pulsa «Mostrar»
- **THEN** se ve la contraseña y el botón dice «Ocultar»

<!-- Del cambio `menu-agrupado`, archivado el 2026-12-07 -->

### Requisito: Menú en una sola fila
El gestor SHALL tener una sola barra arriba (marca · menú · cuenta) con el menú agrupado en Inicio, Redacción, Comercial y Ajustes; cada opción SHALL llevar una línea con su «para qué», y un grupo sin opciones para el rol de quien entra no SHALL pintarse. En el móvil, un botón «Menú» SHALL abrir todas las opciones.

#### Escenario: Oficina
- **WHEN** entra alguien con el rol «Oficina»
- **THEN** ve Inicio, Redacción y Comercial, y no ve Ajustes

#### Escenario: Móvil
- **WHEN** se abre el gestor a 390 px
- **THEN** la cabecera es una fila sin desplazamiento lateral y «Menú» enseña todas sus opciones agrupadas

#### Escenario: Direcciones de siempre
- **WHEN** se abre `?vista=crm` o un enlace de aviso
- **THEN** se abre esa pantalla y su grupo queda marcado


<!-- Del cambio `ver-como`, archivado el 2026-12-11 -->

### Requisito: Ver como…
El editor jefe SHALL poder usar el gestor como Editor, Comercial u Oficina, nunca como superadministrador. Mientras dura, el servidor SHALL darle exactamente los permisos de ese perfil, y lo que guarde SHALL quedar a su nombre con «viendo como». Una franja SHALL decirlo en el gestor, con «Salir». Se SHALL acabar sola a las dos horas y SHALL valer solo para su sesión. Inicio y salida SHALL quedar en el registro del gestor.

#### Escenario: Mirar como editor
- **WHEN** el editor jefe elige «Ver como Editor»
- **THEN** el gestor le enseña y le deja hacer lo mismo que a un editor, y pedir el equipo le contesta que no

#### Escenario: Otro perfil no puede
- **WHEN** la oficina intenta empezar una vista
- **THEN** el servidor contesta 403
