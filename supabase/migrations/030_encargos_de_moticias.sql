-- =====================================================================
-- MOTICIAS · 030 · ENCARGOS DE MOTICIAS (cambio `encargos-de-moticias`, 28-12-2026)
--
-- · prensa_envios.encargo: quién encarga el envío y sus datos para el pie. Vacío = no es un encargo.
-- · prensa_envios.responder_a: el correo que indica el cliente para las respuestas. Vacío = el buzón general.
-- Solo añade columnas. SE PUEDE APLICAR DOS VECES.
-- =====================================================================
alter table prensa_envios add column if not exists encargo jsonb check (encargo is null or (jsonb_typeof(encargo) = 'object' and length(coalesce(encargo->>'nombre', '')) between 2 and 120 and length(coalesce(encargo->>'datos', '')) between 5 and 300));
alter table prensa_envios add column if not exists responder_a text check (responder_a is null or (length(responder_a) <= 200 and responder_a ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'));
