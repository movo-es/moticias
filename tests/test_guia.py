"""La guía interactiva del gestor (cambio guia-interactiva): se carga solo tras entrar y cada rol del gestor está en su guion."""
import json, pathlib, re

RAIZ = pathlib.Path(__file__).resolve().parent.parent
HTML = (RAIZ / "app/public/gestor/index.html").read_text(encoding="utf-8")
GUION = json.loads((RAIZ / "app/public/gestor/guia/moticias.json").read_text(encoding="utf-8"))

# Solo tras entrar: la llamada va justo después de pintar la cuenta, dentro de arrancar().
assert re.search(r"pintarCuenta\(est\);[^\n]*\n\s*cargarGuia\(est\.rol\);", HTML)
assert "<script src=\"/gestor/guia/guia.js\"" not in HTML, "la guía no se carga sin sesión"
assert (RAIZ / "app/public/gestor/guia/guia.js").read_text(encoding="utf-8").startswith("/*! Guía interactiva")

# Cada rol del gestor tiene su entrada en el guion.
roles = re.search(r"const ROL_PANTALLA = \{([^}]*)\}", HTML).group(1)
for rol in re.findall(r"(\w+):", roles):
    assert rol in GUION["papeles"], f"falta el rol {rol} en el guion"

# Cada enlace del guion abre una vista que existe en el menú del gestor.
vistas = set(re.findall(r'data-v="(\w+)"', HTML))
for ir in re.findall(r'"ir":\s*"([^"]+)"', json.dumps(GUION)):
    if ir == "/prensa/":  # la sala de prensa de los clientes: página propia, sin cuenta del gestor
        assert (RAIZ / "app/public/prensa/index.html").exists()
        continue
    m = re.search(r"vista=(\w+)", ir)
    assert m and m.group(1) in vistas, f"{ir} no abre ninguna vista del gestor"
print("guía del gestor: bien")

# Nada de lo que llega al navegador nombra cómo se coordina el grupo por dentro (decisión de Rainer, 07-12-2026).
for f in ("app/public/gestor/index.html", "app/public/gestor/guia/guia.js", "app/public/gestor/guia/moticias.json"):
    t = (RAIZ / f).read_text(encoding="utf-8").lower()
    for mal in ("movo-es/centro", "centro de coordinaci", "del ecosistema"):
        assert mal not in t, f"{f} nombra «{mal}»"
print("guía del gestor: discreción bien")
