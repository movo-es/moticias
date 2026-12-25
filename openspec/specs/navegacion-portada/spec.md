# Capacidad: navegación y portada

El menú de hoy está en `menu-y-voz-del-editor`; aquí, lo que no está allí. Lo sirve `app/public/sitio/m.js` sobre el tema de Ghost.

## Requisito: análisis del editor jefe
La sección «Análisis» reúne los análisis con el autor de cada uno. Nunca lleva cajas patrocinadas ni publicidad dentro del texto.

## Requisito: móvil visual
En el móvil la portada empieza por la apertura (foto, titular, fecha) y nada se sale del ancho de la pantalla a 390 px.

## Requisito: fichas de pieza
Una foto no se repite en la misma página. Una pieza con cajas lleva la marca de patrocinio visible.

## Requisito: la pieza se lee sin esfuerzo (22-12-2026)
Los párrafos van separados, las migas dicen la sección y el titular de la apertura se lee sobre cualquier foto, también en el móvil.

## Requisito: la etiqueta de lo patrocinado se lee siempre (22-12-2026)
#### Escenario: caja sobre fondo oscuro
- CUANDO una caja de publicidad lleva colores propios
- ENTONCES «Contenido patrocinado» o «Publicidad» se lee sobre ese fondo.

## Requisito: suscribirse y seguir leyendo sin llegar al pie (25-12-2026)
La portada dice en un titular qué es MOTICIAS y ofrece la suscripción tras el mapa. Cada pieza la ofrece a mitad del texto si es larga, o al final, con el enlace a privacidad, y termina con «Sigue leyendo»: tres piezas del mismo medio de transporte.

#### Escenario: portada en el móvil
- CUANDO el mapa de la semana tiene más de ocho piezas
- ENTONCES su lista enseña seis y un botón con cuántas hay en total
