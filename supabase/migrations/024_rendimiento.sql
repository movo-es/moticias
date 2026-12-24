-- =====================================================================
-- MOTICIAS · 024 · RENDIMIENTO (cambio `rendimiento-diario`, 24-12-2026)
--
-- · web_diario: lecturas de cada página por día y origen. Solo recuentos: sin cookies, sin dirección IP y sin nada que
--   diga quién lee (lo que ya cuenta la política de privacidad en «Al leer la web»).
-- · buscador_diario: lo que dicen Bing y Google de cada página y de cada búsqueda (clics, veces que sale, posición).
-- · seo_informes: el informe del repaso de cada día y el correo de cada semana.
-- · seo_ajustes: a quién va el correo semanal y si alguien lo ha pedido ya. Los correos viven aquí, no en el repositorio.
-- Mismos permisos que la 014: solo el gestor con su llave; nadie borra. SE PUEDE APLICAR DOS VECES.
-- =====================================================================
create table if not exists web_diario (
  dia     date not null,
  pagina  text not null check (pagina ~ '^/[a-z0-9/_-]{0,180}$'),
  origen  text not null check (origen ~ '^[a-z-]{1,20}$'),
  n       integer not null default 0,
  primary key (dia, pagina, origen)
);

create table if not exists buscador_diario (
  fuente      text not null check (fuente in ('bing', 'google')),
  clase       text not null check (clase in ('sitio', 'pagina', 'consulta')),
  dia         date not null,
  clave       text not null check (length(clave) between 1 and 400),
  clics       integer not null default 0,
  apariciones integer not null default 0,
  posicion    numeric,
  tomado_at   timestamptz not null default now(),
  primary key (fuente, clase, dia, clave)
);

create table if not exists seo_informes (
  dia       date not null,
  tipo      text not null check (tipo in ('diario', 'semanal')),
  estado    text not null default 'en_curso' check (estado in ('en_curso', 'hecho', 'fallo')),
  datos     jsonb not null default '{}'::jsonb,
  creado_at timestamptz not null default now(),
  primary key (dia, tipo)
);

create table if not exists seo_ajustes (
  clave      text primary key check (clave ~ '^[a-z_]{3,40}$'),
  valor      jsonb not null,
  puesto_at  timestamptz not null default now()
);

do $$
declare t text;
begin
  foreach t in array array['web_diario', 'buscador_diario', 'seo_informes', 'seo_ajustes'] loop
    execute format('alter table %I enable row level security', t);
    execute format('revoke all on %I from public, anon, authenticated, service_role', t);
    execute format('drop policy if exists gestor on %I', t);
    execute format('create policy gestor on %I for all to anon using ((select privado.gestor_ok())) with check ((select privado.gestor_ok()))', t);
    execute format('grant select, insert, update on %I to anon', t);
  end loop;
end $$;

-- Una lectura más. El tope de filas por día frena a quien quisiera llenar la tabla de direcciones inventadas.
create or replace function web_visita(p_pagina text, p_origen text) returns void
language sql security invoker set search_path = public as $$
  insert into web_diario (dia, pagina, origen, n)
  select (now() at time zone 'Europe/Madrid')::date, p_pagina, p_origen, 1
   where (select count(*) from web_diario where dia = (now() at time zone 'Europe/Madrid')::date) < 20000
  on conflict (dia, pagina, origen) do update set n = web_diario.n + 1;
$$;

-- Lecturas y cifras de buscadores en una sola respuesta (la API corta las listas largas; un único valor no).
create or replace function rendimiento_datos(p_desde date, p_hasta date) returns jsonb
language sql stable security invoker set search_path = public as $$
  select jsonb_build_object(
    'primer_dia', (select min(dia) from web_diario),
    'visitas', coalesce((select jsonb_agg(jsonb_build_array(dia, pagina, origen, n)) from web_diario where dia between p_desde and p_hasta), '[]'::jsonb),
    'buscadores', coalesce((select jsonb_agg(jsonb_build_array(fuente, clase, dia, clave, clics, apariciones, posicion)) from buscador_diario where dia between p_desde and p_hasta), '[]'::jsonb));
$$;

revoke all on function web_visita(text, text) from public;
revoke all on function rendimiento_datos(date, date) from public;
grant execute on function web_visita(text, text) to anon;
grant execute on function rendimiento_datos(date, date) to anon;
