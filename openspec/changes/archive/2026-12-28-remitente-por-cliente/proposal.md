# Cada cliente, desde su dirección, y la sala de prensa sin tropiezos

## Por qué
Rainer, 28-12-2026: «Cuando usamos comunicaciones de diferentes clientes hay que diferenciarlos claramente como prensa.[nombre cliente]@amarantia.net o incluso, si es cliente importante y lo quiere, con dominio público». Y al probar la sala de prensa encontró «undefined», dos «Le recomendamos» para lo mismo y un mensaje técnico al pulsar «Revisar con IA».

## Qué cambia
- El gestor enseña las notas recibidas en la sala de prensa y prepara con cada una una prueba, con el nombre y la dirección de su cliente.
- Un envío guarda de quién sale. La dirección la propone el sistema y solo valen dominios autenticados.
- Mientras `real` sea `false`, la nota de un cliente solo sale a direcciones de prueba, como mucho tres.
- El asesor da una sola recomendación, con nombres bien escritos y el número real de medios.
- «Revisar con IA» usa la pasarela de Vercel, como el resto del portal. Si falla, lo dice sin tecnicismos. Avisa de las cifras que no estaban en la nota.
- Las plantillas con corchetes se sustituyen por las partes que debe llevar el titular y la entradilla, con un ejemplo inventado.

## Qué no cambia
Quién aprueba, «No contactar», las bajas y los envíos de MOTICIAS, que siguen saliendo de redaccion@moticias.com. La prueba no publica la nota ni cambia su estado.

## Qué verás tú
- https://app.moticias.com/gestor/?vista=prensa → «Notas recibidas en la sala de prensa».
- https://app.moticias.com/prensa/ → «Analizar» y «Revisar con IA».
