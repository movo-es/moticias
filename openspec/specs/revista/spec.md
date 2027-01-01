# Capacidad: revista

Código: `src/revista.py`, `revista/`. Uso: `.claude/commands/revista.md`.

## Requisito: solo lo ya publicado
El diario y la semanal se componen con piezas visibles en moticias.com. Nunca llevan comunicados, contenido patrocinado ni piezas retiradas, y no cambian ninguna pieza.

## Requisito: ningún número sin su pieza
#### Escenario: un gráfico con una cifra que la pieza no dice
- CUANDO el plan de un número trae un valor que no está escrito en la pieza
- ENTONCES la revista no se genera y se dice qué número falla.

## Requisito: diario de dos páginas, en laborables
De lunes a viernes, salvo las fiestas de toda España. Las autonómicas no cuentan.
#### Escenario: festivo
- CUANDO se pide el diario de un festivo o de un fin de semana
- ENTONCES contesta «festivo», termina con código 3 y no escribe nada.
#### Escenario: edición sin cerrar
- CUANDO la edición del día no está en `data/editions/`
- ENTONCES no hay diario y lo dice.

## Requisito: la portada del diario sigue el modelo elegido por Rainer
La página 1 del diario lleva la noticia del día con su antetítulo, titular, entradilla (el subtítulo de la pieza), foto y el principio de su texto a dos columnas, con el enlace a la pieza entera; a la derecha, cuatro llamadas a las noticias de más importancia, cada una con su apartado y la página del diario donde está, y el análisis o La voz del editor en una caja oscura; debajo, tres cifras; después, «Hoy» y las noticias que quepan. Decisión de Rainer, 1-1-2027 («Me gusta este modelo de portada del diario», «Aplícala también a moticias»).
#### Escenario: una llamada cuya noticia no cabe en el diario
- CUANDO la noticia de una llamada se queda fuera de las dos páginas
- ENTONCES la llamada dice «En moticias.com» en vez de una página, y enlaza a la pieza.
#### Escenario: la noticia del día no tiene tres cifras
- CUANDO la pieza que abre tiene menos de tres cifras clave
- ENTONCES las tres cifras son de la pieza del día que más tenga, y la banda dice de cuál.

Bajo las cifras de la portada, una tabla de contenidos breve («Hoy») dice en qué página está cada apartado. Si las noticias no caben, se acortan primero las menos importantes y después se quedan fuera; el diario dice cuántas hay más en moticias.com.
#### Escenario: un día con muchas noticias
- CUANDO las noticias del día no caben en dos páginas
- ENTONCES el diario sigue teniendo dos, conserva las más importantes y dice cuántas más hay en la web.

## Requisito: el mismo orden en la tabla de contenidos y en las piezas
Diario y semanal, en PDF y en EPUB, siguen el orden de `src/orden.py`: tierra, mar y aire; dentro de cada medio, transporte de personas y después logística; por modo; dentro del modo, infraestructura, servicios, gestión y resto; a igualdad, primero lo más importante. Al final, lo común a todos los medios, el documento del día, las cifras, los breves y la agenda. La apertura del diario sigue en portada y La voz del editor, al principio de la semanal. Un apartado sin noticias no se enseña.
#### Escenario: un plan con los artículos desordenados
- CUANDO el plan de un número trae un artículo de aire antes que uno de tierra
- ENTONCES la revista sale con el de tierra delante, también en el sumario.

## Requisito: el número del diario es el de la web
El diario, en PDF y en EPUB, lleva el número de la edición de moticias.com de ese día (`number` en `data/editions/`): en la cabecera o la portada, en el título del documento y en el pie. #### Escenario: del viernes al lunes
- CUANDO entre dos diarios ha habido ediciones de la web sin diario (fines de semana y festivos)
- ENTONCES el número salta, porque sigue al de la web.
#### Escenario: edición sin número
- CUANDO la edición del día no tiene número
- ENTONCES no hay diario y lo dice.

## Requisito: el número de la semanal es la semana del año
La revista semanal, en PDF y en EPUB, lleva el número de la semana del año en que sale («Semana 53 · 2026»), con la cuenta oficial de semanas (ISO 8601, de lunes a domingo): en la cabecera, el pie, el título del documento y el nombre del fichero. No tiene otra cuenta. Decisión de Rainer, 27-12-2026.
#### Escenario: cambio de año
- CUANDO la revista sale el lunes 28-12-2026 y la siguiente, el lunes 4-1-2027
- ENTONCES son «Semana 53 · 2026» y «Semana 1 · 2027».
#### Escenario: el plan no es de esa semana
- CUANDO la fecha de salida escrita en el plan no cae en la semana de su nombre
- ENTONCES la revista no se genera y lo dice.

## Requisito: siempre «Más información en moticias.com»
Va, con enlace, al pie de cada página del diario y de la semanal que lleva pie, y al final de cada capítulo del EPUB; en las piezas del EPUB lleva a la propia pieza.

## Requisito: la semanal abre con La voz del editor
Tras portada y sumario va la columna del editor jefe. Cada artículo lleva un QR a su pieza.

## Requisito: portada con una gran imagen a sangre
La portada de la revista semanal y la de los informes es una foto que llena la página de borde a borde, propia o con licencia libre, con su autor (y su licencia, si es ajena) en el crédito. Decisión de Rainer, 28-12-2026. El estilo anterior («ilustrada»: dibujo vectorial propio y carril macizo) se conserva y se recupera cambiando `verticals → revista.portada`.
#### Escenario: vuelta al estilo antiguo
- CUANDO `revista.portada` vale `ilustrada`
- ENTONCES las portadas nuevas salen con dibujo y carril, como hasta el 28-12-2026, sin tocar el código.
#### Escenario: un número ya entregado
- CUANDO se vuelve a hacer un número anterior al cambio
- ENTONCES sale con la portada ilustrada con la que se entregó.
La foto se busca primero en el archivo de Rainer Uphoff, con las condiciones de su índice, y después en bancos con licencia libre. Se publica recortada y sin ubicación ni datos ocultos.
#### Escenario: una foto del archivo marcada «Dudosa» o «No usar en MOTICIAS»
- CUANDO el índice del archivo la marca así
- ENTONCES no se usa.
#### Escenario: foto pequeña o sin crédito
- CUANDO la foto mide menos de 1654 × 2339 px o le falta el crédito, la descripción o la página de origen
- ENTONCES no se hace el PDF y se dice qué falta.

## Requisito: nada cortado
Si un texto no cabe en su página, el generador lo avisa y termina con error. Un apartado omitido se dice en la página.

#### Escenario: una noticia del diario se sale de su columna
- **Dado** un diario cuyas noticias, una vez cargadas todas las letras, ocupan más que sus columnas
- **Cuando** se maqueta
- **Entonces** se reparten otra vez y, si siguen sin caber, la herramienta da el aviso «Las noticias del diario se salen de su columna» y el número no se envía sin arreglarlo

## Requisito: no envía ni publica
El generador solo escribe PDF en `work/revista/`. El diario y los informes los recibe solo el editor jefe, por una tarea programada; su dirección no está en el repositorio. La semanal se hace pública en un paso aparte (requisito siguiente).

## Requisito: el semanario se llama «MOTICIAS Semanal» y tiene página propia
El semanario es una publicación con título propio, «MOTICIAS Semanal», para poder tener su ISSN, distinto del de la web diaria (Rainer, 1-1-2027). El título, el ISSN, el editor, su dirección, el responsable editorial y el interruptor están en `verticals/movilidad.json → revista.semanal`. La portada lleva el logotipo y, debajo, la palabra «Semanal»; el lomo, el título del documento y la mancheta del sumario dicen «MOTICIAS Semanal»; la mancheta da el ISSN (o, mientras llega, «ISSN en trámite» o «ISSN solicitado el …»), el editor con su dirección y la dirección de la página. `moticias.com/semanal/` (`src/ghost_semanal.py`, cron `ghost_al_dia`) abre con una respuesta directa de 40 a 60 palabras, lista los números publicados con su portada, su PDF y su EPUB, y da los datos de la publicación; lleva datos estructurados de publicación periódica. Los números públicos están en `data/semanal/numeros.json` y sus ficheros en `app/public/semanal/`.
#### Escenario: publicar un número
- CUANDO se ejecuta `python3 -I src/ghost_semanal.py publicar AAAA-sNN` con el PDF y el EPUB de ese número ya hechos
- ENTONCES se copian a `app/public/semanal/`, se saca la portada del PDF, el número entra en el índice y la página lo enseña en la pasada siguiente del cron.
#### Escenario: un número de prueba
- CUANDO el plan del número lleva `"prueba": true`
- ENTONCES no se publica y lo dice.
#### Escenario: retirar
- CUANDO un número lleva `"retirado": true` en el índice
- ENTONCES deja de salir en la página; no se borra del índice.
#### Escenario: apagada
- CUANDO `revista.semanal.activa` no es `true`
- ENTONCES el cron no toca la página.
#### Escenario: llega el ISSN
- CUANDO `revista.semanal.issn` lleva un número con forma de ISSN
- ENTONCES sale en la mancheta, en la página y en los datos estructurados; mientras diga «en trámite», los datos estructurados no declaran ninguno.

## Requisito: fotos y transparencia
Cada foto lleva autor y licencia y no se repite en un número. El número dice que la selección y los gráficos se han hecho con IA.

## Requisito: la marca es la de moticias.com
La cabecera es el logotipo oficial (`revista/marca/`), sin redibujar ni recolorear, en negativo sobre fondo oscuro. Colores y letras son los de la web; el naranja solo señala un dato.
#### Escenario: un color ajeno
- CUANDO el diseño o una portada llevan un color de la identidad de prueba (amarillo o verde agua)
- ENTONCES la prueba de la revista falla.

## Requisito: cada pieza se puede compartir
En la cabecera de cada pieza, en el diario y en la semanal, va el icono de compartir y, a su lado, correo, LinkedIn, X, Facebook y WhatsApp. Cada icono es un enlace que se pulsa en el PDF y comparte el titular y la dirección de la pieza en moticias.com, sin rastreadores. En los breves, que no tienen cabecera, va al final del texto.
#### Escenario: compartir por correo
- CUANDO el lector pulsa el sobre
- ENTONCES se abre un mensaje nuevo sin destinatario, con el titular en el asunto y el titular y el enlace en el texto; lo manda el lector.

## Requisito: la misma edición, en EPUB
`src/revista_epub.py` hace, con la misma selección que el PDF, un EPUB 3 de texto adaptable que vale para cualquier lector de libros. La portada es la primera página. Al principio dice qué es MOTICIAS, con enlace a moticias.com. Cada pieza lleva en su cabecera «Volver al índice» y los enlaces de compartir. No envía ni publica nada.
#### Escenario: un gráfico sin versión para una columna
- CUANDO el plan trae un tipo de gráfico que el EPUB no sabe redibujar
- ENTONCES el EPUB no se genera y lo dice.
#### Escenario: demasiadas fotos
- CUANDO el fichero pasa de 7 MB, que el correo no admite
- ENTONCES las fotos se encogen por igual y, si aun así no cabe, no se genera y lo dice.

## Requisito: Informe en profundidad por edición
El sistema MUST componer un informe por edición (Tierra, Mar, Aire y Logística con todos los modos juntos), en PDF y en EPUB, sin máximo de páginas, con el tema investigado y las noticias publicadas del mes o, si el plan lo dice, de las cuatro semanas anteriores a su salida.

### Escenario: Una cifra sin fuente
- **WHEN** una línea del informe lleva una cifra y ninguna fuente
- **THEN** el programa se detiene, dice qué línea es y no hace el PDF

### Escenario: Informe semanal por turno
- **WHEN** el plan del informe lleva `hasta`
- **THEN** las noticias son las de las cuatro semanas que acaban ese día y el informe lo dice así, no como «del mes»

### Escenario: Noticias de logística
- **WHEN** se compone el informe de Tierra, Mar o Aire
- **THEN** las noticias de mercancías no salen en él, sino en el de Logística

### Escenario: Entrega
- **WHEN** el informe está hecho
- **THEN** se entrega solo a quien lo ha pedido y no se publica en la web
