# Diseño

- `src/boletin.py` compone; `src/iq.py` lo mete en el paquete del suscriptor y manda el correo. Sin IA y sin migración: cada envío queda apuntado en `iq_avisos` como `boletin:AAAA-sNN`.
- Quién encaja lo sigue diciendo `src/perfilador.py`, sin tocarlo (es gemelo del de MOVO). Para proveedores y fabricantes, que el perfilador no valora, se cruza lo que venden con la clase de licitación.
- Las colaboraciones se dicen por tipo de empresa, nunca con un nombre.
- El enlace a la consola de MOVO solo sale en la vista previa: un suscriptor no lo recibe.
- El repositorio es público: las valoraciones se calculan al pedirlas y no se guardan en ningún fichero.
- `necesita` y los demás datos internos se quitan antes de salir del servidor.
