# Revista MOTICIAS

Parte de MOTICIAS que se gestiona sola: hace, con lo ya publicado en moticias.com, un **diario** de dos páginas (laborables) y una **revista semanal**. No publica ni envía nada; escribe PDF en `work/revista/`.

| Qué | Dónde |
|---|---|
| Generador | `src/revista.py` |
| Diseño (colores, letras, rejilla) | `revista/estilo.css` |
| Reparto del texto en columnas y páginas | `revista/maqueta.js` |
| De HTML a PDF | `revista/pdf.cjs` |
| Plan de cada número semanal | `revista/numeros/NNN.json` |
| Ilustración de cada portada | `revista/portadas/NNN.svg` |
| Letras: Newsreader e IBM Plex (licencia OFL) | `revista/fuentes/` |
| Códigos QR: qrcode-generator (licencia MIT) | `revista/lib/` |

```
cd /home/user/moticias && python3 -I src/revista.py diario
cd /home/user/moticias && python3 -I src/revista.py semanal --numero 1
```

El paso a paso para preparar un número, en `.claude/commands/revista.md`. Las reglas, en `openspec/specs/revista/spec.md`.

## Lo que hace reconocible la revista
- El **carril**: banda lateral con la línea discontinua de la carretera, en todas las páginas. Amarillo en tierra y en lo común, verde agua en mar, azul en aire.
- La **cabecera** MOTICIAS a todo el ancho, con la O como rueda.
- **Portada ilustrada**: un solo objeto de la movilidad convertido en la idea de la semana, dibujado en vectores. Nunca una foto de archivo.
- **La voz del editor abre siempre**, sobre amarillo, en la página 3.
