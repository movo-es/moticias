-- Tres funciones buscaban sus tablas según la ruta de quien las llama (aviso de seguridad de
-- Supabase, repaso del 22-12-2026). Con la ruta fija nadie puede colarles otra tabla con el mismo
-- nombre. No cambia lo que hacen. Se puede aplicar dos veces.
do $$
declare f regprocedure;
begin
  for f in
    select p.oid::regprocedure from pg_proc p join pg_namespace n on n.oid = p.pronamespace
    where (n.nspname, p.proname) in (('copia', '_tabla_valida'), ('copia', '_clave'), ('public', 'operadores_agregado'))
  loop
    execute format('alter function %s set search_path = pg_catalog', f);
  end loop;
end $$;
