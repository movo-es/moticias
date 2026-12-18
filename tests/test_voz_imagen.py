"""«La voz del editor»: rechazar la imagen candidata, elegir otra entre las alternativas o pedir otras (cambio voz-cambiar-imagen,
18-12-2026; Rainer: «No hay manera de rechazar y elegir o que me propongas otra imagen»).
python3 -I tests/test_voz_imagen.py"""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [R + "/api", R + "/src"]
import gestor as GS  # noqa: E402

GS.G.urls_fotos = lambda: {"esso.jpg": "https://g/esso.jpg", "repsol-a.jpg": "https://g/a.jpg", "repsol-b.jpg": "https://g/b.jpg"}
GS.gh = lambda *a, **k: (404, {})
a = {"kind": "opinion", "status": "pendiente", "image": {"src": "img/esso.jpg", "credit": "X"},
     "image_alternativas": [{"src": "img/repsol-a.jpg", "credit": "A"}, {"src": "img/no-existe.jpg"}, {"src": "img/repsol-b.jpg", "credit": "B"}]}

v = GS._imagenes_voz(a)
assert v["image"]["src"] == "img/esso.jpg" and [x["n"] for x in v["alternativas"]] == [0, 2], "las alternativas que no existen no se ofrecen"

assert GS._cambiar_imagen_voz(a, {"rechazar": True, "pista": "una gasolinera de Repsol"}, "Rainer")
assert a["voz"]["imagenes_rechazadas"] == ["img/esso.jpg"] and a["voz"]["imagen_pedida"]["pista"] == "una gasolinera de Repsol"
assert a["image"]["src"] == "img/esso.jpg", "rechazar no deja la columna sin imagen mientras llegan otras"
print("ok: rechazar anota la imagen y la pista")

assert GS._cambiar_imagen_voz(a, {"elegir": 0}, "Rainer")
assert a["image"]["src"] == "img/repsol-a.jpg" and a["image_alternativas"][0]["src"] == "img/esso.jpg", "la de antes pasa a alternativa"
assert "imagen_pedida" not in a["voz"] and a["revisiones"][-1]["accion"] == "elige otra imagen"
try:
    GS._cambiar_imagen_voz(a, {"elegir": 1}, "Rainer")  # ahora la 1 es la que no existe
    raise AssertionError("eligió una imagen que no se encuentra")
except ValueError:
    pass
try:
    GS._cambiar_imagen_voz(a, {"elegir": 9}, "Rainer")
    raise AssertionError("eligió una alternativa que no hay")
except ValueError:
    pass
assert GS._cambiar_imagen_voz(a, {}, "Rainer") == ""
print("ok: elegir cambia la imagen y la anterior queda como alternativa")

H = open(R + "/app/public/gestor/index.html", encoding="utf-8").read()
assert "data-voz-cambiar" in H and "No me gusta: cambiar imagen" in H and 'accion: "imagen"' in H and "OTRAS IMÁGENES" in H
print("ok: la tarjeta y la ventana de aprobar ofrecen «Cambiar imagen»")
