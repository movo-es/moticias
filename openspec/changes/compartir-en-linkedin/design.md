# Diseño
- `src/compartir.py` (traído de la propuesta n.º 17): usa `ghost_publish.extracto` en lugar de la `entradilla` que nunca entró.
- `api/gestor.py → detalle`: campo `linkedin` (None si la pieza no está publicada o la red está apagada).
- Gestor: `cajaLinkedin` / `engancharLinkedin`; `?accion=linkedin` baja a la tarjeta. En el móvil usa el menú de compartir del teléfono; en el ordenador, la dirección del redactor de LinkedIn con el texto escrito. La imagen la pone LinkedIn con la tarjeta del enlace.
- No se rescata de la n.º 17: el campo `entradilla` y su migración de 103 piezas (superado por `extracto`), ni los cambios de «La voz del editor» (superados), ni la caja de publicidad única al final de esas páginas (cambia lo que ve el público y no está decidido).
