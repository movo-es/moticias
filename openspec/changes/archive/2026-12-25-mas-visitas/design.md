# Diseño
- **El tema se sube entero desde el repositorio.** La clave de integración de Ghost puede subir y activar temas, pero no listarlos ni bajarlos (403, comprobado en Ghost 6.84). Por eso el tema se versiona y la versión activa se lee en la portada: `<meta name="moticias-tema">`.
- **Nombre por contenido** (`moticias-web-<huella>`): cada versión convive con la anterior y volver es activar la otra. Antes de la primera subida se activa el original (`moticias`), que ya lo está, para confirmar que existe.
- **Comprobación tras activar:** portada y una pieza, enteras y con la versión nueva; si no, se apunta `tema_revertido`, se vuelve y esa versión no se reintenta.
- **Cabecera de la portada propia** con `{{ghost_head exclude="metadata,social_data,schema"}}`; en el resto, la de Ghost.
- **`noindex, follow`, no borrar:** las etiquetas pequeñas siguen sirviendo al lector.
- **El mapa de noticias se lee de Ghost** con su clave pública de lectura: nunca anuncia algo que no esté en la web. Va en `app.moticias.com` porque Ghost no admite ficheros propios en la raíz; lo permite la declaración en `robots.txt`.
