-- =====================================================================
-- MOTICIAS · 018 · Ediciones especiales co-branded (cambio `ediciones-co-branded`, decisión de Rainer del 5-12-2026)
-- · ediciones_altas: cada envío del formulario de suscripción de una edición especial (moticias.com/<slug>/): a qué
--   edición, correo, nombre y empresa si los dio, intereses marcados y, aparte, si consintió que entreguemos sus datos al
--   socio de la edición (a quién, para qué y con qué versión del texto). Es la PRUEBA del consentimiento: no se corrige ni se
--   borra a mano; un cambio de opinión es una fila nueva y manda la última de cada correo.
-- · La suscripción a MOTICIAS la confirma Ghost (enlace por correo); la exportación para el socio solo saca a quien confirmó
--   en Ghost y mantiene hoy la etiqueta cesion:<slug>.
-- · Conservación: 36 meses; después se vacían los datos personales y la fila queda (cifras), como en la 013.
-- Misma regla de la 003/004/013: solo el gestor, con su llave; nadie del sitio lee la tabla. SE PUEDE APLICAR DOS VECES.
-- =====================================================================

create table if not exists ediciones_altas (
  id             bigint generated always as identity primary key,
  edicion        text not null check (edicion ~ '^[a-z0-9][a-z0-9-]{2,40}$'),
  email          text check (email is null or length(email) <= 200),
  nombre         text check (nombre is null or length(nombre) <= 120),
  empresa        text check (empresa is null or length(empresa) <= 160),
  intereses      text[] not null default '{}',
  cesion         boolean not null default false,          -- consintió entregar sus datos al socio de la edición
  destinatario   text check (destinatario is null or length(destinatario) <= 300),
  finalidad      text check (finalidad is null or length(finalidad) <= 300),
  texto_version  text check (texto_version is null or length(texto_version) <= 40),
  pagina         text check (pagina is null or length(pagina) <= 200),
  procedencia    text check (procedencia is null or length(procedencia) <= 80),
  dispositivo    text check (dispositivo is null or length(dispositivo) <= 20),
  purgado_at     timestamptz,
  creado_at      timestamptz not null default now(),
  check (cesion = false or (destinatario is not null and finalidad is not null and texto_version is not null))
);
create index if not exists ediciones_altas_edicion on ediciones_altas (edicion, creado_at desc);
create index if not exists ediciones_altas_email on ediciones_altas (lower(email), creado_at desc);

alter table ediciones_altas enable row level security;
revoke all on ediciones_altas from public, anon, authenticated;
drop policy if exists gestor on ediciones_altas;
create policy gestor on ediciones_altas for all to anon using (privado.gestor_ok()) with check (privado.gestor_ok());
grant select, insert on ediciones_altas to anon;   -- sin update ni delete: la prueba no se toca (la purga es del trabajo programado)
grant usage on all sequences in schema public to anon;

-- Purga a los 36 meses: vacía los datos personales y deja la fila (edición, intereses, si hubo cesión, versión y fecha).
select cron.unschedule('ediciones-altas-purga-36-meses') where exists (select 1 from cron.job where jobname = 'ediciones-altas-purga-36-meses');
select cron.schedule('ediciones-altas-purga-36-meses', '35 3 * * *',
  $$update public.ediciones_altas set email = null, nombre = null, empresa = null, purgado_at = now()
    where purgado_at is null and creado_at < now() - interval '36 months'$$);
