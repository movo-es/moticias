-- =====================================================================
-- MOTICIAS · 029 · REMITENTE POR CLIENTE (cambio `remitente-por-cliente`, 28-12-2026)
--
-- · prensa_envios: de qué nombre y dirección sale el envío de un cliente y de qué nota viene. Vacío = sale de MOTICIAS.
-- Solo añade columnas. SE PUEDE APLICAR DOS VECES.
-- =====================================================================
alter table prensa_envios add column if not exists remite_nombre text check (remite_nombre is null or length(remite_nombre) between 2 and 120);
alter table prensa_envios add column if not exists remite_correo text check (remite_correo is null or (remite_correo = lower(remite_correo) and length(remite_correo) <= 200 and remite_correo ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'));
alter table prensa_envios add column if not exists nota_id text references prensa_notas(id);
create index if not exists prensa_envios_remite on prensa_envios (remite_correo) where remite_correo is not null;
