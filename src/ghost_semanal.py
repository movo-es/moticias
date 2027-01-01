#!/usr/bin/env python3
"""MOTICIAS Semanal: la página pública del semanario, `moticias.com/semanal/`, con sus números y los datos de la publicación.

El semanario tiene nombre propio para poder pedir su ISSN (Rainer, 1-1-2027; cambio `moticias-semanal`). El nombre, el ISSN,
el editor y el interruptor están en `verticals/movilidad.json → revista.semanal`. Los números publicados, en
`data/semanal/numeros.json`; sus ficheros, en `app/public/semanal/` (se sirven en app.moticias.com/semanal/).

  python3 -I src/ghost_semanal.py                    # comprueba y deja una vista previa en work/semanal/
  python3 -I src/ghost_semanal.py publicar 2026-s53  # pasa a público el PDF y el EPUB ya hechos de ese número

Publicar un número no lo escribe: copia el PDF y el EPUB que hicieron `src/revista.py` y `src/revista_epub.py`. Un número
marcado «prueba» no se publica. Nada se borra: un número que se retira lleva `"retirado": true` y deja de salir.
"""
import hashlib
import html
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://www.moticias.com"
INDICE = os.path.join(ROOT, "data", "semanal", "numeros.json")
PUBLICO = os.path.join(ROOT, "app", "public", "semanal")
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
E = html.escape

CSS = ("<style>.ms-n{display:grid;grid-template-columns:150px 1fr;gap:20px;align-items:start;margin:0 0 28px;padding-top:18px;border-top:2px solid #0b1b3f}"
       ".ms-n img{width:150px;height:auto;display:block;box-shadow:0 2px 10px rgba(11,27,63,.25)}.ms-n h3{margin:2px 0 6px;font-size:1.25em;line-height:1.2}"
       ".ms-k{font:600 .72em/1.3 ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:#5e6a85;margin:0}"
       ".ms-b{display:flex;flex-wrap:wrap;gap:10px;margin-top:12px}.ms-b a{display:block;background:#0b1b3f;color:#fff!important;text-decoration:none;padding:10px 14px;border-radius:4px;font-weight:700;line-height:1.25}"
       ".ms-b a small{display:block;font-weight:400;opacity:.85}.ms-d{background:#f4f6fb;padding:16px 18px;margin-top:10px}.ms-d p{margin:0 0 6px}"
       "@media(max-width:520px){.ms-n{grid-template-columns:96px 1fr;gap:14px}.ms-n img{width:96px}}</style>")


def vertical():
    with open(os.path.join(ROOT, "verticals", "movilidad.json"), encoding="utf-8") as f:
        return json.load(f)


def cfg(v=None):
    return ((v or vertical()).get("revista") or {}).get("semanal") or {}


def activa(v=None):
    return cfg(v).get("activa") is True


def leer():
    if not os.path.exists(INDICE):
        return {"numeros": []}
    with open(INDICE, encoding="utf-8") as f:
        return json.load(f)


def fecha_larga(iso):
    a, m, d = (int(x) for x in iso[:10].split("-"))
    return "%d de %s de %d" % (d, MESES[m - 1], a)


def rotulo(sem):
    a, n = sem.split("-s")
    return "Semana %d · %s" % (int(n), a)


def _peso(b):
    return ("%.1f MB" % (b / 1e6)).replace(".", ",") if b >= 1e6 else "%d KB" % round(b / 1e3)


def visibles(d):
    return sorted((n for n in d.get("numeros", []) if not n.get("retirado")), key=lambda n: n["fecha"], reverse=True)


def validar(d, c):
    err = []
    for k in ("titulo", "issn", "slug", "descargas", "editor", "direccion", "responsable"):
        if not c.get(k):
            err.append("falta revista.semanal.%s en el vertical" % k)
    vistos = set()
    for n in d.get("numeros", []):
        for k in ("id", "fecha", "titular", "pdf", "epub", "portada"):
            if not n.get(k):
                err.append("al número %s le falta «%s»" % (n.get("id", "?"), k))
        if n.get("id") in vistos:
            err.append("el número %s está dos veces" % n["id"])
        vistos.add(n.get("id"))
        for k in ("pdf", "epub", "portada"):
            if n.get(k) and os.path.isdir(PUBLICO) and not os.path.exists(os.path.join(PUBLICO, n[k])):
                err.append("no está el fichero %s del número %s" % (n[k], n["id"]))
    return err


def respuesta(c):
    """La respuesta directa que abre la página (40–60 palabras)."""
    return ("%s es el semanario de MOTICIAS. Cada lunes reúne en una revista las mejores piezas de la semana sobre el transporte de personas "
            "y mercancías por tierra, mar y aire, con La voz del editor, las cifras de la semana y lo que viene. Cada número se descarga en PDF y en EPUB."
            % c["titulo"])


def construir(d=None, v=None):
    c, d = cfg(v), d if d is not None else leer()
    nums, resp, url, dl = visibles(d), respuesta(cfg(v)), "%s/%s/" % (BASE, c["slug"]), c["descargas"].rstrip("/")
    fichas = ""
    for n in nums:
        fichas += ('<article class="ms-n"><a href="%s/%s"><img src="%s/%s" alt="Portada de %s, %s" width="300" height="424" loading="lazy"></a><div>'
                   '<p class="ms-k">%s · %s</p><h3>%s</h3><p>%s</p><div class="ms-b"><a href="%s/%s">PDF<small>para leer en pantalla o imprimir · %s</small></a>'
                   '<a href="%s/%s">EPUB<small>para el libro electrónico · %s</small></a></div></div></article>') % (
            dl, E(n["pdf"]), dl, E(n["portada"]), E(c["titulo"]), E(rotulo(n["id"]).lower()), E(rotulo(n["id"])), E(fecha_larga(n["fecha"])),
            E(n["titular"]), E(n.get("texto", "")), dl, E(n["pdf"]), _peso(n.get("pdf_bytes", 0)), dl, E(n["epub"]), _peso(n.get("epub_bytes", 0)))
    primero = min(nums, key=lambda n: n["fecha"]) if nums else None
    datos_pub = ('<div class="ms-d"><p><b>Título:</b> %s.</p><p><b>Periodicidad:</b> semanal, los lunes.%s <b>Idioma:</b> español.</p>'
                 '<p><b>Edita:</b> %s, %s.</p><p><b>Responsable editorial:</b> %s.</p><p><b>Soporte:</b> en línea, en esta dirección, con edición en PDF y en EPUB. %s.</p></div>'
                 '<p>Es una publicación distinta del diario <a href="%s/">MOTICIAS</a>, del mismo editor. Sus piezas se han publicado antes en moticias.com, cada una con sus fuentes.</p>') % (
        E(c["titulo"]), " <b>Primer número:</b> %s, %s." % (E(rotulo(primero["id"]).lower().replace(" · ", " de ")), E(fecha_larga(primero["fecha"]))) if primero else "",
        E(c["editor"]), E(c["direccion"]), E(c["responsable"]), E(c["issn"]), BASE)
    cuerpo = ('<h1>%s</h1><p>%s</p><h2>Todos los números</h2>%s<h2>Datos de la publicación</h2>%s' % (
        E(c["titulo"]), E(resp), fichas or "<p>El primer número se publica aquí en cuanto esté listo.</p>", datos_pub))
    ld = {"@context": "https://schema.org", "@type": "Periodical", "name": c["titulo"], "url": url, "description": resp, "inLanguage": "es-ES",
          "publisher": {"@type": "Organization", "name": c["editor"], "url": "https://avionline.es/", "sameAs": [BASE + "/"]},
          "hasPart": [{"@type": "PublicationIssue", "issueNumber": n["id"], "name": "%s · %s" % (c["titulo"], rotulo(n["id"])), "datePublished": n["fecha"],
                       "url": "%s/%s" % (dl, n["pdf"])} for n in nums]}
    import re
    m = re.search(r"\b\d{4}-\d{3}[\dXx]\b", c["issn"])
    if m:
        ld["issn"] = m.group(0)
    huella = hashlib.sha1((cuerpo + json.dumps(ld, ensure_ascii=False, sort_keys=True)).encode("utf-8")).hexdigest()[:12]
    from ediciones_especiales import CSS_CABECERA
    return {"title": c["titulo"], "slug": c["slug"], "html": '<!--kg-card-begin: html--><div class="mt-semanal" data-huella="%s">%s\n%s\n</div><!--kg-card-end: html-->' % (huella, CSS, cuerpo),
            "custom_excerpt": resp[:300].rsplit(" ", 1)[0] if len(resp) > 300 else resp, "meta_description": (resp[:155].rsplit(" ", 1)[0] + "…") if len(resp) > 156 else resp,
            "codeinjection_head": CSS_CABECERA + '<script type="application/ld+json">%s</script>' % json.dumps(ld, ensure_ascii=False),
            "_huella": huella, "_ld": ld}


def al_dia(base_url, admin_key, v=None):
    """Cron ghost_al_dia: publica o rehace la página cuando cambia su huella. Nunca borra nada."""
    from ediciones_especiales import _html_en_ghost, _upsert_pagina
    v = v or vertical()
    if not activa(v):
        return {"ok": True, "apagada": True}
    err = validar(leer(), cfg(v))
    if err:
        return {"ok": False, "error": "; ".join(err)[:300]}
    pag = construir(v=v)
    if 'data-huella="%s"' % pag["_huella"] in _html_en_ghost(pag["slug"], base_url, admin_key):
        return {"ok": True, "al_dia": True}
    st, r = _upsert_pagina(pag, base_url, admin_key)
    return {"ok": st in (200, 201), "estado": st, "error": None if st in (200, 201) else str(r)[:300]}


def publicar(sem):
    """Pasa a público un número ya hecho: copia su PDF y su EPUB, saca la portada del PDF y lo apunta en el índice."""
    with open(os.path.join(ROOT, "revista", "numeros", sem + ".json"), encoding="utf-8") as f:
        num = json.load(f)
    if num.get("prueba"):
        sys.exit("El número %s está marcado «prueba»: no se publica." % sem)
    os.makedirs(PUBLICO, exist_ok=True)
    os.makedirs(os.path.dirname(INDICE), exist_ok=True)
    fila = {"id": sem, "fecha": num["fecha"], "antetitulo": num["portada"]["antetitulo"], "titular": " ".join(num["portada"]["titular"]), "texto": num["portada"]["texto"]}
    for ext in ("pdf", "epub"):
        o = os.path.join(ROOT, "work", "revista", "revista-moticias-%s.%s" % (sem, ext))
        if not os.path.exists(o):
            sys.exit("Falta %s: haz antes el número (src/revista.py semanal y src/revista_epub.py)." % o)
        nombre = "moticias-semanal-%s.%s" % (sem, ext)
        shutil.copyfile(o, os.path.join(PUBLICO, nombre))
        fila[ext], fila[ext + "_bytes"] = nombre, os.path.getsize(o)
    base = os.path.join(PUBLICO, "moticias-semanal-%s" % sem)
    subprocess.run(["pdftoppm", "-f", "1", "-l", "1", "-scale-to-x", "600", "-scale-to-y", "-1", "-jpeg", "-jpegopt", "quality=82", "-singlefile", base + ".pdf", base],
                   check=True, stderr=subprocess.DEVNULL)
    fila["portada"] = os.path.basename(base) + ".jpg"
    d = leer()
    d["numeros"] = [n for n in d.get("numeros", []) if n["id"] != sem] + [fila]
    d["numeros"].sort(key=lambda n: n["fecha"])
    with open(INDICE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("Publicado", sem, "·", fila["pdf"], _peso(fila["pdf_bytes"]), "·", fila["epub"], _peso(fila["epub_bytes"]))


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "publicar":
        publicar(sys.argv[2])
    c, d = cfg(), leer()
    err = validar(d, c)
    if err:
        sys.exit("\n".join(err))
    pag = construir(d)
    o = os.path.join(ROOT, "work", "semanal")
    os.makedirs(o, exist_ok=True)
    with open(os.path.join(o, "index.html"), "w", encoding="utf-8") as f:
        f.write('<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>%s</title>'
                '<body style="max-width:720px;margin:20px auto;padding:0 16px;font-family:system-ui">%s</body></html>'
                % (pag["title"], pag["html"].replace(c["descargas"].rstrip("/") + "/", "../../app/public/semanal/")))
    print(pag["slug"], "·", pag["title"], "·", len(visibles(d)), "números ·", pag["_huella"], "·", "pública" if activa() else "apagada (revista.semanal.activa)")


if __name__ == "__main__":
    main()
