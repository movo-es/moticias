---
description: Revista MOTICIAS — hace el diario de la mañana (PDF de 2 páginas, laborables) o prepara la revista semanal (portada ilustrada, La voz del editor y las mejores piezas), solo con lo ya publicado
---

Lee antes `revista/README.md` y `openspec/specs/revista/spec.md`. Todo sale de piezas publicadas: no se escribe información nueva ni se cambia ninguna pieza. El PDF se entrega a quien lo haya pedido; **no se manda a nadie más**. La dirección de quien lo recibe no se escribe en el repositorio.

## Diario (`/revista diario`)
1. `git pull` de `main` y `python3 -I src/revista.py diario`. Si contesta «festivo» (código 3), termina sin enviar nada. Si dice que la edición no está cerrada, espera a que llegue a `main` y repite; si no llega, se dice.
2. Tiene que dar `"paginas":2,"avisos":[]`. Con avisos no se entrega.
3. Mira las dos páginas (`pdftoppm -r 80 -png`): nada cortado, ningún hueco grande, fotos bien encuadradas.

## Semanal (`/revista semanal`)
1. **Elegir.** Piezas de los siete días: la última columna de «La voz del editor», una para portada y seis u ocho más, con tierra, mar y aire representados. Nunca comunicados ni contenido patrocinado.
2. **Portada.** Una idea, un titular de tres o cuatro palabras y una ilustración vectorial propia en `revista/portadas/NNN.svg` (190 × 297). El tercio de arriba queda libre para la cabecera y el de abajo para el texto. Sin rostros, marcas ni mapas inexactos. Colores: solo los de `revista/README.md`; un objeto naranja como mucho.
3. **Plan.** `revista/numeros/NNN.json`, tomando el anterior como modelo: `sumario`, `voz`, `cifras`, `articulo`, `breves`, `agenda`, `contra`. Gráficos: `columnas`, `barras`, `linea`, `relojes`, `nodo`; cada número tiene que estar escrito en la pieza y llevar su fuente. No repitas el mismo tipo de gráfico en páginas seguidas.
4. **Hacer y mirar.** `python3 -I src/revista.py semanal --numero N`. Páginas en múltiplo de cuatro y cero avisos. Mira **todas** las páginas. Si una pieza no cabe, baja `alto` u omite un apartado con `omitir` (la página lo dice y remite a la web); si sobra media página, sube `alto` o añade `grafico_final`.
5. Guarda plan e ilustración en el repositorio.
