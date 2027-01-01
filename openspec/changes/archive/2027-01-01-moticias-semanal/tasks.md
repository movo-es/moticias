# Tareas

- [x] Nombre, ISSN y datos del editor en `verticals → revista.semanal`. Comprobado: `tests/test_semanal.py`.
- [x] Cabecera: portada, lomo, título del PDF y del EPUB y mancheta. Comprobado: número de la semana 53 rehecho, 24 páginas, cero avisos; portada y sumario mirados como imagen; EPUBCheck sin errores.
- [x] Página `/semanal/` (`src/ghost_semanal.py`) y paso `semanal` del cron `ghost_al_dia`. Comprobado: vista previa en `work/semanal/` y pruebas.
- [x] Primer número público: semana 53 de 2026, en `app/public/semanal/` y `data/semanal/numeros.json`.
- [x] Spec, `revista/README.md`, orden `/revista` y `CLAUDE.md`.

Queda en `docs/PENDIENTE.md`: mirar la página ya publicada, pedir el ISSN y, cuando llegue, escribirlo en `revista.semanal.issn`; enlace a «Semanal» en el menú de la web.
