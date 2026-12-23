# Decisiones técnicas

- **De dónde salen los datos.** `movo-es/conocimiento` lee las fuentes oficiales cada mañana (GitHub Actions) y manda un paquete a `api/iq?a=recibir`, firmado con la identidad de GitHub (OIDC): no hay ninguna clave que guardar. Se acepta solo de ese repositorio y de su rama `main`. Un paquete cojo se rechaza y sigue valiendo el anterior.
- **Dónde vive.** Tablas `iq_*` en la base privada de MOTICIAS (migración 022): el repositorio es público y no lleva ningún dato de persona. Todo pasa por el servidor.
- **Cuenta propia**, separada del gestor y de Ghost. El correo se confirma con un enlace de un solo uso y la contraseña se elige al abrirlo; así nadie abre una cuenta con el correo de otro. La respuesta es la misma exista o no la cuenta.
- **Qué se mide**: pantallas, indicadores, concursos, normas e informes que abre cada cuenta, para mejorar y para el informe semanal. Se dice en el alta y en la privacidad.
- **Conservación**: 30 días tras la baja o sin confirmar el correo; lo borra un trabajo diario de la base. Los recuentos se quedan.
- **El recuadro no es un hueco de publicidad.** No ocupa ni desplaza ningún hueco vendido y no cuenta en el tope de tres. Presenta una sección de MOTICIAS, dice «by movo» y lleva el texto que dictó Rainer, sin la etiqueta «Contenido patrocinado». La página dice que MOTICIAS y MOVO son de la misma empresa.
- **Modelos «en laboratorio»**: no salen del servidor hacia un suscriptor hasta que Rainer los dé por serios.
- **Texto de privacidad condicionado**: `src/ghost_legales.py` publica un trozo entre `<!-- si transport_iq -->` y `<!-- fin -->` solo con ese apartado del vertical activo. Apagado, la página publicada no cambia ni en una letra (misma huella).
- **Encender** es poner `activo`, `portada` y `menu` a `true` y la fecha de `version` del día. Apagar, lo contrario: la página de Ghost no se borra.
