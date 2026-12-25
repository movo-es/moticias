# Más visitas: la web, preparada para que la encuentren, la compartan y se suscriban

Petición de Rainer, 25-12-2026: «Intenta conseguir aumentar notablemente visitas a la web». Aprobado por él ese día: título e imagen de la portada, mapa de noticias para Google y guías de las normas que ya se buscan («Adelante. Arregla todo eso. Tienes los permisos»).

## Por qué
Medido el 24 y 25-12-2026: 19 lecturas en el primer día contado, 12 de Google. La portada se titulaba solo «Moticias», se compartía con la imagen de muestra de Ghost y no había mapa de noticias. De 1.138 páginas de etiqueta, 782 tenían una sola pieza. En el móvil la portada medía más de 30.000 píxeles, 20.000 de ellos en la lista del mapa, y el formulario de suscripción estaba al final. Ninguna pieza se podía compartir con un botón y «Sigue leyendo» no salía nunca.

## Qué cambia
- El tema de Ghost vive en `ghost/theme/` y se publica solo al cambiar, con vuelta atrás automática.
- Portada: título, descripción, imagen para compartir y datos estructurados propios; un titular que dice qué es MOTICIAS.
- Páginas de etiqueta con menos de tres piezas, fuera de buscadores hasta que las tengan.
- Mapa de noticias de los dos últimos días en `app.moticias.com/noticias.xml`, declarado en `robots.txt`.
- En cada pieza: compartir por WhatsApp, LinkedIn, correo o copiando el enlace; suscripción a mitad del texto; y «Sigue leyendo» con tres piezas.
- En el móvil, la lista del mapa enseña seis piezas y un botón para el resto.
- Las fotos nuevas se piden a 1280 px o al ancho del original.

No cambia el texto, la firma ni las fuentes de ninguna pieza.

## Qué verás tú
https://www.moticias.com desde el móvil: el titular bajo la fecha, la suscripción tras el mapa y, en cualquier noticia, los botones para compartir.
