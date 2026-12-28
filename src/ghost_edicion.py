#!/usr/bin/env python3
"""MOTICIAS · La página de la edición en moticias.com (Ghost), solo biblioteca estándar.

  python3 -I src/ghost_edicion.py --date AAAA-MM-DD --dry-run     escribe work/ghost/edicion-hoy.html y no toca Ghost
  python3 -I src/ghost_edicion.py --date AAAA-MM-DD               actualiza la página «edicion-hoy» en Ghost

Qué es. La portada de www.moticias.com la pinta el tema a partir de dos cosas: los posts (cada pieza, que sube
src/ghost_publish.py) y la página de Ghost con slug `edicion-hoy`, de la que toma el título (solo el día: «sábado, 14 de noviembre de 2026»),
el extracto («Cierre HH:MM CET») y el cuerpo con los bloques de la edición: teletipo del BOE, documento del día, mapa de la
semana, tabla de boletines, próximos plazos y nota metodológica. Este script construye ese cuerpo desde `data/`
(editions, boletines, agenda, articles) y lo guarda en la página. Si la página no la actualiza nadie, la web sigue
enseñando la edición anterior aunque las piezas nuevas ya estén publicadas: eso fue lo que pasó el 9-11-2026.

Tipos de contenido (15-11-2026): la portada editorial solo admite `editorial` y `noticia` (src/tipos.py → en_portada); las
notas de prensa (#comunicado, #tipo-nota-de-prensa) y lo patrocinado no entran en el mapa, ni en el recuento, ni en la apertura.

Decisión de Rainer (9-11-2026): el resumen de la edición («Edición nº N de MOTICIAS, …: P piezas, B referencias del BOE y
A plazos. Apertura: …») NO va arriba, distrae; va al final de la edición, en pequeño. Por eso `meta_description` de la
página queda vacía (el tema la pintaba bajo el título) y el resumen se escribe como última línea del cuerpo.

Cabecera sin número (decisión de Rainer, 15-11-2026, cambio `cabecera-sin-numero`): la cabecera de moticias.com enseña
solo la fecha y la hora; el número de la edición se conserva en `data/editions/` y, en Ghost, en una etiqueta <meta> de la
inyección de cabecera de la página (`moticias-edicion`), que no ve el lector y de la que lo lee el cron `ghost_al_dia`.

Variables de entorno (nunca en el repositorio): GHOST_URL y GHOST_ADMIN_KEY (id:secret), como en ghost_publish.py.
"""
import argparse, datetime, glob, html, json, os, sys, urllib.error, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ghost_publish import admin_base, api, ghost_token  # noqa: E402
import tipos as T  # noqa: E402  (la portada solo admite contenido editorial y noticias; openspec tipos-de-contenido)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG = "edicion-hoy"
FORMATO_PORTADA = "2|"  # súbelo cuando cambie lo que pinta la portada: el cron la rehace (huella_nota)
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
MES_CORTO = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
SECCION = {"tierra": "Tierra", "mar": "Mar", "aire": "Aire", "logistica": "Logística", "regulacion": "Regulación",
           "licitaciones": "Licitaciones", "analisis": "Análisis"}
MODO = {"tierra": "Tierra", "mar": "Mar", "aire": "Aire", "logistica": "Logística", "transversal": "transversal"}
TIPO_PLAZO = {"consulta": "Consulta", "evento": "Evento", "plazo": "Plazo", "vigor": "Entrada en vigor"}


def e(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def fecha(iso):
    return datetime.date.fromisoformat(iso[:10])


def larga(iso):  # «viernes, 6 de noviembre de 2026»
    d = fecha(iso)
    return "%s, %d de %s de %d" % (DIAS[d.weekday()], d.day, MESES[d.month - 1], d.year)


def sin_dia(iso):  # «6 de noviembre de 2026»
    d = fecha(iso)
    return "%d de %s de %d" % (d.day, MESES[d.month - 1], d.year)


def corta(iso):  # «6 nov 2026»
    d = fecha(iso)
    return "%d %s %d" % (d.day, MES_CORTO[d.month - 1], d.year)


def puntos(iso):  # «06.11.2026»
    return fecha(iso).strftime("%d.%m.%Y")


def carga(carpeta):
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "data", carpeta, "*.json"))):
        with open(p, encoding="utf-8") as fh:
            out.append(json.load(fh))
    return out


def publicadas_en_ghost(vertical):
    """Slugs de los posts publicados, leídos de la Content API pública de Ghost (clave pública en verticals/*.json → ghost).
    Sirve para enlazar en el mapa solo piezas que existen en la web (las del editor jefe sin aprobar son borradores).
    Si no se puede leer, devuelve None y se usa la regla de `status`."""
    g = vertical.get("ghost") or {}
    if not g.get("content_key"):
        return None
    slugs, page = set(), 1
    try:
        while True:
            q = urllib.parse.urlencode({"key": g["content_key"], "limit": 100, "page": page, "fields": "slug"})
            req = urllib.request.Request((g.get("admin_url") or g.get("url")).rstrip("/") + "/ghost/api/content/posts/?" + q,
                                         headers={"User-Agent": "Moticias/1.0 (+https://moticias.com)", "Accept-Version": "v5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.loads(r.read())
            slugs |= {p["slug"] for p in d.get("posts", [])}
            if not (d.get("meta", {}).get("pagination", {}).get("next")):
                return slugs
            page += 1
    except (urllib.error.URLError, ValueError, KeyError, OSError):
        return None


# ---------- La infografía del día (decisión de Rainer, 5-12-2026) ----------
# Una al día, en lugar destacado de la portada y con el mismo estilo siempre: las cifras clave de la pieza que abre la
# edición (solo las de su «key_data», cada una con su fuente: nada se calcula ni se inventa) y la semana de MOTICIAS por
# medio de transporte. Pie fijo «© <año> Avionline S.L. y moticias.com». m.js la sube junto con el mapa bajo la apertura.
NUMERO = __import__("re").compile(r"[+\-−]?\d[\d.,]*(?:\s?(?:%|M€|€|M\b|millones|mill\.|km|kWh|t\b))?")
AÑO = __import__("re").compile(r"(19|20)\d\d")
MEDIOS_INFO = [("tierra", "Tierra"), ("mar", "Mar"), ("aire", "Aire"), ("varios", "Varios medios")]
CSS_INFO = (
    "<style>.m-infografia{--n:#0d1b2a;--o:#f26b1d;background:var(--n);color:#fff;border-radius:16px;padding:24px 22px 16px;margin:24px 0;"
    "font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;position:relative;overflow:hidden}"
    ".m-infografia::after{content:'';position:absolute;right:-90px;top:-90px;width:280px;height:280px;border-radius:50%;"
    "background:radial-gradient(circle,var(--o),transparent 70%);opacity:.25}.m-infografia>*{position:relative;z-index:1}"
    ".m-infografia .mi-k{font-size:11px;line-height:1.4;font-weight:800;letter-spacing:.14em;text-transform:uppercase;color:var(--o);margin:0 0 6px}"
    ".m-infografia h2{font-family:Georgia,'Times New Roman',serif;font-size:clamp(21px,2.6vw,28px);line-height:1.2;margin:0 0 18px;color:#fff}"
    ".m-infografia h2 a{color:#fff;text-decoration:none}.m-infografia h2 a:hover{text-decoration:underline}"
    ".m-infografia .mi-g{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:18px}"
    ".m-infografia .mi-t{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}"
    ".m-infografia .mi-c{background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.12);border-radius:12px;padding:14px}"
    ".m-infografia .mi-c b{display:block;font-size:clamp(26px,3.4vw,36px);line-height:1;font-weight:800;color:var(--o);letter-spacing:-.02em;margin:0 0 8px}"
    ".m-infografia .mi-c strong{display:block;font-size:14px;line-height:1.3;color:#fff;margin:0 0 4px}"
    ".m-infografia .mi-c span{display:block;font-size:12.5px;line-height:1.4;color:#cbd5e1}"
    ".m-infografia .mi-c small{display:block;font-size:11px;line-height:1.4;color:#94a3b8;margin-top:6px}"
    ".m-infografia h3{font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:#cbd5e1;margin:0 0 12px}"
    ".m-infografia .mi-b{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 10px;margin:0 0 10px;font-size:14px}"
    ".m-infografia .mi-b em{font-style:normal;font-weight:800}.m-infografia .mi-b i{grid-column:1/-1;height:8px;border-radius:99px;background:rgba(255,255,255,.1);overflow:hidden}"
    ".m-infografia .mi-b s{display:block;height:100%;background:var(--o);border-radius:99px}"
    ".m-infografia .mi-d{display:flex;align-items:flex-end;gap:5px;height:70px;margin-top:14px;border-bottom:1px solid rgba(255,255,255,.2)}"
    ".m-infografia .mi-d div{flex:1;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;height:100%;font-size:10px;font-weight:700}"
    ".m-infografia .mi-d s{display:block;width:100%;background:#fff;opacity:.85;border-radius:3px 3px 0 0;min-height:2px;margin-top:2px}"
    ".m-infografia .mi-x{display:flex;gap:5px;font-size:10px;color:#94a3b8;margin-top:3px}.m-infografia .mi-x span{flex:1;text-align:center}"
    ".m-infografia .mi-pie{font-size:11px;line-height:1.5;color:#94a3b8;margin:16px 0 0;padding-top:10px;border-top:1px solid rgba(255,255,255,.12)}"
    "@media(max-width:700px){.m-infografia .mi-g{grid-template-columns:1fr}.m-infografia .mi-t{grid-template-columns:1fr 1fr}.m-infografia .mi-c span{display:none}"
    ".m-infografia .mi-c b{font-size:24px}.m-infografia{padding:20px 16px 14px;border-radius:12px}}</style>")


def es_cifra(v, x):
    """Un año, una fecha (03-12-2026) o un tramo de años (2027-2031) no son la cifra de una tarjeta."""
    t = x.group(0).strip().lstrip("+-−")
    antes, despues = v[max(0, x.start() - 1):x.start()], v[x.end():x.end() + 2]
    if AÑO.fullmatch(t) or (antes[-1:].isdigit()) or (antes == "-" and x.start() > 1 and v[x.start() - 2].isdigit()):
        return False
    return not (len(despues) == 2 and despues[0] in "-/" and despues[1].isdigit())


def cifras_clave(a, n=4):
    """Las cifras de la pieza que tienen un número, con su etiqueta, el texto completo y su fuente (tal cual están en la pieza)."""
    out = []
    for k in a.get("key_data") or []:
        v = str(k.get("value") or "")
        m = next((x for x in NUMERO.finditer(v) if es_cifra(v, x)), None)
        if not m or not k.get("source") or not k.get("label"):
            continue
        out.append({"numero": m.group(0).strip().rstrip(",."), "etiqueta": k["label"], "texto": v, "fuente": k["source"]})
        if len(out) == n:
            break
    return out


def infografia_del_dia(dia, arts, lead, publicada, base):
    """La infografía del día (HTML) o "" si la pieza que abre no tiene al menos dos cifras con fuente."""
    elegida = lead if len(cifras_clave(lead)) >= 2 else next(
        (a for a in sorted(arts.values(), key=lambda a: a.get("published_time") or "", reverse=True)
         if a.get("date") == dia and publicada(a) and len(cifras_clave(a)) >= 3), None)
    if not elegida:
        return ""
    cif = cifras_clave(elegida)
    d0 = fecha(dia)
    semana = [a for a in arts.values() if publicada(a) and 0 <= (d0 - fecha(a.get("date") or dia)).days < 7]
    por_medio = [(nom, sum(1 for a in semana if (a.get("medio") or a.get("section")) == k)) for k, nom in MEDIOS_INFO]
    por_medio = [x for x in por_medio if x[1]]
    mx = max([n for _, n in por_medio] + [1])
    dias = [(d0 - datetime.timedelta(days=i)) for i in range(6, -1, -1)]
    por_dia = [(x, sum(1 for a in semana if a.get("date") == x.isoformat())) for x in dias]
    mxd = max([n for _, n in por_dia] + [1])
    tarjetas = "".join('<div class="mi-c"><b>%s</b><strong>%s</strong><span>%s</span><small>Fuente: %s</small></div>'
                       % (e(c["numero"]), e(c["etiqueta"]), e(c["texto"]), e(c["fuente"])) for c in cif)
    barras = "".join('<div class="mi-b"><span>%s</span><em>%d</em><i><s style="width:%d%%"></s></i></div>' % (e(nom), n, max(4, round(100 * n / mx)))
                     for nom, n in por_medio)
    columnas = "".join('<div title="%s: %d">%s<s style="height:%d%%"></s></div>' % (e(corta(x.isoformat())), n, n or "", max(3, round(80 * n / mxd))) for x, n in por_dia)
    ejes = "".join("<span>%s</span>" % DIAS[x.weekday()][:2].capitalize() for x, _ in por_dia)
    return ('<section class="m-infografia" data-pieza="%s">%s<p class="mi-k">La infografía del día · %s</p>'
            '<h2><a href="%s/%s/">%s</a></h2><div class="mi-g"><div class="mi-t">%s</div>'
            '<div><h3>La semana en MOTICIAS</h3>%s<div class="mi-d">%s</div><div class="mi-x">%s</div></div></div>'
            '<p class="mi-pie">© %d Avionline S.L. y moticias.com · Cifras: las de la pieza, cada una con su fuente. '
            'Semana: %d piezas publicadas por MOTICIAS del %s al %s, por medio de transporte.</p></section>'
            % (e(elegida["id"]), CSS_INFO, e(corta(dia)), base, e(elegida["id"]), e(elegida.get("title")), tarjetas, barras, columnas, ejes,
               d0.year, len(semana), e(corta(dias[0].isoformat())), e(corta(dia))))


def construir(dia, vertical):
    base = ((vertical.get("ghost") or {}).get("url") or "https://%s" % vertical.get("domain", "www.moticias.com")).rstrip("/")
    en_ghost = publicadas_en_ghost(vertical)

    def publicada(a):
        if a.get("status") in ("pendiente", "borrador", "retirada") or not T.en_portada(a, "articles", vertical):
            return False
        return a["id"] in en_ghost if en_ghost is not None else a.get("status") == "publicado"
    ed = json.load(open(os.path.join(ROOT, "data", "editions", dia + ".json"), encoding="utf-8"))
    arts = {a["id"]: a for a in carga("articles")}
    bols = sorted([b for b in carga("boletines") if b.get("edicion") == dia], key=lambda b: (b.get("fecha", ""), b.get("referencia", "")))
    hace7 = (fecha(dia) - datetime.timedelta(days=7)).isoformat()
    plazos = sorted([p for p in carga("agenda") if p.get("date", "") >= dia or p.get("edicion") == dia], key=lambda p: (p.get("date", ""), p.get("title", "")))[:14]
    # Portada editorial: solo `editorial` y `noticia` (src/tipos.py); las notas de prensa y lo patrocinado nunca entran.
    con_lugar = [a for a in arts.values() if a.get("geo") and T.en_portada(a, "articles", vertical)
                 and (publicada(a) or a.get("date") == dia and a.get("status") == "publicado") and hace7 < a.get("date", "") <= dia]
    con_lugar.sort(key=lambda a: (a.get("date", ""), a.get("published_time", "")), reverse=True)
    publicadas = [a for a in arts.values() if a.get("date") == dia and a.get("status") == "publicado" and T.en_portada(a, "articles", vertical)]  # las del día que van a la web
    lead = arts.get(ed.get("lead_id")) or {}

    # Todo el cuerpo va como una sola tarjeta HTML de Ghost (marcas kg-card-begin/end): sin ellas, Ghost convierte el HTML
    # a su editor y pierde clases, atributos data-* y las secciones, y el tema deja de pintar el mapa y los bloques.
    h = ['<!--kg-card-begin: html-->', '<div class="m-ed" data-date="%s" data-nota="%s">' % (e(dia), huella_nota(ed))]
    # Teletipo del BOE (el tema lo sube bajo la cabecera).
    h.append('<div class="m-ticker"><span class="m-ticker-label">%s %s</span><ul>%s</ul></div>' % (
        e(ed.get("ticker_label") or "Boletines"), e(corta(dia)),
        "".join('<li><b>%s</b> <a href="%s" rel="noopener">%s</a></li>' % (e(t.get("ref")), e(t.get("url")), e(t.get("text"))) for t in ed.get("ticker") or [])))
    # La infografía del día y el mapa, arriba: m.js los pone además bajo la apertura (decisión de Rainer, 5-12-2026).
    info = infografia_del_dia(dia, arts, lead, publicada, base)
    if info:
        h.append(info)
    # El mapa de la semana.
    if con_lugar:
        h.append('<section class="m-mapa"><div class="m-sh"><h2>El mapa de la semana<small>%d piezas con lugar en los últimos siete días</small></h2></div>'
                 '<div class="m-map-grid"><div class="m-map" data-map="" aria-hidden="true"></div><ul class="m-map-list">%s</ul></div></section>' % (
                     len(con_lugar), "".join(
                         '<li data-lat="%s" data-lon="%s" data-sec="%s"><span class="m-place">%s</span><span class="m-kicker %s">%s</span><a href="%s/%s/">%s</a></li>' % (
                             e(a["geo"].get("lat")), e(a["geo"].get("lon")), e(a.get("section")), e(a["geo"].get("place")), e(a.get("section")),
                             e(SECCION.get(a.get("section"), a.get("section"))), base, e(a["id"]), e(a.get("title"))) for a in con_lugar)))
    # El documento del día.
    doc = ed.get("document") or {}
    if doc.get("title"):
        guia = [l.strip() for l in (doc.get("summary") or "").split("\n") if l.strip()]
        meta = [x for x in (doc.get("source"), corta(doc["date"]) if doc.get("date") else None, doc.get("ref")) if x]
        h.append('<section class="m-doc"><div class="m-sh regulacion"><h2>El documento del día<small>fuente primaria</small></h2></div>'
                 '<div class="m-doc-card"><div class="m-kicker regulacion">%s</div><h3><a href="%s" rel="noopener">%s</a></h3>'
                 '<ul class="m-doc-guide">%s</ul><div class="m-meta"><span class="m-badge">%s</span>%s</div></div></section>' % (
                     e(doc.get("kicker")), e(doc.get("url")), e(doc["title"]), "".join("<li>%s</li>" % e(l) for l in guia),
                     e(meta[0]), "".join("<span>%s</span>" % e(m) for m in meta[1:])))
    # Boletines oficiales.
    if bols:
        dias_boe = sorted({b.get("fecha") for b in bols if b.get("fecha")})
        etiqueta = "BOE " + (corta(dias_boe[-1]) if len(dias_boe) == 1 else "%s y %s" % (corta(dias_boe[0]), corta(dias_boe[-1])))
        filas = []
        for b in bols:
            modo = (b.get("modos") or ["transversal"])[0]
            filas.append('<tr><td class="date">%s</td><td class="ref"><a href="%s" rel="noopener">%s</a></td><td class="org">%s</td>'
                         '<td class="t"><a href="%s" rel="noopener">%s</a>%s</td><td><span class="m-tag %s">%s</span></td></tr>' % (
                             e(puntos(b["fecha"])), e(b.get("url")), e(b.get("referencia")), e(b.get("organo")), e(b.get("url")),
                             e(b.get("titulo_corto") or b.get("titulo")), '<div class="nota">%s</div>' % e(b["nota"]) if b.get("nota") else "",
                             e(modo), e(MODO.get(modo, modo))))
        h.append('<section class="m-boletines"><div class="m-sh"><h2>Boletines oficiales<small>%d referencias seleccionadas · %s</small></h2></div>'
                 '<div class="m-table-wrap"><table class="m-data"><thead><tr><th>Fecha</th><th>Referencia</th><th>Órgano</th><th>Qué es</th><th>Modo</th></tr></thead>'
                 '<tbody>%s</tbody></table></div></section>' % (len(bols), e(etiqueta), "".join(filas)))
    # Próximos plazos.
    if plazos:
        h.append('<section class="m-plazos"><div class="m-sh licitaciones"><h2>Próximos plazos<small>ofertas, consultas y entradas en vigor</small></h2></div><div class="m-deadlines">%s</div>%s</section>' % ("".join(
            '<div class="m-deadline %s" data-date="%s"><div class="when"><span>%s · %s</span><b class="m-countdown"></b></div>'
            '<div class="what"><a href="%s" rel="noopener">%s</a></div><div class="who">%s</div></div>' % (
                e(p.get("kind")), e(p.get("date")), e(puntos(p["date"])), e(TIPO_PLAZO.get(p.get("kind"), p.get("kind"))),
                e(p.get("url")), e(p.get("title")), e(p.get("authority"))) for p in plazos),
            # Solo con la página encendida (cambio licitaciones-abiertas, 26-12-2026).
            '<p class="m-todas"><a href="/licitaciones-abiertas/">Ver todas las licitaciones abiertas</a></p>' if (vertical.get("licitaciones_abiertas") or {}).get("activa") else ""))
    # Nota metodológica.
    if ed.get("note_metodologica"):
        h.append('<section class="m-nota"><div class="m-sh"><h2>Nota metodológica</h2></div><p>%s</p></section>' % e(ed["note_metodologica"]))
    # El resumen, al final y en pequeño (decisión del 9-11-2026), y el cierre.
    resumen = "Edición nº %s de MOTICIAS, %s: %d piezas publicadas, %d referencias del BOE y %d plazos a la vista.%s" % (
        ed.get("number"), larga(dia), len(publicadas), len(bols), len([p for p in plazos if p.get("date", "") >= dia]),
        " Apertura: «%s»." % lead["title"] if lead.get("title") else "")
    h.append('<p class="m-resumen-ed" style="font-size:.8em;opacity:.7;margin-top:1.5em">%s</p>' % e(resumen))
    h.append('<p class="m-fin-ed">FIN DE EDICIÓN · %s, %s CET</p>' % (e(sin_dia(dia)), e(ed.get("closed_at") or "")))
    h.append("</div>")
    h.append("<!--kg-card-end: html-->")
    pagina = {"title": larga(dia), "custom_excerpt": "Cierre %s CET" % (ed.get("closed_at") or ""),
              # El número no se enseña (15-11-2026), pero se guarda aquí para saber qué edición tiene la web.
              "codeinjection_head": '<meta name="moticias-edicion" content="%s" data-fecha="%s">' % (e(ed.get("number")), e(dia)),
              # Un espacio de anchura cero: con la descripción vacía, Ghost pinta en su lugar la descripción del sitio, y el tema
              # la mostraba bajo el título. Hasta que el tema versionado quite ese párrafo (y la regla CSS de
              # ghost/inyeccion-cabecera.html lo oculte), así queda en blanco.
              "meta_description": "\u200b", "html": "\n".join(h)}
    return pagina, {"piezas": len(publicadas), "boletines": len(bols), "plazos": len(plazos), "con_lugar": len(con_lugar), "infografia": bool(info), "resumen": resumen}


def subir(pagina, base_url, token):
    base = admin_base(base_url)
    st, r = api("GET", base + "/ghost/api/admin/pages/slug/%s/?fields=id,updated_at" % SLUG, token)
    if st == 200 and r.get("pages"):
        p = r["pages"][0]
        st, r = api("PUT", base + "/ghost/api/admin/pages/%s/?source=html" % p["id"], token, {"pages": [dict(pagina, updated_at=p["updated_at"])]})
    else:
        st, r = api("POST", base + "/ghost/api/admin/pages/?source=html", token, {"pages": [dict(pagina, slug=SLUG, status="published")]})
    if st not in (200, 201):
        return None, r
    p = r["pages"][0]
    return {"id": p["id"], "url": p.get("url"), "updated_at": p.get("updated_at")}, None


def subir_inyeccion(base_url, token):
    """Sube ghost/inyeccion-cabecera.html y ghost/inyeccion-pie.html a Settings → Code injection (la clave de integración
    puede editar ajustes, pero no el tema: los temas solo se suben desde el panel con sesión de usuario)."""
    base = admin_base(base_url)
    cab = open(os.path.join(ROOT, "ghost", "inyeccion-cabecera.html"), encoding="utf-8").read().strip()
    pie = open(os.path.join(ROOT, "ghost", "inyeccion-pie.html"), encoding="utf-8").read().strip()
    st, r = api("PUT", base + "/ghost/api/admin/settings/", token,
                {"settings": [{"key": "codeinjection_head", "value": cab}, {"key": "codeinjection_foot", "value": pie}]})
    return st, (None if st == 200 else r)


def huella_nota(ed):
    """Marca de la nota metodológica que lleva la portada: si la nota de la edición cambia (una corrección), el cron
    `ghost_al_dia` lo ve y rehace la portada (22-11-2026). Lleva también la versión del formato de la portada: al cambiarla
    (5-12-2026: infografía del día), el cron rehace sola la portada que ya estaba publicada."""
    import hashlib
    return hashlib.sha1((FORMATO_PORTADA + (ed.get("note_metodologica") or "") + ((ed.get("document") or {}).get("title") or "")).encode("utf-8")).hexdigest()[:10]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="AAAA-MM-DD de la edición (obligatorio salvo con --inyeccion)")
    ap.add_argument("--vertical", default="movilidad")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--inyeccion", action="store_true", help="sube solo ghost/inyeccion-*.html a Code injection, sin tocar la página")
    a = ap.parse_args()
    vertical = json.load(open(os.path.join(ROOT, "verticals", a.vertical + ".json"), encoding="utf-8"))
    if a.inyeccion:
        key = os.environ.get("GHOST_ADMIN_KEY")
        if not key or ":" not in key:
            sys.exit("Falta GHOST_ADMIN_KEY (id:secret) en el entorno")
        base_url = os.environ.get("GHOST_URL", "https://%s" % vertical.get("domain", "")).rstrip("/")
        st, err = subir_inyeccion(base_url, ghost_token(key))
        print(json.dumps({"inyeccion": "subida" if st == 200 else "error", "detalle": err}, ensure_ascii=False)); return
    if not a.date:
        sys.exit("Falta --date AAAA-MM-DD")
    pagina, cifras = construir(a.date, vertical)
    os.makedirs(os.path.join(ROOT, "work", "ghost"), exist_ok=True)
    with open(os.path.join(ROOT, "work", "ghost", SLUG + ".html"), "w", encoding="utf-8") as fh:
        fh.write(pagina["html"])
    if a.dry_run:
        print(json.dumps(dict(cifras, modo="prueba", title=pagina["title"], fichero="work/ghost/%s.html" % SLUG), ensure_ascii=False)); return
    key = os.environ.get("GHOST_ADMIN_KEY")
    if not key or ":" not in key:
        sys.exit("Falta GHOST_ADMIN_KEY (id:secret) en el entorno; usa --dry-run para probar sin Ghost")
    base_url = os.environ.get("GHOST_URL", "https://%s" % vertical.get("domain", "")).rstrip("/")
    res, err = subir(pagina, base_url, ghost_token(key))
    if err:
        sys.exit("Ghost no aceptó la página: %s" % json.dumps(err, ensure_ascii=False)[:400])
    print(json.dumps(dict(cifras, modo="publicada", title=pagina["title"], **res), ensure_ascii=False))


if __name__ == "__main__":
    main()
