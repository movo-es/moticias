# Capacidad: buscador que entiende (web y agente)

Extiende `buscador-bajo-demanda` (cambio `plataforma-2027`). Código: `src/buscador.py` (agente), `src/export_search_index.py` (índice) y la lupa y el cuadro de www.moticias.com (`app/public/sitio/m.js`, apartado 14, y `app/public/sitio/buscador.js`).

## Requisito: un solo diccionario
Los sinónimos (`verticals/<vertical>.json → busqueda.sinonimos`) y la taxonomía son los mismos para el agente y para la web: ambos los leen del vertical o del índice generado a partir de él. Un término de la consulta acierta si él o cualquiera de sus equivalentes aparece en la pieza, por palabra completa con raíz común o por expresión.

#### Escenario: sinónimo
- CUANDO el lector busca «concesiones caducadas»
- ENTONCES encuentra piezas que dicen «vencidas», «prórroga» o «prolongación tácita».

## Requisito: el topónimo es un filtro
Si la consulta nombra un territorio (por su nombre o por un alias), deja de ser palabra a buscar y pasa a ser filtro de `territorios`. El lector ve «Buscas … en <territorio>».

#### Escenario: territorio sin cobertura o con cobertura floja
- CUANDO el territorio pedido no tiene ninguna pieza que trate el asunto en su cabecera
- ENTONCES el buscador añade las piezas de las comunidades vecinas que sí lo tratan y lo dice: «Poco de Asturias; sí de Cantabria (vecina)». El veredicto para el agente es `parcial`, nunca `cubierto`.

## Requisito: erratas
Un término de cinco letras o más que no aparece en ninguna pieza se sustituye por la palabra más parecida del vocabulario de cabeceras (distancia de edición ≤ 1, o ≤ 2 si tiene nueve letras o más) y se muestra «¿Quisiste decir …?». No se corrigen siglas ni términos que sí existen.

#### Escenario: nombre de empresa
- CUANDO el lector busca «Movenbus» y no hay ninguna pieza
- ENTONCES el buscador lo dice y no enseña las de otra empresa de nombre parecido.

## Requisito: índice estático
`src/export_search_index.py` genera `app/public/buscador/index.json` (taxonomía con alias y vecinos, sinónimos y una entrada por pieza con `status` publicable: id, cabecera, resumen recortado, fecha, tipo, autor, ejes, etiquetas, foto, URL, texto plano de búsqueda). Se regenera en cada edición (paso 7 ter) y lo sirve Vercel con CORS para `www.moticias.com` y caché de diez minutos. Al pasar de 2 MB se parte por años.

#### Escenario: índice inaccesible
- CUANDO el tema no puede cargar el índice
- ENTONCES el cuadro dice que solo funciona la búsqueda sencilla y ofrece abrir la nativa de Ghost; si no se puede cargar el propio buscador, la lupa abre directamente la de Ghost.

## Requisito: sin resultado, propuesta
El cuadro ofrece siempre «Proponer este tema», destacado cuando no hay resultados o son de fuera del territorio pedido (ver `temas-de-lectores`). Con la función apagada, lleva a un correo a la redacción.

## Requisito: la lupa, a la vista
Toda página de www.moticias.com con la cabecera del tema lleva un botón «Buscar en MOTICIAS»: junto al logotipo si la ventana pasa de 860 px y junto a «Suscríbete» si no. Abre un cuadro con el foco en el campo, que se cierra con Escape, con la × o pulsando fuera y devuelve el foco a la lupa. `sitio/buscador.js` y el índice no se descargan hasta pulsarla. Lo que se busca no se envía a ningún servidor ni se guarda; solo viaja lo que un suscriptor propone como tema al pulsar «Enviar».

#### Escenario: móvil
- CUANDO se abre la portada a 390 px
- ENTONCES la lupa se ve sin desplazarse y la página no se sale por el lado.

## Requisito: primero lo que trata el asunto
Una noticia con las palabras del lector en el titular va delante de la que acierta por un sinónimo o en el resumen; a igualdad, la más reciente. Si tres o más tratan todos los términos, solo se enseñan esas.
