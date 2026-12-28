-- =====================================================================
-- MOTICIAS · 026 · ADJUDICACIONES VALORADAS (cambio `adjudicaciones-valoradas`, 28-12-2026)
--
-- · iq_valoraciones: «Qué enseña este concurso», la valoración de cada adjudicación o recurso resuelto. Es contenido de la
--   suscripción y por eso NO va en el repositorio, que es público: aquí, y solo sale por api/iq.py a quien tiene sesión.
--   Sin nombres de empresas ni de personas (lo comprueba src/adjudicaciones.py antes de guardar).
--   La parte pública de cada caso (órgano, objeto, resultado, adjudicatario e importe del anuncio oficial) está en data/adjudicaciones/.
-- Mismos permisos que la 022. SE PUEDE APLICAR DOS VECES.
-- =====================================================================
create table if not exists iq_valoraciones (
  caso        text primary key check (caso ~ '^[a-z0-9][a-z0-9-]{2,119}$'),
  cuerpo      jsonb not null,
  creado_at   timestamptz not null default now(),
  revisado_at timestamptz
);
alter table iq_valoraciones enable row level security;
revoke all on iq_valoraciones from public, anon, authenticated;
drop policy if exists gestor on iq_valoraciones;
create policy gestor on iq_valoraciones for all to anon using (privado.gestor_ok()) with check (privado.gestor_ok());
grant select, insert, update on iq_valoraciones to anon;
