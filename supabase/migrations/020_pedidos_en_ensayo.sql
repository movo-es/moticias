-- =====================================================================
-- MOTICIAS · 020 · PEDIDOS EN ENSAYO DE OTROS SISTEMAS (cambio `pedidos-de-amarantia`, 22-12-2026)
--
-- Notas que otro sistema del grupo (hoy, solo Amarantia) deposita por api/amarantia.py para que el asesor las valore y se
-- cuenten los destinatarios posibles. Van en su propia tabla, NO en prensa_notas, a propósito: ninguna rutina de
-- publicación ni de difusión lee esta tabla, así que una nota de ensayo no puede publicarse ni enviarse por descuido.
-- No crea cuentas ni personas en el CRM. No guarda el contacto de prensa de la nota (no hace falta para el ensayo).
-- Mismos permisos que la 003/005/007: solo el gestor con su llave; nadie borra. SE PUEDE APLICAR DOS VECES.
-- =====================================================================
create table if not exists prensa_pedidos_ensayo (
  id               text primary key check (id ~ '^pe-[a-f0-9]{24}$'),
  origen           text not null check (origen in ('amarantia')),
  referencia       text not null check (length(referencia) between 1 and 80),
  clave_repeticion text not null check (length(clave_repeticion) between 8 and 128),
  huella           text not null check (huella ~ '^[a-f0-9]{64}$'),              -- del cuerpo recibido: misma clave con otro cuerpo = 409
  modo             text not null default 'ensayo' check (modo = 'ensayo'),
  organizacion     text not null check (length(btrim(organizacion)) between 1 and 200),
  web              text check (web is null or length(web) <= 300),
  ficticio         boolean not null default false,
  titulo           text not null check (length(btrim(titulo)) between 3 and 300),
  nota             jsonb not null default '{}'::jsonb,                            -- {subtitulo, cuerpo}
  objetivo         text not null default 'noticia' check (objetivo in ('noticia', 'lanzamiento', 'marca', 'venta')),
  alcance          text not null check (alcance in ('publicacion', 'difusion', 'difusion_amplia')),
  asesor           jsonb not null default '{}'::jsonb,
  recomendacion    jsonb not null default '{}'::jsonb,
  estado           text not null default 'registrada' check (estado in ('registrada', 'retirada')),
  motivo           text check (motivo is null or length(motivo) <= 500),
  recibido_at      timestamptz not null default now(),
  retirado_at      timestamptz,
  unique (origen, clave_repeticion)
);
create index if not exists prensa_pedidos_ensayo_recientes on prensa_pedidos_ensayo (recibido_at desc);

alter table prensa_pedidos_ensayo enable row level security;
revoke all on prensa_pedidos_ensayo from public, anon, authenticated, service_role;
drop policy if exists gestor on prensa_pedidos_ensayo;
create policy gestor on prensa_pedidos_ensayo for all to anon using (privado.gestor_ok()) with check (privado.gestor_ok());
grant select, insert, update on prensa_pedidos_ensayo to anon;
