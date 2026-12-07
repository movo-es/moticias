# Diseño

- `src/equipo.py`: `pedir_recuperacion` guarda en la persona `recuperacion` = {huella del token, pedida, expira (60 min)}; solo la huella. No sube la versión: así nadie echa a otro pidiendo enlaces con su correo. Un correo cada 2 minutos por persona. `recuperar` comprueba huella y caducidad, pone la contraseña, borra el enlace y sube la versión (cierra las otras sesiones).
- `api/gestor.py`: acciones públicas `olvido` (respuesta única, tiempo fijo de 1,5 s) y `recuperar` (devuelve la sesión como `aceptar`). El correo sale por Brevo con `menciones.enviar_correo` y los remitentes de avisos. El enlace usa siempre `app.moticias.com` (o una vista previa propia de Vercel), nunca el dominio que diga la cabecera: evita que alguien desvíe el enlace a otro sitio.
- Pantalla: `olvido()`, `recuperarClave()` (`?recuperar=`) y `ojos()`, que pone el botón a todo campo de contraseña.
- Se descarta, por ahora, «Entrar con un enlace por correo» sin contraseña: el enlace de recuperación ya deja entrar a quien la pierde.
