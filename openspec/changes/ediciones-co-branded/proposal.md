# Propuesta: ediciones co-branded (y la primera, Moticias Feriabus)

## Por qué
Rainer quiere ofrecer a socios y clientes del sector una edición especial de MOTICIAS con su marca al lado, como promoción. La primera es para Feriabus (feria de autobuses y servicios afines, Málaga, 25 y 26 de febrero de 2027; organizan APETAM y FEDINTRA), gratis (decisión de Rainer, 05-12-2026). Después vendrá la de APETAM, sobre la misma pieza.

## Qué cambia
- Una pieza común, `ediciones_especiales` en el vertical, que describe cada edición: socio, evento, filtro de piezas, intereses, cesión de datos, banner y cobertura mínima. Nada específico del socio va en el código.
- Página propia en Ghost, `moticias.com/<slug>/` (la primera, `/feriabus2027/`), generada en el servidor con las piezas que pasan el filtro, cabecera con las dos marcas, ficha del evento, formulario de suscripción, preguntas frecuentes, nota de independencia y datos estructurados. Se rehace sola en el cron `ghost_al_dia` cuando cambia su huella y sigue viva después del evento como filtro del sector.
- Menú «Noticias Feriabus» en moticias.com hasta el último día de la feria.
- Banners en negativo con el logo integrado, al 50 % Movenbus y 50 % Feriabus («reparto»); los de Feriabus llevan a la edición especial.
- Suscripciones: van a los miembros de Ghost con marca de procedencia e intereses, y a la tabla privada `ediciones_altas` (migración 018). La base descargable del socio solo incluye a quien marcó la cesión, sigue confirmado en Ghost y no se dio de baja. La casilla de cesión nace apagada hasta que Rainer apruebe el texto legal.
- La edición diaria publica al menos una pieza del sector de cada edición activa, con las reglas de siempre (fuente primaria, sin trato aparte al socio).
- Instrucciones para la web del socio (`docs/clientes/feriabus/instrucciones-web.md`).

## Qué no cambia
La firma, la aprobación, los tipos de contenido y las reglas de publicidad (tope de huecos, etiqueta visible, `rel="sponsored"`).

## Qué verás tú
- Tras la fusión y la siguiente pasada del cron: https://www.moticias.com/feriabus2027/ y el botón «Noticias Feriabus» en el menú de https://www.moticias.com.
- Los banners negros de Movenbus y Feriabus en portada y artículos.
- La base del socio, en CSV: https://app.moticias.com/api/gestor?a=edicion_exportar&edicion=feriabus2027 (con tu sesión del gestor).
