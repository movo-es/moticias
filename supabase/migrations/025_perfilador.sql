-- =====================================================================
-- MOTICIAS · 025 · PERFILADOR DE OPORTUNIDADES (cambio `perfilador-de-oportunidades`, 28-12-2026)
--
-- · Tres datos de la empresa que faltaban para saber si un concurso es para ella: en qué otras provincias trabaja, si tiene
--   vehículos adaptados y si va en UTE. Vacío quiere decir «no lo ha dicho», que no es lo mismo que «no».
-- · iq_avisos: de qué se ha avisado ya a cada suscriptor, para no repetirlo. Solo la dirección del anuncio y a quién. De solo añadir.
-- Mismos permisos que la 022. SE PUEDE APLICAR DOS VECES.
-- =====================================================================
alter table iq_suscriptores add column if not exists trabaja_en text[] not null default '{}';
alter table iq_suscriptores add column if not exists adaptados boolean;
alter table iq_suscriptores add column if not exists ute boolean;

create table if not exists iq_avisos (
  id          bigint generated always as identity primary key,
  suscriptor  uuid not null references iq_suscriptores(id),
  url         text not null check (length(url) between 1 and 600),
  creado_at   timestamptz not null default now(),
  unique (suscriptor, url)
);
alter table iq_avisos enable row level security;
revoke all on iq_avisos from public, anon, authenticated;
drop policy if exists gestor on iq_avisos;
create policy gestor on iq_avisos for all to anon using (privado.gestor_ok()) with check (privado.gestor_ok());
grant select, insert on iq_avisos to anon;
grant usage on sequence iq_avisos_id_seq to anon;
