#!/usr/bin/env python3
"""Fotos con licencia libre cuando el banco de siempre (Openverse) limita las consultas (22-12-2026, cambio `fotos-que-no-bloquean`).

Una pieza escrita y verificada no se queda parada por una foto. Orden: Openverse → Wikimedia Commons por categorías →
fototeca propia (`portal/img/`). Commons se lee por sus páginas públicas de categoría y de fichero, que su robots.txt admite;
nunca por el buscador (`/w/`), despacio (una petición cada 6 s) y respetando su `Retry-After`.

    python3 -I src/fotos.py esperando                          piezas escritas que solo esperan foto
    python3 -I src/fotos.py fototeca tranvia barcelona         fotos propias que casan, con las veces que se han usado
    python3 -I src/fotos.py categoria "Euskotren Tranbia" …    ficheros y subcategorías de una categoría de Commons
    python3 -I src/fotos.py ficha "File:Nombre.jpg" …          autor, licencia, fecha y tamaño
    python3 -I src/fotos.py guardar "File:Nombre.jpg" mi-slug  baja la foto a portal/img/ y anota su crédito
    python3 -I src/fotos.py poner <id-pieza> mi-slug "Texto alternativo"   la pone en la pieza y la deja publicada

Antes de `guardar` y de `poner` hay que MIRAR la foto: motivo concreto, sin rostros reconocibles, sin menores.
Solo entran CC0, dominio público, CC BY y CC BY-SA.
"""
import glob
import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "portal", "img")
CREDITOS = os.path.join(IMG, "credits.json")
UA = "Moticias/1.0 (https://www.moticias.com; redaccion@moticias.com)"
PAUSA = 6
_ultima = [0.0]


def bajar(url, intentos=9):
    """GET con pausa entre peticiones y respeto del `Retry-After`. None si no contesta bien."""
    for n in range(intentos):
        time.sleep(max(0, _ultima[0] + PAUSA - time.time()))
        _ultima[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503):
                return None
            espera = e.headers.get("Retry-After") or ""
            time.sleep(min(60, int(espera) if espera.isdigit() else 10 * (n + 1)))
        except OSError:
            time.sleep(3)
    return None


def _pagina(titulo):
    return "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(titulo.replace(" ", "_"), safe=":/(),'")


def _texto(trozo):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", trozo or ""))).strip()


def leer_categoria(doc):
    """({fichero, miniatura, ancho, alto}, [subcategorías]) de la página HTML de una categoría."""
    ficheros = []
    for caja in re.split(r'<li class="gallerybox"', doc)[1:]:
        t = re.search(r'title="(File:[^"]+)"', caja)
        s = re.search(r'src="([^"]+/thumb/[^"]+)"', caja)
        w = re.search(r'data-file-width="(\d+)" data-file-height="(\d+)"', caja)
        if t and s and w:
            ficheros.append({"fichero": html.unescape(t.group(1)), "miniatura": html.unescape(s.group(1)).split("?")[0],
                             "ancho": int(w.group(1)), "alto": int(w.group(2))})
    subs = [html.unescape(x) for x in re.findall(r'CategoryTreeItem.{0,300}?title="Category:([^"]+)"', doc, re.S)]
    return ficheros, subs


def licencia_admitida(corta):
    """La licencia normalizada si sirve para un medio con publicidad (sin NC ni ND); None si no."""
    c = re.sub(r"\s+", " ", corta or "").strip()
    if re.search(r"\b(NC|ND)\b", c, re.I):
        return None
    m = re.match(r"CC BY(-SA)? (\d\.\d)", c)
    if m:
        return "CC BY%s %s" % (m.group(1) or "", m.group(2))
    if re.match(r"CC0|CC-0", c, re.I):
        return "CC0 1.0"
    if re.match(r"(public domain|dominio p)", c, re.I):
        return "Dominio público"
    return None


def leer_ficha(doc, titulo):
    """Autor, licencias, fecha y original de la página HTML de un fichero."""
    doc = doc.replace("&#95;", "_")

    def celda(ident):
        m = re.search(r'id="%s".*?</td>\s*<td[^>]*>(.*?)</td>' % ident, doc, re.S)
        return _texto(m.group(1)) if m else ""
    lic = [_texto(x) for x in re.findall(r'class="licensetpl_short"[^>]*>(.*?)</span>', doc, re.S)]
    enlaces = [_texto(x) for x in re.findall(r'class="licensetpl_link"[^>]*>(.*?)</span>', doc, re.S)]
    buenas = [(licencia_admitida(x), enlaces[i] if i < len(enlaces) else "") for i, x in enumerate(lic)]
    buenas = [x for x in buenas if x[0]]
    orig = re.search(r'class="fullImageLink"[^>]*><a href="([^"?]+)', doc)
    tam = re.search(r'data-file-width="(\d+)" data-file-height="(\d+)"', doc)
    return {"titulo": titulo, "autor": celda("fileinfotpl_aut")[:160], "fecha": celda("fileinfotpl_date")[:60],
            "descripcion": celda("fileinfotpl_desc")[:300], "licencias": lic, "licencia": buenas[0][0] if buenas else None,
            "licencia_url": buenas[0][1] if buenas else "", "original": orig.group(1) if orig else None,
            "ancho": int(tam.group(1)) if tam else 0, "alto": int(tam.group(2)) if tam else 0, "pagina": _pagina(titulo)}


def url_ancho(original, ancho_real):
    """Miniatura estándar de Wikimedia de 1280 px; si el original no llega, el original entero. Nunca menos ancho del que hay:
    Google solo enseña la foto en grande desde 1200 px (cambio mas-visitas, 25-12-2026)."""
    if ancho_real > 1280:
        m = re.match(r"(https://upload\.wikimedia\.org/wikipedia/commons)/(./../)([^/]+)$", original)
        if m:
            return "%s/thumb/%s%s/1280px-%s" % (m.group(1), m.group(2), m.group(3), m.group(3))
    return original


def _llano(t):
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


def articulos():
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "articles", "*.json"))):
        with open(f, encoding="utf-8") as fh:
            yield f, json.load(fh)


def esperando():
    return [(a["id"], a.get("title")) for _, a in articulos()
            if a.get("status") == "pendiente" and not (a.get("image") or {}).get("src")]


def fototeca(palabras):
    usos = {}
    alts = {}
    for _, a in articulos():
        im = a.get("image") or {}
        if im.get("src"):
            usos.setdefault(im["src"], []).append(a.get("published_at") or "")
            alts[im["src"]] = im.get("alt")
    creditos = json.load(open(CREDITOS, encoding="utf-8"))
    pal = [_llano(p) for p in palabras]
    for n in sorted(os.listdir(IMG)):
        if not n.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        src, slug = "img/" + n, os.path.splitext(n)[0]
        t = _llano(" ".join([slug, alts.get(src) or "", str((creditos.get(slug) or {}).get("title"))]))
        if all(p in t for p in pal):
            yield {"slug": slug, "alt": alts.get(src), "usos": len(usos.get(src, [])), "ultimo": max(usos.get(src) or [""])[:10]}


def guardar(titulo, slug):
    f = leer_ficha((bajar(_pagina(titulo)) or b"").decode("utf-8", "replace"), titulo)
    if not f["licencia"] or not f["original"]:
        raise SystemExit("No se guarda: licencia no admitida o ficha ilegible (%s)" % f["licencias"])
    if not re.fullmatch(r"[a-z0-9-]{4,80}", slug):
        raise SystemExit("El nombre solo admite minúsculas, cifras y guiones")
    creditos = json.load(open(CREDITOS, encoding="utf-8"))
    ruta = os.path.join(IMG, slug + ".jpg")
    if slug in creditos or os.path.exists(ruta):
        raise SystemExit("Ya hay una foto con ese nombre")
    if not re.search(r"\.jpe?g$", f["original"], re.I):
        raise SystemExit("Solo JPEG")
    datos = bajar(url_ancho(f["original"], f["ancho"]))
    if not datos or datos[:2] != b"\xff\xd8":
        raise SystemExit("No se ha podido bajar la imagen")
    with open(ruta, "wb") as fh:
        fh.write(datos)
    creditos[slug] = {"query": "", "title": re.sub(r"^File:|\.jpe?g$", "", titulo, flags=re.I), "creator": f["autor"], "creator_url": "",
                      "license": f["licencia"], "license_version": "", "license_url": f["licencia_url"], "source": f["pagina"],
                      "provider": "wikimedia", "width": f["ancho"], "height": f["alto"], "openverse_id": ""}
    with open(CREDITOS, "w", encoding="utf-8") as fh:
        json.dump(creditos, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    return f


def imagen_de(slug, alt):
    """El campo `image` de una pieza a partir de la fototeca: el que ya usó otra pieza o el de credits.json."""
    src = "img/%s.jpg" % slug
    if not os.path.exists(os.path.join(ROOT, "portal", src)):
        raise SystemExit("No existe portal/" + src)
    for _, a in articulos():
        im = a.get("image") or {}
        if im.get("src") == src and im.get("credit"):
            return dict({k: im[k] for k in ("credit", "license", "source", "source_url") if im.get(k)}, src=src, alt=alt)
    c = json.load(open(CREDITOS, encoding="utf-8"))[slug]
    lic = c["license"]
    if not lic.upper().startswith(("CC", "DOMINIO")):
        lic = "CC " + lic.upper()
    return {"src": src, "alt": alt, "credit": c["creator"], "license": (lic + " " + (c.get("license_version") or "")).strip(), "source": c["source"]}


def poner(ident, slug, alt):
    ruta = os.path.join(ROOT, "data", "articles", ident + ".json")
    with open(ruta, encoding="utf-8") as fh:
        previo = fh.read()
    a = json.loads(previo)
    a["image"] = imagen_de(slug, alt)
    if a.get("status") == "pendiente":
        a["status"] = "publicado"
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(a, fh, ensure_ascii=False, indent=2 if previo.startswith('{\n  "') else 1)  # la sangría que ya tenía
        fh.write("\n" if previo.endswith("\n") else "")
    return a


def main(args):
    orden, resto = (args[0] if args else ""), args[1:]
    if orden == "esperando":
        for i, t in esperando():
            print(i, "|", t)
    elif orden == "fototeca":
        for x in fototeca(resto):
            print("%(slug)s | %(alt)s | usos %(usos)s, último %(ultimo)s" % x)
    elif orden == "categoria" and resto:
        for c in resto:
            doc = bajar(_pagina("Category:" + c))
            if not doc:
                print("## %s: no existe o no contesta" % c)
                continue
            fs, subs = leer_categoria(doc.decode("utf-8", "replace"))
            print("## %s: %d ficheros; subcategorías: %s" % (c, len(fs), "; ".join(subs[:40]) or "ninguna"))
            for f in fs:
                if f["ancho"] >= 1000 and f["ancho"] > f["alto"]:
                    print("%(fichero)s | %(ancho)sx%(alto)s | %(miniatura)s" % f)
    elif orden == "ficha" and resto:
        for t in resto:
            print(json.dumps(leer_ficha((bajar(_pagina(t)) or b"").decode("utf-8", "replace"), t), ensure_ascii=False, indent=1))
    elif orden == "guardar" and len(resto) == 2:
        print(json.dumps(guardar(*resto), ensure_ascii=False, indent=1))
    elif orden == "poner" and len(resto) == 3:
        print("Puesta en", poner(*resto)["id"])
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
