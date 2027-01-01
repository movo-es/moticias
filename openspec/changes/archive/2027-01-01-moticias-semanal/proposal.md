# moticias-semanal

**Por qué.** Rainer, 1-1-2027, al dar nombre propio al semanario de Doble Página para pedir su ISSN: «Haz lo mismo para MOTICIAS SEMANAL». Un ISSN corresponde a un título: la web diaria y el semanario son dos publicaciones y cada una pide el suyo. Para pedirlo en línea hace falta un título fijo en la cabecera, una dirección donde se publica, los datos del editor a la vista y un primer número publicado.

**Qué cambia.**
- El semanario se llama «MOTICIAS Semanal»: en la portada (la palabra «Semanal» bajo el logotipo), en el lomo, en el título del PDF y del EPUB y en la mancheta, que ahora da el ISSN («en trámite» hasta que llegue), el editor con su dirección y la dirección de la página.
- Página propia, separada del diario: `moticias.com/semanal/`, con los números para descargar en PDF y EPUB y los datos de la publicación.
- Primer número público: el de la semana 53 de 2026 (28-12-2026), que deja de llevar la marca «prueba». Su nota sigue diciendo que la selección, los titulares cortos y los gráficos se han hecho con IA, sin revisión previa de una persona.
- Todo se cambia en un sitio: `verticals/movilidad.json → revista.semanal` (título, ISSN, `activa`).

**Se descarta** llamarlo «Revista MOTICIAS»: no lo distingue de los informes y no es lo que pidió. Se descarta subir los PDF a Ghost: el cron no lleva los ficheros; se sirven en `app.moticias.com/semanal/` y la página de moticias.com los enlaza.

**Qué verás tú.** https://www.moticias.com/semanal/ (la publica el cron `ghost_al_dia` en su pasada siguiente, de 7 a 20 h) y el PDF en https://app.moticias.com/semanal/moticias-semanal-2026-s53.pdf
