# Capacidad: panel SEO y asistentes de IA (cambio `panel-seo-llm`, 16-11-2026)

### Requisito: batería de asistentes
Cada semana, repartidas por días, y a mano desde el panel, las preguntas fijas del sector se hacen a cada asistente configurado; se guarda si citan moticias.com y si nombran a MOVO, Movenbus y MUFMI asociadas con lo suyo, y el panel compara con la ronda anterior.

### Requisito: propuestas y «Hazlo con IA»
El panel ordena las propuestas por impacto. Título y descripción para buscadores, enlaces internos y marcado se aplican directo, se republican y se pueden deshacer, editar o regenerar; lo que toque el texto de una pieza pasa por la vista previa del editor.

#### Escenario: deshacer
- DADO un título para buscadores aplicado con «Hazlo con IA»
- CUANDO el editor jefe pulsa «Deshacer»
- ENTONCES la pieza vuelve al valor anterior en el repositorio y en moticias.com y el cambio queda como «deshecho»

#### Escenario: sin cifras inventadas
- DADO que la IA propone un título con una cifra que no está en la pieza
- CUANDO se pide «Hazlo con IA»
- ENTONCES no se aplica y el panel pide regenerarlo

### Requisito: Search Console
Las cifras de Google entran solo con una cuenta de servicio de permiso restringido cuyas claves viven en Vercel; nunca en el repositorio.

### Requisito: aviso a Bing de lo publicado (cambio `aviso-a-buscadores`, 16-12-2026)
Cada pasada del cron `ghost_al_dia` manda a Bing las piezas publicadas o cambiadas en las últimas 48 horas según el mapa del sitio de Ghost, una sola vez por dirección y fecha de cambio, como mucho 20 por pasada y 90 al día. La clave (`BING_WEBMASTER_KEY`) vive solo en Vercel; sin ella no se manda nada y un fallo nunca para la publicación.

### Requisito: propiedades verificadas
moticias.com está verificada en Google Search Console (prefijo `https://www.moticias.com/`, etiqueta en la cabecera de Ghost, que no se borra) y dada de alta en Bing Webmaster, con el mapa del sitio enviado en los dos (16-12-2026).

### Requisito: rendimiento (cambio `rendimiento-diario`, 24-12-2026)
Cada página abierta en moticias.com suma una lectura a su recuento del día y de su origen, sin cookies ni dato alguno de quien lee; los robots y el editor jefe no cuentan. La pestaña «Rendimiento y SEO» compara los últimos días completos con los anteriores y dice qué triunfa, qué sube, qué cae, de dónde llegan los lectores, las cifras de cada buscador conectado y qué conviene hacer. Lo que no se sabe se dice, nunca se rellena.

#### Escenario: una noticia que envejece
- DADO una noticia de hace más de tres días que se lee menos que la semana anterior
- CUANDO se abre el panel
- ENTONCES la caída se cuenta como normal y no se propone tocarla

### Requisito: repaso diario
Una vez al día se leen los buscadores, se corrigen solos títulos y descripciones para buscadores y enlaces entre piezas, dentro de los topes de `seo.rendimiento`, y las piezas parecidas pasan a enlazar a las que funcionan. Queda un informe con cada arreglo y su motivo, y cada uno se puede deshacer o editar. Nunca se toca el texto, el titular ni la firma, ni las columnas de opinión, ni la portada. Un título para buscadores ya puesto que solo se pasa unos caracteres no se cambia, y ningún título da por ocurrido lo que solo está anunciado o acordado.

#### Escenario: lo que una persona ha corregido
- DADO un arreglo que el editor jefe deshizo o editó
- CUANDO pasa el repaso cualquier otro día
- ENTONCES ese campo de esa pieza no se vuelve a tocar

### Requisito: informe semanal por correo
Los miércoles por la tarde sale un correo, una vez, con lo que triunfa, sube y cae, lo arreglado y un enlace para intervenir en cada cosa. Los destinatarios se cambian en el panel y viven en la base privada. «Mandármelo ahora» lo envía en el momento.
