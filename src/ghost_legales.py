#!/usr/bin/env python3
"""Páginas legales de moticias.com (`/aviso-legal/`, `/privacidad/`, `/cookies/`, `/como-trabajamos/`) desde docs/legal/.

Nacen apagadas: solo se publican con `verticals/movilidad.json → paginas_legales.activo: true`, que pone Rainer con su sí al
texto. El cron `ghost_al_dia` las publica o las rehace cuando cambia su huella; nunca borra una página.

  python3 -I src/ghost_legales.py              # comprueba los textos y deja una vista previa en work/legales/
"""
import datetime
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()


def vertical():
    with open(os.path.join(ROOT, "verticals", "movilidad.json"), encoding="utf-8") as f:
        return json.load(f)


def cfg(v=None):
    return (v or vertical()).get("paginas_legales") or {}


def activas(v=None):
    return cfg(v).get("activo") is True


def enlaces(v=None):
    """Lo que el pie de la web enlaza (m.js, apartado 11): vacío mientras las páginas no estén publicadas."""
    return [{"slug": p["slug"], "nombre": p["nombre"]} for p in cfg(v).get("paginas") or []] if activas(v) else []


def fecha_larga(iso):
    d = datetime.date.fromisoformat(iso)
    return "%d de %s de %d" % (d.day, MESES[d.month - 1], d.year)


def _bloques(md, version, v):
    """Un trozo entre «<!-- si nombre -->» y «<!-- fin -->» solo se publica con ese apartado del vertical activo; entonces cuenta su versión."""
    def pon(m):
        nonlocal version
        apartado = v.get(m.group(1)) or {}
        if apartado.get("activo") is not True:
            return ""
        version = max(version, apartado["version"])
        return m.group(2)
    md = re.sub(r"<!-- si (\w+) -->\n(.*?)<!-- fin -->\n", pon, md, flags=re.S)
    return md, version


def construir(p, c, v=None):
    from ghost_publish import md_to_html
    with open(os.path.join(ROOT, p["fichero"]), encoding="utf-8") as f:
        md, version = _bloques(f.read(), c["version"], v or vertical())
    m = re.match(r"# (.+)\n", md)
    if not m:
        raise ValueError("%s no empieza por «# Título»" % p["fichero"])
    if re.search(r"\[(?!.*?\]\(http)[^\]]*\](?!\()", md):
        raise ValueError("%s tiene huecos sin rellenar entre corchetes" % p["fichero"])
    cuerpo = md_to_html(md[m.end():]) + "\n<p><small>Versión del %s.</small></p>" % fecha_larga(version)
    huella = hashlib.sha1((m.group(1) + cuerpo + p["descripcion"]).encode("utf-8")).hexdigest()[:12]
    html = '<!--kg-card-begin: html--><div class="mt-legal" data-huella="%s">\n%s\n</div><!--kg-card-end: html-->' % (huella, cuerpo)
    return {"title": m.group(1).strip(), "slug": p["slug"], "html": html, "custom_excerpt": p["descripcion"],
            "meta_description": p["descripcion"], "show_title_and_feature_image": True, "_huella": huella}


def al_dia(base_url, admin_key, v=None):
    from ediciones_especiales import _html_en_ghost, _upsert_pagina
    v = v or vertical()
    if not activas(v):
        return {"ok": True, "apagadas": True}
    c, out = cfg(v), {}
    for p in c["paginas"]:
        pag = construir(p, c, v)
        if 'data-huella="%s"' % pag["_huella"] in _html_en_ghost(p["slug"], base_url, admin_key):
            out[p["slug"]] = {"ok": True, "al_dia": True}
            continue
        st, r = _upsert_pagina(pag, base_url, admin_key)
        out[p["slug"]] = {"ok": st in (200, 201), "estado": st, "error": None if st in (200, 201) else str(r)[:300]}
    return {"ok": all(x["ok"] for x in out.values()), "paginas": out}


def main():
    c = cfg()
    d = os.path.join(ROOT, "work", "legales")
    os.makedirs(d, exist_ok=True)
    for p in c["paginas"]:
        pag = construir(p, c)
        with open(os.path.join(d, p["slug"] + ".html"), "w", encoding="utf-8") as f:
            f.write('<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                    "<title>%s</title><h1>%s</h1>%s</html>" % (pag["title"], pag["title"], pag["html"]))
        print(p["slug"], "·", pag["title"], "·", pag["_huella"])
    print("Publicadas" if activas() else "Apagadas: esperan el sí de Rainer (verticals → paginas_legales.activo)")


if __name__ == "__main__":
    main()
