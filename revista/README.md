# Revista MOTICIAS

Parte de MOTICIAS que se gestiona sola: hace, con lo ya publicado en moticias.com, un **diario** de dos páginas (laborables) y una **revista semanal**. No publica ni envía nada; escribe PDF en `work/revista/`.

| Qué | Dónde |
|---|---|
| Generador | `src/revista.py` |
| Diseño (colores, letras, rejilla) | `revista/estilo.css` |
| Reparto del texto en columnas y páginas | `revista/maqueta.js` |
| La misma edición en EPUB | `src/revista_epub.py`, con `revista/epub.css` y `revista/fuentes/epub-*.ttf` |
| De HTML a PDF | `revista/pdf.cjs` |
| Plan de cada número semanal | `revista/numeros/AAAA-sNN.json` |
| Ilustración de cada portada | `revista/portadas/AAAA-sNN.svg` |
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
- **Portada ilustrada**: un solo objeto de la movilidad convertido en la idea de la semana, dibujado en vectores. Nunca una foto de archivo.
- **La voz del editor abre siempre**, sobre azul, en la página 3.

El **número del diario** es el de la edición de la web de ese día; el de la semanal, la semana del año en que sale («Semana 53 · 2026»). Al pie va siempre «Más información en moticias.com».

Cada pieza lleva en su cabecera el icono de compartir con correo, LinkedIn, X, Facebook y WhatsApp (`compartir()` en `src/revista.py`); son enlaces a su página de moticias.com que se pulsan en el PDF.

## Orden
Lo pone `src/orden.py`, no el plan. Para ver cómo queda un día: `python3 -I src/orden.py AAAA-MM-DD`.

## Informes en profundidad (`informes/`)

`python3 -I src/informe.py 2026-12-tierra` → `work/revista/informe-moticias-2026-12-tierra.pdf`; con `src/revista_epub.py`, el EPUB. Ediciones: `tierra`, `mar`, `aire` y `logistica`.

- **`AAAA-MM-<edición>.md`**, el texto. Cada capítulo empieza por `# id | Antetítulo | Título` y `> entradilla`. `+ Título | texto | remate` es una ficha. `[[clave]]` es la fuente de lo que precede; `[[-]]`, un cálculo propio que el texto explica. Una línea con cifras y sin fuente detiene el programa. El primer capítulo es «En un minuto».
- **`AAAA-MM-<edición>.json`**: portada, cuatro cifras, gráficos por capítulo (`arriba`, `abajo`, `porque`) y fuentes (título, quién, fecha y dirección; o `pieza`, si es una de MOTICIAS).
- Las noticias salen solas de lo publicado, en el orden de `src/orden.py`: las del mes natural o, si el `.json` lleva `"hasta": "AAAA-MM-DD"`, las de las cuatro semanas que acaban ese día (así van los informes semanales por turno). Si en un mes cae dos veces la misma edición, el segundo se llama `AAAA-MM-<edición>-2`.
