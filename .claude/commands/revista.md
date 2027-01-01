---
description: Revista MOTICIAS — hace el diario de la mañana (PDF de 2 páginas, laborables) o prepara la revista semanal (portada con una gran foto a sangre, La voz del editor y las mejores piezas), solo con lo ya publicado
---

Lee antes `revista/README.md` y `openspec/specs/revista/spec.md`. Todo sale de piezas publicadas: no se escribe información nueva ni se cambia ninguna pieza. El PDF se entrega a quien lo haya pedido; **no se manda a nadie más**. La dirección de quien lo recibe no se escribe en el repositorio.

El orden no se elige: lo pone `src/orden.py` en el diario, la semanal y los dos EPUB (tierra, mar y aire; personas y después logística; por modo; infraestructura, servicios, gestión y resto; a igualdad, lo más importante). Las listas están en `verticals/movilidad.json → taxonomia.orden`.

## Diario (`/revista diario`)
1. `git pull` de `main` y `python3 -I src/revista.py diario`. Si contesta «festivo» (código 3), termina sin enviar nada. Si dice que la edición no está cerrada, espera a que llegue a `main` y repite; si no llega, se dice.
2. Tiene que dar `"paginas":2,"avisos":[]`. Con avisos no se entrega.
3. Mira las dos páginas (`pdftoppm -r 80 -png`): nada cortado, ningún hueco grande, la tabla «Hoy» con sus páginas, fotos bien encuadradas.

## Semanal (`/revista semanal`)
1. **Elegir.** Piezas de los siete días: la última columna de «La voz del editor», una para portada y seis u ocho más, con tierra, mar y aire representados. Nunca comunicados ni contenido patrocinado.
2. **Portada**, a sangre (decisión de Rainer, 28-12-2026; manda sobre cualquier texto anterior que pida un `.svg`). Una idea, un titular de tres o cuatro palabras y una gran foto que llena la página, en `revista/portadas/AAAA-sNN.jpg`, con sus datos en `portada.foto` (`revista/README.md`, «Dos estilos de portada»).
   - **Primero, el archivo de Rainer** (28-12-2026): en su Google Drive, carpeta «Fotos profesionales de Rainer», subcarpeta «Transporte y movilidad» (con el conector de Drive; el nombre de cada foto dice fecha, medio, qué se ve y lugar). Los índices en hoja de cálculo de esa carpeta mandan: solo las de estado «Incluida», nunca una «Dudosa» o «Descartada», y se respeta lo que diga «Observaciones» («No usar en MOTICIAS», «solo para temas históricos»). Si el lugar es «Por confirmar», el crédito no lo dice. Las de autobuses y servicios del grupo (MUFMI, AVO) no van en portada. El crédito es «Foto: Rainer Uphoff» y `source`, «Archivo de Rainer Uphoff»; ni el identificador ni la dirección de la carpeta se escriben en el repositorio.
   - La foto tiene que ser honesta con el tema: una línea convencional no ilustra un accidente de alta velocidad. Si no casa, se busca otra.
   - Prepararla: `python3 -I src/portada_foto.py original.heic <id> --x 0.5`: abre el HEIC del iPhone, recorta en vertical y quita la ubicación y los demás datos ocultos. Nunca se sube el original.
   - Si en su archivo no hay ninguna que valga, bancos con licencia libre (CC0, dominio público, CC BY o CC BY-SA), autor y licencia en el crédito. Sin rostros reconocibles; sin marcas, salvo que la noticia sea de esa empresa. Si no es del hecho, «imagen de archivo».
   - Original grande: con menos de 1654 × 2339 px ya recortado, el programa la rechaza. No se amplía una foto pequeña. Bancos donde buscar: Openverse, Wikimedia Commons, images.nasa.gov (aviación) y las fotos de prensa oficiales con licencia libre.
   - Encuadre vertical: el motivo, en el centro; el tercio de arriba, tranquilo, para la cabecera; lo de abajo queda bajo el velo del texto. Mírala siempre como imagen antes de entregar.
   - Si no hay ninguna que valga, `"estilo": "ilustrada"` con un dibujo propio, y se dice al entregar.
   - Si Rainer pide «el estilo antiguo», se cambia una palabra: `verticals/movilidad.json → revista.portada`, a `ilustrada`.
3. **Plan.** `revista/numeros/AAAA-sNN.json` (año y semana del año en que sale: el lunes 28-12-2026, `2026-s53`; es el número que se lee, «Semana 53 · 2026»), tomando el anterior como modelo: `sumario`, `voz`, `cifras`, `articulo`, `breves`, `agenda`, `contra`. El orden en que escribas los artículos y los breves no cuenta: el generador los coloca y pone los apartados del sumario. Gráficos: `columnas`, `barras`, `linea`, `relojes`, `nodo`; cada número tiene que estar escrito en la pieza y llevar su fuente. No repitas el mismo tipo de gráfico en páginas seguidas.
4. **Hacer y mirar.** `python3 -I src/revista.py semanal --fecha AAAA-MM-DD` (el lunes en que sale). Páginas en múltiplo de cuatro y cero avisos. Mira **todas** las páginas. Si una pieza no cabe, baja `alto` u omite un apartado con `omitir` (la página lo dice y remite a la web); si sobra media página, sube `alto` o añade `grafico_final`.
5. Guarda plan y foto de portada en el repositorio.
6. **Publicar** (desde el 1-1-2027 el semanario se llama «MOTICIAS Semanal» y es público en `moticias.com/semanal/`). Con el PDF mirado y el EPUB sin errores: `python3 -I src/ghost_semanal.py publicar AAAA-sNN` y sube `data/semanal/` y `app/public/semanal/`. Un número con `"prueba": true` no se publica. El cron pone la página al día.

## Informe en profundidad (`/revista informe`)
Petición de Rainer, 27-12-2026. Uno por medio (`tierra`, `mar`, `aire`) y uno de `logistica` con todos los modos juntos. Sin máximo de páginas. Cadencia (Rainer, tarjeta, 28-12-2026): uno cada semana, los miércoles por la tarde, por turno Tierra, Mar, Aire y Logística; el `.json` lleva `"hasta"` con el día de salida y recoge las noticias de las cuatro semanas anteriores. Solo para él; antes de entregar, la segunda comprobación de hechos de los datos del informe.
1. **Tema.** El del mes con más consecuencias para quien decide. Se investiga en fuente primaria, abierta en la sesión.
2. **Texto y datos.** `revista/informes/AAAA-MM-<edición>.md` y `.json` (formato en `revista/README.md`). Cada línea con cifras lleva su fuente; lo que no consta se dice.
3. **Portada** a sangre, como la de la semanal (paso 2), en `revista/portadas/AAAA-MM-<edición>.jpg`.
4. **Hacer y mirar.** `python3 -I src/informe.py AAAA-MM-<edición>` y después `python3 -I src/revista_epub.py AAAA-MM-<edición>`. Cero avisos, todas las páginas miradas y EPUBCheck sin errores. Las noticias del periodo entran solas.

## EPUB, para lectores de libros
1. Después del PDF: `python3 -I src/revista_epub.py AAAA-MM-DD` (diario) o `python3 -I src/revista_epub.py AAAA-sNN` (semanal; la portada sale de su PDF).
2. Pásale EPUBCheck: tiene que dar cero errores y cero avisos. Con alguno, no se entrega.
3. Mira la portada, el índice y dos o tres piezas a 620 px de ancho: nada cortado. Una página medio vacía no es un fallo: depende del tamaño de letra del lector.
