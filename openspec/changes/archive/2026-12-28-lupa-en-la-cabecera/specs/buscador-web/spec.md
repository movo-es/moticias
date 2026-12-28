# Cambios en buscador-web

## ADDED

## Requisito: la lupa, a la vista
Toda página de www.moticias.com con la cabecera del tema lleva un botón «Buscar en MOTICIAS»: junto al logotipo si la ventana pasa de 860 px y junto a «Suscríbete» si no. Abre un cuadro con el foco en el campo, que se cierra con Escape, con la × o pulsando fuera y devuelve el foco a la lupa. `sitio/buscador.js` y el índice no se descargan hasta pulsarla. Lo que escribe el lector no se envía a ningún servidor ni se guarda.

#### Escenario: móvil
- CUANDO se abre la portada a 390 px
- ENTONCES la lupa se ve sin desplazarse y la página no se sale por el lado.

## Requisito: primero lo que trata el asunto
Una noticia con las palabras del lector en el titular va delante de la que acierta por un sinónimo o en el resumen; a igualdad, la más reciente. Si tres o más tratan todos los términos, solo se enseñan esas.

## MODIFIED

## Requisito: un solo diccionario
El texto no cambia. Escenario «sinónimo»: CUANDO el lector busca «concesiones caducadas», ENTONCES encuentra piezas que dicen «vencidas», «prórroga» o «prolongación tácita». (Ya no se fija qué pieza sale la primera: cambia con lo que se publica.)

## Requisito: erratas
Un término de cinco letras o más que no aparece en ninguna pieza se sustituye por la palabra más parecida del vocabulario de cabeceras (distancia de edición ≤ 1, o ≤ 2 si tiene nueve letras o más) y se muestra «¿Quisiste decir …?». No se corrigen siglas ni términos que sí existen.

#### Escenario: nombre de empresa
- CUANDO el lector busca «Movenbus» y no hay ninguna pieza
- ENTONCES el buscador lo dice y no enseña las de otra empresa de nombre parecido.

## Requisito: índice estático — escenario «índice inaccesible»
- CUANDO no se puede cargar el índice
- ENTONCES el cuadro dice que solo funciona la búsqueda sencilla y ofrece abrir la nativa de Ghost; si no se puede cargar el propio buscador, la lupa abre directamente la de Ghost.

## Requisito: sin resultado, propuesta
Cuando una búsqueda devuelve cero piezas, o solo piezas de fuera del territorio pedido, el cuadro ofrece «Proponer este tema», que abre un correo a la redacción con la consulta ya escrita. No promete que se escriba. Sustituye a «Pídela: la investigamos y la escribimos» mientras no exista el formulario de pieza bajo demanda.
