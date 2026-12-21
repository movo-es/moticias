## AÑADIDO

### Requisito: lo que consta como publicado está en la web (22-12-2026)
El cron `web_reintentos` comprueba en la web, unas pocas por pasada, las piezas y las cajas de contenido patrocinado que constan como publicadas. Lo que falta se vuelve a subir, y lo que ya está se apunta.

#### Escenario: pieza que consta y no existe en la web
- DADO una pieza con estado «publicado» y fecha pasada cuya dirección da «no existe»
- CUANDO pasa el cron
- ENTONCES se pone en la lista de subidas y sale en la misma pasada o en la siguiente
