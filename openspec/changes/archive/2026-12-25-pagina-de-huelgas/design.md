# Diseño
- Mismo patrón que `/suscriptores/`: el HTML lo compone `src/ghost_huelgas.py`, lo sube el cron `ghost_al_dia` y solo cuando cambia su huella. La fecha de hoy entra en la huella: se rehace una vez al día.
- El estado que se guarda es lo que dice la fuente; «en marcha» y «terminada» se calculan. Descartado que «sin ratificar» pase solo a «en marcha» al llegar la fecha.
- La revisión la hace una persona o la redacción leyendo las fuentes (`/huelgas-revisar`), no un robot que copie: las listas del Ministerio solo traen aviación y ferrocarril, y las desconvocatorias salen en las webs de los sindicatos.
- Fuentes de prensa admitidas en huelgas locales sin resolución en línea; la ficha dice «Según …» y no «Resolución oficial».
- Los vigilantes de las instalaciones de El Prat (convocatoria del 21-12) no están: no se pudo comprobar si sigue viva.
