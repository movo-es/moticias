# La cola del editor no espera (18-12-2026)

## Por qué
Por la mañana se decidió que todo se publica solo y que lo crítico se avisa para poder retirarlo (`publicacion-automatica-con-aviso`). Se cambiaron las reglas de la redacción, pero la cola del gestor seguía pidiendo «Confirmar» tema a tema, y por la tarde había 70 temas esperando. Rainer, 18-12-2026: «por qué no se publican automáticamente si te dije que lo hicieras, con aviso con enlace, para que pueda cambiar o retirarlo a posteriori si no me gusta. Publica todos los pendientes».

## Qué cambia
- `api/gestor.py → cola_confirmar_solos`: en cada pasada del cron `web_reintentos` (cada 20 minutos), los temas «nuevo» con fiabilidad primaria o secundaria pasan solos a la redacción horaria, hasta 40 por pasada, primero los de más importancia.
- Ese día se confirmaron a mano los 70 que esperaban (encargos 12 a 81) y se publicaron con su fecha original las 24 piezas que seguían pendientes y tenían imagen.
- `CLAUDE.md`, `src/cola.py` (cabecera) y la spec `cola-del-editor`.

## Qué no cambia
- Lo «sin confirmar» no se confirma; lo que proponen otros perfiles espera al editor jefe.
- Sin fuente primaria la redacción no escribe y el tema vuelve a la cola «Sin fuente».
- Sin imagen no se publica: tres piezas antiguas siguen en borrador.

## Qué verás tú
La cola del gestor (`https://app.moticias.com/gestor/?vista=cola`) se vacía sola en unos minutos y los temas aparecen en «Confirmados»; lo que publique la redacción y sea crítico te llega con su enlace para retirarlo.
