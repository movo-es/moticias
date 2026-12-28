#!/usr/bin/env python3
"""Prepara la foto de una portada a sangre: la abre (JPEG, PNG o HEIC del iPhone), la recorta en vertical y le quita los datos ocultos.

  python3 -I src/portada_foto.py original.heic 2027-01-tierra [--x 0.5] [--y 0.5]   → revista/portadas/2027-01-tierra.jpg

--x y --y dicen qué parte se conserva: 0 es el borde izquierdo (o el de arriba) y 1, el derecho (o el de abajo).
El fichero sale sin ubicación, fecha ni aparato: el repositorio es público. Una foto pequeña no se amplía: se rechaza.
Necesita Pillow y, para HEIC, `pip install --break-system-packages pillow-heif`.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import revista as R  # noqa: E402

FINAL = (1860, 2631)  # un A4 a 225 puntos por pulgada


def caja(ancho, alto, x=.5, y=.5):
    """El mayor recorte con la proporción del A4, colocado donde se pide."""
    w = min(ancho, round(alto * FINAL[0] / FINAL[1]))
    h = min(alto, round(ancho * FINAL[1] / FINAL[0]))
    i, j = round((ancho - w) * min(max(x, 0), 1)), round((alto - h) * min(max(y, 0), 1))
    return i, j, i + w, j + h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("original")
    ap.add_argument("nombre")
    ap.add_argument("--x", type=float, default=.5)
    ap.add_argument("--y", type=float, default=.5)
    a = ap.parse_args()
    from PIL import Image, ImageOps
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except ImportError:
        pass
    im = ImageOps.exif_transpose(Image.open(a.original)).convert("RGB")
    c = caja(*im.size, a.x, a.y)
    m = (c[2] - c[0], c[3] - c[1])
    if m[0] < R.FOTO_MIN[0] or m[1] < R.FOTO_MIN[1]:
        sys.exit("Recortada mide %d × %d y hacen falta al menos %d × %d: busca otra más grande" % (m + R.FOTO_MIN))
    limpia = Image.new("RGB", FINAL)
    limpia.paste(im.crop(c).resize(FINAL, Image.LANCZOS))
    p = os.path.join(R.REV, "portadas", a.nombre + ".jpg")
    limpia.save(p, "JPEG", quality=87, optimize=True)
    print(p, "%d × %d, recorte de %d × %d" % (FINAL + m))


if __name__ == "__main__":
    main()
