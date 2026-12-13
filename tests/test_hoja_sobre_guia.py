"""La hoja de confirmación (Aprobar una columna, etc.) y los avisos van POR ENCIMA de la guía interactiva.
Con la guía abierta en el móvil, la hoja quedaba debajo: solo se veía el velo oscuro y «Aprobar» no hacía nada (13-12-2026).
python3 -I tests/test_hoja_sobre_guia.py"""
import os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = open(R + "/app/public/gestor/index.html", encoding="utf-8").read()
G = open(R + "/app/public/gestor/guia/guia.js", encoding="utf-8").read()
def z(css, sel):
    m = re.search(re.escape(sel) + r"\{[^}]*?z-index:(\d+)", css); assert m, sel; return int(m.group(1))
guia = max(int(x) for x in re.findall(r"z-index:(\d+)", G))
assert z(H, ".q-velo") > guia, "el velo de la hoja tiene que tapar la guía"
assert z(H, ".q-hoja") > z(H, ".q-velo"), "la hoja va encima de su velo"
assert z(H, "#aviso") > z(H, ".q-hoja"), "los avisos se leen también con una hoja abierta"
assert 'id="v-falta"' in H, "la hoja de Aprobar dice qué casilla falta"
print("ok: hoja y avisos por encima de la guía")

# La lista de «La voz del editor» lee las pendientes frescas de GitHub, no del despliegue (13-12-2026):
# si no, una columna recién aprobada seguía saliendo como pendiente.
API = open(R + "/api/gestor.py", encoding="utf-8").read()
cuerpo = API.split("def voz_propuestas():", 1)[1].split("\ndef ", 1)[0]
assert "leer(os.path.relpath(f, ROOT))" in cuerpo, "voz_propuestas tiene que leer frescas las pendientes"
print("ok: la lista de pendientes lee de GitHub")
