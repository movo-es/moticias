# Revista MOTICIAS

Parte de MOTICIAS que se gestiona sola: hace, con lo ya publicado en moticias.com, un **diario** de dos páginas (laborables) y una **revista semanal**. No publica ni envía nada; escribe PDF en `work/revista/`.


El semanario se llama **MOTICIAS Semanal** (Rainer, 1-1-2027) y es una publicación con ISSN propio, distinta de la web diaria. Su nombre, su ISSN y sus datos de editor están en `verticals/movilidad.json → revista.semanal`; su página, `moticias.com/semanal/`, la hace `src/ghost_semanal.py`. Un número pasa a público con `python3 -I src/ghost_semanal.py publicar AAAA-sNN`.

La **portada del diario** sigue un modelo fijo (Rainer, 1-1-2027): la noticia del día con entradilla, foto y el principio de su texto a dos columnas; a la derecha, cuatro llamadas con su página y el análisis en caja oscura; debajo, tres cifras. Sale sola de las piezas publicadas.
| Qué | Dónde |
|---|---|
| Generador | `src/revista.py` |
| Diseño (colores, letras, rejilla) | `revista/estilo.css` |
| Reparto del texto en columnas y páginas | `revista/maqueta.js` |
| La misma edición en EPUB | `src/revista_epub.py`, con `revista/epub.css` y `revista/fuentes/epub-*.ttf` |
| De HTML a PDF | `revista/pdf.cjs` |
| Plan de cada número semanal | `revista/numeros/AAAA-sNN.json` |
| Foto de cada portada (estilo «sangre») | `revista/portadas/AAAA-sNN.jpg` |
| Dibujo de cada portada (estilo «ilustrada») | `revista/portadas/AAAA-sNN.svg` |
| Una muestra de cada estilo | `revista/muestras/` |
| Logotipo oficial de moticias.com (positivo y negativo) | `revista/marca/` |
| Letras de la web: Newsreader, Plus Jakarta Sans e IBM Plex Mono (licencia OFL) | `revista/fuentes/` |
| Códigos QR: qrcode-generator (licencia MIT) | `revista/lib/` |

```
cd /home/user/moticias && python3 -I src/revista.py diario
cd /home/user/moticias && python3 -I src/revista.py semanal --fecha 2026-12-23
cd /home/user/moticias && python3 -I src/revista_epub.py 2026-s52
```

El paso a paso para preparar un número, en `.claude/commands/revista.md`. Las reglas, en `openspec/specs/revista/spec.md`.

## Lo que hace reconocible la revista
- El **carril**: banda lateral con la línea discontinua de la carretera, en todas las páginas. Con los colores de sección de la web: tinta en tierra, azul en mar y en lo común, cielo en aire.
- La **cabecera**: el logotipo oficial, con la M del ecosistema, sin redibujar ni recolorear; en negativo sobre fondo oscuro. La M sola, en el pie de cada página.
- La **paleta** de moticias.com: azul `#0033A1`, cielo `#2E9BE6`, tinta `#0B1B3F` y niebla `#F4F6FB`; el naranja `#F26A1B`, solo para señalar un dato.
- **Portada a sangre**: una gran foto que llena la página, con el logotipo arriba y el titular abajo (ver «Dos estilos de portada»).
- **La voz del editor abre siempre**, sobre azul, en la página 3.

El **número del diario** es el de la edición de la web de ese día; el de la semanal, la semana del año en que sale («Semana 53 · 2026»). Al pie va siempre «Más información en moticias.com».

Cada pieza lleva en su cabecera el icono de compartir con correo, LinkedIn, X, Facebook y WhatsApp (`compartir()` en `src/revista.py`); son enlaces a su página de moticias.com que se pulsan en el PDF.

## Dos estilos de portada
Decisión de Rainer, 28-12-2026: la revista semanal y los informes, semanales o mensuales, llevan una gran imagen a sangre. El estilo anterior se conserva entero, por si pide volver a él.

| Estilo | Cómo es | Muestra |
|---|---|---|
| **`sangre`** (el de ahora) | Una foto llena la página de borde a borde. Sin banda: la línea discontinua y el lomo van sobre la imagen. Velo azul tinta arriba y abajo para que se lea el texto. Titular a 74 puntos. | `muestras/portada-sangre.jpg` |
| **`ilustrada`** (el antiguo) | Un solo objeto de la movilidad convertido en la idea de la semana, en dibujo vectorial propio (190 × 297), sobre fondo tinta y con el carril macizo a la izquierda. Colores de la paleta y un objeto naranja como mucho. Titular a 62 puntos. Nunca una foto. | `muestras/portada-ilustrada.jpg` |

- **Volver al estilo antiguo** (si Rainer dice «vuelve al estilo antiguo»): en `verticals/movilidad.json → revista.portada`, cambiar `sangre` por `ilustrada`. Nada más; los números nuevos necesitan entonces su dibujo.
- Un solo número en otro estilo: `"estilo"` en su `portada`. Para probar, `--portada sangre` o `--portada ilustrada`.
- Los números entregados hasta el 28-12-2026 llevan escrito `"estilo": "ilustrada"` y salen siempre como salieron.
- El diario no tiene portada y no cambia.

La foto va en `portada.foto`: `src` (JPEG en `revista/portadas/`), `alt`, `credito` (qué se ve, cuándo, «imagen de archivo» si no es del hecho, autor y licencia), `source` (la página de donde sale) y, si hace falta, `foco` (qué parte se conserva al encajar, `50% 50%`). Mínimo 1654 × 2339 px. `src/portada_foto.py` la recorta a 1860 × 2631 y le quita la ubicación. Primero se busca en el archivo de fotos de Rainer (Google Drive) y después en los bancos con licencia libre; el paso a paso, en `.claude/commands/revista.md`.

## Orden
Lo pone `src/orden.py`, no el plan. Para ver cómo queda un día: `python3 -I src/orden.py AAAA-MM-DD`.

## Informes en profundidad (`informes/`)

`python3 -I src/informe.py 2026-12-tierra` → `work/revista/informe-moticias-2026-12-tierra.pdf`; con `src/revista_epub.py`, el EPUB. Ediciones: `tierra`, `mar`, `aire` y `logistica`.

- **`AAAA-MM-<edición>.md`**, el texto. Cada capítulo empieza por `# id | Antetítulo | Título` y `> entradilla`. `+ Título | texto | remate` es una ficha. `[[clave]]` es la fuente de lo que precede; `[[-]]`, un cálculo propio que el texto explica. Una línea con cifras y sin fuente detiene el programa. El primer capítulo es «En un minuto».
- **`AAAA-MM-<edición>.json`**: portada, cuatro cifras, gráficos por capítulo (`arriba`, `abajo`, `porque`) y fuentes (título, quién, fecha y dirección; o `pieza`, si es una de MOTICIAS).
- Las noticias salen solas de lo publicado, en el orden de `src/orden.py`: las del mes natural o, si el `.json` lleva `"hasta": "AAAA-MM-DD"`, las de las cuatro semanas que acaban ese día (así van los informes semanales por turno). Si en un mes cae dos veces la misma edición, el segundo se llama `AAAA-MM-<edición>-2`.
