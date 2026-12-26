# Diseño

- **Dos fuentes, una lista.** `data/agenda/` (`kind: plazo`) y `IQ.paquete(bd)["concursos"]`. Ninguna IA: modo, grupo y limpieza del título son reglas fijas de `verticals/movilidad.json → licitaciones_abiertas`. El orden es `src/orden.py`; a igualdad, cierre más próximo y después mayor importe.
- **Repetidas.** El mismo anuncio con dos fechas: la última. El mismo concurso en nuestra agenda y en la lectura: manda el nuestro. El mismo en el diario europeo sin importe y en la plataforma española con él: se queda el segundo.
- **Enlaces** solo a dominios oficiales de la lista (`dominios_oficiales`). Sin anuncio oficial ni noticia nuestra, no sale.
- **Si falla la lectura del día no se rehace** y el paso devuelve error (avisa a la tercera). La página de ayer esconde sola lo que ya cerró.
- **El hueco del anuncio** lo pinta `m.js` como las demás cajas (seguimiento y etiqueta comunes); el desplegable de cada fila lo pinta el servidor, porque lleva la dirección de la licitación.
- **A MOVO** viajan la dirección oficial, `de=moticias` y `hueco=lista`; nada del lector.
