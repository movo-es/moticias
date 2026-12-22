# Cambio: seo-que-llega-a-la-web

Fecha: 22 de diciembre de 2026. Origen: auditoría de MOTICIAS.

**Qué fallaba.** El SEO de los lunes deja títulos y descripciones para buscadores en `data/articles/`, pero nada los subía a moticias.com: 61 piezas publicadas llevaban semanas con los antiguos en la web (comprobado comparando el repositorio con Ghost).

**Qué cambia.** El repaso de formato del cron `ghost_al_dia` compara también esa ficha y republica las que no coinciden, sin tocar el texto, el estado ni la portada. Se descarta apuntar cada pieza a mano en `gestor_registro`: depende de que cada tarea se acuerde y esa vía sí repone el destacado que tenga la pieza en `data/`.

**Qué verás tú.** En Google y al compartir, el título corto. Por ejemplo, https://www.moticias.com/el-topo-ya-cruza-donostia-bajo-tierra-4-2-kilometros-y-tres-ef54/ en la pestaña del navegador: «El Topo cruza Donostia bajo tierra: tres estaciones nuevas».
