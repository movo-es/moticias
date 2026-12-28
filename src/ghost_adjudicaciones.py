#!/usr/bin/env python3
"""Adjudicaciones: moticias.com/adjudicaciones/ (encargo de Rainer, 28-12-2026, cambio adjudicaciones-valoradas).

Qué concursos de transporte se han resuelto: quién lo adjudicó, a quién, por cuánto y con cuántas ofertas, y los recursos que cambian
un resultado. Solo lo que dice el documento oficial que se enlaza, comprobado dos veces. La valoración («Qué enseña este concurso») no
está aquí: es de la suscripción y solo sale con sesión (src/adjudicaciones.py, api/iq.py). La publica el cron `ghost_al_dia` si
`adjudicaciones.activa`.

  python3 -I src/ghost_adjudicaciones.py vista [AAAA-MM-DD]   # vista previa en work/adjudicaciones/adjudicaciones.html, aunque esté apagada
"""
import hashlib
import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adjudicaciones as AD  # noqa: E402
from ghost_huelgas import BASE, _enlace, _f, hoy_madrid  # noqa: E402
from ghost_iq import numero  # noqa: E402
from ghost_legales import fecha_larga  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG = "adjudicaciones"
TITULO = "Adjudicaciones de transporte"
ZONA = "https://app.moticias.com/suscriptores/#adjudicaciones"
A_LA_VISTA = 20
MEDIO = {"tierra": "Tierra", "mar": "Mar", "aire": "Aire", "varios": "Varios medios"}
E = html.escape

PREGUNTAS = [
    ("¿Qué sale aquí?", "Concursos de transporte y movilidad ya resueltos: adjudicaciones, concursos que quedan desiertos y recursos o sentencias que cambian un resultado. "
     "No están todos: salen los de más peso para el sector."),
    ("¿De dónde salen los datos?", "Del documento oficial que enlazamos en cada caso: el anuncio del boletín o de la plataforma de contratación, o la resolución del tribunal. "
     "Antes de publicarlo, una segunda lectura independiente abre esa misma fuente y comprueba órgano, adjudicatario, importe y fechas."),
    ("¿El importe lleva impuestos?", "Depende del documento: unos dan el importe de adjudicación sin impuestos y otros con ellos. Lo decimos cuando el documento lo aclara; "
     "si no, míralo en el enlace."),
    ("¿Una adjudicación es definitiva?", "No siempre. Puede recurrirse, y un tribunal puede anularla meses después. Cuando eso pasa, lo contamos como un caso nuevo y no borramos el anterior."),
    ("¿Dónde está la valoración?", "«Qué enseña este concurso» es para suscriptores: qué funcionó, qué errores hubo y qué habría sido mejor hacer, sin señalar a ninguna empresa. "
     "Es una lectura periodística, no asesoría legal ni fiscal."),
]

CSS = (
    ".mtx-ad .a-cifras{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0 28px;margin:26px 0 0}.mtx-ad .a-cifras p{margin:0;color:var(--s);font-size:16px;line-height:1.35}"
    ".mtx-ad .a-cifras b{display:block;font-size:clamp(30px,4.4vw,48px);line-height:1.05;letter-spacing:-.03em;color:var(--b);font-weight:800;white-space:nowrap}"
    ".mtx-ad .a-l{list-style:none;margin:30px 0 0;padding:0}.mtx-ad .a-c{margin:0;padding:26px 0;border-top:1px solid var(--l)}"
    ".mtx-ad .a-c .a-k{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;margin:0;font-size:14px;color:var(--s)}"
    ".mtx-ad .a-c .a-k b{font-weight:700;color:#fff;background:var(--b);border-radius:999px;padding:3px 12px;font-size:13px;letter-spacing:.02em}.mtx-ad .a-c .a-k b.rec{background:#8a4b12}"
    ".mtx-ad .a-c h3{margin:10px 0 0;font-size:clamp(21px,2.6vw,27px);line-height:1.2;font-weight:800;color:var(--t)}.mtx-ad .a-c h3 a{color:inherit;text-decoration:none}.mtx-ad .a-c h3 a:hover{text-decoration:underline}"
    ".mtx-ad .a-d{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px 24px;margin:16px 0 0;padding:0}.mtx-ad .a-d div{margin:0;min-width:0}"
    ".mtx-ad .a-d dt{font-size:13px;color:var(--s);text-transform:uppercase;letter-spacing:.05em}.mtx-ad .a-d dd{margin:2px 0 0;font-size:17px;font-weight:700;color:var(--t);overflow-wrap:anywhere}"
    ".mtx-ad .a-c p.a-r{margin:14px 0 0;font-size:17px;line-height:1.55;color:var(--t)}.mtx-ad .a-c p.a-f{margin:14px 0 0;font-size:15px;color:var(--s)}"
    ".mtx-ad .a-v{display:block;margin:16px 0 0;padding:14px 16px;border:1px solid var(--l);border-left:4px solid var(--b);border-radius:10px;background:var(--f);font-size:16px;line-height:1.45;color:var(--t);text-decoration:none}"
    ".mtx-ad .a-v b{color:var(--b)}.mtx-ad .a-v:hover{background:#fff}.mtx-ad details.a-mas{margin:0}.mtx-ad details.a-mas>summary{cursor:pointer;padding:18px 0;font-weight:700;color:var(--b);border-top:1px solid var(--l)}"
    "@media(max-width:640px){.mtx-ad .a-cifras{grid-template-columns:1fr;gap:14px}.mtx-ad .a-d{grid-template-columns:1fr 1fr}}"
)


def config(v=None):
    return AD.config(v)


def activa(c=None):
    return AD.activa(c)


def euros(n):
    """El importe del documento, sin redondear: «2.100.000 €»."""
    return numero(n, 0 if float(n).is_integer() else 2) + " €"


def respuesta(casos, hoy):
    """Los 40 a 60 primeras palabras: qué hay y de cuándo es lo último. Solo cuenta; no calcula importes."""
    if not casos:
        return "Todavía no hay adjudicaciones publicadas. Aquí saldrán los concursos de transporte ya resueltos, con el enlace a su documento oficial."
    adj, rec = sum(1 for k in casos if k["clase"] == "adjudicacion"), sum(1 for k in casos if k["clase"] in ("recurso", "sentencia"))
    return ("Aquí están los concursos de transporte y movilidad ya resueltos en España que seguimos: %s y %s. "
            "De cada uno decimos quién lo convocó, cómo acabó, a quién se adjudicó y por cuánto, con el enlace a su documento oficial. El más reciente es del %s."
            % ("1 adjudicación" if adj == 1 else "%d adjudicaciones" % adj,
               "1 recurso o sentencia que cambia o confirma un resultado" if rec == 1 else "%d recursos o sentencias que cambian o confirman un resultado" % rec,
               fecha_larga(casos[0]["fecha"])))


def _dato(nombre, valor):
    return "<div><dt>%s</dt><dd>%s</dd></div>" % (E(nombre), valor) if valor else ""


def _caso(k, con_valoracion):
    datos = (_dato("Órgano", E(k["organo"])) + _dato("Adjudicatario", E(k.get("adjudicatario") or ""))
             + _dato("Importe", (E(euros(k["importe"])) + ("<br><small>%s</small>" % E(k["importe_nota"]) if k.get("importe_nota") else "")) if k.get("importe") else "")
             + _dato("Ofertas", ("Una sola" if k["ofertas"] == 1 else "%d" % k["ofertas"]) if k.get("ofertas") is not None else "") + _dato("Dónde", E(k["territorio"])))
    titulo = E(k["titulo"])
    if k.get("noticia"):
        titulo = '<a href="%s/%s/">%s</a>' % (BASE, E(k["noticia"]), titulo)
    return ('<li class="a-c" id="%s"><p class="a-k"><b%s>%s</b><span>%s</span><span>%s</span></p><h3>%s</h3><p class="a-r"><strong>%s</strong></p><dl class="a-d">%s</dl>%s<p class="a-f">Fuente: %s. Leída el %s.</p>%s</li>'
            % (E(k["id"]), "" if k["clase"] == "adjudicacion" else ' class="rec"', E(k["clase_nombre"]), E(fecha_larga(k["fecha"])), E(MEDIO[k["medio"]]), titulo, E(k["resultado"]), datos,
               "".join('<p class="a-r">%s</p>' % E(p) for p in k["resumen"]), _enlace(k["fuente"]["url"], k["fuente"]["nombre"]), E(fecha_larga(k["fuente"]["leida"])),
               '<a class="a-v" href="%s"><b>Qué enseña este concurso.</b> Qué funcionó, qué errores hubo y qué habría sido mejor hacer. Para suscriptores.</a>' % ZONA if con_valoracion else ""))


def construir(casos, hoy=None, c=None):
    """`casos` son fichas (AD.ficha), lo más nuevo primero."""
    from ediciones_especiales import CSS_CABECERA, JS_CABECERA, _ld
    from ghost_huelgas import CSS as CSS_COMUN
    hoy, c = hoy or hoy_madrid(), c or config()
    resp, val = respuesta(casos, hoy), AD.con_valoracion(c)
    mes = sum(1 for k in casos if (hoy - _f(k["fecha"])).days <= 30)
    unica = sum(1 for k in casos if k.get("ofertas") == 1)
    cifras = "".join("<p><b>%s</b>%s</p>" % x for x in (("%d" % len(casos), "casos resueltos"), ("%d" % mes, "de los últimos 30 días"), ("%d" % unica, "con una sola oferta")))
    hechos = [_caso(k, val) for k in casos]
    lista = '<ul class="a-l">%s</ul>' % "".join(hechos[:A_LA_VISTA])
    if hechos[A_LA_VISTA:]:
        lista += '<details class="a-mas"><summary>Ver %d anteriores</summary><ul class="a-l">%s</ul></details>' % (len(hechos) - A_LA_VISTA, "".join(hechos[A_LA_VISTA:]))
    cuerpo = ('<section class="h-top"><div class="h-tx"><span class="h-rev">Al día, %s</span><h1 class="h-t">%s</h1><p>%s</p></div></section>' % (fecha_larga(hoy.isoformat()), E(TITULO), E(resp))
              + '<div class="a-cifras">%s</div>' % cifras + '<h2 class="h-sec">Lo último que se ha resuelto</h2>' + lista
              + '<h2 class="h-sec">Preguntas</h2>' + "".join("<details><summary>%s</summary><p>%s</p></details>" % (E(a), E(b)) for a, b in PREGUNTAS)
              + '<p class="h-nota">Vale siempre lo que diga el documento oficial enlazado. Los concursos que todavía admiten ofertas están en %s.</p>' % _enlace(BASE + "/licitaciones-abiertas/", "Licitaciones abiertas"))
    datos = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": TITULO, "url": "%s/%s/" % (BASE, SLUG), "description": resp, "inLanguage": "es-ES", "dateModified": hoy.isoformat(),
              "publisher": {"@type": "Organization", "name": "MOTICIAS", "url": BASE + "/"},
              "mainEntity": {"@type": "ItemList", "numberOfItems": len(casos), "itemListElement": [
                  {"@type": "ListItem", "position": n + 1, "name": k["titulo"], "url": k["fuente"]["url"]} for n, k in enumerate(casos)]}},
             {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in PREGUNTAS]}]
    ld, css = "".join(_ld(x) for x in datos), CSS_COMUN + CSS
    huella = hashlib.sha1((TITULO + css + cuerpo + ld).encode("utf-8")).hexdigest()[:12]
    return {"title": TITULO, "slug": SLUG,
            "html": '<!--kg-card-begin: html--><div class="mtx-edicion mtx-hu mtx-ad" data-huella="%s" data-titulo="%s"><style>%s</style>%s%s</div><!--kg-card-end: html-->' % (huella, E(TITULO), css, cuerpo, JS_CABECERA),
            "custom_excerpt": resp[:300].rsplit(" ", 1)[0] if len(resp) > 300 else resp, "codeinjection_head": CSS_CABECERA + ld, "feature_image": None,
            "meta_title": "Adjudicaciones de transporte en España: quién gana cada concurso",
            "meta_description": "Concursos de tren, autobús, puertos y aeropuertos ya resueltos: a quién se adjudican, por cuánto y con cuántas ofertas, con enlace al documento oficial.",
            "_huella": huella}


def al_dia(base_url, admin_key, hoy=None, c=None, casos=None):
    from ediciones_especiales import _html_en_ghost, _upsert_pagina
    c, hoy = c or config(), hoy or hoy_madrid()
    if not activa(c):
        return {"ok": True, "apagada": True}
    fichas = [AD.ficha(k) for k in AD.publicables(casos, c, hoy)]
    if not fichas:
        return {"ok": True, "vacia": True}  # sin casos comprobados no se publica una página hueca
    pag = construir(fichas, hoy, c)
    if 'data-huella="%s"' % pag["_huella"] in _html_en_ghost(pag["slug"], base_url, admin_key):
        return {"ok": True, "al_dia": True}
    st, r = _upsert_pagina(pag, base_url, admin_key)
    return {"ok": st in (200, 201), "estado": st, "error": None if st in (200, 201) else str(r)[:300]}


def main():
    hoy = _f(sys.argv[2]) if len(sys.argv) > 2 else hoy_madrid()
    c = dict(config(), activa=True, valoracion=True)  # la vista previa enseña cómo quedará encendida
    fichas = [AD.ficha(k) for k in AD.publicables(None, c, hoy)]
    pag = construir(fichas, hoy, c)
    ruta = os.path.join(ROOT, "work", "adjudicaciones", "adjudicaciones.html")
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(pag["html"])
    print(pag["custom_excerpt"], "\n", len(fichas), "casos,", len(pag["html"]), "caracteres →", ruta)
    return 0


if __name__ == "__main__":
    sys.exit(main())
