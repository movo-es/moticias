# Diseño

- Se conservan los mismos botones `data-v` dentro de `<details>`: todo el código que marca `#nav button.on` o esconde un botón por rol sigue funcionando sin tocarlo.
- `ajustaGrupos()` esconde el grupo cuyos botones están todos escondidos; se llama después de aplicar los permisos.
- Sin JavaScript los `<details>` se abren y cierran solos; con él, abrir un grupo cierra los demás y el menú se cierra al elegir, al pulsar fuera y con Esc. En el móvil, «Menú» despliega todos los grupos.
- El grupo que contiene la pantalla abierta se marca (`:has(button.on)`).
- Comprobado a 390, 800 y 1280 px con los cuatro roles: una fila de 56–58 px, sin desplazamiento lateral, la cuenta a la vista.
