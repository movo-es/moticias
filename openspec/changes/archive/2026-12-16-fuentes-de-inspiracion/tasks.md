# Tareas · fuentes-de-inspiracion

- [x] 1. Comprobar qué medios se seguían (13 españoles; de los pedidos, solo Transporte Profesional). Verificado leyendo `verticals/movilidad.json` y `docs/fuentes.md`.
- [x] 2. Probar los RSS de los medios pedidos y de unas 40 cabeceras de Europa, EE. UU. y Asia con la lectura del servidor (`python3 -I src/sensores_titulares.py probar`): 3 españoles y 19 de fuera dan titulares.
- [x] 3. Alta en `sensores.medios` (españoles, y de fuera con `uso: tendencias`), `filtro` en `src/sensores_titulares.py` y sin avisos de gran noticia para los de tendencias. Prueba: `tests/test_sensores.py`.
- [x] 4. Edición diaria: excluye los `int-` del repaso; añade los tres españoles a la lista de respaldo y elEconomista a la prensa que ayuda a encontrar (`docs/tarea-edicion-diaria.md`).
- [x] 5. Rutina `/tendencias-semana` y lectura del informe en La Voz del editor.
- [x] 6. `docs/fuentes.md`, `CLAUDE.md` y `docs/PENDIENTE.md` al día.
