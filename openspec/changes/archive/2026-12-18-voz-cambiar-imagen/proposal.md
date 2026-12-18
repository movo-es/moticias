# Cambiar la imagen de una columna (18-12-2026)

## Por qué
Rainer, 18-12-2026, ante la columna «El carbono llega al surtidor sin su contrapartida» con una gasolinera de Esso: «No hay manera de rechazar y elegir o que me propongas otra imagen, en este caso mejor de Repsol». En la ventana de aprobar solo había una casilla para aprobar la imagen; para cambiarla había que escribirlo a mano en «Pedir otra versión».

## Qué cambia
- Cada columna de «La voz del editor», pendiente o programada, tiene el botón **Cambiar imagen**; la ventana de aprobar lleva **No me gusta: cambiar imagen**.
- En esa ventana se ve la imagen de ahora y las alternativas que dejó la redacción (`image_alternativas`), cada una con su crédito, licencia y origen, y **Elegir esta**. La de antes pasa a alternativa: no se pierde.
- **Rechazar esta y pedir otras**, con una pista opcional («una gasolinera de Repsol»): la rechazada queda en `voz.imagenes_rechazadas` y no vuelve, y se encarga a la redacción (`/retoques`) que deje tres imágenes, la mejor como candidata y dos alternativas.
- La tarea de los sábados deja desde ahora dos alternativas en cada columna.
- La columna del carbono lleva ya una de Repsol (Torreblanca, Castellón; CC BY 4.0), con la de Esso y otra de Repsol (Sarrià, Barcelona; CC BY-SA 4.0) para elegir. Una tercera de Repsol se descartó por llevar caras en carteles y una matrícula legible.
- Tocado: `api/gestor.py` (acción `imagen` de `redaccion`, alternativas en la cola), `app/public/gestor/index.html`, `docs/tarea-voz-del-editor.md`, `.claude/commands/retoques.md`, spec `menu-y-voz-del-editor` y la prueba `tests/test_voz_imagen.py`.

## Qué no cambia
- Ninguna columna sale sin imagen ni con una que no se encuentra; rechazar no la deja sin imagen mientras llegan las nuevas.
- La regla de siempre de las fotos: licencia libre con crédito, del sujeto concreto, sin rostros reconocibles.
- Solo el editor jefe cambia la imagen. Una columna ya publicada se cambia en «Leer y editar».

## Qué verás tú
En https://app.moticias.com/gestor/?vista=cola, la tarjeta «La voz del editor»: en cada columna, «Cambiar imagen (3)»; al pulsarlo ves las tres y eliges, o rechazas y pides otras.
