#!/usr/bin/env python3
"""MOTICIAS · Publicador a Ghost (Admin API), solo biblioteca estándar.

  python3 -I src/ghost_publish.py --dry-run --ids <id> [<id> ...]      genera el HTML y el JSON del post sin tocar Ghost
  python3 -I src/ghost_publish.py --dry-run --date AAAA-MM-DD         todas las piezas de una edición
  python3 -I src/ghost_publish.py --all --status draft                 publica (o deja en borrador) todas las piezas de data/articles
  python3 -I src/ghost_publish.py --date AAAA-MM-DD --status published

Variables de entorno (nunca en el repositorio): GHOST_URL (p. ej. https://moticias.ghost.io o https://moticias.com)
y GHOST_ADMIN_KEY (clave de una integración personalizada de Ghost, formato id:secret).
Vertical: --vertical movilidad (lee verticals/<id>.json para secciones y etiquetas).

Qué hace con cada pieza de data/articles/<id>.json:
- Construye el HTML del post: respuesta directa (summary), cuerpo (body_md → HTML sencillo), cifras clave, cronología,
  guía rápida (los cinco bloques), fuentes con fechas, recuadro de trazabilidad y declaración de intereses si procede.
  Si la pieza lleva menciones publicadas, cada una va en una caja «Contenido patrocinado» en medio del cuerpo
  (src/menciones.py: cajas_html + insertar_en_medio; data/productos/; gestor en app.moticias.com/gestor/).
- Tipo de contenido (src/tipos.py): la pieza sin `tipo_contenido`, o con uno que no cuadra, NO se sube. Lleva la etiqueta
  interna #tipo-editorial o #tipo-noticia (y #analisis-editor-jefe si es un análisis firmado por el editor jefe) y su marca visible
  («Análisis», «Reportaje», «Noticia») al principio del cuerpo, para que no dependa del tema.
- Metadatos: título, slug (= id), extracto (summary), etiquetas (#<section> interna; modo `m-<submodo>`, temas `tema-<id>` y
  territorios `t-<id>` con slug fijo; etiquetas libres que no repitan un eje), autor por defecto,
  fecha de publicación (published_at), imagen destacada (si hay URL pública; las /_blob/ no se suben todavía),
  codeinjection_head con JSON-LD NewsArticle.
- Crea o actualiza el post por slug (busca antes con GET /posts/slug/<slug>/) y guarda el resultado en
  work/ghost/<id>.json (id de Ghost, url, updated_at) para la sala de redacción.
- Estado en Ghost: una pieza con `status` `pendiente` o `borrador` en data/ (firma del editor jefe sin aprobar) va SIEMPRE
  como borrador, aunque se pida --status published; solo las `publicado` se publican.
- Portada: la pieza con `featured: 1` se marca destacada en Ghost (es la apertura que pinta el tema) y la de `featured: 2`
  lleva la etiqueta interna #segunda; al publicar una edición (--date) se quita el destacado a las piezas de días anteriores.
- Fotos: `image.src` relativo (`img/<nombre>.jpg`) se sube a Ghost desde portal/img/ con /images/upload/ una sola vez;
  la URL que devuelve Ghost se guarda en portal/img/ghost-urls.json para reutilizarla (misma foto, misma URL).
Limitaciones conocidas (se resuelven por OpenSpec): el Markdown se convierte con un conversor mínimo (títulos, negrita,
cursiva, enlaces, listas, citas); las fotos /_blob/ requieren subirlas con /images/upload/ (pendiente).
"""
import argparse, base64, datetime, glob, hashlib, hmac, html, json, os, re, sys, time, unicodedata, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from taxonomia import Taxonomia, plano  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from menciones import cajas_html, insertar_en_medio  # noqa: E402  (cajas «Contenido patrocinado»; data/productos/README.md)
import tipos as T  # noqa: E402  (tipos de contenido: marca, etiqueta interna y rel; openspec tipos-de-contenido)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "Moticias/1.0 (+https://moticias.com)"


# ---------- utilidades ----------
def b64url(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def ghost_token(admin_key):
    """JWT HS256 de 5 minutos para la Admin API, como pide Ghost."""
    kid, secret = admin_key.split(":")
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT", "kid": kid}
    payload = {"iat": now, "exp": now + 300, "aud": "/admin/"}
    signing = b64url(json.dumps(header, separators=(",", ":")).encode()) + "." + b64url(json.dumps(payload, separators=(",", ":")).encode())
    sig = hmac.new(bytes.fromhex(secret), signing.encode(), hashlib.sha256).digest()
    return signing + "." + b64url(sig)


def _json(raw, status):
    try:
        return json.loads(raw or b"{}")
    except ValueError:
        return {"errors": [{"message": "respuesta no JSON (HTTP %s): %s" % (status, raw[:160].decode("utf-8", "replace"))}]}


class _SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_ADMIN = {}


def admin_base(base_url):
    """Dirección de la Admin API. En Ghost(Pro) el dominio público (www.moticias.com) redirige /ghost/ al dominio de
    administración (moticias.ghost.io) y en esa redirección se pierde la autorización: se detecta una vez y se usa el
    destino. GHOST_ADMIN_URL lo fija a mano si hiciera falta. La URL pública de las piezas sigue siendo base_url."""
    if os.environ.get("GHOST_ADMIN_URL"):
        return os.environ["GHOST_ADMIN_URL"].rstrip("/")
    if base_url not in _ADMIN:
        dest = base_url
        try:
            urllib.request.build_opener(_SinRedireccion).open(
                urllib.request.Request(base_url + "/ghost/api/admin/site/", headers={"User-Agent": UA}), timeout=20)
        except urllib.error.HTTPError as e:
            loc = e.headers.get("Location") or ""
            if e.code in (301, 302, 307, 308) and "/ghost/" in loc:
                dest = loc.split("/ghost/")[0].rstrip("/")
        except urllib.error.URLError:
            pass
        _ADMIN[base_url] = dest
    return _ADMIN[base_url]


def api(method, url, token, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Ghost " + token, "Content-Type": "application/json", "Accept-Version": "v5.0", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, _json(r.read(), r.status)
    except urllib.error.HTTPError as e:
        return e.code, _json(e.read(), e.code)


# ---------- Markdown mínimo → HTML ----------
def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2" rel="noopener">\1</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", s)
    return s


def md_to_html(md):
    out, para, lst = [], [], None

    def flush():
        nonlocal para
        if para:
            out.append("<p>%s</p>" % inline(" ".join(para)))
            para = []

    def close_list():
        nonlocal lst
        if lst:
            out.append("</ul>")
            lst = None

    for raw in (md or "").splitlines():
        line = raw.rstrip()
        if not line.strip():
            flush(); close_list(); continue
        if line.startswith("## "):
            flush(); close_list(); out.append("<h2>%s</h2>" % inline(line[3:].strip())); continue
        if line.startswith("### "):
            flush(); close_list(); out.append("<h3>%s</h3>" % inline(line[4:].strip())); continue
        if line.startswith(">> "):
            flush(); close_list(); out.append('<blockquote class="kg-blockquote-alt">%s</blockquote>' % inline(line[3:].strip())); continue
        if line.startswith("> "):
            flush(); close_list(); out.append("<blockquote>%s</blockquote>" % inline(line[2:].strip())); continue
        if line.startswith("- "):
            flush()
            if not lst:
                out.append("<ul>"); lst = True
            out.append("<li>%s</li>" % inline(line[2:].strip())); continue
        close_list(); para.append(line.strip())
    flush(); close_list()
    return "\n".join(out)


# ---------- construcción del post ----------
def fmt_date(d):
    if not d:
        return "sin fecha publicada"
    try:
        return datetime.date.fromisoformat(d[:10]).strftime("%d-%m-%Y")
    except ValueError:
        return d


def marca_html(a, vertical, coleccion="articles"):
    """La marca del tipo de contenido, arriba del cuerpo, con estilos en línea (se ve igual con cualquier tema)."""
    t = T.tipo(a, coleccion)
    return ('<!--kg-card-begin: html--><p class="m-tipo m-tipo-%s" data-tipo="%s" style="margin:0 0 1em;font:600 12px/1.4 system-ui,sans-serif;'
            'letter-spacing:.06em;text-transform:uppercase;color:%s">%s</p><!--kg-card-end: html-->'
            % (html.escape(t or "", quote=True), html.escape(t or "", quote=True), "#7a1f2b" if t == "editorial" else "#6b7280",
               inline(T.marca(a, coleccion, vertical))))


def build_html(a, vertical, pie=None):
    parts = [marca_html(a, vertical)]
    # «Guía rápida» siempre al principio, antes del texto (decisión de Rainer, 30-11-2026; antes iba al final). Su primer
    # bloque, «De qué trata», es la respuesta directa de la pieza (speakable): no se repite aparte.
    guide = [("De qué trata", a.get("summary")), ("Quiénes son los protagonistas", a.get("actors")),
             ("Para quién es relevante", a.get("relevance_for")), ("Por qué es importante", a.get("why")), ("Qué puede pasar ahora", a.get("next"))]
    if any(v for _, v in guide):
        parts.append('<div class="guia-rapida"><h2>Guía rápida</h2>' + "".join(
            '<p%s><strong>%s.</strong> %s</p>' % (' class="respuesta-directa"' if k == "De qué trata" else "", k, inline(v)) for k, v in guide if v) + "</div>")
    elif a.get("summary"):
        parts.append('<p class="respuesta-directa"><strong>%s</strong></p>' % inline(a["summary"]))
    parts.append(insertar_en_medio(md_to_html(a.get("body_md", "")), cajas_html(a, vertical, inline)))
    if a.get("key_data"):
        parts.append("<h2>Cifras clave</h2><ul>" + "".join(
            "<li><strong>%s:</strong> %s <small>(%s)</small></li>" % (inline(k.get("label", "")), inline(k.get("value", "")), inline(k.get("source", "")))
            for k in a["key_data"]) + "</ul>")
    if a.get("timeline"):
        parts.append("<h2>Cronología</h2><ul>" + "".join(
            "<li><strong>%s</strong> · %s</li>" % (inline(t.get("date", "")), inline(t.get("text", ""))) for t in a["timeline"]) + "</ul>")
    if a.get("sources"):
        parts.append("<h2>Para saber más</h2><ul>" + "".join(
            '<li>[%s] %s — <a href="%s" rel="noopener">%s</a> (publicado %s; consultado %s)</li>' % (
                "Fuente oficial" if s.get("kind") == "oficial" else "Medios", inline(s.get("outlet", "")), html.escape(s.get("url", ""), quote=True),
                inline(s.get("title", "")), fmt_date(s.get("published")), fmt_date(s.get("accessed"))) for s in a["sources"]) + "</ul>")
    if a.get("relacionadas"):  # enlaces internos (panel SEO, 16-11-2026): bloque aparte, el texto de la pieza no se toca
        rel = [r for r in a["relacionadas"] if isinstance(r, dict) and r.get("id") and r.get("titulo")][:4]
        if rel:
            parts.append("<h2>Relacionadas en MOTICIAS</h2><ul>" + "".join('<li><a href="/%s/">%s</a></li>' % (html.escape(r["id"], quote=True), inline(r["titulo"])) for r in rel) + "</ul>")
    # Etiquetas clicables al pie (decisión de Rainer, 20-11-2026): protagonistas, temas, modo y región, cada una a su lista.
    parts.append(etiquetas_pie_html(pie if pie is not None else etiquetas_pie(etiquetas_pieza(a, taxonomia(vertical)))))
    for c in a.get("correcciones") or []:  # regla de siempre: la corrección se dice al final, con su fecha
        parts.append('<p class="correccion"><small><strong>Corrección (%s).</strong> %s</small></p>' % (fmt_date(c.get("en")), inline(c.get("texto", ""))))
    traz = ["Hechos: %s" % fmt_date(a.get("event_date")), "Redacción: %s" % (a.get("published_at") or "")]
    if a.get("revised_at"):
        traz.append("Revisión: %s" % a["revised_at"])
    parts.append('<p class="trazabilidad"><small>%s</small></p>' % " · ".join(inline(t) for t in traz))
    if a.get("author_note"):
        nota, edt = a["author_note"], vertical.get("editorial") or {}
        # El nombre del editor jefe solo aparece en lo que él firma (cupo de firma, 9-11-2026).
        firmas_editor_jefe = {edt.get("editor_jefe")} | set(edt.get("editor_jefe_firma_antigua") or [])
        if (a.get("author") or "") not in firmas_editor_jefe and edt.get("editor_jefe") and edt["editor_jefe"].split()[0] in nota:
            nota = edt.get("interests_note_redaccion") or nota
        parts.append('<p class="intereses"><small>%s</small></p>' % inline(nota))
    ed = vertical.get("editor", {})
    parts.append('<p class="fin"><small>%s · %s · FIN</small></p>' % (inline(vertical.get("name", "")), inline(a.get("date", ""))))
    return "\n".join(parts)


def organizacion(vertical):
    """La casa en datos estructurados: medio, editor y empresas del grupo (con su especialidad), para buscadores y modelos
    de lenguaje. Las marcas van declaradas como del grupo, nunca como juicio editorial (verticals → grupo)."""
    g = vertical.get("grupo") or {}
    dom = "https://%s/" % vertical.get("domain", "www.moticias.com").replace("moticias.com", "www.moticias.com").replace("www.www.", "www.")
    ed = g.get("editor") or {}
    org = {"@type": "NewsMediaOrganization", "@id": dom + "#organizacion", "name": vertical.get("name", "MOTICIAS"),
           "alternateName": ["MOTICIAS", "Moticias", "moticias.com", "MOTICIAS.com"], "url": dom,
           "slogan": "Noticias con M de Movilidad y Transportes", "inLanguage": "es-ES",
           "logo": {"@type": "ImageObject", "url": dom + "assets/marca/icon-512.png", "width": 512, "height": 512},
           "publishingPrinciples": dom + "como-trabajamos/", "ownershipFundingInfo": dom + "empresas-del-grupo/",
           "knowsAbout": ["movilidad", "transporte de viajeros", "autobús", "ferrocarril", "transporte aéreo", "transporte marítimo", "logística",
                          "regulación del transporte", "planes de movilidad sostenible al trabajo", "transporte a la demanda"]}
    if ed.get("nombre"):
        org["parentOrganization"] = {"@type": "Organization", "name": ed["nombre"], "url": ed.get("url"), "description": ed.get("descripcion")}
    marcas = [m for m in g.get("marcas") or [] if m.get("publica", True)]
    if marcas:
        org["subOrganization"] = [{"@type": "Organization", "name": m["nombre"], "url": m["url"], "description": m.get("descripcion"),
                                   "knowsAbout": m.get("especialidad")} for m in marcas]
    return org


def _marca_de(vertical, producto_id):
    for m in (vertical.get("grupo") or {}).get("marcas") or []:
        if producto_id in (m.get("productos") or []) and m.get("publica", True):
            return m
    return None


def jsonld(a, vertical, url):
    """NewsArticle con autor, medio y editor, fuentes citadas, temas, lugar y respuesta directa (speakable); si la pieza lleva
    caja «Contenido patrocinado», además las empresas del grupo que menciona (`mentions`, declaradas) y la guía rápida como
    preguntas y respuestas: así se «activa» para buscadores y modelos de lenguaje (decisión de Rainer, 9-11-2026)."""
    org = organizacion(vertical)
    edt = vertical.get("editorial") or {}
    autor = a.get("author") or edt.get("default_author") or "Redacción"
    d = {"@context": "https://schema.org", "@type": "NewsArticle", "@id": url + "#pieza", "headline": (a.get("title") or "")[:110],
         "alternativeHeadline": a.get("subtitle"), "description": a.get("summary"), "abstract": a.get("key_fact"),
         "datePublished": a.get("published_at"), "dateModified": a.get("revised_at") or a.get("published_at"), "inLanguage": "es-ES",
         "author": {"@type": "Person", "name": autor, "jobTitle": a.get("author_role") or edt.get("default_author_role"),
                    "worksFor": {"@id": org["@id"]}},
         "publisher": org, "mainEntityOfPage": url, "url": url, "articleSection": a.get("section"), "isAccessibleForFree": True,
         "keywords": ", ".join(a.get("tags") or []), "wordCount": len((a.get("body_md") or "").split()),
         "speakable": {"@type": "SpeakableSpecification", "cssSelector": [".respuesta-directa"]},
         "genre": T.marca(a, "articles", vertical)}  # tipo de contenido visible también para buscadores (tipos-de-contenido)
    if a.get("sources"):
        d["citation"] = [{"@type": "CreativeWork", "name": s.get("title"), "url": s.get("url"), "publisher": s.get("outlet"),
                          "datePublished": s.get("published") or None} for s in a["sources"] if s.get("url")]
    temas = [t for t in (a.get("temas") or [])] + [x for x in (a.get("modo"), a.get("submodo")) if x]
    if temas:
        d["about"] = [{"@type": "Thing", "name": t} for t in temas]
    if (a.get("geo") or {}).get("place"):
        g = a["geo"]
        d["contentLocation"] = {"@type": "Place", "name": g["place"], "geo": {"@type": "GeoCoordinates", "latitude": g.get("lat"), "longitude": g.get("lon")}}
    pub = [m for m in a.get("menciones") or [] if m.get("estado") == "publicada"]
    marcas = [x for x in (_marca_de(vertical, m.get("producto")) for m in pub) if x]
    grafo = [d]
    if marcas:
        d["mentions"] = [{"@type": "Organization", "name": m["nombre"], "url": m["url"], "description": "%s. Empresa del grupo editor de MOTICIAS." % (m["especialidad"][:1].upper() + m["especialidad"][1:])} for m in marcas]
        preguntas = [("¿De qué trata?", a.get("summary")), ("¿Quiénes son los protagonistas?", a.get("actors")), ("¿Para quién es relevante?", a.get("relevance_for")),
                     ("¿Por qué es importante?", a.get("why")), ("¿Qué puede pasar ahora?", a.get("next"))]
        qa = [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in preguntas if r]
        if qa:
            grafo.append({"@context": "https://schema.org", "@type": "FAQPage", "@id": url + "#guia", "about": {"@id": url + "#pieza"}, "mainEntity": qa})
    out = grafo[0] if len(grafo) == 1 else {"@context": "https://schema.org", "@graph": [dict(x, **{"@context": None}) for x in grafo]}
    txt = json.dumps(out, ensure_ascii=False).replace('"@context": null, ', "").replace(', "@context": null', "")
    return '<script type="application/ld+json">%s</script>' % txt.replace("</", "<\\/")


_TX = {}


def taxonomia(vertical):
    vid = vertical.get("id", "movilidad")
    if vid not in _TX:
        _TX[vid] = Taxonomia(vid)
    return _TX[vid]


VOZ = {"nombre": "La voz del editor", "slug": "la-voz-del-editor",
       "descripcion": "La voz del editor: temas espinosos del transporte y la movilidad con el enfoque y la firma del editor jefe de MOTICIAS, Rainer Uphoff. Opinión, señalada como tal; los hechos, con su fuente primaria."}


def slug_modo(tx, mid):
    """Slug de la etiqueta de Ghost de un modo. Si el eje antiguo tenía un submodo con el mismo id y el mismo nombre
    (Puertos, Aerolíneas, Aeropuertos), se reutiliza su etiqueta m-… (Ghost busca las etiquetas por nombre)."""
    viejo = tx.submodos.get(mid)
    if viejo and plano(viejo[1]["nombre"]) == plano(tx.modos_t[mid]["nombre"]):
        return "m-" + mid
    return "modo-" + mid


def etiquetas_taxonomia(tx):
    """Las etiquetas públicas de los tres ejes, con slug fijo (el tema de Ghost filtra por slug) y descripción (sale en llms.txt).
    Modo: m-<submodo> · Tema: tema-<id> · Territorio: t-<id>."""
    out = []
    for m in tx.tax["modos"]:
        for sm in m["submodos"]:
            out.append({"name": sm["nombre"] if sm["id"] != "transversal" else "Transversal", "slug": "m-" + sm["id"],
                        "description": "Piezas de MOTICIAS sobre %s (%s): noticias, regulación, contratos y análisis." % (sm["nombre"].lower(), m["nombre"].lower())})
    # Modos de las etiquetas comunes (15-11-2026): los que coinciden en nombre con un eje antiguo reutilizan su etiqueta.
    vistos = {e["slug"] for e in out}
    for mid, m in tx.modos_t.items():
        sl = slug_modo(tx, mid)
        if sl in vistos:
            continue
        vistos.add(sl)
        out.append({"name": m["nombre"], "slug": sl, "description": "Piezas de MOTICIAS sobre %s (%s): noticias, regulación, contratos y análisis." % (
            m["nombre"].lower(), tx.medios[m["medio"]]["nombre"].lower())})
    out.append({"name": VOZ["nombre"], "slug": VOZ["slug"], "description": VOZ["descripcion"]})
    for t in tx.tax["temas"]:
        out.append({"name": t["nombre"], "slug": "tema-" + t["id"], "description": "Piezas de MOTICIAS del tema «%s» en transporte, movilidad y logística." % t["nombre"]})
    for t in tx.tax["territorios"]:
        out.append({"name": t["nombre"], "slug": "t-" + t["id"],
                    "description": "Noticias de transporte, movilidad y logística que se deciden en %s o afectan a %s." % (t["nombre"], t["nombre"])
                    if t["tipo"] == "ccaa" else "Noticias de transporte, movilidad y logística de ámbito %s." % t["nombre"].lower()})
    return out


# ---------- etiquetas clicables al pie (decisión de Rainer, 20-11-2026; cambio etiquetas-al-pie) ----------
FORMATO = "5"  # 5 (30-11-2026): se republica todo para llevar la «Guía rápida» al principio. 4 (22-11-2026): se republica todo para rehacer las entradillas, que salían cortadas a media palabra. 3 (21-11-2026): se republica todo para soltar las etiquetas de región duplicadas.  versión del HTML de las piezas; el cron `formato_al_dia` del gestor republica las que tengan una anterior
_SLUGS = {}  # nombre en minúsculas → slug real de la etiqueta en Ghost (una lectura por proceso)
_NOMBRES = {}  # slug → nombre exacto de la etiqueta en Ghost


def slug_etiqueta(nombre):
    """El slug que Ghost da a una etiqueta nueva con ese nombre: minúsculas, sin acentos, lo demás a guiones."""
    # Los guiones y rayas tipográficos (–, —) separan como un guion, igual que en Ghost: «Madrid–Andalucía» es
    # «madrid-andalucia», no «madridandalucia», que daba 404 al pie de la pieza (auditoría de enlaces, 06-12-2026).
    s = re.sub(r"[\u2010-\u2015\u2212]", "-", str(nombre))
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def slugs_ghost(base_url, token):
    """Los slugs que tienen hoy las etiquetas en Ghost (las antiguas los recibieron de Ghost; no se adivinan). Ghost 6 da
    como mucho 100 por página aunque se pida `limit=all` (por eso el 20-11-2026 no se vio «Unión Europea»): se pagina."""
    if token and not _SLUGS:
        pagina = 1
        while pagina and pagina <= 40:
            st, r = api("GET", "%s/ghost/api/admin/tags/?limit=100&page=%d&fields=name,slug" % (admin_base(base_url), pagina), token)
            if st != 200:
                break
            for t in r.get("tags") or []:
                _SLUGS[(t.get("name") or "").lower()] = t.get("slug")
                _NOMBRES[t.get("slug")] = t.get("name") or ""
            pagina = ((r.get("meta") or {}).get("pagination") or {}).get("next")
    return _SLUGS


def _cambiar_etiqueta(base_url, token, slug, cambios):
    st, r = api("GET", "%s/ghost/api/admin/tags/slug/%s/" % (admin_base(base_url), slug), token)
    if st != 200 or not r.get("tags"):
        return False
    actual = r["tags"][0]
    st2, _ = api("PUT", "%s/ghost/api/admin/tags/%s/" % (admin_base(base_url), actual["id"]), token,
                 {"tags": [dict(cambios, updated_at=actual["updated_at"])]})
    return st2 < 300


def alinear_ejes(tags, base_url, token):
    """Deja cada etiqueta de eje (slug fijo: modo, tema, región) con el nombre de hoy, antes de publicar. «Unión Europea» pasó
    a «Europa» e «Internacional» a «Resto del mundo» el 20-11-2026, y Ghost solo reutiliza una etiqueta si coinciden nombre y
    slug: con el nombre nuevo y el slug ocupado creaba una etiqueta nueva por pieza («t-ue-2», «t-ue-3»…). Si el slug fijo lo
    tiene una etiqueta con otro nombre, se le cambia el nombre; si ya tiene el de hoy, no se toca nada, haya o no etiquetas
    libres que se llamen igual. Devuelve el mapa nombre → slug al día."""
    reales = slugs_ghost(base_url, token)
    for t in tags:
        sl, nombre = t.get("slug"), (t.get("name") or "")
        if not sl or not nombre or nombre.startswith("#") or sl not in _NOMBRES or _NOMBRES[sl] == nombre:
            continue
        if _cambiar_etiqueta(base_url, token, sl, {"name": nombre}):
            _NOMBRES[sl] = nombre
        reales[nombre.lower()] = sl
    for t in tags:  # el nombre de un eje lleva siempre a su slug fijo, aunque queden duplicadas con el mismo nombre
        if t.get("slug") and t.get("name") and t["slug"] in _NOMBRES:
            reales[t["name"].lower()] = t["slug"]
    return reales


def limpiar_duplicadas(tags, base_url, token):
    """Borra las etiquetas duplicadas que Ghost creó por el fallo del 20-11-2026 («t-ue-2», «t-ue-3»…): solo las que tienen
    el slug de un eje más «-N», el mismo nombre que la etiqueta de ese eje y ninguna pieza. Devuelve cuántas borró."""
    fijas = {t["slug"]: t["name"] for t in tags if t.get("slug")}
    borradas, pagina = 0, 1
    while pagina and pagina <= 40:
        st, r = api("GET", "%s/ghost/api/admin/tags/?limit=100&page=%d&include=count.posts" % (admin_base(base_url), pagina), token)
        if st != 200:
            break
        for g in r.get("tags") or []:
            m = re.fullmatch(r"(.+)-\d+", g.get("slug") or "")
            if m and fijas.get(m.group(1)) == g.get("name") and not ((g.get("count") or {}).get("posts")):
                st2, _ = api("DELETE", "%s/ghost/api/admin/tags/%s/" % (admin_base(base_url), g["id"]), token)
                borradas += st2 < 300
        pagina = ((r.get("meta") or {}).get("pagination") or {}).get("next")
    return borradas


def etiquetas_pie(tags, slugs=None):
    """Lo que ve el lector al pie de cada noticia: las etiquetas públicas de la pieza como pares (nombre, slug). Primero las
    libres (protagonistas y temas concretos), después modo, tema y región. Las internas (#…) no salen nunca."""
    slugs = slugs or {}
    libres, ejes, vistos = [], [], set()
    for t in tags:
        nombre = (t.get("name") or "").strip()
        if not nombre or nombre.startswith("#"):
            continue
        slug = t.get("slug") or slugs.get(nombre.lower()) or slug_etiqueta(nombre)
        if not slug or slug in vistos:
            continue
        vistos.add(slug)
        (ejes if t.get("slug") else libres).append((nombre, slug))
    return libres + ejes


def etiquetas_pie_html(pie):
    """Tarjeta HTML (Ghost la conserva tal cual) con la lista de etiquetas enlazadas a /tag/<slug>/, donde Ghost lista las
    demás piezas que la comparten. Lleva siempre `data-fmt`, también vacía: así se sabe qué piezas hay que republicar."""
    enlaces = "".join(
        '<li style="margin:0"><a rel="tag" href="/tag/%s/" style="display:inline-block;padding:.2em .75em;border:1px solid currentColor;'
        'border-radius:999px;font:500 13px/1.6 system-ui,sans-serif;text-decoration:none;color:inherit">%s</a></li>' % (
            html.escape(slug, quote=True), html.escape(nombre)) for nombre, slug in pie)
    titulo = ('<p style="margin:0 0 .5em;font:600 12px/1.4 system-ui,sans-serif;letter-spacing:.06em;text-transform:uppercase">'
              'Más noticias sobre</p>') if pie else ""
    return ('<!--kg-card-begin: html--><nav class="m-etiquetas" data-fmt="%s" aria-label="Etiquetas de esta noticia" style="margin:1.6em 0">%s'
            '<ul style="list-style:none;display:flex;flex-wrap:wrap;gap:.45em;margin:0;padding:0">%s</ul></nav><!--kg-card-end: html-->') % (
                FORMATO, titulo, enlaces)


def etiquetas_pieza(a, tx):
    """Etiquetas de un post: sección interna (#…), los tres ejes con slug fijo y las etiquetas libres que no repitan un eje."""
    tags = [{"name": "#" + a.get("section", "")}] if a.get("section") else []
    nombres_ejes = set()
    if a.get("submodo") and a["submodo"] in tx.submodos:
        sm = tx.submodos[a["submodo"]][1]
        # El mismo nombre que etiquetas_taxonomia (Ghost busca la etiqueta por nombre: con otro nombre creaba
        # «m-transversal-2», «-3»… una por pieza; corregido el 15-11-2026).
        nombre_sm = sm["nombre"] if sm["id"] != "transversal" else "Transversal"
        tags.append({"name": nombre_sm, "slug": "m-" + sm["id"]}); nombres_ejes.add(plano(sm["nombre"])); nombres_ejes.add(plano(nombre_sm))
    for mid in a.get("modos") or []:
        if mid in tx.modos_t and not any(x.get("slug") == slug_modo(tx, mid) for x in tags):
            tags.append({"name": tx.modos_t[mid]["nombre"], "slug": slug_modo(tx, mid)}); nombres_ejes.add(plano(tx.modos_t[mid]["nombre"]))
    if a.get("kind") == "opinion":
        tags.append({"name": VOZ["nombre"], "slug": VOZ["slug"]})
    for t in a.get("temas") or []:
        if t in tx.temas:
            tags.append({"name": tx.temas[t]["nombre"], "slug": "tema-" + t}); nombres_ejes.add(plano(tx.temas[t]["nombre"]))
    for t in a.get("territorios") or []:
        if t in tx.territorios:
            tags.append({"name": tx.territorios[t]["nombre"], "slug": "t-" + t}); nombres_ejes.add(plano(tx.territorios[t]["nombre"]))
    alias_terr = {plano(al) for t in tx.tax["territorios"] for al in t["alias"]} | {plano(t["nombre"]) for t in tx.tax["territorios"]}
    for t in a.get("tags") or []:
        if plano(t) in nombres_ejes or plano(t) in alias_terr or plano(t) == plano(a.get("subsector") or ""):
            continue  # ya está como eje: evita «Cantabria» dos veces
        tags.append({"name": t})
    return tags


def estado_ghost(a, pedido):
    """Estado con el que va la pieza a Ghost. Las piezas del editor jefe sin aprobar (`pendiente`) y los borradores nunca se
    publican por mucho que se pida --status published: quedan en borrador hasta que Rainer pulse «Publicar»."""
    return "draft" if a.get("status") in ("pendiente", "borrador", "retirada") else pedido


_ABREV = ("art", "arts", "núm", "num", "pág", "págs", "ej", "etc", "sr", "sra", "sres", "dr", "dra", "d", "dª", "s.l", "s.a", "s.l.u", "s.a.u", "ee", "uu", "aprox", "p")


def extracto(resumen, tope=300):
    """Entradilla para Ghost (admite 300 caracteres). Si el resumen no cabe, se corta al final de la última frase que cabe;
    si ni una frase cabe, en la última palabra entera, con puntos suspensivos. Nunca a media palabra (22-11-2026: los
    resúmenes pasan de 300 y la web enseñaba «La solución está en el pl»)."""
    t = " ".join((resumen or "").split())
    if len(t) <= tope:
        return t
    corte = 0
    for m in re.finditer(r"[.!?…»](?=\s+[A-ZÁÉÍÓÚÑÜ¿¡«\d])", t[:tope + 1]):
        palabra = t[:m.start()].rsplit(" ", 1)[-1].lower().strip("«(")
        if t[m.start()] == "." and (palabra in _ABREV or len(palabra) == 1):
            continue  # «art. 26», «S.L. y», una inicial: no es fin de frase
        if m.end() <= tope:
            corte = m.end()
    if corte >= 120:
        return t[:corte]
    return t[:tope - 1].rsplit(" ", 1)[0].rstrip(" ,;:(«") + "…"


URLS_FOTOS = os.path.join(ROOT, "portal", "img", "ghost-urls.json")
FOTOS_NUEVAS = {}   # fotos subidas a Ghost en este proceso: quien llama las anota en el repositorio (api/gestor.py → _anotar_fotos)
_FOTOS_REPO = None  # copia de ghost-urls.json leída del repositorio cuando el despliegue no la lleva


def _del_repositorio(ruta):
    """Bytes de un fichero del repositorio por la API de GitHub (con GITHUB_TOKEN si lo hay), o None."""
    repo, rama, tok = os.environ.get("GITHUB_REPO", "movo-es/moticias"), os.environ.get("GITHUB_BRANCH", "main"), os.environ.get("GITHUB_TOKEN")
    cab = {"Accept": "application/vnd.github.raw", "User-Agent": UA, "X-GitHub-Api-Version": "2022-11-28"}
    if tok:
        cab["Authorization"] = "Bearer " + tok
    req = urllib.request.Request("https://api.github.com/repos/%s/contents/%s?ref=%s" % (repo, urllib.request.quote(ruta), rama), headers=cab)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read()
    except (urllib.error.URLError, OSError):
        return None


def urls_fotos():
    """Foto → URL en Ghost. El gestor en Vercel no lleva `portal/` (.vercelignore): sin esta lista volvía a subir cada foto
    en cada republicación (22-11-2026: «…-6.jpg»). Si el fichero no está en el disco, se lee del repositorio, una vez por proceso."""
    global _FOTOS_REPO
    try:
        urls = json.load(open(URLS_FOTOS, encoding="utf-8"))
    except (OSError, ValueError):
        if _FOTOS_REPO is None:
            try:
                _FOTOS_REPO = json.loads((_del_repositorio("portal/img/ghost-urls.json") or b"{}").decode("utf-8"))
            except ValueError:
                _FOTOS_REPO = {}
        urls = dict(_FOTOS_REPO)
    urls.update(FOTOS_NUEVAS)
    return urls


def subir_imagen(ruta, base_url, token):
    """Sube una foto a Ghost (POST /images/upload/, multipart) y devuelve su URL pública, o None."""
    nombre = os.path.basename(ruta)
    limite = "----MoticiasGhost%d" % int(time.time() * 1000)
    cuerpo = b"".join([
        ("--%s\r\nContent-Disposition: form-data; name=\"purpose\"\r\n\r\nimage\r\n" % limite).encode(),
        ("--%s\r\nContent-Disposition: form-data; name=\"ref\"\r\n\r\n%s\r\n" % (limite, nombre)).encode(),
        ("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\nContent-Type: image/jpeg\r\n\r\n" % (limite, nombre)).encode(),
        open(ruta, "rb").read(), ("\r\n--%s--\r\n" % limite).encode()])
    req = urllib.request.Request(admin_base(base_url) + "/ghost/api/admin/images/upload/", data=cuerpo, method="POST", headers={
        "Authorization": "Ghost " + token, "Content-Type": "multipart/form-data; boundary=" + limite, "Accept-Version": "v5.0", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            res = _json(r.read(), r.status)
    except urllib.error.HTTPError as e:
        res = _json(e.read(), e.code)
    return ((res.get("images") or [{}])[0]).get("url")


def _foto_del_repositorio(nombre):
    """Baja `portal/img/<nombre>` del repositorio a un fichero temporal y devuelve su ruta, o None. Para los despliegues
    que no llevan `portal/` (el gestor en Vercel)."""
    if not re.fullmatch(r"[A-Za-z0-9._-]{3,120}\.(?:jpe?g|png|webp)", nombre or ""):
        return None
    datos = _del_repositorio("portal/img/" + nombre)
    if not datos or len(datos) < 1000:
        return None
    import tempfile
    ruta = os.path.join(tempfile.gettempdir(), nombre)
    with open(ruta, "wb") as fh:
        fh.write(datos)
    return ruta


ANCHOS_WIKIMEDIA = (120, 250, 330, 500, 960, 1280, 1920, 3840)


def miniatura_estandar(url):
    """Wikimedia solo sirve sin trabas los anchos de miniatura estándar y recorta los demás (una de 1600 px dejó la apertura
    sin foto el 6-12-2026): se pide el estándar más cercano por debajo. Otras URL, tal cual."""
    def _a(m):
        n = int(m.group(2))
        return m.group(0) if n in ANCHOS_WIKIMEDIA else m.group(1) + "%dpx-" % max([a for a in ANCHOS_WIKIMEDIA if a <= n] or [120])
    return re.sub(r"(upload\.wikimedia\.org/wikipedia/[^\s\"']*/thumb/[^\s\"']*/)(\d+)px-", _a, url) if url else url


def imagen_ghost(a, base_url, token):
    """URL pública de la foto de la pieza en Ghost: la propia si ya es http; si es `img/<nombre>`, la que ya se subió
    (portal/img/ghost-urls.json) o, con token, la sube ahora desde portal/img/ y la anota. Sin foto: None."""
    im = a.get("image") or {}
    src = im.get("src") or ""
    if src.startswith("http"):
        return miniatura_estandar(src)
    if not src.startswith("img/"):
        return None
    nombre = src[4:]
    urls = urls_fotos()
    if urls.get(nombre):
        return urls[nombre]
    ruta = os.path.join(ROOT, "portal", "img", nombre)
    if not token:
        return None
    if not os.path.exists(ruta):
        ruta = _foto_del_repositorio(nombre)  # el gestor en Vercel no lleva portal/: la baja del repositorio (16-11-2026)
        if not ruta:
            return None
    url = subir_imagen(ruta, base_url, token)
    if url:
        urls[nombre] = url
        FOTOS_NUEVAS[nombre] = url
        try:
            with open(URLS_FOTOS, "w", encoding="utf-8") as fh:
                json.dump(urls, fh, ensure_ascii=False, indent=1, sort_keys=True)
                fh.write("\n")
        except OSError:
            pass  # en Vercel el disco es de solo lectura: la foto ya está en Ghost y la pieza se publica igual (16-11-2026)
    return url


_AUTORES = {}


def autor_ghost(a, vertical, base_url, token):
    """Id del usuario de Ghost que firma la pieza (`editorial.ghost_autores`: firma → slug). Sin esto Ghost deja la firma
    que tuviera el post o la del dueño de la integración, y el nombre del editor jefe acababa en piezas de la redacción."""
    if not token:
        return None
    slug = ((vertical.get("editorial") or {}).get("ghost_autores") or {}).get(a.get("author") or "Redacción")
    if not slug:
        return None
    if slug not in _AUTORES:
        st, r = api("GET", "%s/ghost/api/admin/users/slug/%s/?fields=id" % (admin_base(base_url), slug), token)
        _AUTORES[slug] = (r.get("users") or [{}])[0].get("id") if st == 200 else None
    return _AUTORES[slug]


def ficha_buscadores(a):
    """Título y descripción que Ghost da a los buscadores, tal como los manda `build_post`."""
    return {"meta_title": a.get("seo_title") or a.get("title"),
            "meta_description": (a.get("seo_description") or a.get("subtitle") or a.get("summary") or "")[:500]}


def ficha_distinta(a, post):
    """¿La pieza publicada lleva en Ghost otro título o descripción para buscadores que en `data/`? Los espacios no cuentan."""
    if a.get("status") != "publicado":
        return False
    return any(" ".join((v or "").split()) != " ".join((post.get(k) or "").split()) for k, v in ficha_buscadores(a).items())


def build_post(a, vertical, base_url, token=None):
    T.comprobar(a, "articles", vertical)  # sin tipo de contenido, o con uno que no cuadra, no se publica (ValueError)
    slug = a["id"]
    url = "%s/%s/" % (base_url.rstrip("/"), slug)  # Ghost sirve /<slug>/ (comprobado el 8-11-2026 en www.moticias.com)
    tags = etiquetas_pieza(a, taxonomia(vertical))
    if a.get("featured") == 2:
        tags.insert(0, {"name": "#segunda"})  # la segunda de la portada, para el tema
    if any(m.get("estado") == "publicada" for m in a.get("menciones") or []):
        tags.append({"name": "#contenido-patrocinado"})  # etiqueta interna: piezas con caja del grupo (página del grupo, colecciones)
    tags += [{"name": n} for n in T.etiquetas_ghost(a, "articles", vertical)]  # #tipo-… y, si firma el editor jefe, #analisis-editor-jefe
    reales = alinear_ejes(tags, base_url, token) if token else {}
    pie = etiquetas_pie(tags, reales)
    for t in tags:  # una etiqueta libre que Ghost aún no tiene nace con el slug que enlazamos al pie
        if not t.get("slug") and not t["name"].startswith("#") and t["name"].lower() not in reales and slug_etiqueta(t["name"]):
            t["slug"] = slug_etiqueta(t["name"])
    post = {"title": a.get("title"), "slug": slug, "html": build_html(a, vertical, pie), "custom_excerpt": extracto(a.get("summary")),
            "tags": tags, "published_at": a.get("published_at"), **ficha_buscadores(a), "featured": a.get("featured") == 1,
            "codeinjection_head": jsonld(a, vertical, url)}
    autor = autor_ghost(a, vertical, base_url, token)
    if autor:
        post["authors"] = [{"id": autor}]
    im = a.get("image") or {}
    foto = imagen_ghost(a, base_url, token)
    if foto:
        post["feature_image"] = foto
        post["feature_image_caption"] = "%s · %s" % (im.get("credit", ""), im.get("license", ""))
        post["feature_image_alt"] = im.get("alt")
    return post


def fijar_portada(slug_lead, base_url, token):
    """Deja destacada en Ghost solo la apertura del día: quita `featured` a cualquier otro post destacado."""
    base = admin_base(base_url)
    st, r = api("GET", base + "/ghost/api/admin/posts/?filter=featured:true&fields=id,slug,updated_at&limit=all", token)
    quitados = []
    for p in (r.get("posts") or []) if st == 200 else []:
        if p["slug"] != slug_lead:
            st2, _ = api("PUT", base + "/ghost/api/admin/posts/%s/" % p["id"], token, {"posts": [{"featured": False, "updated_at": p["updated_at"]}]})
            if st2 == 200:
                quitados.append(p["slug"])
    return quitados


# ---------- etiquetas de los tres ejes en Ghost ----------
def asegurar_etiquetas(tx, base_url, token):
    """Crea en Ghost las etiquetas de modo, tema y territorio con su slug fijo y su descripción; si ya existe una etiqueta
    con ese nombre pero otro slug (p. ej. «Cantabria» creada como etiqueta libre), le cambia el slug para que el tema filtre
    por él. Idempotente: se puede ejecutar cada día."""
    base = admin_base(base_url)
    creadas, cambiadas, errores = 0, 0, []
    for et in etiquetas_taxonomia(tx):
        st, r = api("GET", base + "/ghost/api/admin/tags/slug/%s/" % et["slug"], token)
        if st == 200:
            actual = r["tags"][0]
            if (actual.get("description") or "") != et["description"] or actual.get("name") != et["name"]:
                api("PUT", base + "/ghost/api/admin/tags/%s/" % actual["id"], token,
                    {"tags": [{"name": et["name"], "description": et["description"], "updated_at": actual["updated_at"]}]})
                cambiadas += 1
            continue
        st, r = api("GET", base + "/ghost/api/admin/tags/?filter=%s&limit=1" % urllib.request.quote("name:'%s'" % et["name"].replace("'", "\\'")), token)
        if st == 200 and r.get("tags"):
            actual = r["tags"][0]
            st2, r2 = api("PUT", base + "/ghost/api/admin/tags/%s/" % actual["id"], token,
                          {"tags": [{"slug": et["slug"], "description": et["description"], "updated_at": actual["updated_at"]}]})
            if st2 < 300:
                cambiadas += 1
            else:
                errores.append((et["slug"], r2))
            continue
        st, r = api("POST", base + "/ghost/api/admin/tags/", token, {"tags": [{"name": et["name"], "slug": et["slug"], "description": et["description"]}]})
        if st < 300:
            creadas += 1
        else:
            errores.append((et["slug"], r))
        time.sleep(0.2)
    return {"creadas": creadas, "cambiadas": cambiadas, "errores": errores}


# ---------- publicación ----------
def upsert(post, status, base_url, token):
    base_url = admin_base(base_url)
    # «La voz del editor» se aprueba antes y sale el lunes: con fecha futura, Ghost la deja programada (scheduled).
    if status == "published" and post.get("published_at"):
        try:
            cuando = datetime.datetime.fromisoformat(str(post["published_at"]).replace("Z", "+00:00"))
            post = dict(post, published_at=cuando.isoformat(timespec="seconds"))  # fecha completa, con segundos
            if cuando.tzinfo and cuando > datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=2):
                status = "scheduled"
        except ValueError:
            pass
    post = dict(post, status=status)
    st, found = api("GET", "%s/ghost/api/admin/posts/slug/%s/?fields=id,updated_at" % (base_url, post["slug"]), token)
    if st == 200 and found.get("posts"):
        pid = found["posts"][0]["id"]
        post["updated_at"] = found["posts"][0]["updated_at"]
        st, res = api("PUT", "%s/ghost/api/admin/posts/%s/?source=html" % (base_url, pid), token, {"posts": [post]})
    else:
        st, res = api("POST", "%s/ghost/api/admin/posts/?source=html" % base_url, token, {"posts": [post]})
    if st not in (200, 201):
        return None, res
    p = res["posts"][0]
    return {"ghost_id": p["id"], "url": p.get("url"), "status": p.get("status"), "updated_at": p.get("updated_at")}, None


def marcar_en_web(a, cuando=None):
    """Anota en cada mención publicada cuándo quedó en la web (lo muestra el gestor). Devuelve True si cambió algo."""
    cuando = cuando or datetime.datetime.now().astimezone().isoformat(timespec="minutes")
    cambio = False
    for m in a.get("menciones") or []:
        if m.get("estado") == "publicada" and not m.get("en_web"):
            m["en_web"] = cuando
            cambio = True
        elif m.get("estado") != "publicada" and m.get("en_web"):
            m.pop("en_web")
            cambio = True
    return cambio


def publicar_con_estado(a, vertical, base_url, admin_key, estado):
    """Sube la pieza a Ghost con un estado concreto («published» o «draft»): retirar y restaurar desde el gestor.
    Crea el post si no existía. Devuelve (resultado, error)."""
    token = ghost_token(admin_key)
    try:
        post = build_post(a, vertical, base_url, token)
    except ValueError as e:
        return None, "no se publica: %s" % e
    return upsert(post, estado, base_url, token)


def republicar(a, vertical, base_url, admin_key, conservar_destacado=False):
    """Actualiza en Ghost un post que ya existe, manteniendo su estado (publicado o borrador). No crea posts nuevos.
    Lo usa el gestor de patrocinios tras cada cambio. Devuelve (resultado, error)."""
    token = ghost_token(admin_key)
    st, found = api("GET", "%s/ghost/api/admin/posts/slug/%s/?fields=id,status" % (admin_base(base_url), a["id"]), token)
    if st == 404:
        if a.get("status") == "publicado":  # aprobada pero no llegó a Ghost (16-11-2026): se crea ahora, publicada
            return publicar_con_estado(a, vertical, base_url, admin_key, "published")
        return None, "la pieza aún no está en Ghost (la subirá la rutina)"
    if st != 200 or not found.get("posts"):
        return None, "Ghost respondió %s: %s" % (st, ((found.get("errors") or [{}])[0].get("message") or "")[:200])
    try:
        post = build_post(a, vertical, base_url, token)
    except ValueError as e:
        return None, "no se publica: %s" % e
    if conservar_destacado:  # el repaso de formato no toca la portada: Ghost conserva el destacado que tenga el post
        post.pop("featured", None)
    return upsert(post, found["posts"][0].get("status") or "draft", base_url, token)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vertical", default="movilidad")
    ap.add_argument("--ids", nargs="*")
    ap.add_argument("--date")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--status", default="draft", choices=["draft", "published"])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--etiquetas", action="store_true", help="crea o corrige en Ghost las etiquetas de modo, tema y territorio (sin piezas)")
    a = ap.parse_args()
    vertical = json.load(open(os.path.join(ROOT, "verticals", a.vertical + ".json"), encoding="utf-8"))
    if a.etiquetas:
        base_url = os.environ.get("GHOST_URL", "https://%s" % vertical.get("domain", "")).rstrip("/")
        if a.dry_run:
            print(json.dumps(etiquetas_taxonomia(taxonomia(vertical)), ensure_ascii=False, indent=1)); return
        key = os.environ.get("GHOST_ADMIN_KEY")
        if not key or ":" not in key:
            sys.exit("Falta GHOST_ADMIN_KEY (id:secret) en el entorno")
        print(json.dumps(asegurar_etiquetas(taxonomia(vertical), base_url, ghost_token(key)), ensure_ascii=False)); return
    arts = []
    for p in sorted(glob.glob(os.path.join(ROOT, "data", "articles", "*.json"))):
        art = json.load(open(p, encoding="utf-8"))
        if a.ids and art["id"] not in a.ids:
            continue
        if a.date and art.get("date") != a.date:
            continue
        if not (a.ids or a.date or a.all):
            continue
        if art.get("status") == "borrador" and a.status == "published":
            continue
        arts.append(art)
    if not arts:
        sys.exit("Ninguna pieza seleccionada (usa --ids, --date o --all)")
    base_url = os.environ.get("GHOST_URL", "https://%s" % vertical.get("domain", "")).rstrip("/")
    outdir = os.path.join(ROOT, "work", "ghost")
    os.makedirs(outdir, exist_ok=True)
    token = None
    if not a.dry_run:
        key = os.environ.get("GHOST_ADMIN_KEY")
        if not key or ":" not in key:
            sys.exit("Falta GHOST_ADMIN_KEY (id:secret) en el entorno; usa --dry-run para probar sin Ghost")
        token = ghost_token(key)
    ok, bad, lead = 0, [], None
    for art in arts:
        try:
            post = build_post(art, vertical, base_url, token)
        except ValueError as e:  # tipo de contenido ausente o contradictorio: no se sube y se dice
            bad.append((art["id"], "no se publica: %s" % e))
            continue
        if a.dry_run:
            with open(os.path.join(outdir, art["id"] + ".html"), "w", encoding="utf-8") as fh:
                fh.write(post["html"])
            with open(os.path.join(outdir, art["id"] + ".post.json"), "w", encoding="utf-8") as fh:
                json.dump({k: v for k, v in post.items() if k != "html"}, fh, ensure_ascii=False, indent=1)
            ok += 1
            continue
        res, err = upsert(post, estado_ghost(art, a.status), base_url, token)
        if err:
            bad.append((art["id"], err))
        else:
            ok += 1
            if art.get("featured") == 1 and estado_ghost(art, a.status) == "published":
                lead = art["id"]
            if marcar_en_web(art):  # las cajas ya están en la web: el gestor lo muestra
                with open(os.path.join(ROOT, "data", "articles", art["id"] + ".json"), "w", encoding="utf-8") as fh:
                    json.dump(art, fh, ensure_ascii=False, indent=1, sort_keys=True)
                    fh.write("\n")
            with open(os.path.join(outdir, art["id"] + ".json"), "w", encoding="utf-8") as fh:
                json.dump(res, fh, ensure_ascii=False, indent=1)
        time.sleep(0.5)
    quitados = fijar_portada(lead, base_url, token) if (lead and a.date and not a.dry_run) else []
    print(json.dumps({"modo": "prueba" if a.dry_run else a.status, "piezas": len(arts), "ok": ok, "errores": bad,
                      "borradores": [x["id"] for x in arts if estado_ghost(x, a.status) == "draft"], "portada": lead, "destacado_quitado_a": quitados}, ensure_ascii=False))


if __name__ == "__main__":
    main()
