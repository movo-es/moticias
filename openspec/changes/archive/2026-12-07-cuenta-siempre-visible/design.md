# Diseño: cuenta-siempre-visible

- El gestor es una sola página (`app/public/gestor/index.html`): el icono lo pinta `pintarCuenta(est)` con lo que ya devuelve `?a=yo` (rol y nombre). El acceso común se reconoce como hasta ahora, por el nombre «Acceso común (…)». El rol en pantalla sale de la misma tabla que la pestaña «Equipo».
- Móvil (≤ 640 px): solo el icono; al tocarlo se abre un panel con el texto y los botones. Escritorio: todo en línea. Medido a 390 y 1.280 px sin desbordar.
- «Contraseña» llama a `mi_clave` (POST, con la cabecera anti-CSRF del gestor): solo cuentas personales; comprueba la actual con `EQ.cambiar_clave()`, guarda la huella nueva, sube la versión (cierra las demás sesiones) y devuelve la galleta nueva para esta. Con el acceso común contesta 403 con su frase.
- «Entrar con mi cuenta» abre el formulario de entrar, nunca la portada; la sesión común sigue hasta que entra con su cuenta o pulsa «Salir».
- Preparado para el megaadmin (categoría 0): el panel admitirá «Ir a otra plataforma»; hoy no se pinta.
