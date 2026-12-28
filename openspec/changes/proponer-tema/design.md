# Diseño
- **Quién propone.** Ghost firma un documento (JWT) que caduca en minutos; `src/miembro_ghost.py` comprueba la firma y pregunta a Ghost si la cuenta es gratuita o de pago (`paid` o `comped`). El navegador no puede decir quién es ni qué plan tiene.
- **Qué se guarda.** Una huella (HMAC) del identificador de Ghost, el texto y lo decidido. Texto y huella se vacían a los 90 días.
- **Topes en la base**, con cerrojo: dos toques a la vez no se los saltan. Solo gasta el tope del día lo que se encarga. Frenos de gasto añadidos por Code: valoraciones por persona (5 y 30) y, entre todos, 150 valoraciones y 14 encargos al día (la redacción hace 14 pasadas y atiende un tema de lector en cada una).
- **La IA no manda.** Solo puede señalar como cubiertas piezas que le ha dado el buscador; el motivo del rechazo que lee el lector sale de una lista fija; lo que escribe el lector va marcado como dato, sin direcciones, correos ni teléfonos en el encargo.
- **No se escribe en el acto** sino en la siguiente pasada: ahí están las reglas de fuentes, foto, doble comprobación y aviso.
- **Descartado:** formulario abierto a cualquiera (sin cuenta no hay tope posible) y pasar por la cola del editor (pide intervención).
- **Se apaga** con `verticals → temas_lectores.activo`; el buscador ofrece entonces el correo.
