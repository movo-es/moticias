# Diseño

- Datos en la propia pieza, sin base nueva: `image` (la candidata), `image_alternativas` (lista con el mismo formato) y en `voz` las rechazadas (`imagenes_rechazadas`) y la petición en curso (`imagen_pedida`, con la pista). Ghost solo lee `image`.
- El servidor (`_cambiar_imagen_voz`) comprueba que la elegida existe (en Ghost o en el repositorio) antes de ponerla, y solo deja cambiar columnas pendientes o programadas que aún no han salido.
- Rechazar no quita la imagen: así una columna programada nunca se queda sin portada. La nueva llega por `/retoques` (instrucción «OTRAS IMÁGENES»), igual que «Pedir imagen».
- Alternativa descartada: buscar imágenes desde el propio gestor en el momento. Openverse limita las peticiones y la comprobación de caras y marcas de agua necesita mirar la foto; mejor que la redacción las deje preparadas.
