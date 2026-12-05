# Diseño

- **Configuración, no código:** cada edición es una entrada de `verticals/movilidad.json → ediciones_especiales.lista`. Apetam añade la suya sin tocar `src/ediciones_especiales.py`.
- **Filtro estricto:** una pieza entra si su modo principal (`submodo` o primer modo) está en `filtro.modos`, o si una palabra de `filtro.palabras` sale en antetítulo, título, subtítulo o etiquetas. Los territorios, si se ponen, son condición «y». Las notas de prensa nunca entran. Probado: con la palabra suelta en el resumen entraban trenes y peajes.
- **Página generada en el servidor:** buena para buscadores y asistentes, funciona sin JavaScript. Huella por piezas y fase (antes, durante, después), para no republicar sin motivo.
- **Reparto 50/50:** campo `reparto` en el anuncio; `m.js` elige al azar entre los anuncios de un mismo reparto en cada hueco, sin repetir en la página. Un banner nunca se enseña en la página a la que lleva.
- **Negativo:** caja de texto con fondo `negativo` (#0d1b2a, texto y botón blancos) y logo en SVG blanco; si el logo no carga, sale el nombre en texto.
- **Tipo de los anuncios:** el de Feriabus promociona una edición de MOTICIAS, así que su tipo es `grupo` y se etiqueta «Contenido patrocinado», como manda `tipos.py`.
- **Datos:** doble confirmación de Ghost; en la tabla, la última fila de cada correo decide; para exportar, además, la etiqueta `cesion:<slug>` tiene que seguir en Ghost. Sin borrado ni edición para la clave pública; purga a los 36 meses con `pg_cron`. Solo superadministrador y comercial exportan, y cada exportación queda en el registro.
