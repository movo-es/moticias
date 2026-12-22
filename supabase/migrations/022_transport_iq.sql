-- MOTICIAS · 022 · Transport IQ, sección «Suscriptores» (cambio transport-iq-suscriptores, 22-12-2026; petición de Rainer).
-- Todo pasa por el servidor (api/iq.py) con la llave del gestor; el navegador no habla nunca con estas tablas.
-- Se puede aplicar dos veces. No borra ni cambia nada de lo que ya hay.

-- 1. El paquete del día que manda la biblioteca de Conocimiento: una sola fila, la última lectura buena.
create table if not exists iq_paquete (
  id        smallint primary key default 1 check (id = 1),
  dia       date not null,
  generado  timestamptz,
  commit    text,
  paquete   jsonb not null,
  recibido  timestamptz not null default now()
);

-- 2. Quién se ha suscrito. Datos de la persona y de su empresa, los que pide el formulario y ninguno más.
create table if not exists iq_suscriptores (
  id                uuid primary key default gen_random_uuid(),
  creado_at         timestamptz not null default now(),
  estado            text not null default 'pendiente' check (estado in ('pendiente','activo','baja')),
  nombre            text,
  correo            text,
  telefono          text,
  cargo             text,
  funcion           text,
  empresa           text,
  nif               text,
  web               text,
  tipo_empresa      text not null check (tipo_empresa in ('operador','administracion','proveedor','fabricante','comprador','consultoria','otro')),
  plantilla         text,
  flota             text,
  provincia         text,
  segmentos         text[] not null default '{}',
  intereses         text[] not null default '{}',
  sal               text,
  huella            text,
  version           integer not null default 1,
  enlace_at         timestamptz,
  fallos            smallint not null default 0,
  bloqueado_hasta   timestamptz,
  verificado_at     timestamptz,
  ultima_entrada_at timestamptz,
  baja_at           timestamptz,
  purgado_at        timestamptz,
  origen            text
);
create unique index if not exists iq_suscriptores_correo on iq_suscriptores (lower(correo)) where correo is not null;
create index if not exists iq_suscriptores_estado on iq_suscriptores (estado, creado_at desc);

-- 3. Qué aceptó cada persona, con el texto exacto que leyó. Solo se añade.
create table if not exists iq_permisos (
  id          bigint generated always as identity primary key,
  suscriptor  uuid not null references iq_suscriptores(id),
  permiso     text not null check (permiso in ('condiciones','novedades')),
  dado        boolean not null,
  texto       text not null,
  version     text not null,
  creado_at   timestamptz not null default now()
);

-- 4. Qué se usa. Solo se añade: qué pestaña, qué indicador, qué concurso. Nunca lo que alguien escribe en la calculadora.
create table if not exists iq_eventos (
  id          bigint generated always as identity primary key,
  suscriptor  uuid references iq_suscriptores(id),
  tipo        text not null check (tipo in ('alta','verificacion','entrada','vista','indicador','concurso','norma','modelo','informe','filtro','deseo','baja')),
  objeto      text,
  creado_at   timestamptz not null default now()
);
create index if not exists iq_eventos_fecha on iq_eventos (creado_at desc);
create index if not exists iq_eventos_suscriptor on iq_eventos (suscriptor, creado_at desc);

-- 5. «Me gustaría encontrar aquí…»: cada deseo es un posible proyecto de mejora, que aprueba Rainer.
create table if not exists iq_deseos (
  id           bigint generated always as identity primary key,
  suscriptor   uuid references iq_suscriptores(id),
  tipo_empresa text,
  texto        text not null,
  estado       text not null default 'nuevo' check (estado in ('nuevo','en_estudio','propuesto','aprobado','hecho','descartado')),
  valoracion   text,
  creado_at    timestamptz not null default now(),
  revisado_at  timestamptz
);
create index if not exists iq_deseos_estado on iq_deseos (estado, creado_at desc);

do $$
declare t text;
begin
  foreach t in array array['iq_paquete','iq_suscriptores','iq_permisos','iq_eventos','iq_deseos'] loop
    execute format('alter table %I enable row level security', t);
    execute format('revoke all on %I from public, anon, authenticated', t);
    execute format('drop policy if exists gestor on %I', t);
    execute format('create policy gestor on %I for all to anon using (privado.gestor_ok()) with check (privado.gestor_ok())', t);
  end loop;
end $$;
grant select, insert, update on iq_paquete, iq_suscriptores, iq_deseos to anon;
grant select, insert on iq_permisos, iq_eventos to anon;   -- de solo añadir
grant usage on all sequences in schema public to anon;

-- 6. Lo que caduca solo, cada noche: el alta que nadie confirmó en 30 días y quien se dio de baja hace más de 30 días
--    se quedan sin datos de persona ni de empresa (la fila y las cifras siguen).
select cron.unschedule('iq-purga') where exists (select 1 from cron.job where jobname = 'iq-purga');
select cron.schedule('iq-purga', '45 3 * * *',
  $$update public.iq_suscriptores
       set nombre = null, correo = null, telefono = null, cargo = null, empresa = null, nif = null, web = null,
           sal = null, huella = null, estado = 'baja', purgado_at = now(), baja_at = coalesce(baja_at, now()), version = version + 1
     where purgado_at is null
       and ((estado = 'pendiente' and creado_at < now() - interval '30 days')
         or (estado = 'baja' and baja_at < now() - interval '30 days'))$$);
