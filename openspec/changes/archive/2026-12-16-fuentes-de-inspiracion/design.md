# Diseño · fuentes-de-inspiracion

- **Dónde viven los medios.** En `verticals/movilidad.json → sensores.medios`, como los demás: configuración, no código. Los de fuera llevan `uso: tendencias`, `region` y `tema`, y su id empieza por `int-`, para que la edición los excluya con un `medio not like 'int-%'` sin tocar la base (sin migración).
- **Por qué no en el repaso diario.** La edición tiene tope de tokens y ya repasa entera la lista española (decisión del 20 y 22-11-2026). Unos 300 titulares semanales en inglés y francés la desbordarían. Una lectura semanal agrupa por tendencias, que es lo que se pidió, y cuesta una sesión de 120.000 tokens como mucho.
- **Avisos de gran noticia.** Las reglas `grandes` son de hechos españoles; un medio de tendencias nunca las dispara (`recoger`).
- **Filtro.** Expresión regular sobre el titular sin acentos y en minúsculas, con límites de palabra (que «businesses» no pase por «bus»). Solo en los generalistas (South China Morning Post, The Straits Times, The Japan Times).
- **Elección de medios.** Se probaron con la lectura del servidor el 16-12-2026; solo entran los que dan titulares. Descartados: Lloyd's List, IRJ, Politico Europe y DVZ (403), Intelligent Transport y Global Railway Review (sin RSS legible), Splash247 (rechaza la cabecera), Nikkei Asia (RSS sin titulares), Mass Transit (sin RSS). Lista en `docs/fuentes.md`.
- **Tiempo de la pasada.** Con 35 medios en serie, la pasada local tardó 45 s; la función tiene 300 s. Si crece, se paraleliza `recoger`.
- **Nada se copia.** La rutina trabaja con titulares; abre como mucho diez artículos para entender una tendencia y escribe temas con enfoque español y fuente primaria. Ningún medio se nombra en texto público (regla del 22-11-2026).
- **Dónde deja el informe.** `docs/asesor/`, que es ruta permitida del buzón del repositorio (las sesiones programadas no siempre pueden subir).
