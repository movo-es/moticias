# recuperar-contrasena

## Por qué
La norma común de entrada del grupo (`movo-es/centro`, `docs/normas/entrada.md`, aprobada por Rainer el 07-12-2026) pide que, donde hay contraseña, haya «¿Has olvidado tu contraseña?» con un enlace de un solo uso por correo y el ojo para ver lo escrito. El gestor de MOTICIAS no lo tenía: quien olvidaba la contraseña dependía de que el editor jefe le mandase un enlace a mano. La comprobación del centro lo marcaba en rojo.

## Qué cambia
- En «Entrar», el enlace «¿Has olvidado tu contraseña?»: se escribe el correo y llega un enlace que vale una hora y se usa una vez.
- La respuesta es siempre la misma: «Si ese correo tiene acceso, te hemos enviado un enlace…», con el mismo tiempo de espera.
- Pedir el enlace no toca nada; usarlo pone la contraseña nueva, entra y cierra las demás sesiones.
- Todos los campos de contraseña del gestor llevan «Mostrar» / «Ocultar» con `aria-pressed`.
- El segundo factor no entra: se pondrá en marcha al salir al mercado, como tarde en el ensayo general (decisión de Rainer, 07-12-2026).

Itinerario que toca: el de cualquier persona del equipo que entra en el gestor.

## Qué verás tú
En el móvil, https://app.moticias.com/gestor/ sin sesión: debajo de «Entrar», «¿Has olvidado tu contraseña?». Escribe tu correo y te llega «MOTICIAS · contraseña nueva para el gestor».
