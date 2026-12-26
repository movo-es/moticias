## ADDED Requirements

## Requisito: el número del diario es el de la web
El diario, en PDF y en EPUB, lleva el número de la edición de moticias.com de ese día (`number` en `data/editions/`): en la cabecera o la portada, en el título del documento y en el pie. La semanal tiene su propia cuenta (n.º 1, n.º 2…).
#### Escenario: del viernes al lunes
- CUANDO entre dos diarios ha habido ediciones de la web sin diario (fines de semana y festivos)
- ENTONCES el número salta, porque sigue al de la web.
#### Escenario: edición sin número
- CUANDO la edición del día no tiene número
- ENTONCES no hay diario y lo dice.

## Requisito: siempre «Más información en moticias.com»
Va, con enlace, al pie de cada página del diario y de la semanal que lleva pie, y al final de cada capítulo del EPUB; en las piezas del EPUB lleva a la propia pieza.
