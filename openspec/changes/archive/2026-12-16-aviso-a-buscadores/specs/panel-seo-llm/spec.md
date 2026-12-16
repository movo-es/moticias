## ADDED Requirements

### Requisito: aviso a Bing de lo publicado
Cada pasada del cron `ghost_al_dia` manda a Bing las piezas publicadas o cambiadas en las últimas 48 horas según el mapa del sitio de Ghost, una sola vez por dirección y fecha de cambio, como mucho 20 por pasada y 90 al día. La clave vive solo en Vercel; sin ella no se manda nada y un fallo nunca para la publicación.

#### Escenario: pieza nueva
- DADO que Ghost publica una pieza a las 07:00
- CUANDO pasa el cron siguiente
- ENTONCES su dirección se manda a Bing y queda apuntada en `gestor_registro`

#### Escenario: sin repetir
- DADO una pieza ya avisada que no ha cambiado
- CUANDO pasa el cron
- ENTONCES no se vuelve a mandar
