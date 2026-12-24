## ADDED Requirements

### Requisito: rendimiento (cambio `rendimiento-diario`, 24-12-2026)
Cada página abierta en moticias.com suma una lectura a su recuento del día y de su origen, sin cookies ni dato alguno de quien lee; los robots y el editor jefe no cuentan. La pestaña «Rendimiento y SEO» compara los últimos días completos con los anteriores y dice qué triunfa, qué sube, qué cae, de dónde llegan los lectores, las cifras de cada buscador conectado y qué conviene hacer. Lo que no se sabe se dice, nunca se rellena.

#### Escenario: una noticia que envejece
- DADO una noticia de hace más de tres días que se lee menos que la semana anterior
- CUANDO se abre el panel
- ENTONCES la caída se cuenta como normal y no se propone tocarla

### Requisito: repaso diario
Una vez al día se leen los buscadores, se corrigen solos títulos y descripciones para buscadores y enlaces entre piezas, dentro de los topes de `seo.rendimiento`, y las piezas parecidas pasan a enlazar a las que funcionan. Queda un informe con cada arreglo y su motivo, y cada uno se puede deshacer o editar. Nunca se toca el texto, el titular ni la firma, ni las columnas de opinión, ni la portada.

#### Escenario: lo que una persona ha corregido
- DADO un arreglo que el editor jefe deshizo o editó
- CUANDO pasa el repaso cualquier otro día
- ENTONCES ese campo de esa pieza no se vuelve a tocar

### Requisito: informe semanal por correo
Los miércoles por la tarde sale un correo, una vez, con lo que triunfa, sube y cae, lo arreglado y un enlace para intervenir en cada cosa. Los destinatarios se cambian en el panel y viven en la base privada. «Mandármelo ahora» lo envía en el momento.
