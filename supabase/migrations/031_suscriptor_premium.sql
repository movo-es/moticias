-- =====================================================================
-- MOTICIAS · 031 · SUSCRIPTOR PREMIUM DE TRANSPORT IQ (cambio `suscriptor-premium`, 30-12-2026)
--
-- · iq_suscriptores.premium: vacío = suscriptor normal. Con valor, recibe cada oportunidad con su valoración y su propuesta de
--   cómo ir. `perfil` (opcional) es su perfil hecho a medida, para quien no es operador ni consultora. Lo pone el equipo; nunca
--   el alta ni la pantalla del suscriptor.
-- Solo añade una columna. SE PUEDE APLICAR DOS VECES.
-- =====================================================================
alter table iq_suscriptores add column if not exists premium jsonb check (premium is null or jsonb_typeof(premium) = 'object');
