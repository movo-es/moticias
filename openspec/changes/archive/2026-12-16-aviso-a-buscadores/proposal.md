# Aviso a buscadores (16-12-2026)

## Por qué
Rainer, 16-12-2026: «prepáralo ahora mismo», tras conectar moticias.com a Google Search Console y a Bing Webmaster. Google y Bing leen el mapa del sitio por su cuenta, pero pueden tardar horas o días. Bing acepta un aviso al momento, y de Bing tiran DuckDuckGo, Yahoo, Ecosia y la búsqueda de ChatGPT.

## Qué cambia
- `src/buscadores.py`: lee el mapa del sitio de Ghost, elige lo publicado o cambiado en las últimas 48 horas que no se ha avisado, y se lo manda a Bing por su API de envío de direcciones.
- El cron `ghost_al_dia` (cada 15 minutos, de 7 a 20) lo llama en cada pasada. Lo avisado queda en `gestor_registro` («bing_aviso») con su huella: nada se manda dos veces. Como mucho 20 por pasada y 90 al día.
- La clave, `BING_WEBMASTER_KEY`, solo en Vercel. Sin ella no hace nada.
- `verticals/movilidad.json → seo`: `bing` con los ajustes; `search_console` con la propiedad verificada el 16-12 (prefijo `https://www.moticias.com/`) y los enlaces de los pasos corregidos.
- Sin migración.

## Qué verás tú
En Bing Webmaster, https://www.bing.com/webmasters/urlsubmission?siteUrl=https://www.moticias.com/ , las piezas del día aparecen enviadas a los pocos minutos de publicarse.
