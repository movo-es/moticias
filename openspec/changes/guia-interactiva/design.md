# Diseño

- El gestor es una página sola sin marco: la guía se inserta con un `<script>` creado por `cargarGuia()` justo después de pintar la cuenta, así nunca llega a quien no ha entrado. El rol va en `<span hidden data-guia-papel>`.
- Las rutas de la guía son `/gestor/?vista=…`, que el gestor ya entiende al arrancar.
- `X-Frame-Options: DENY` se queda: no se copia el visor de página partida; la guía se abre como panel lateral dentro del propio gestor.
