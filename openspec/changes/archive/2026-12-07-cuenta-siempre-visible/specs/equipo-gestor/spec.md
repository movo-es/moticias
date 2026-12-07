# Capacidad: equipo del gestor (cambio `cuenta-siempre-visible`)

## ADDED Requisito: la cuenta, siempre a mano
Arriba a la derecha del gestor, en todas sus pantallas, un icono de cuenta según la norma común del centro (`docs/normas/cuenta.md`): con cuenta personal, inicial, «nombre · rol», «Contraseña» y «Salir»; con el acceso común, silueta, «Has entrado sin tu cuenta», «Entrar con mi cuenta» y «Salir»; sin sesión, silueta y «Entrar». En el móvil se pliega al icono. No se pinta en moticias.com para lectores.

#### Escenario: acceso común
- DADO que alguien entró con la contraseña común
- CUANDO toca el icono y «Entrar con mi cuenta»
- ENTONCES ve el formulario de entrar con su correo, no la portada del gestor

## ADDED Requisito: cambiar la propia contraseña
Quien tiene cuenta personal cambia su contraseña desde «Contraseña» escribiendo la actual y la nueva (mínimo 10 caracteres). Se cierran sus sesiones en otros dispositivos y la actual sigue abierta. Con el acceso común no se puede.

#### Escenario: contraseña actual equivocada
- CUANDO escribe mal la actual
- ENTONCES el gestor dice «la contraseña actual no es correcta» y no cambia nada
