# Capacidad: fotos

## Requisito: licencia y crédito
Toda foto tiene licencia libre (CC BY, CC BY-SA, CC0, dominio público) y crédito visible (`image.credit`, `license`, `source`). La pieza sin foto lleva `image: null`.

## Requisito: pertinencia
La foto muestra el sujeto concreto de la pieza (el tren, el buque de esa naviera, la estación, la sede), ≥ 1000 px de ancho, sin rostros reconocibles, sin menores, sin fotos de prensa ni de agencias. Se mira antes de elegir.

## Requisito: no repetir
Una misma foto no aparece dos veces en la misma página del portal; si coincide, el portal usa una ilustración de sección.

## Requisito: almacenamiento
Se redimensiona a 1600 px (JPEG 82), se sube al artefacto (`/_blob/<assetId>`) y se guarda copia en `portal/img/b-<assetId>.jpg` con su crédito en `portal/img/credits.json`.

### Requisito: una pieza sin foto no se queda parada (22-12-2026)
Cada pasada de la redacción horaria empieza por las piezas escritas que esperan imagen (`python3 -I src/fotos.py esperando`), busca foto libre del sujeto concreto y, si la hay, la publica. Las noticias menores no esperan: salen sin foto si el hecho sigue vigente.

#### Escenario: noticia principal escrita sin imagen
- DADO una pieza principal verificada con el estado de espera y sin foto
- CUANDO pasa la redacción horaria
- ENTONCES se buscan candidatas en Wikimedia Commons y en la fototeca propia, se mira la elegida, se guarda con autor, licencia y origen, y la pieza sale; si no hay ninguna buena, sigue esperando y el gestor dice «Le falta la foto»

### Requisito: la foto se reparte por importancia (23-12-2026)
Salen siempre con foto las noticias principales (importancia 4–5), las piezas de fondo, las columnas y aquellas en las que la imagen da información sobre el hecho. Una noticia menor (importancia 1–3, sin imagen que aporte) puede publicarse sin foto. Si no hay fotos para todas, se reparten antes de publicar, primero las que la necesitan.

#### Escenario: se agota el cupo de los bancos de imágenes
- DADO una edición con una apertura y tres noticias menores, y una sola foto pertinente
- CUANDO la redacción prepara la publicación
- ENTONCES la foto va a la apertura y las tres menores salen con `image: null`

#### Escenario: principal sin foto
- DADO una pieza de importancia 4 o de fondo sin foto pertinente
- CUANDO se han agotado las búsquedas
- ENTONCES queda en espera y la redacción horaria vuelve a buscarla

### Requisito: fotos con ancho bastante (25-12-2026)
La foto de Wikimedia se pide a 1280 px; si el original es menor, entero. Google solo la enseña en grande desde 1200 px.
