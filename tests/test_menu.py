"""Menú del gestor en una sola fila (cambio menu-agrupado, 7-12-2026; norma común del centro, docs/normas/menus.md)."""
import re, pathlib
HTML = (pathlib.Path(__file__).resolve().parent.parent / "app/public/gestor/index.html").read_text(encoding="utf-8")
nav = HTML[HTML.index('<nav id="nav"'):HTML.index("</nav>")]
assert HTML.index('<nav id="nav"') < HTML.index('<div id="cuenta"') < HTML.index("</header>"), "el menú va en la misma fila que la cuenta"
vistas = re.findall(r'data-v="(\w+)"', nav)
ir = re.search(r"\(\{(inicio:verInicio.*?)\}\)\[v\]", HTML).group(1)
for v in re.findall(r"(\w+):ver\w+", ir):
    if v != "seguimiento":  # «seguimiento» se abre desde Publicidad
        assert v in vistas, f"la vista {v} no está en el menú"
assert len(vistas) == len(set(vistas)), "una vista repetida en el menú"
for b in re.findall(r'<div class="hoja">(.*?)</div>', nav, re.S):
    for boton in re.findall(r"<button[^>]*>.*?</button>", b, re.S):
        assert "<small>" in boton, f"opción sin su «para qué»: {boton[:60]}"
assert "function ajustaGrupos" in HTML and "ajustaGrupos();" in HTML, "los grupos vacíos por rol no se esconden"
print("ok: menú agrupado,", len(vistas), "vistas")
