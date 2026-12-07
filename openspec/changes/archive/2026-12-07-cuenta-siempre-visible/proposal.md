# Cambio: cuenta-siempre-visible

Fecha: 6 de diciembre de 2026. Origen: Rainer pregunta «¿Dónde está el icono de la cuenta para salir y entrar a la cuenta, de manera común para todo?». Norma común del centro de coordinación (`movo-es/centro`, `docs/normas/cuenta.md`, PR n.º 8); referencia construida en buq-hub (`componentes/DistintivoSesion.tsx`, PR n.º 189).

## Qué cambia

1. Arriba a la derecha del gestor de app.moticias.com, siempre, el icono de la cuenta:
   - con cuenta personal: la inicial en un círculo verde de MOTICIAS, «nombre · rol» (Editor jefe, Editor, Comercial u Oficina), «Contraseña» y «Salir»;
   - con el acceso común (la contraseña de emergencia o la antigua de oficina): la silueta, «Has entrado sin tu cuenta», «Entrar con mi cuenta» y «Salir»;
   - sin haber entrado: la silueta y «Entrar».
   En el móvil se pliega al icono y, al tocarlo, se abre con las mismas opciones.
2. «Contraseña» abre «Tu contraseña»: la persona cambia la suya con la actual (mínimo 10 caracteres, con «Mostrar las contraseñas»). Se cierran sus sesiones en otros dispositivos y esta sigue abierta. Si no recuerda la actual, el editor jefe le manda un enlace desde «Equipo», como hasta ahora.
3. La barra de pestañas ya no se ve en la pantalla de entrar (estaba visible aunque no servía).

## Qué no cambia

moticias.com para lectores (la norma lo deja fuera), los permisos, cómo se entra y los enlaces de invitación. Sin migración.

## Qué verás tú

https://app.moticias.com/gestor/ → arriba a la derecha, tu inicial con «Rainer Uphoff · Editor jefe», «Contraseña» y «Salir». En el móvil, toca el círculo.
