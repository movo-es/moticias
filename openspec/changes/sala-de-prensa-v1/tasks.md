# Tareas: sala-de-prensa-v1

## Hecho el 9-11-2026
- [x] 1. Configuración `prensa` en `verticals/movilidad.json` (planes con tarifas confirmadas, visibilidad, filtro de valor, asesor, método de impacto).
- [x] 2. `src/prensa_asesor.py`: puntuación, avisos con la frase, propuestas, segunda pasada IA opcional, recomendador con la audiencia real de la base.
- [x] 3. Unión con `prensa-y-medios`: `src/prensa_valor.py` (relevancia por ejes sobre medios y periodistas, tope semanal, LinkedIn → `src/prensa.py sql`); sin lista propia.
- [x] 4. Migración `007_sala_de_prensa.sql`: `prensa_notas` y ampliación de `prensa_coberturas`.
- [x] 5. `src/prensa_difusion.py`: borrador en `prensa_envios` con motivo por destinatario, aviso a quien aprueba, resumen B2C por Ghost.
- [x] 6. Aprobación de la oficina en notas pagadas de clientes (`notas_clientes` en `src/equipo.py`, `api/gestor.py`, gestor); enlace `?envio=<n>`.
- [x] 7. `src/prensa_publicar.py` (desde-pedido, nueva, publicar, retirar, lista) y `src/prensa_impacto.py` sobre la base.
- [x] 8. `app/public/prensa/` + `api/prensa.py` (cliente al CRM, pedido a la base, confirmación, informe al día).
- [x] 9. Comandos `/prensa-difusion`, `/prensa-impacto`; `/prensa-buzon` al día. Docs en `docs/prensa/`.
- [x] 10. `src/ghost_theme.py` (descargar, buscar, reemplazar, subir) para versionar el tema y cambiar el pie.
- [x] 11. Pruebas sin base con datos ficticios (`ejemplo/`).

## Pendiente
- [x] 12. (9-11-2026, Rainer desde su sesión de Code) Aplicar en Supabase la `005_prensa_medios` (de `prensa-y-medios`) , la `006_prensa_cargar` y después la `007_sala_de_prensa`. En la base ya hay otra «005» (`005_seguimiento_y_encargos`): se aplican con su nombre tal cual.
- [ ] 13. Exportación de LinkedIn: solicitada el 9-11-2026 a las 20:57 desde el navegador de la app (archivo completo; LinkedIn avisa por correo). Al llegar: `src/prensa_valor.py linkedin` → `src/prensa.py sql`.
- [x] 14. Ghost (9-11-2026, desde la sesión de Rainer en el panel): etiqueta `notas-de-prensa` creada; boletín «Notas de prensa» creado (sin alta automática ni suscripción de los miembros existentes); página publicada https://www.moticias.com/difunde-tu-nota/ con Service + FAQPage; tema `moticias`: pie y `llms.hbs` con «Rainer Uphoff», y `home.hbs` y `llms.hbs` excluyen `tag:hash-comunicado`. Falta versionar el tema en `ghost/theme/` (`src/ghost_theme.py descargar` con la clave) y añadir las etiquetas `np-<modo>` al formulario de alta.
- [ ] 15. Brevo: dominio moticias.com autenticado (DNS en Hostinger) y remitente de `PRENSA_REMITENTE`.
- [x] 16. Vercel (proyecto `moticias-app`): `BREVO_API_KEY` puesta; la IA va por la pasarela de Vercel y no necesita clave (28-12-2026).
- [ ] 17. Tarea programada «MOTICIAS · sala de prensa» (laborables 09:3x): `/prensa-buzon`, `/prensa-difusion`, `/prensa-impacto`, en el entorno con las claves.
- [x] 18. Portada y `llms.txt` del tema excluyen `tag:hash-comunicado` (9-11-2026); las secciones filtran por etiqueta principal, que en una nota es `notas-de-prensa`.
- [ ] 19. Revisión de `docs/prensa/legal-contactos.md` por un abogado antes del primer envío a periodistas en nombre de un cliente.
