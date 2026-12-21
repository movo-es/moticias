# Decisiones
- La búsqueda de foto la hace la redacción horaria y no un cron: hay que mirar la imagen (sujeto concreto, sin rostros reconocibles) antes de elegirla. `src/fotos.py` solo busca candidatas con su licencia y guarda la elegida con su crédito.
- Las 33 noticias se programan en Ghost cada 16 minutos en vez de salir de golpe: 33 piezas a la vez taparían la edición del día.
- Una pieza «publicada» que la web no tiene se detecta mirando la web, no el registro: el registro es justo lo que mentía.
