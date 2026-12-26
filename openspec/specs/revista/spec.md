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

## Requisito: la semanal abre con La voz del editor
Tras portada y sumario va la columna del editor jefe. La portada es una ilustración propia. Cada artículo lleva un QR a su pieza.

## Requisito: nada cortado
Si un texto no cabe en su página, el generador lo avisa y termina con error. Un apartado omitido se dice en la página.

## Requisito: no envía ni publica
El generador solo escribe PDF en `work/revista/`. Mientras sea prueba lo recibe solo el editor jefe, por una tarea programada; su dirección no está en el repositorio.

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
