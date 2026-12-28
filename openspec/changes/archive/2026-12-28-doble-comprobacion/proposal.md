# Doble comprobación antes de publicar

## Por qué
Rainer, 28-12-2026: «antes de publicar cada edición haz un fact check con otro modelo. Empieza los barridos una hora antes. […] vamos a intentar tener información "a prueba de bomba" con la importante (licitaciones, leyes, regulaciones... y grandes noticias pasando a conocimiento permanente tras esa doble comprobación. Eso incluye legislación europea». «Si eso me deja sin tokens, lo dejamos».

## Qué cambia
- La edición arranca a las 06:05. La recogida de titulares de las 06:00 ya existía.
- Escribe Opus y comprueba Fable, con un solo agente, antes de escribir en el portal o en la web. Reglas en `docs/doble-comprobacion.md`; selección, formato y resumen en `src/comprobado.py`.
- La redacción horaria y las ediciones extra hacen lo mismo con lo importante. Las noticias menores no, por tokens.
- El resultado queda en `data/comprobado/`; de ahí lo toman la revista y Conocimiento.

## Qué no cambia
La hora de cierre, la espera al BOE (07:50), la firma ni la publicación automática con aviso. La edición nunca se para por falta del segundo modelo.

## Qué verás tú
El aviso de cada mañana dirá cuántas piezas se comprobaron dos veces, cuántas se corrigieron y cuáles no salieron.
