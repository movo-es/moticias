# MOTICIAS · Lo que queda por mirar o concluir

Lista de pendientes del proyecto (norma del centro, 07-12-2026): al fusionar un cambio de OpenSpec con todas sus tareas hechas se archiva en el mismo paso, y lo que quede por mirar con una persona en el sitio real, o mejoras para más adelante, se apunta aquí en vez de dejar el cambio abierto. Solo se deja un cambio abierto si falta un sí legal o si es un mapa con hijos abiertos. Quien resuelva una línea la quita en el mismo cambio.

## Para mirar en el sitio real (Rainer o el equipo)
- Categoría común de cada rol en «Equipo»: https://app.moticias.com/gestor/?vista=equipo (de `categorias-de-roles`).
- Icono de la cuenta arriba a la derecha y «Contraseña»: https://app.moticias.com/gestor/ (de `cuenta-siempre-visible`).
- «¿Has olvidado tu contraseña?»: pedir el enlace una vez y comprobar que llega el correo (de `recuperar-contrasena`).
- Recorrer la guía interactiva con cada rol (de `guia-interactiva`).
- Probar «Otro enfoque con IA» en una pieza (de `editor-jefe-y-crm`).
- Banners de texto: Rainer reenvía el ejemplo del formato (de `imagenes-de-banner`).

## Mejoras para más adelante
- Mandar la invitación del equipo por correo desde el gestor, como ya se manda el de recuperar la contraseña (de `equipo-gestor`).
- Estilo `.contenido-patrocinado` dentro del tema de Ghost (`ghost/theme/`); hoy va en línea y funciona (de `patrocinios-en-linea`).
- Inventario verificado de fuentes de Portugal e Iberoamérica en `docs/fuentes.md` (de `decisiones-20-11`).
- Envíos del boletín segmentados por las preferencias de temas y regiones, cuando arranque el boletín (de `decisiones-20-11`).
- Preferencias en la ventana de suscripción de Ghost (Portal), que hoy no admite etiquetas (de `decisiones-20-11`).
- Barridos que encarga un aviso de sensores en fin de semana: hoy esperan a las batidas de las 11:00 y las 17:30 (de `decisiones-20-11`).
- Una sola caja de publicidad al final de las páginas de «La voz del editor»: idea de la propuesta n.º 17, sin decidir (cambia lo que ve el público).
- Comprobar la primera pasada del aviso a Bing (de `aviso-a-buscadores`): una fila `bing_aviso` con `ok` en `gestor_registro` y las URL en Bing Webmaster → URL Submission. La clave está en Vercel desde el 16-12-2026.
- Tareas programadas «MOTICIAS · tendencias de la semana» (viernes 16:37 y miércoles 18:37) creadas el 16-12-2026: comprobar en la primera pasada (miércoles 16-12, 18:37) que llega al conector de Supabase y deja temas en la cola (de `fuentes-de-inspiracion`).
- Comprobar tras la primera pasada del cron `sensores` que los medios `int-` y los tres españoles nuevos tienen `ultimo_ok` en `sensores_medios` (de `fuentes-de-inspiracion`).
