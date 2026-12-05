# Capacidad: edicion-apetam (delta)

## ADDED Requisito: edición de socio configurada fuera del código
La edición «Moticias Apetam» se define en `verticals/socios/apetam.json` (marca, filtro por modos de transporte, temas y territorios, secciones, fuentes diarias). Cambiar de socio o de filtro no toca el código.

#### Escenario: pieza de autobús de Andalucía
- CUANDO se publica una pieza con `modos` que incluye `autobus` y `territorios` que incluye `andalucia`
- ENTONCES aparece en la edición, en el feed `apetam.json` y en el boletín semanal; y si menciona Málaga o su provincia, va primero.

#### Escenario: pieza de mercancías
- CUANDO una pieza es de carretera pero trata de camiones o mercancías
- ENTONCES no entra en la edición.

## ADDED Requisito: selector por los tres ejes
`src/selector.py` acepta en los filtros de un perfil `modos_transporte`, `temas` y `territorios`; una pieza pasa si coincide en al menos un valor de cada eje pedido. Los perfiles sin esos filtros siguen igual.

## ADDED Requisito: hecho diario sin forzar
Con el socio activo, la edición diaria busca cada día al menos un hecho del filtro en sus fuentes primarias. Si no hay ninguno, no se escribe nada para cumplir.

## ADDED Requisito: independencia
La página de la edición dice que la redacción es independiente y que el socio no elige ni revisa las piezas. Los comunicados del socio van por la sala de prensa, marcados.
