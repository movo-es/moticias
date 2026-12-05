# Capacidad: ediciones co-branded (delta ADDED)

## Requisito: cada edición es configuración
Las ediciones viven en `verticals/movilidad.json → ediciones_especiales.lista`. `src/ediciones_especiales.py validar` rechaza una edición sin socio, sin filtro, con fechas incoherentes o con la cesión activa sin destinatario, finalidad y versión.

## Requisito: página propia que sigue viva
Cada edición tiene su página en `moticias.com/<slug>/` con las dos marcas, respuesta directa de 40–60 palabras, piezas del filtro, formulario, preguntas frecuentes, nota de independencia y `CollectionPage`, `FAQPage` y `Event`. Tras el evento, la página sigue como filtro del sector.

#### Escenario: no cambia nada
- CUANDO las piezas y la fase son las mismas que en la última publicación
- ENTONCES el cron no republica la página.

## Requisito: menú con fecha de fin
El menú de moticias.com enseña la edición entre `desde` y `menu.hasta` (hora de Madrid), detrás de «La voz del editor».

## Requisito: banners repartidos y en negativo
Los anuncios con el mismo `reparto` se alternan al azar en cada hueco. Ninguna caja se enseña en la página a la que lleva.

## Requisito: suscripción con procedencia y cesión legal
El alta entra en Ghost con `origen:<slug>`, los intereses marcados y, solo si la persona marca la casilla, `cesion:<slug>`; y en `ediciones_altas` con la versión del texto aceptado.

#### Escenario: cesión apagada
- CUANDO la edición tiene `cesion.activa: false`
- ENTONCES el formulario no enseña la casilla y el servidor rechaza un alta que diga lo contrario.

#### Escenario: exportar la base del socio
- CUANDO un superadministrador o comercial exporta
- ENTONCES el CSV solo lleva correos cuya última alta tiene la cesión, que siguen en Ghost con la etiqueta de cesión, y la exportación queda registrada.

## Requisito: cobertura diaria
Mientras dure `cobertura.hasta`, la edición diaria publica al menos una pieza del filtro con las reglas de siempre; si no hay ninguna con fuente primaria, lo dice en el aviso al editor jefe.
