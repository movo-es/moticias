# MOTICIAS · Lo que queda por mirar o concluir

Lista de pendientes del proyecto (norma del centro, 07-12-2026): al fusionar un cambio de OpenSpec con todas sus tareas hechas se archiva en el mismo paso, y lo que quede por mirar con una persona en el sitio real, o mejoras para más adelante, se apunta aquí en vez de dejar el cambio abierto. Solo se deja un cambio abierto si falta un sí legal o si es un mapa con hijos abiertos. Quien resuelva una línea la quita en el mismo cambio.

## Para mirar en el sitio real (Rainer o el equipo)
- Categoría común de cada rol en «Equipo»: https://app.moticias.com/gestor/?vista=equipo (de `categorias-de-roles`).
- Icono de la cuenta arriba a la derecha y «Contraseña»: https://app.moticias.com/gestor/ (de `cuenta-siempre-visible`).
- «¿Has olvidado tu contraseña?»: pedir el enlace una vez y comprobar que llega el correo (de `recuperar-contrasena`).
- Recorrer la guía interactiva con cada rol (de `guia-interactiva`).
- Probar «Otro enfoque con IA» en una pieza (de `editor-jefe-y-crm`).
- Banners de texto: Rainer reenvía el ejemplo del formato (de `imagenes-de-banner`).

- Páginas legales y boletín diario: escritos y apagados, esperan el sí de Rainer (`paginas_legales.activo` y `boletin_diario.activo` en `verticals/movilidad.json`; de `legales-boletin-y-agenda-al-dia`).
- Comprobar que reciben correo redaccion@moticias.com, prensa@moticias.com y privacidad@avionline.es (de `publicar-en-ghost-v1`).
- Primer envío de prueba de la base de prensa a una dirección propia (de `prensa-y-medios`).
- Copia de seguridad en el Mac: no consta ninguna (tabla `copias_registro` vacía el 22-12-2026).

## Mejoras para más adelante
- Alta gratuita con consentimientos separados y tema de Ghost versionado en `ghost/theme/` (de `publicar-en-ghost-v1`).
- Partir el índice del buscador por años al pasar de 2 MB, previsto para 2028 (de `navegacion-y-buscador`).
- Al abrir buq.es al público: activar su marca en `grupo.marcas` y publicar `src/ghost_grupo.py` (de `seguimiento-y-seo`).
- Puerta para los sistemas de Amarantia y de moXo en `api/`, una sola con credencial por conexión (`docs/espejos/` de esos repositorios).
- Mandar la invitación del equipo por correo desde el gestor, como ya se manda el de recuperar la contraseña (de `equipo-gestor`).
- Estilo `.contenido-patrocinado` dentro del tema de Ghost (`ghost/theme/`); hoy va en línea y funciona (de `patrocinios-en-linea`).
- Inventario verificado de fuentes de Portugal e Iberoamérica en `docs/fuentes.md` (de `decisiones-20-11`).
- Envíos del boletín segmentados por las preferencias de temas y regiones, cuando arranque el boletín (de `decisiones-20-11`).
- Preferencias en la ventana de suscripción de Ghost (Portal), que hoy no admite etiquetas (de `decisiones-20-11`).
- Una sola caja de publicidad al final de las páginas de «La voz del editor»: idea de la propuesta n.º 17, sin decidir (cambia lo que ve el público).
