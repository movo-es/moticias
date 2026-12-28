# MOTICIAS · Lo que queda por mirar o concluir

Lista de pendientes del proyecto (norma del centro, 07-12-2026): al fusionar un cambio de OpenSpec con todas sus tareas hechas se archiva en el mismo paso, y lo que quede por mirar con una persona en el sitio real, o mejoras para más adelante, se apunta aquí en vez de dejar el cambio abierto. Solo se deja un cambio abierto si falta un sí legal o si es un mapa con hijos abiertos. Quien resuelva una línea la quita en el mismo cambio.

## Para mirar en el sitio real (Rainer o el equipo)
- Doble comprobación con Fable: mirar el 29 y el 30-12-2026 cuánto tarda, cuántos tokens gasta y qué corrige; si deja a Rainer sin tokens, se quita (de `doble-comprobacion`).
- Categoría común de cada rol en «Equipo»: https://app.moticias.com/gestor/?vista=equipo (de `categorias-de-roles`).
- Icono de la cuenta arriba a la derecha y «Contraseña»: https://app.moticias.com/gestor/ (de `cuenta-siempre-visible`).
- «¿Has olvidado tu contraseña?»: pedir el enlace una vez y comprobar que llega el correo (de `recuperar-contrasena`).
- Recorrer la guía interactiva con cada rol (de `guia-interactiva`).
- Probar «Otro enfoque con IA» en una pieza (de `editor-jefe-y-crm`).
- Banners de texto: Rainer reenvía el ejemplo del formato (de `imagenes-de-banner`).

- Revista en PDF (de `revista-en-pdf`): que Rainer dé por bueno el diseño y decida si sale para alguien más. La semanal sale los lunes por la mañana (decisión suya, 24-12-2026).
- **Transport IQ by movo, sección «Suscriptores»** (de `transport-iq-suscriptores`): encendida el 23-12-2026 con el sí de Rainer y probada de principio a fin. Falta que el abogado revise el texto de datos de personas (`docs/legal/privacidad.md`, apartado «Si te suscribes a Transport IQ»), ya publicado y con altas abiertas, y mirar la entrega de la primera mañana (24-12-2026).
- Páginas legales: publicadas con el sí de Rainer (22-12-2026); falta que las revise un abogado (`docs/legal/README.md`).
- Buzones (28-12-2026): redaccion@moticias.com existe; prensa@moticias.com, no, y Rainer decide si se crea (de `publicar-en-ghost-v1`); privacidad@avionline.es ya recibe (comprobado el 22-12-2026).
- Primer envío de prueba de la base de prensa a una dirección propia (de `prensa-y-medios`): en el borrador, «Añadir una dirección mía».
- Respuestas de los medios (de `envios-de-prensa-a-mano`): falta la llave del buzón redaccion@moticias.com en Vercel (`PRENSA_BUZON_LLAVE`) y volver a publicar; después, contestar al envío de prueba y ver que llega a https://app.moticias.com/gestor/?vista=prensa. La lectura del buzón de verdad está sin probar.
- Copia de seguridad en el Mac: no consta ninguna (tabla `copias_registro` vacía el 22-12-2026).
- Conectar Google Search Console con el panel (de `rendimiento-diario`): cuenta de servicio que crea Rainer; hasta entonces no hay clics ni búsquedas de Google.
- Primera pasada del repaso diario y primer informe por correo, mirados en la web (de `rendimiento-diario`).
- Anuncio de MOVO en `/licitaciones-abiertas/` (de `licitaciones-abiertas`): aprobado por Rainer el 26-12-2026. Se enciende con `"status": "activo"` en `data/ads/grupo-movo-ofertas.json` cuando https://movo.es/ofertas/licitacion esté publicada y probada.

## Mejoras para más adelante
- Buscador de la web (28-12-2026): probarlo con el dedo en un iPhone y un Android de verdad, y comprobar que un correo de «Proponer este tema» llega a redaccion@moticias.com.
- Formulario público de pieza bajo demanda («Pídela»): decidir quién puede pedir y qué se promete. Hasta entonces el buscador ofrece «Proponer este tema», por correo a redaccion@moticias.com (de `lupa-en-la-cabecera`).
- Medir si los arreglos del repaso funcionan, comparando 14 días antes y 14 después de cada uno, desde mediados de enero de 2027 (de `rendimiento-diario`).
- Alta gratuita con consentimientos separados (de `publicar-en-ghost-v1`).
- A mediados de enero de 2027, comparar lecturas, compartidos y altas con las 19 lecturas del 24-12-2026 (de `mas-visitas`).
- Pasar a `ghost/theme/` los retoques que hoy hace `app/public/sitio/m.js`, poco a poco (de `mas-visitas`).
- Partir el índice del buscador por años al pasar de 2 MB, previsto para 2028 (de `navegacion-y-buscador`).
- Al abrir buq.es al público: activar su marca en `grupo.marcas` y publicar `src/ghost_grupo.py` (de `seguimiento-y-seo`).
- Puerta de Amarantia (`api/amarantia.py`, solo en ensayo), construida el 22-12-2026. La enciende Rainer con una misma llave en los dos lados: `AMARANTIA_LLAVE` en Vercel de MOTICIAS y `MOTICIAS_LLAVE` en Vercel de Amarantia, con `MOTICIAS_API_URL` = `https://app.moticias.com/api/amarantia/v1`. Sin ella contesta «sin configurar».
- Difusión real de notas de clientes de Amarantia: decisión escrita de Rainer y abogado (`docs/prensa/legal-contactos.md` § 6). No está construida.
- Puerta de la agencia digital (`api/agencia.py`), construida el 23-12-2026. La enciende Rainer con una misma llave en los dos lados: `MOXO_LLAVE` en Vercel de MOTICIAS y `MOTICIAS_LLAVE` en Vercel de moXo, con `MOTICIAS_API_URL` = `https://app.moticias.com/api/v1`. Sin ella contesta «sin configurar». Emisores de fuera del grupo: con otra decisión de Rainer. El lado de MOTICIAS quedó puesto por Rainer el 23-12-2026; falta el de moXo.
- Mandar la invitación del equipo por correo desde el gestor, como ya se manda el de recuperar la contraseña (de `equipo-gestor`).
- Estilo `.contenido-patrocinado` dentro del tema de Ghost (`ghost/theme/`); hoy va en línea y funciona (de `patrocinios-en-linea`).
- Inventario verificado de fuentes de Portugal e Iberoamérica en `docs/fuentes.md` (de `decisiones-20-11`).
- Envíos del boletín segmentados por las preferencias de temas y regiones, cuando arranque el boletín (de `decisiones-20-11`).
- Preferencias en la ventana de suscripción de Ghost (Portal), que hoy no admite etiquetas (de `decisiones-20-11`).
- Una sola caja de publicidad al final de las páginas de «La voz del editor»: idea de la propuesta n.º 17, sin decidir (cambia lo que ve el público).
- Hemeroteca (artefacto privado) parada en la edición del 7-12-2026: cada día hay que volver a publicar el fichero del mes entero y la tarea no publica un fichero que no ha leído completo. Arreglo propuesto: un fichero por día en vez de por mes (`src/hemeroteca_build.py` y `hemeroteca/app.js`), con lo que cada sesión publica solo lo que ha escrito. No falta contenido: todas las ediciones están en `data/` y en moticias.com.

## Perfilador de oportunidades (28-12-2026)
- **Avisos por correo:** en pruebas, solo para las altas del equipo (`para_ti_correo: "prueba"`). Cuando uno llegue bien al buzón, poner `true` (sí de Rainer, 28-12-2026). La pantalla «Para ti» está encendida.

## Adjudicaciones valoradas (28-12-2026)
- **Rainer:** encender tras ver los tres ejemplos (muestra en `/mnt/project-files/moticias-adjudicaciones/`). Son dos interruptores en `verticals/movilidad.json → adjudicaciones`: `activa` (página y pestaña) y `valoracion` (lo de suscriptores).
- Al encender: crear la tarea diaria con Opus (`/adjudicaciones`) y pasar los tres ejemplos por la segunda comprobación antes de publicarlos; hoy están fuera del repositorio porque solo los ha leído quien los escribió.
- Enlace a «Adjudicaciones» en el menú y desde «Licitaciones abiertas»: sin poner, hasta ver la página con casos.
- Cuando la suscripción deje de ser gratuita, cambiar `aviso_pago`.
