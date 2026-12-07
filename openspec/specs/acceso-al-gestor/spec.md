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
