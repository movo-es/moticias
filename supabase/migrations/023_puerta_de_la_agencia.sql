-- =====================================================================
-- MOTICIAS · 023 · PUERTA DE LA AGENCIA (cambio `puerta-de-la-agencia`, 23-12-2026)
--
-- · prensa_pedidos_ensayo admite también las notas de la agencia digital (origen «agencia») y titulares más cortos.
-- · agencia_peticiones: contenidos patrocinados que pide la agencia. Guarda la clave de repetición para no abrir dos
--   veces la misma oportunidad en el CRM; cuenta_id queda vacío hasta que la oportunidad está apuntada.
-- Mismos permisos que la 020: solo el gestor con su llave; nadie borra. SE PUEDE APLICAR DOS VECES.
-- =====================================================================
alter table prensa_pedidos_ensayo drop constraint if exists prensa_pedidos_ensayo_origen_check;
alter table prensa_pedidos_ensayo add constraint prensa_pedidos_ensayo_origen_check check (origen in ('amarantia', 'agencia'));
alter table prensa_pedidos_ensayo drop constraint if exists prensa_pedidos_ensayo_titulo_check;
alter table prensa_pedidos_ensayo add constraint prensa_pedidos_ensayo_titulo_check check (length(btrim(titulo)) between 1 and 300);

create table if not exists agencia_peticiones (
  id               text primary key check (id ~ '^pa-[a-f0-9]{24}$'),
  clave_repeticion text not null unique check (length(clave_repeticion) between 8 and 128),
  huella           text not null check (huella ~ '^[a-f0-9]{64}$'),
  emisor           text not null check (length(emisor) between 2 and 120),
  asunto           text not null check (length(btrim(asunto)) between 5 and 160),
  detalle          text not null check (length(btrim(detalle)) between 20 and 2000),
  cuenta_id        uuid references crm_cuentas(id),
  recibida_at      timestamptz not null default now()
);

alter table agencia_peticiones enable row level security;
revoke all on agencia_peticiones from public, anon, authenticated, service_role;
drop policy if exists gestor on agencia_peticiones;
create policy gestor on agencia_peticiones for all to anon using (privado.gestor_ok()) with check (privado.gestor_ok());
grant select, insert, update on agencia_peticiones to anon;
