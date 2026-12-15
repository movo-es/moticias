"""La foto candidata de «La voz del editor» se ve en el gestor desplegado, y una que no existe nunca llega rota a la aprobación.
En Vercel el despliegue no lleva portal/ (.vercelignore): la lista foto → URL de Ghost se leía del disco, no estaba, y la foto
caía a una copia del repositorio que no existe: icono de imagen rota («Sin foto», Rainer, 15-12-2026).
python3 -I tests/test_foto_candidata.py"""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [R + "/api", R + "/src"]
import gestor as GS  # noqa: E402

GS.G.urls_fotos = lambda: {"en-ghost.jpg": "https://storage.ghost.io/x/en-ghost.jpg"}
GS.gh = lambda metodo, ruta, *a, **k: (200, {}) if "en-repo.jpg" in ruta else (404, {})
assert GS.FOTOS_GHOST_URL("img/en-ghost.jpg") == "https://storage.ghost.io/x/en-ghost.jpg", "la de Ghost, aunque el disco no tenga la lista"
assert GS.FOTOS_GHOST_URL("img/en-repo.jpg").startswith("https://raw.githubusercontent.com/"), "si solo está en el repositorio, su copia"
assert GS.FOTOS_GHOST_URL("img/no-existe.jpg") is None, "ni en Ghost ni en el repositorio: ninguna URL (nada de foto rota)"
print("ok: la foto candidata sale de Ghost o del repositorio, o de ningún sitio")

H = open(R + "/app/public/gestor/index.html", encoding="utf-8").read()
assert "p.foto_rota" in H and "onerror=" in H, "la tarjeta avisa de la foto que no está y de la que no carga"
API = open(R + "/api/gestor.py", encoding="utf-8").read()
assert "la imagen candidata de esta columna no se encuentra" in API, "el servidor no deja aprobar con la foto que no existe"
print("ok: una columna con la foto rota no se aprueba")
