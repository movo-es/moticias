# Cambio: edicion-apetam

Fecha: 5 de diciembre de 2026. Origen: encargo de Rainer del mismo día («Haz otra cosa igual para apetam centrada en autocares, autobuses, transporte público y a la demanda en Málaga y Andalucía y concesiones y escolares. A modo de servicio para socios donde podremos ir creando perfiles para cada uno como panel de presentación de operadores que será un perfecto Business Intelligence para Movenbus. Podremos crear incluso una etiqueta "operador certificado por Movenbus"»). Estado: **construido en la rama, pendiente del «sí» de Rainer** y de dos decisiones (al final).

Depende de `ediciones-co-branded` (lo construye el hilo de Feriabus): la página de noticias `/apetam/`, la suscripción marcada `origen:apetam`, la exportación y el menú temporal son de ese cambio. Este cambio añade lo que es solo de APETAM.

## Por qué

APETAM (Asociación Provincial de Empresas de Transporte y Agencias de Málaga, desde 1976, más de 130 empresas, miembro de FEDINTRA y CONFEBUS, coorganizadora de Feriabus) no tiene un servicio de noticias diario para sus socios ni un escaparate de sus operadores. Para MOTICIAS es audiencia profesional cualificada y una fuente de hechos locales; para Movenbus, conocer de primera mano quién opera qué flota y dónde, con el permiso de cada empresa.

## Qué cambia

1. **Edición «Moticias Apetam»** en `moticias.com/apetam/`: las piezas de MOTICIAS de autobús, autocar, transporte público y a la demanda de Andalucía y de ámbito estatal, con Málaga primero (concesiones, contratos, escolar, normativa). Configuración en `verticals/socios/apetam.json`; el selector común filtra ahora por los tres ejes de la taxonomía (`modos_transporte`, `temas`, `territorios`), para esta edición y para cualquier otra (Feriabus incluida).
2. **Noticias diarias de verdad**: la edición diaria busca cada día al menos un hecho del filtro en fuentes primarias de Málaga y Andalucía (BOJA, BOP, Consorcio, Junta, contratación, CONFEBUS). Si no lo hay, no se escribe nada para cumplir. Se enciende cuando Rainer diga sí (`estado` deja de ser «propuesta»).
3. **Boletín semanal y widget** con el perfil `data/perfiles/apetam.json` (empaquetador y widget que ya existen): el feed `app.moticias.com/feed/apetam.json` y el bloque para la portada de apetam.org.
4. **Directorio de operadores socios** en `moticias.com/apetam/socios/`: una ficha por empresa (flota por tipo, servicios, zona, certificados, contacto general), con respuesta directa y datos estructurados. Cada ficha la aprueba la propia empresa. Formulario «Crea la ficha de tu empresa» (`/apetam/socios/alta/`), que guarda en la base privada y nunca publica solo.
5. **Información de negocio para Movenbus** con permiso: lo privado de cada ficha (tecnología, capacidad libre, intereses) queda en la base; Movenbus ve empresa a empresa solo las que marcaron su casilla y, del resto, recuentos de 5 empresas o más (migración 019).
6. **Sellos de Movenbus** («Operador verificado por Movenbus», «Disponible en Movenbus», «Compatible con Movenbus»): reglas propuestas en `docs/movenbus/sello.md`, diseño en negativo y vigencia. **Nacen apagados.**
7. **Instrucciones para apetam.org** con todo para copiar y pegar (`docs/clientes/apetam/instrucciones-web.md`) y **texto legal** (`docs/legal/socios-perfiles-y-movenbus.md`).

## Lo que no hace

- No toca los 14 cambios abiertos de MOTICIAS ni la pieza común de ediciones co-branded.
- No publica ninguna ficha real ni enciende ningún sello: las dos fichas del repositorio son de empresas inventadas y nunca se publican.
- No aplica la migración 019 ni sube nada a Ghost: lo hace Rainer (SQL para pegar) o el despliegue, tras su sí.
- No pide a APETAM su lista de socios: cada empresa se apunta sola.

## Decisiones de Rainer pendientes

1. Decidido: gratis durante 2027, y se revisa al cerrar el año (decisión de Rainer, 05-12-2026).
2. Decidido: las fichas salen ya con datos públicos, sin esperar a la empresa, que puede corregirlas o pedir que se retiren (decisión de Rainer, 05-12-2026). Un autónomo sigue necesitando su permiso.
3. Reglas de los sellos (`docs/movenbus/sello.md`). Decidido: «verificado», no «certificado» (decisión de Rainer, 05-12-2026).

## Qué verás tú

- La maqueta navegable en el móvil (enlace en el hilo): edición con las piezas reales de hoy, directorio, ficha de ejemplo, formulario y los tres sellos.
- Tras el sí y el despliegue: `https://www.moticias.com/apetam/`, `https://www.moticias.com/apetam/socios/` y `https://www.moticias.com/apetam/socios/alta/`.
