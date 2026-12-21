# Que ninguna noticia se quede a medio camino (22-12-2026)

## Por qué
Encargo de Rainer, 21-12-2026: «haz una auditoría […] y arregla lo que encuentres, huecos, incongruencias, cadenas de trabajo con saltos lógicos. Comprueba desde diferentes perspectivas y roles». Siguiendo cada noticia desde el titular hasta la web aparecieron estos saltos:

- 33 noticias escritas y verificadas llevaban hasta tres días sin salir solo porque no tenían foto. Nadie volvía a buscarla y ninguna pantalla lo decía.
- Dos guías de referencia constaban como publicadas y en la web daban «no existe».
- Las cajas de contenido patrocinado de nueve piezas ya estaban en la web y el gestor las daba por pendientes de subir.
- El mismo hecho, visto por varios medios, entraba varias veces en la cola como aviso.
- Las horas de invierno y verano se calculaban con un desfase fijo.
- Los eventos propuestos cuya fecha ya había pasado seguían esperando aprobación.
- Algunas pantallas ofrecían a un rol lo que su rol no puede hacer, o le contestaban con un error sin explicar.

## Qué cambia
- `src/fotos.py` y el primer paso de `/noticias-gestor`: cada pasada busca foto libre para lo que esté escrito sin imagen, en Wikimedia Commons y en la fototeca propia. Sin foto sigue sin publicarse nada.
- El gestor marca «Le falta la foto» en lo que espera por eso.
- `web_reintentos` se da cuenta solo de lo que consta como publicado y no está en la web (piezas y cajas) y lo sube o lo apunta.
- Avisos de sensores agrupados por hecho; horas siempre de Madrid.
- Eventos propuestos con la fecha pasada: pasan a «retirado» con su motivo y se pueden recuperar.
- «Restaurar» enseña primero lo último, y las pantallas sin permiso dicen a quién le toca.

## Qué no cambia
Las reglas editoriales: fuente, firma, aviso de lo crítico, foto libre con su crédito y nada se borra.

## Qué verás tú
En https://www.moticias.com/ van saliendo el 22 de diciembre, cada 16 minutos entre las 07:20 y las 15:52, las 33 noticias que esperaban. En https://app.moticias.com/gestor/?vista=cola , si alguna vuelve a quedarse sin foto, lo dirá.
