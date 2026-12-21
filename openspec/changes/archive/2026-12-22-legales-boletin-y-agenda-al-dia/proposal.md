# Páginas legales, boletín diario y agenda al día

Auditoría pedida por Rainer (21-12-2026). Tres promesas de la web que no se cumplían:

- La agenda pública llevaba sin rehacerse desde el 30-11-2026: faltaba en el despliegue el mapa que necesita y el fallo no avisaba a nadie.
- La portada enlazaba a «Cómo trabajamos» y «Privacidad», que no existían.
- La web ofrecía un boletín cada mañana que nunca se había enviado.

## Qué cambia
- El mapa viaja a Vercel y un paso del cron que falla tres veces en un día avisa por correo.
- Los cuatro textos legales están reescritos con lo que MOTICIAS hace hoy y listos para publicarse solos. **Apagados** hasta el sí de Rainer.
- El boletín diario está construido. **Apagado** hasta el sí de Rainer. Mientras, la web deja de prometerlo.
- Los valores de fábrica de Ghost (redes de Ghost, botón en inglés) se corrigen.
- Se cierran siete cambios ya terminados; lo que les quedaba está en `docs/PENDIENTE.md`.

## Qué verás tú
- https://www.moticias.com/agenda/ con la fecha de la última comprobación al día.
- https://www.moticias.com/ sin enlaces que no llevan a ningún sitio.
