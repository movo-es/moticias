-- =====================================================================
-- MOTICIAS · 026 · ENVÍOS DE PRENSA A MANO, DEVUELTAS Y RESPUESTAS (cambio `envios-de-prensa-a-mano`, 28-12-2026)
--
-- · prensa_destinatarios: quitar a alguien de un borrador no lo borra; se apunta quién lo quitó y cuándo. Sigue «pendiente»
--   para que el recálculo no lo cuente como contacto.
-- · prensa_devueltas: direcciones que no existen, según Brevo. Se apartan de los envíos siguientes. Se pueden recuperar.
-- · prensa_respuestas: lo que contestan los medios al buzón de la redacción. Solo de quien está en la base de prensa o contesta
--   a un envío; de lo demás no se guarda nada.
-- · prensa_buzon: hasta qué mensaje se ha leído y si la última lectura falló.
-- Datos de personas: solo aquí, con la llave del gestor. Nadie borra. SE PUEDE APLICAR DOS VECES.
-- =====================================================================
alter table prensa_destinatarios add column if not exists quitado_at timestamptz;
alter table prensa_destinatarios add column if not exists quitado_por text;
alter table prensa_destinatarios add column if not exists anadido_por text;  -- null = lo propuso el filtro

create table if not exists prensa_devueltas (
  correo          text primary key check (correo = lower(correo) and correo ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'),
  motivo          text not null check (motivo in ('no_existe', 'no_valida')),
  detalle         text check (detalle is null or length(detalle) <= 300),
  envio_id        bigint references prensa_envios(id),
  at              timestamptz not null default now(),
  recuperada_at   timestamptz,
  recuperada_por  text
);

create table if not exists prensa_respuestas (
  id               bigint generated always as identity primary key,
  clave            text not null unique check (length(clave) between 1 and 400),
  correo           text not null check (correo = lower(correo) and length(correo) <= 200),
  nombre           text check (nombre is null or length(nombre) <= 160),
  asunto           text check (asunto is null or length(asunto) <= 300),
  extracto         text check (extracto is null or length(extracto) <= 2000),
  recibido_at      timestamptz not null,
  automatica       boolean not null default false,
  envio_id         bigint references prensa_envios(id),
  destinatario_id  bigint references prensa_destinatarios(id),
  cuenta_id        uuid references crm_cuentas(id),
  persona_id       uuid references crm_personas(id),
  atendida_at      timestamptz,
  atendida_por     text,
  at               timestamptz not null default now()
);
create index if not exists prensa_resp_cuenta on prensa_respuestas (cuenta_id, recibido_at desc);
create index if not exists prensa_resp_envio on prensa_respuestas (envio_id);

create table if not exists prensa_buzon (
  buzon       text primary key check (buzon = lower(buzon)),
  ultimo_uid  bigint not null default 0,
  leido_at    timestamptz,
  error       text check (error is null or length(error) <= 300)
);

do $$
declare t text;
begin
  foreach t in array array['prensa_devueltas', 'prensa_respuestas', 'prensa_buzon'] loop
    execute format('alter table %I enable row level security', t);
    execute format('revoke all on %I from public, anon, authenticated', t);
    execute format('drop policy if exists gestor on %I', t);
    execute format('create policy gestor on %I for all to anon using (privado.gestor_ok()) with check (privado.gestor_ok())', t);
    execute format('grant select, insert, update on %I to anon', t);
  end loop;
end $$;
grant usage on sequence prensa_respuestas_id_seq to anon;
