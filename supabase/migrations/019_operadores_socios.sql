-- 019 · Directorio de operadores socios y su uso por Movenbus (cambio OpenSpec `edicion-apetam`, 05-12-2026).
-- La 018 es de `ediciones-co-branded` (suscripciones de socio). Esta no depende de ella.
--
-- · operadores_envios: lo que llega por «Crear la ficha» (moticias.com/<socio>/socios/alta/), con los permisos tal como
--   se marcaron. Nunca publica nada: la ficha pública es un JSON de data/operadores/<socio>/ que escribe el gestor
--   cuando la empresa la ha revisado.
-- · operadores_privado: lo que NO se publica de cada ficha (persona de contacto, tecnología, capacidad libre, intereses).
-- · operadores_permisos: historial de solo añadir de cada permiso (publicación, Movenbus, boletín): quién, cuándo, qué
--   texto exacto y si se dio o se retiró. El estado vigente es el último apunte de cada permiso.
-- · operadores_sellos: sellos de Movenbus (certificado · disponible · compatible), con su evidencia y su caducidad.
-- · vista operadores_para_movenbus: solo las fichas con el permiso «movenbus» vigente.
-- · función operadores_agregado(): recuentos por servicio, vehículo y zona; un grupo con menos de 5 empresas no sale.
-- Misma regla de siempre: solo el gestor, con su llave; nadie borra. SE PUEDE APLICAR DOS VECES.

create table if not exists operadores_envios (
  id                     uuid primary key default gen_random_uuid(),
  creado_at              timestamptz not null default now(),
  socio                  text not null check (socio ~ '^[a-z][a-z0-9-]{1,30}$'),           -- «apetam»
  estado                 text not null default 'recibido' check (estado in ('recibido', 'en_revision', 'datos_pedidos', 'publicado', 'descartado', 'spam')),
  operador_id            text check (operador_id is null or operador_id ~ '^[a-z0-9-]{2,80}$'),  -- data/operadores/<socio>/<id>.json
  ficha                  jsonb not null,                                                      -- campos públicos tal como llegaron
  privado                jsonb not null default '{}'::jsonb,                                  -- campos privados tal como llegaron
  nombre                 text not null check (length(btrim(nombre)) between 2 and 120),      -- quien rellena (nunca se publica)
  cargo                  text check (cargo is null or length(cargo) <= 160),
  correo                 text not null check (length(correo) <= 200 and correo ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'),
  telefono               text check (telefono is null or length(regexp_replace(telefono, '\D', '', 'g')) between 9 and 15),
  es_autonomo            boolean not null default false,                                      -- persona física: más cautela al publicar
  permisos_texto         jsonb not null,                                                      -- texto exacto de cada casilla y si se marcó
  huella_origen          text check (huella_origen is null or length(huella_origen) <= 80),
  cuenta_id              uuid references crm_cuentas(id),
  historial              jsonb not null default '[]'::jsonb,
  actualizado_at         timestamptz not null default now()
);
create index if not exists operadores_envios_estado on operadores_envios (socio, estado, creado_at desc);
create index if not exists operadores_envios_origen on operadores_envios (huella_origen, creado_at desc);

create table if not exists operadores_privado (
  operador_id     text primary key check (operador_id ~ '^[a-z0-9-]{2,80}$'),
  socio           text not null check (socio ~ '^[a-z][a-z0-9-]{1,30}$'),
  cuenta_id       uuid references crm_cuentas(id),
  persona_id      uuid references crm_personas(id),                                           -- persona de contacto (CRM)
  tecnologia      jsonb not null default '{}'::jsonb,   -- {gestion, venta_en_linea, localizacion_flota, validadoras…} tal como lo declara
  capacidad_libre text check (capacidad_libre is null or length(capacidad_libre) <= 300),
  intereses       text[] not null default '{}',          -- lo que la empresa dice buscar (vender plazas, flota, personal, financiación…)
  notas_movenbus  text check (notas_movenbus is null or length(notas_movenbus) <= 2000),
  actualizado_at  timestamptz not null default now()
);

create table if not exists operadores_permisos (
  id           bigint generated always as identity primary key,
  operador_id  text not null check (operador_id ~ '^[a-z0-9-]{2,80}$'),
  permiso      text not null check (permiso in ('publicacion', 'movenbus', 'boletin')),
  dado         boolean not null,                         -- true = lo da; false = lo retira
  texto        text not null check (length(texto) between 10 and 600),
  quien        text not null check (length(quien) between 2 and 120),   -- «formulario», «correo de la empresa», persona del gestor
  envio_id     uuid references operadores_envios(id),
  creado_at    timestamptz not null default now()
);
create index if not exists operadores_permisos_op on operadores_permisos (operador_id, permiso, creado_at desc);

create table if not exists operadores_sellos (
  id            bigint generated always as identity primary key,
  operador_id   text not null check (operador_id ~ '^[a-z0-9-]{2,80}$'),
  tipo          text not null check (tipo in ('certificado', 'disponible', 'compatible')),
  estado        text not null default 'solicitado' check (estado in ('solicitado', 'concedido', 'suspendido', 'retirado', 'caducado')),
  desde         date,
  hasta         date,
  evidencias    jsonb not null default '[]'::jsonb,       -- [{que, fuente_url, fecha, comprobado_por}] sin copias de documentos
  motivo        text check (motivo is null or length(motivo) <= 600),
  quien         text not null check (length(quien) between 2 and 120),
  creado_at     timestamptz not null default now(),
  check (hasta is null or desde is null or hasta > desde)
);
create index if not exists operadores_sellos_op on operadores_sellos (operador_id, tipo, creado_at desc);

-- Permiso vigente = último apunte de cada (operador, permiso).
create or replace view operadores_permisos_vigentes as
select distinct on (operador_id, permiso) operador_id, permiso, dado, creado_at
from operadores_permisos order by operador_id, permiso, creado_at desc, id desc;

-- Lo que puede ver Movenbus empresa a empresa: solo con el permiso «movenbus» vigente.
create or replace view operadores_para_movenbus as
select p.*
from operadores_privado p
join operadores_permisos_vigentes v on v.operador_id = p.operador_id and v.permiso = 'movenbus' and v.dado;

alter view operadores_permisos_vigentes set (security_invoker = true);
alter view operadores_para_movenbus set (security_invoker = true);

alter table operadores_envios enable row level security;
alter table operadores_privado enable row level security;
alter table operadores_permisos enable row level security;
alter table operadores_sellos enable row level security;
revoke all on operadores_envios, operadores_privado, operadores_permisos, operadores_sellos from public, authenticated;
revoke all on operadores_permisos_vigentes, operadores_para_movenbus from public, authenticated;
drop policy if exists gestor on operadores_envios;
create policy gestor on operadores_envios for all to anon using (privado.gestor_ok()) with check (privado.gestor_ok());
drop policy if exists gestor on operadores_privado;
create policy gestor on operadores_privado for all to anon using (privado.gestor_ok()) with check (privado.gestor_ok());
-- Permisos y sellos: de solo añadir (leer e insertar; ni actualizar ni borrar).
drop policy if exists gestor_leer on operadores_permisos;
create policy gestor_leer on operadores_permisos for select to anon using (privado.gestor_ok());
drop policy if exists gestor_anadir on operadores_permisos;
create policy gestor_anadir on operadores_permisos for insert to anon with check (privado.gestor_ok());
drop policy if exists gestor_leer on operadores_sellos;
create policy gestor_leer on operadores_sellos for select to anon using (privado.gestor_ok());
drop policy if exists gestor_anadir on operadores_sellos;
create policy gestor_anadir on operadores_sellos for insert to anon with check (privado.gestor_ok());
revoke delete on operadores_envios, operadores_privado, operadores_permisos, operadores_sellos from anon;
revoke update on operadores_permisos, operadores_sellos from anon;

-- Agregados para Movenbus sin permiso empresa a empresa: recuentos de las fichas PUBLICADAS (datos públicos que se le
-- pasan como JSON), y ningún grupo con menos de `minimo` empresas.
create or replace function operadores_agregado(fichas jsonb, minimo int default 5)
returns table (dimension text, valor text, empresas int)
language sql immutable as $$
  with f as (select x from jsonb_array_elements(fichas) x),
  s as (
    select 'servicio' d, jsonb_array_elements_text(x->'servicios') v, x->>'id' id from f
    union all select 'vehiculo', k, x->>'id' from f, jsonb_object_keys(coalesce(x->'flota', '{}'::jsonb)) k
    union all select 'municipio', x->>'municipio', x->>'id' from f where x ? 'municipio'
  )
  select d, v, count(distinct id)::int from s group by d, v having count(distinct id) >= greatest(minimo, 5)
$$;
revoke all on function operadores_agregado(jsonb, int) from public;
grant execute on function operadores_agregado(jsonb, int) to anon;
