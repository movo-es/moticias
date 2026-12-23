## ADDED Requirements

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
