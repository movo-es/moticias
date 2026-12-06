# Guía interactiva en el gestor

## Por qué

Rainer pidió el 06-12-2026 que todos los productos del ecosistema lleven un onboarding de entrada, un manual con enlace directo a cada función y un modo «¿Qué quieres hacer?» que acompaña paso a paso. La pieza es común y vive en movo-es/centro (`modulos/guia/`, norma `docs/normas/guias.md`); cada producto la carga con su guion. El mismo día eligió consolidarla en todos.

## Qué cambia

- `app/public/gestor/guia/guia.js` (copia de la pieza común, no se retoca aquí) y `app/public/gestor/guia/moticias.json` (el guion, copia del centro).
- El gestor (`app/public/gestor/index.html`) la carga al entrar, con el rol de la cuenta (editor jefe, editor, comercial u oficina). Sin sesión no se carga.
- `tests/test_guia.py`: la guía solo se carga tras entrar, cada rol está en el guion y cada enlace abre una vista del gestor.

## Qué no cambia

Ni la API, ni los permisos, ni moticias.com: la guía solo enseña enlaces y señala.

## Qué verás tú

Entra en https://app.moticias.com/gestor/. Abajo a la derecha (en el móvil, la pestaña «?» al borde) aparece «Guía», con «Empezar», «¿Qué quieres hacer?» y el «Manual» de tu rol.
