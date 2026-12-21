# Capacidad: fotos

## Requisito: licencia y crédito
Cada pieza lleva una foto con licencia libre (CC BY, CC BY-SA, CC0, dominio público) y crédito visible (`image.credit`, `license`, `source`), o `image: null` si no existe ninguna pertinente.

## Requisito: pertinencia
La foto muestra el sujeto concreto de la pieza (el tren, el buque de esa naviera, la estación, la sede), ≥ 1000 px de ancho, sin rostros reconocibles, sin menores, sin fotos de prensa ni de agencias. Se mira antes de elegir.

## Requisito: no repetir
Una misma foto no aparece dos veces en la misma página del portal; si coincide, el portal usa una ilustración de sección.

## Requisito: almacenamiento
Se redimensiona a 1600 px (JPEG 82), se sube al artefacto (`/_blob/<assetId>`) y se guarda copia en `portal/img/b-<assetId>.jpg` con su crédito en `portal/img/credits.json`.

### Requisito: una pieza sin foto no se queda parada (22-12-2026)
Cada pasada de la redacción horaria empieza por las piezas escritas que esperan imagen (`python3 -I src/fotos.py esperando`), busca foto libre del sujeto concreto y, si la hay, la publica. Sin foto no se publica.

#### Escenario: noticia escrita sin imagen
- DADO una pieza verificada con el estado de espera y sin foto
- CUANDO pasa la redacción horaria
- ENTONCES se buscan candidatas en Wikimedia Commons y en la fototeca propia, se mira la elegida, se guarda con autor, licencia y origen, y la pieza sale; si no hay ninguna buena, sigue esperando y el gestor dice «Le falta la foto»
