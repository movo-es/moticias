# Añadido a la capacidad revista

## Requisito: portada con una gran imagen a sangre
La portada de la revista semanal y la de los informes es una foto que llena la página de borde a borde, con licencia libre, autor y licencia en el crédito. Decisión de Rainer, 28-12-2026. El estilo anterior («ilustrada»: dibujo vectorial propio y carril macizo) se conserva y se recupera cambiando `verticals → revista.portada`.
#### Escenario: vuelta al estilo antiguo
- CUANDO `revista.portada` vale `ilustrada`
- ENTONCES las portadas nuevas salen con dibujo y carril, como hasta el 28-12-2026, sin tocar el código.
#### Escenario: un número ya entregado
- CUANDO se vuelve a hacer un número anterior al cambio
- ENTONCES sale con la portada ilustrada con la que se entregó.
#### Escenario: foto pequeña o sin crédito
- CUANDO la foto mide menos de 1654 × 2339 px o le falta el crédito, la descripción o la página de origen
- ENTONCES no se hace el PDF y se dice qué falta.
