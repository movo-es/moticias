## AÑADIDO

### Requisito: una pieza sin foto no se queda parada (22-12-2026)
Cada pasada de la redacción horaria empieza por las piezas escritas que esperan imagen (`python3 -I src/fotos.py esperando`), busca foto libre del sujeto concreto y, si la hay, la publica. Sin foto no se publica.

#### Escenario: noticia escrita sin imagen
- DADO una pieza verificada con el estado de espera y sin foto
- CUANDO pasa la redacción horaria
- ENTONCES se buscan candidatas en Wikimedia Commons y en la fototeca propia, se mira la elegida, se guarda con autor, licencia y origen, y la pieza sale; si no hay ninguna buena, sigue esperando y el gestor dice «Le falta la foto»
