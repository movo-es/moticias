# Fuentes de inspiración (16-12-2026)

## Por qué
Rainer, 16-12-2026: «comprueba si estás inspirándote (sin copiar tal cual) en lo que sale publicado en diariodetransporte.com, transporteprofesional.es, transporte3.com, revistaviajeros.com, el suplemento de transportes de elEconomista y las mejores publicaciones de noticias, tecnología y gestión de transporte, movilidad y logística de Europa, EE. UU. y Asia, como fuente de inspiración, detección de tendencias y aprendizaje».

Lo que había: 13 medios españoles en los sensores horarios. De los suyos, solo Transporte Profesional. Ninguna cabecera de fuera se leía de forma sistemática: Railway Gazette, FlightGlobal, Lloyd's List y otras estaban en `docs/fuentes.md`, pero solo se miraban si un WebSearch las traía.

## Qué cambia
- Sensores (cada hora, sin IA): entran Diario de Transporte, Transporte 3 y Viajeros, con el mismo trato que los demás (repaso diario de la edición).
- elEconomista no admite lecturas automáticas (403, también su RSS): entra en la lista de prensa que ayuda a encontrar, por WebSearch.
- 19 medios de referencia de Europa, EE. UU. y Asia, con `uso: tendencias` e ids `int-`: el servidor recoge sus titulares cada hora con los demás, pero no entran en el repaso diario (para no gastar el tope de la edición) ni disparan avisos de gran noticia.
- `filtro` en un medio: en los generalistas asiáticos, solo pasan los titulares de transporte, movilidad y logística.
- Nueva rutina semanal `/tendencias-semana`: lee los titulares de la semana, agrupa tendencias, explica por qué importan en España y propone de 3 a 5 temas propios a la cola del editor (rutina `tendencias`), cada uno con su fuente primaria prevista. Nunca copia ni publica: confirma el editor jefe y siguen las reglas de siempre. Informe interno en `docs/asesor/tendencias-AAAA-MM-DD.md`.
- La Voz del editor del sábado lee ese informe como inspiración.
- Sin migración.

## Qué verás tú
Los viernes, en la Cola del gestor (https://app.moticias.com/gestor/?vista=cola), entre 3 y 5 temas con la etiqueta de rutina «tendencias», listos para confirmar o descartar. Antes, en cuanto el servidor haga su próxima pasada, los titulares de los medios nuevos ya cuentan en la lectura diaria (los tres españoles).
