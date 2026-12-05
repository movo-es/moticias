# Diseño: edicion-apetam

## Piezas y dónde viven

| Pieza | Fichero | Nota |
|---|---|---|
| Configuración del socio | `verticals/socios/apetam.json` | Marca, filtro, secciones, fuentes diarias, directorio, permisos. Nada de APETAM en el código. |
| Selector por ejes | `src/selector.py` | Filtros `modos_transporte` (campo `modos` de la pieza), `temas`, `territorios`; el resumen devuelve los tres ejes. Aditivo: los perfiles que no los usan no cambian. |
| Perfil del boletín y del widget | `data/perfiles/apetam.json` | Empaquetador y `export_feed.py` existentes. |
| Fichas públicas | `data/operadores/apetam/<id>.json` | Solo datos de la empresa. Estados: borrador · pendiente_empresa · publicado · retirado · ejemplo. |
| Páginas, sellos, maqueta, publicación | `src/operadores.py` | Patrón de `ghost_agenda.py`: HTML en una tarjeta de Ghost, estilo propio con prefijo `m-socios`, respuesta directa, ItemList y Organization. |
| Formulario | `api/socios.py` → `operadores.recibir()` | Patrón de «Subir mi evento»: campo trampa, cronómetro, límite por origen, nunca publica. |
| Base privada | `supabase/migrations/019_operadores_socios.sql` | Envíos, datos privados, permisos y sellos (estos dos, de solo añadir), vista para Movenbus y agregado con mínimo de 5. |
| Rutas de Ghost | `ghost/routes.yaml` | `/apetam/socios/`, `/apetam/socios/alta/` y colección de fichas `#apetam-socio` fuera de la portada. |
| Fuentes del barrido diario | `docs/tarea-edicion-diaria.md` | Párrafo «Ediciones de socios», que solo actúa con el socio fuera de «propuesta». |

## Decisiones técnicas (sin consecuencias para Rainer)

- **Fichas en el repositorio, no en la base.** Lo publicado es contenido, como `data/eventos/`: se versiona, se revisa y Ghost se rehace desde ahí. Lo privado nunca entra en el repositorio (es público).
- **Slug de Ghost = id de la ficha**, con la comprobación de que no coincide con el de ninguna pieza.
- **Logo**: APETAM mandó su logo en color el 05-12-2026. Sobre fondo oscuro va una versión preparada para él (`apetam-negativo.png`: solo el autobús, fondo transparente y el negro en blanco, para que se lea); el logo original, con «50 años», va sobre fondo claro (`apetam-color.png`). Si la imagen no carga, la cabecera pone «APETAM» como texto; nunca una imagen rota.
- **Color**: azul petróleo `#38677d`, sacado del logo que mandó APETAM el 05-12-2026 (contraste con blanco 6,2:1). El naranja del logo (`#ffa12d`) solo como adorno. Logos alojados en `app/public/sitio/socios/` (color y negativo).
- **Feed con CORS abierto** (`/feed/*` en `vercel.json`): el widget de apetam.org lo lee desde otro dominio; son titulares públicos.
- **Numeración**: 018 para `ediciones-co-branded`, 019 para este.

## Información de negocio para Movenbus

- Empresa a empresa: vista `operadores_para_movenbus` (solo con el permiso «movenbus» vigente; el último apunte de `operadores_permisos` manda).
- Mercado: `operadores_agregado(fichas, 5)` sobre las fichas publicadas: servicios, tipos de vehículo y municipios con al menos 5 empresas.
- Siguiente paso (otro cambio): panel «Socios» en el gestor con la cola de envíos, la aprobación por correo de la empresa y la exportación para Movenbus.

## Riesgos

- Que se lea el directorio como recomendación editorial: la página lo niega en una línea y los sellos no aparecen en noticias.
- Que una empresa se apunte sin ser socia: la ficha pasa por revisión y se puede confirmar con APETAM antes de publicar.
