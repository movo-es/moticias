# ADDED

## Requisito: para quién es cada concurso
La lectura diaria trae de cada concurso para qué tipo de empresa es y cuántas ofertas suelen recibir los parecidos, sin nombrar a ninguna empresa. El suscriptor lo ve solo con `verticals/movilidad.json → transport_iq.para_quien` en `true`; apagado, el servidor lo quita antes de responder.

#### Escenario: apagado
- CUANDO un suscriptor abre «Concursos» y `para_quien` está en `false`
- ENTONCES la respuesta no contiene ese dato, ni en pantalla ni por dentro.

