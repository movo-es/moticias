-- MOTICIAS · 028 · Aviso por correo a quien propuso un tema, cuando se publica (cambio `proponer-tema`; Rainer, 28-12-2026).
-- Solo la hora del aviso: el correo no se guarda. SE PUEDE APLICAR DOS VECES.
alter table temas_lectores add column if not exists avisado_at timestamptz;
create index if not exists temas_lectores_por_avisar on temas_lectores (encargo) where avisado_at is null and lector is not null;
