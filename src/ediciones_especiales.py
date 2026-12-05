#!/usr/bin/env python3
"""MOTICIAS · Ediciones especiales co-branded (cambio OpenSpec `ediciones-co-branded`, decisión de Rainer del 5-12-2026).

Una edición especial es una página propia de moticias.com (/<slug>/) con las piezas de MOTICIAS que cumplen su filtro,
la marca del socio AL LADO de la de MOTICIAS (marca compartida, nunca blanca), un formulario de suscripción que marca la
procedencia del suscriptor y, si el socio lo pide y Rainer lo ha aprobado, la cesión de datos con un consentimiento aparte.
La redacción es la de siempre: el socio no elige, no revisa ni paga las piezas. Configuración en
`verticals/movilidad.json → ediciones_especiales`; primer uso, Feriabus 2027 (/feriabus2027/); encima, Apetam.

Todo el contenido va en el HTML de la página (respuesta directa, ficha del evento, piezas, suscripción, preguntas y datos
estructurados), así que se lee sin JavaScript y lo indexan los buscadores. El script del sitio (m.js, apartado 10) solo
añade la entrada temporal del menú y el envío del consentimiento.

  python3 -I src/ediciones_especiales.py validar
  python3 -I src/ediciones_especiales.py piezas feriabus2027 [--hoy AAAA-MM-DD]
  python3 -I src/ediciones_especiales.py html feriabus2027 [--hoy AAAA-MM-DD] > work/feriabus2027.html
  python3 -I src/ediciones_especiales.py publicar [slug]       (GHOST_URL, GHOST_ADMIN_KEY)
"""
import argparse, datetime, hashlib, html, json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

E = lambda s: html.escape(str(s if s is not None else ""), quote=True)  # noqa: E731
BASE = "https://www.moticias.com"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
MES_C = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sept", "oct", "nov", "dic"]
SLUG_OK = re.compile(r"^[a-z0-9][a-z0-9-]{2,40}$")
CLAVE_OK = re.compile(r"^[a-z0-9-]{2,30}$")
TIPOS = ("editorial", "noticia", "nota_de_prensa", "patrocinado")
LIMITE_PIEZAS = 40
# Etiquetas del suscriptor en Ghost (las comparten el formulario de la página, m.js y la exportación):
ETQ_ORIGEN, ETQ_CESION, ETQ_INTERES = "origen:%s", "cesion:%s", "interes:%s-%s"


# ---------- configuración ----------
def vertical(nombre="movilidad"):
    return json.load(open(os.path.join(ROOT, "verticals", nombre + ".json"), encoding="utf-8"))


def ediciones(v):
    return list(((v or {}).get("ediciones_especiales") or {}).get("lista") or [])


def edicion(v, slug):
    return next((e for e in ediciones(v) if e.get("slug") == slug), None)


def _fecha(s):
    try:
        return datetime.date.fromisoformat(str(s))
    except (TypeError, ValueError):
        return None


def _hoy(hoy=None):
    return _fecha(hoy) if isinstance(hoy, str) else (hoy or datetime.date.today())


def validar(v):
    """Errores que impiden publicar las ediciones (lista vacía si todo vale)."""
    tx = v.get("taxonomia") or {}
    modos = {m["id"] for m in tx.get("modos_transporte") or []} | {s["id"] for m in tx.get("modos") or [] for s in m.get("submodos") or []}
    terr = {t["id"] for t in tx.get("territorios") or []}
    err, vistos = [], set()
    for e in ediciones(v):
        s = e.get("slug") or "?"
        if not SLUG_OK.match(s):
            err.append("%s: slug no válido" % s)
        if s in vistos:
            err.append("%s: slug repetido" % s)
        vistos.add(s)
        for k in ("nombre", "titulo"):
            if not str(e.get(k) or "").strip():
                err.append("%s: falta %s" % (s, k))
        so = e.get("socio") or {}
        if not so.get("nombre") or not str(so.get("web") or "").startswith("https://"):
            err.append("%s: el socio necesita nombre y web https" % s)
        if so.get("logo") and not str(so["logo"]).startswith("https://"):
            err.append("%s: el logo del socio tiene que ser https" % s)
        m = e.get("menu") or {}
        if m and (not m.get("etiqueta") or not _fecha(m.get("hasta"))):
            err.append("%s: el menú necesita etiqueta y fecha «hasta»" % s)
        ev = e.get("evento")
        if ev:
            a, b = _fecha(ev.get("inicio")), _fecha(ev.get("fin") or ev.get("inicio"))
            if not a or not b or b < a:
                err.append("%s: fechas del evento no válidas" % s)
            if not str(ev.get("fuente") or "").startswith("https://") or not _fecha(ev.get("comprobado")):
                err.append("%s: el evento necesita fuente https y fecha de comprobación (nada sin comprobar)" % s)
        r = str(e.get("respuesta") or "").strip()
        if r and not 25 <= len(r.split()) <= 55:
            err.append("%s: la «respuesta» propia tiene que tener entre 25 y 55 palabras (con la frase del evento queda en 40–60)" % s)
        for x in e.get("enlaces") or []:
            if not x.get("texto") or not (str(x.get("url") or "").startswith("https://") or str(x.get("url") or "").startswith("/")):
                err.append("%s: cada enlace necesita texto y url https o /ruta/" % s)
        f = e.get("filtro") or {}
        if not f.get("modos") and not f.get("palabras"):
            err.append("%s: el filtro necesita modos o palabras" % s)
        for x in f.get("modos") or []:
            if x not in modos:
                err.append("%s: modo desconocido %r" % (s, x))
        for x in f.get("territorios") or []:
            if x not in terr:
                err.append("%s: territorio desconocido %r" % (s, x))
        for x in f.get("excluir_tipos") or []:
            if x not in TIPOS:
                err.append("%s: tipo desconocido %r" % (s, x))
        for par in e.get("intereses") or []:
            if not (isinstance(par, list) and len(par) == 2 and CLAVE_OK.match(str(par[0])) and par[1]):
                err.append("%s: interés mal escrito %r" % (s, par))
        c = e.get("cesion") or {}
        if c.get("activa"):
            for k in ("destinatario", "finalidad", "version"):
                if not str(c.get(k) or "").strip():
                    err.append("%s: la cesión activa necesita %s" % (s, k))
    return err


def fase(e, hoy=None):
    """antes · durante · despues del evento (sin evento: «sin_evento»)."""
    ev, h = e.get("evento") or {}, _hoy(hoy)
    a, b = _fecha(ev.get("inicio")), _fecha(ev.get("fin") or ev.get("inicio"))
    if not a:
        return "sin_evento"
    return "antes" if h < a else "durante" if h <= b else "despues"


def en_menu(e, hoy=None):
    m = e.get("menu") or {}
    hasta, desde = _fecha(m.get("hasta")), _fecha(e.get("desde"))
    h = _hoy(hoy)
    return bool(e.get("activa") and hasta and h <= hasta and (not desde or h >= desde))


def publico(v, hoy=None, base=BASE):
    """Lo que el índice del buscador (app/public/buscador/index.json → ediciones) le da al script del sitio."""
    out = []
    for e in ediciones(v):
        if not e.get("activa"):
            continue
        so = e.get("socio") or {}
        out.append({"slug": e["slug"], "nombre": e["nombre"], "url": "%s/%s/" % (base.rstrip("/"), e["slug"]),
                    "etiqueta": (e.get("menu") or {}).get("etiqueta") or e["titulo"], "hasta": (e.get("menu") or {}).get("hasta"),
                    "menu": en_menu(e, hoy), "socio": so.get("nombre"),
                    "cesion": bool((e.get("cesion") or {}).get("activa")), "version": (e.get("cesion") or {}).get("version")})
    return out


# ---------- filtro de piezas ----------
def plano(s):
    s = unicodedata.normalize("NFKD", str(s or "")).lower()
    return re.sub(r"[^a-z0-9/ ]+", " ", "".join(c for c in s if not unicodedata.combining(c)))


def cumple(e, p):
    """¿Entra la pieza `p` (una entrada del índice del buscador) en la edición `e`? (modos O palabras) Y territorios Y tipo."""
    f = e.get("filtro") or {}
    if p.get("tc") in (f.get("excluir_tipos") or []):
        return False
    tr = f.get("territorios") or []
    if tr and not set(tr) & set(p.get("tr") or []):
        return False
    # El modo cuenta si es el PRINCIPAL de la pieza (su submodo o el primero de sus modos): una pieza de trenes que menciona
    # de pasada el autobús no es de esta edición. Las palabras se buscan en lo que define la pieza (antetítulo, titular,
    # subtítulo y etiquetas), no en el resumen ni en «para quién es relevante», que nombran a medio sector.
    modos = set(f.get("modos") or [])
    if modos & {p.get("sm"), (p.get("mo") or [None])[0]}:
        return True
    x = " %s " % " ".join(plano(" ".join(str(p.get(k) or "") for k in ("k", "t", "s")) + " " + " ".join(p.get("tg") or [])).split())
    return any((" " + " ".join(plano(w).split())) in x for w in f.get("palabras") or [] if plano(w).strip())


def piezas_de(e, piezas, limite=LIMITE_PIEZAS):
    """Las piezas de la edición, de la más reciente a la más antigua (solo publicadas: el índice ya las filtra)."""
    return sorted([p for p in piezas if cumple(e, p)], key=lambda p: (p.get("d") or "", p.get("id") or ""), reverse=True)[:limite]


def indice_piezas():
    import export_search_index as X
    return X.construir()["piezas"]


# ---------- textos ----------
def fecha_larga(f):
    d = _fecha(f)
    return "%d de %s de %d" % (d.day, MESES[d.month - 1], d.year)


def fechas_evento(ev):
    a, b = _fecha(ev["inicio"]), _fecha(ev.get("fin") or ev["inicio"])
    if a == b:
        return fecha_larga(ev["inicio"])
    if (a.year, a.month) == (b.year, b.month):
        return "%d y %d de %s de %d" % (a.day, b.day, MESES[a.month - 1], a.year) if (b - a).days == 1 else \
            "del %d al %d de %s de %d" % (a.day, b.day, MESES[a.month - 1], a.year)
    return "del %s al %s" % (fecha_larga(ev["inicio"]), fecha_larga(ev["fin"]))


def corta(iso):
    d = _fecha(iso)
    return "%d %s %d" % (d.day, MES_C[d.month - 1], d.year) if d else ""


def respuesta(e, n, hoy=None):
    """La respuesta directa del arranque (40–60 palabras, answer-first)."""
    so, ev, fa = e.get("socio") or {}, e.get("evento") or {}, fase(e, hoy)
    propia = str(e.get("respuesta") or "").strip().rstrip(".")
    base = propia.replace("{nombre}", e["nombre"]) if propia else (
        "%s es la edición especial de MOTICIAS para el transporte de viajeros por carretera: autobuses, autocares, transporte "
        "a la demanda y los productos y servicios que necesita quien los opera. Reúne cada día las piezas de la redacción de MOTICIAS sobre ese sector"
        % e["nombre"])
    if fa == "antes":
        return base + ", camino de %s (%s, %s)." % (ev["nombre"], fechas_evento(ev), ev.get("ciudad") or ev.get("lugar"))
    if fa == "durante":
        return base + ". %s se celebra hoy en %s." % (ev["nombre"], ev.get("ciudad") or ev.get("lugar"))
    if fa == "despues":
        return base + ". %s se celebró en %s %s; la edición sigue viva." % (ev["nombre"], ev.get("ciudad") or ev.get("lugar"),
                                                                       ("el " if (_fecha(ev["inicio"]) == _fecha(ev.get("fin") or ev["inicio"])) else "los ") + fechas_evento(ev))
    return base + "."


def preguntas(e, hoy=None):
    so, ev, c = e.get("socio") or {}, e.get("evento") or {}, e.get("cesion") or {}
    q = [("¿Qué es %s?" % e["nombre"], respuesta(e, 0, hoy)),
         ("¿Quién escribe estas noticias?",
          "La redacción de MOTICIAS, con su método de siempre: fuente primaria, cifras con su origen y fecha. %s no elige, no revisa ni paga "
          "ninguna pieza; presta su marca a la edición y la promociona entre sus visitantes y expositores." % so.get("nombre", "El socio"))]
    if ev:
        q.append(("¿Cuándo y dónde es %s?" % ev["nombre"],
                  "%s, en %s. %s. Datos comprobados en %s el %s." % (fechas_evento(ev)[0].upper() + fechas_evento(ev)[1:], ev.get("lugar"),
                                                                     ev.get("acceso") or "", re.sub(r"^https://", "", ev["fuente"]).rstrip("/"), fecha_larga(ev["comprobado"]))))
    q.append(("¿Qué recibo si me suscribo?",
              "Los boletines de MOTICIAS, con prioridad para lo que publica esta edición. Te das de baja en cada correo."
              + (" Si además marcas la casilla de %s, tus datos se los entregamos a %s para %s; es opcional y aparte." % (so.get("nombre"), c.get("destinatario"), c.get("finalidad"))
                 if c.get("activa") else "")))
    return q


# ---------- página ----------
CSS = (
    ".mtx-edicion{--n:#0d1b2a;--o:#f26b1d;--g:#5d6b82;--l:#e5e7eb;font-family:inherit}"
    ".mtx-edicion .ed-cab{background:var(--n);color:#fff;border-radius:14px;padding:28px 26px 26px;margin:0 0 26px;position:relative;overflow:hidden}"
    ".mtx-edicion .ed-cab::after{content:'';position:absolute;right:-60px;top:-60px;width:220px;height:220px;border-radius:50%;background:radial-gradient(circle,rgba(242,107,29,.35),rgba(242,107,29,0) 70%)}"
    ".mtx-edicion .ed-marcas{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:0 0 18px}"
    ".mtx-edicion .ed-mot{font:800 20px/1 system-ui,sans-serif;letter-spacing:.06em}.mtx-edicion .ed-mot span{color:var(--o)}"
    ".mtx-edicion .ed-x{font:400 18px/1 system-ui,sans-serif;opacity:.6}"
    ".mtx-edicion a.ed-socio{color:#fff;text-decoration:none}.mtx-edicion .ed-socio img{height:34px;width:auto;display:block}.mtx-edicion .ed-socio b{font:800 20px/1 system-ui,sans-serif;letter-spacing:.04em}"
    ".mtx-edicion .ed-socio img+b{display:none}"
    ".mtx-edicion h2.ed-t{color:#fff;font-size:34px;line-height:1.1;margin:0 0 10px}.mtx-edicion .ed-st{color:#cbd5e1;font-size:17px;line-height:1.45;margin:0;max-width:640px}"
    ".mtx-edicion .ed-resp{font-size:18px;line-height:1.55;margin:0 0 22px}"
    ".mtx-edicion .ed-evento{display:grid;grid-template-columns:auto 1fr auto;gap:18px;align-items:center;border:1px solid var(--l);border-radius:12px;padding:16px 18px;margin:0 0 30px}"
    ".mtx-edicion .ed-dia{background:var(--o);color:#fff;border-radius:10px;padding:10px 14px;text-align:center;font:800 26px/1 system-ui,sans-serif}"
    ".mtx-edicion .ed-dia small{display:block;font:700 11px/1.4 system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase}"
    ".mtx-edicion .ed-evento p{margin:0;font-size:15px;line-height:1.45;color:var(--g)}.mtx-edicion .ed-evento p b{color:var(--n);font-size:17px}"
    ".mtx-edicion .ed-enlaces{display:flex;flex-wrap:wrap;gap:10px;margin:-14px 0 30px}"
    ".mtx-edicion .ed-enlaces a{display:block;border:1px solid var(--l);border-radius:10px;padding:10px 14px;color:var(--n)!important;text-decoration:none;font:700 15px system-ui,sans-serif}"
    ".mtx-edicion .ed-enlaces a small{display:block;font-weight:400;font-size:13px;color:var(--g)}"
    ".mtx-edicion .ed-btn{display:inline-block;background:var(--n);color:#fff!important;border-radius:999px;padding:10px 18px;font:700 14px system-ui,sans-serif;text-decoration:none;white-space:nowrap}"
    ".mtx-edicion h3.ed-h{font:700 12px/1.4 system-ui,sans-serif;letter-spacing:.1em;text-transform:uppercase;color:var(--g);margin:0 0 14px;padding-bottom:8px;border-bottom:2px solid var(--n)}"
    ".mtx-edicion ul.ed-lista{list-style:none;margin:0 0 34px;padding:0;display:grid;gap:20px}"
    ".mtx-edicion ul.ed-lista li{display:grid;grid-template-columns:180px 1fr;gap:16px;align-items:start;padding-bottom:20px;border-bottom:1px solid var(--l)}"
    ".mtx-edicion ul.ed-lista img,.mtx-edicion ul.ed-lista .ed-sf{width:180px;height:118px;object-fit:cover;border-radius:8px;background:#eef0f2}"
    ".mtx-edicion .ed-sf{display:flex;align-items:center;justify-content:center;background:var(--n)!important;color:#fff;font:700 12px system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase;text-decoration:none}"
    ".mtx-edicion .ed-k{font:600 11px/1.4 system-ui,sans-serif;letter-spacing:.06em;text-transform:uppercase;color:#6b7280;margin:0 0 6px}.mtx-edicion .ed-k b{color:#7a1f2b}"
    ".mtx-edicion ul.ed-lista h4{font-size:20px;line-height:1.25;margin:0 0 6px}.mtx-edicion ul.ed-lista h4 a{color:inherit;text-decoration:none}"
    ".mtx-edicion ul.ed-lista p.ed-r{margin:0;color:#374151;font-size:15px;line-height:1.45}"
    ".mtx-edicion .ed-sus{background:#f4f6f9;border-radius:14px;padding:24px;margin:0 0 34px}"
    ".mtx-edicion .ed-sus h3{margin:0 0 6px;font-size:22px}.mtx-edicion .ed-sus>p{margin:0 0 14px;color:var(--g)}"
    ".mtx-edicion .ed-campos{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:0 0 12px}"
    ".mtx-edicion .ed-campos input{width:100%;box-sizing:border-box;padding:11px 12px;border:1px solid #cfd6e0;border-radius:8px;font:15px system-ui,sans-serif;background:#fff}"
    ".mtx-edicion fieldset{border:0;margin:0 0 12px;padding:0}.mtx-edicion legend{font:600 14px system-ui,sans-serif;margin:0 0 6px;padding:0}"
    ".mtx-edicion .ed-ck{display:flex;gap:8px;align-items:flex-start;margin:4px 0;font:14px/1.45 system-ui,sans-serif;cursor:pointer}.mtx-edicion .ed-ck input{margin-top:3px;flex:none}"
    ".mtx-edicion .ed-cesion{border-top:1px solid #dde3ea;padding-top:10px;margin-top:10px}"
    ".mtx-edicion .ed-enviar{background:var(--o);color:#fff;border:0;border-radius:999px;padding:12px 22px;font:700 15px system-ui,sans-serif;cursor:pointer;margin-top:6px}"
    ".mtx-edicion .ed-legal{font-size:12px;line-height:1.5;color:var(--g);margin:10px 0 0}"
    ".mtx-edicion [data-members-success],.mtx-edicion [data-members-error]{display:none;margin:10px 0 0;font-weight:600}"
    ".mtx-edicion form.success [data-members-success]{display:block;color:#11643a}.mtx-edicion form.error [data-members-error]{display:block;color:#a12b2b}"
    ".mtx-edicion details{border-bottom:1px solid var(--l);padding:12px 0}.mtx-edicion summary{font-weight:700;cursor:pointer}.mtx-edicion details p{margin:8px 0 0;color:#374151}"
    ".mtx-edicion .ed-pie{font-size:13px;color:var(--g);margin:26px 0 0}"
    "@media(max-width:640px){.mtx-edicion h2.ed-t{font-size:27px}.mtx-edicion .ed-evento{grid-template-columns:auto 1fr}.mtx-edicion .ed-evento .ed-btn{grid-column:1/-1;text-align:center}"
    ".mtx-edicion ul.ed-lista li{grid-template-columns:1fr}.mtx-edicion ul.ed-lista img,.mtx-edicion ul.ed-lista .ed-sf{width:100%;height:190px}.mtx-edicion .ed-campos{grid-template-columns:1fr}}"
)


def _pieza_html(p):
    img = p.get("gi") or (p.get("img") if str(p.get("img") or "").startswith("https://") else None)
    foto = ('<a href="%s"><img src="%s" alt="%s" loading="lazy" onerror="this.style.visibility=\'hidden\'"></a>' % (E(p["url"]), E(img), E(p.get("alt") or ""))) if img else \
        '<a class="ed-sf" href="%s" aria-hidden="true" tabindex="-1">MOTICIAS</a>' % E(p["url"])
    return ('<li>%s<div><p class="ed-k"><b>%s</b> · %s</p><h4><a href="%s">%s</a></h4>%s</div></li>'
            % (foto, E(p.get("mc") or ""), E(corta(p.get("d"))), E(p["url"]), E(p.get("t")), ('<p class="ed-r">%s</p>' % E(p["r"])) if p.get("r") else ""))


def formulario(e):
    """Suscripción con el mecanismo propio de Ghost (data-members-form): Ghost manda el enlace de confirmación y, al confirmar,
    el suscriptor queda con sus etiquetas: origen:<slug>, interes:<slug>-<clave> y, solo si marcó la casilla, cesion:<slug>.
    El script del sitio guarda además la prueba del consentimiento (texto y versión) en la base privada."""
    s, so, c = e["slug"], e.get("socio") or {}, e.get("cesion") or {}
    ints = "".join('<label class="ed-ck"><input type="checkbox" class="ed-int" value="%s"> %s</label>' % (E(ETQ_INTERES % (s, k)), E(t)) for k, t in e.get("intereses") or [])
    ces = ""
    if c.get("activa"):
        ces = ('<div class="ed-cesion"><label class="ed-ck"><input type="checkbox" class="ed-ces" value="%s"> '
               '<span>Además, quiero que MOTICIAS entregue mi nombre, empresa, correo e intereses a %s para %s. <em>Opcional.</em></span></label></div>'
               % (E(ETQ_CESION % s), E(c["destinatario"]), E(c["finalidad"])))
    return (
        '<section class="ed-sus" id="suscribete"><h3>Recibe %s</h3><p>Gratis. Las noticias de esta edición en los boletines de MOTICIAS. Te das de baja en cada correo.</p>'
        '<form class="mtx-ed-form" data-members-form="signup" data-edicion="%s" data-version="%s">'
        '<input type="hidden" data-members-label value="%s">'
        '<div class="ed-campos"><input data-members-name type="text" autocomplete="name" placeholder="Nombre" aria-label="Nombre">'
        '<input data-members-email type="email" required autocomplete="email" placeholder="Correo electrónico *" aria-label="Correo electrónico">'
        '<input class="ed-empresa" type="text" autocomplete="organization" placeholder="Empresa (opcional)" aria-label="Empresa" style="grid-column:1/-1"></div>'
        '%s%s'
        '<button class="ed-enviar" type="submit">Suscribirme</button>'
        '<p data-members-success>Revisa tu correo: te hemos mandado un enlace para confirmar.</p><p data-members-error>No se ha podido enviar. Prueba otra vez en un momento.</p>'
        '<p class="ed-legal">Al suscribirte, Avionline S.L., editora de MOTICIAS, trata tu correo y lo que marques para mandarte los boletines y saber qué te interesa. '
        'No cedemos tus datos a nadie salvo que marques la casilla de la cesión. Puedes acceder, corregir o borrar tus datos escribiendo a privacidad@moticias.com. '
        '<a href="%s/privacidad/">Política de privacidad</a>.</p></form></section>'
        % (E(e["titulo"]), E(s), E(c.get("version") or ""), E(ETQ_ORIGEN % s),
           ('<fieldset><legend>¿Qué te interesa? <small>(opcional)</small></legend>%s</fieldset>' % ints) if ints else "", ces, BASE))


def _ld(obj):
    return '<script type="application/ld+json">%s</script>' % json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def construir(e, piezas, hoy=None):
    """La página completa como diccionario de Ghost (title, slug, html, metadatos)."""
    s, so, ev = e["slug"], e.get("socio") or {}, e.get("evento") or {}
    lista = piezas_de(e, piezas)
    fa = fase(e, hoy)
    url = "%s/%s/" % (BASE, s)
    logo = ('<img src="%s" alt="%s" onerror="this.remove()">' % (E(so["logo"]), E(so["nombre"]))) if so.get("logo") else ""
    cab = ('<header class="ed-cab"><div class="ed-marcas"><span class="ed-mot" translate="no">MO<span>TICIAS</span></span><span class="ed-x">×</span>'
           '<a class="ed-socio" href="%s" rel="noopener" target="_blank">%s<b translate="no">%s</b></a></div>'
           '<h2 class="ed-t">%s</h2><p class="ed-st">%s</p></header>' % (E(so["web"]), logo, E(so["nombre"].upper()), E(e["titulo"]), E(e.get("subtitulo") or "")))
    evh = ""
    if ev:
        a = _fecha(ev["inicio"])
        dia = "%d%s" % (a.day, "–%d" % _fecha(ev["fin"]).day if ev.get("fin") and ev["fin"] != ev["inicio"] else "")
        txt = {"antes": "Inscripción gratuita", "durante": "Hoy en %s" % ev.get("ciudad", ""), "despues": "Ver la feria"}.get(fa, "Ver la feria")
        evh = ('<aside class="ed-evento"><div class="ed-dia">%s<small>%s %d</small></div><p><b>%s</b><br>%s · %s<br>%s</p>'
               '<a class="ed-btn" href="%s" rel="noopener" target="_blank">%s →</a></aside>'
               % (E(dia), E(MES_C[a.month - 1]), a.year, E(ev["nombre"]), E(fechas_evento(ev)), E(ev.get("lugar")), E(ev.get("lema") or ""),
                  E(ev.get("inscripcion") if fa == "antes" and ev.get("inscripcion") else ev["fuente"]), E(txt)))
    enl = [x for x in (e.get("enlaces") or []) if x.get("texto") and x.get("url")]
    enlh = ('<nav class="ed-enlaces">%s</nav>' % "".join(
        '<a href="%s">%s%s</a>' % (E(x["url"]), E(x["texto"]), ('<small>%s</small>' % E(x["nota"])) if x.get("nota") else "") for x in enl)) if enl else ""
    noticias = ('<h3 class="ed-h">Las noticias</h3><ul class="ed-lista">%s</ul>' % "".join(_pieza_html(p) for p in lista)) if lista else \
        '<h3 class="ed-h">Las noticias</h3><p>Las primeras piezas de esta edición se publican en la edición diaria de MOTICIAS de mañana.</p>'
    faq = preguntas(e, hoy)
    faqh = '<h3 class="ed-h">Preguntas</h3>' + "".join("<details><summary>%s</summary><p>%s</p></details>" % (E(a), E(b)) for a, b in faq)
    pie = ('<p class="ed-pie">Edición especial de MOTICIAS con %s (marca compartida). La redacción de MOTICIAS es independiente: %s no elige ni revisa las noticias. '
           'MOTICIAS pertenece a Avionline S.L.; su editor jefe es cofundador de Movenbus, operador del sector, y MOTICIAS no cubre las operaciones propias de Movenbus.</p>'
           % (E(so["nombre"]), E(so["nombre"])))
    datos = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": e["nombre"], "url": url, "description": respuesta(e, len(lista), hoy),
              "inLanguage": "es-ES", "isPartOf": {"@type": "WebSite", "name": "MOTICIAS", "url": BASE + "/"},
              "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": p["url"], "name": p.get("t")} for i, p in enumerate(lista[:20])]}},
             {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in faq]}]
    if ev:
        datos.append({"@context": "https://schema.org", "@type": "Event", "name": ev["nombre"], "startDate": ev["inicio"], "endDate": ev.get("fin") or ev["inicio"],
                      "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode", "eventStatus": "https://schema.org/EventScheduled",
                      "location": {"@type": "Place", "name": ev.get("ciudad"), "address": ev.get("lugar")}, "url": ev["fuente"],
                      "organizer": {"@type": "Organization", "name": so.get("organizadores") or so["nombre"], "url": so["web"]}})
    hu = huella(e, lista, hoy)
    cuerpo = ('<div class="mtx-edicion" data-edicion="%s" data-huella="%s"><style>%s</style>%s<p class="ed-resp">%s</p>%s%s%s%s%s%s</div>%s'
              % (E(s), hu, CSS, cab, E(respuesta(e, len(lista), hoy)), evh, enlh, noticias, formulario(e), faqh, pie, "".join(_ld(x) for x in datos)))
    return {"title": e["nombre"], "slug": s, "html": cuerpo, "custom_excerpt": respuesta(e, len(lista), hoy)[:300],
            "meta_title": "%s · noticias del autobús y el autocar" % e["nombre"] if "autobus" in ((e.get("filtro") or {}).get("modos") or []) else e["nombre"],
            "meta_description": (e.get("subtitulo") or respuesta(e, len(lista), hoy))[:155], "tags": [{"name": "#edicion-especial"}], "_huella": hu}


def huella(e, lista, hoy=None):
    """Cambia si cambia la edición, sus piezas o la fase del evento: así el cron solo republica cuando hace falta."""
    h = hashlib.sha1()
    h.update(json.dumps(e, sort_keys=True, ensure_ascii=False).encode())
    h.update(("|".join("%s:%s" % (p.get("id"), p.get("d")) for p in lista)).encode())
    h.update(fase(e, hoy).encode())
    return h.hexdigest()[:16]


# ---------- Ghost ----------
def _upsert_pagina(obj, base_url, admin_key):
    import ghost_publish as G
    tok, b = G.ghost_token(admin_key), G.admin_base(base_url.rstrip("/"))
    st, f = G.api("GET", "%s/ghost/api/admin/pages/slug/%s/?fields=id,updated_at" % (b, obj["slug"]), tok)
    p = {k: x for k, x in obj.items() if not k.startswith("_")}
    p["status"] = "published"
    if st == 200 and f.get("pages"):
        p["updated_at"] = f["pages"][0]["updated_at"]
        return G.api("PUT", "%s/ghost/api/admin/pages/%s/?source=html" % (b, f["pages"][0]["id"]), tok, {"pages": [p]})
    return G.api("POST", "%s/ghost/api/admin/pages/?source=html" % b, tok, {"pages": [p]})


def _html_en_ghost(slug, base_url, admin_key):
    import ghost_publish as G
    tok, b = G.ghost_token(admin_key), G.admin_base(base_url.rstrip("/"))
    st, r = G.api("GET", "%s/ghost/api/admin/pages/slug/%s/?formats=html&fields=id,html" % (b, slug), tok)
    return ((r or {}).get("pages") or [{}])[0].get("html", "") if st == 200 else ""


def al_dia(base_url, admin_key, v=None, hoy=None, piezas=None, forzar=False):
    """Publica o rehace en Ghost las páginas de las ediciones activas cuya huella cambió. Nunca borra: una edición que se
    desactiva deja su página como está (se retira a mano en Ghost pasándola a borrador, si alguien lo decide)."""
    v = v or vertical()
    piezas = piezas if piezas is not None else indice_piezas()
    out = {}
    for e in ediciones(v):
        if not e.get("activa"):
            continue
        pag = construir(e, piezas, hoy)
        if not forzar and ('data-huella="%s"' % pag["_huella"]) in _html_en_ghost(e["slug"], base_url, admin_key):
            out[e["slug"]] = {"ok": True, "al_dia": True}
            continue
        st, r = _upsert_pagina(pag, base_url, admin_key)
        out[e["slug"]] = {"ok": st in (200, 201), "estado": st, "error": None if st in (200, 201) else str(r)[:300]}
    return out


# ---------- consentimientos y exportación ----------
def alta_valida(v, d):
    """Comprueba lo que manda el formulario de una edición (m.js) antes de guardarlo. Devuelve (fila, None) o (None, error)."""
    e = edicion(v, str(d.get("edicion") or ""))
    if not e or not e.get("activa"):
        return None, "edición no encontrada"
    email = " ".join(str(d.get("email") or "").split()).lower()[:200]
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return None, "el correo no es válido"
    claves = {k for k, _ in e.get("intereses") or []}
    ints = sorted({str(x) for x in (d.get("intereses") or []) if str(x) in claves})
    c = e.get("cesion") or {}
    cesion = bool(d.get("cesion")) and bool(c.get("activa"))
    if d.get("cesion") and not c.get("activa"):
        return None, "esta edición no cede datos"
    if cesion and str(d.get("version") or "") != str(c.get("version")):
        return None, "el texto del consentimiento ha cambiado: recarga la página"
    return {"edicion": e["slug"], "email": email, "nombre": " ".join(str(d.get("nombre") or "").split())[:120] or None,
            "empresa": " ".join(str(d.get("empresa") or "").split())[:160] or None, "intereses": ints, "cesion": cesion,
            "destinatario": c.get("destinatario") if cesion else None, "finalidad": c.get("finalidad") if cesion else None,
            "texto_version": c.get("version") if cesion else None, "pagina": str(d.get("pagina") or "")[:200] or None}, None


def csv_cesion(filas, intereses_nombres=None):
    """CSV para el socio (separador «;», UTF-8 con BOM para que Excel lo abra bien). Solo filas con cesión y suscripción confirmada."""
    import csv, io
    nombres = dict(intereses_nombres or [])
    b = io.StringIO()
    w = csv.writer(b, delimiter=";", lineterminator="\r\n")
    w.writerow(["Nombre", "Empresa", "Correo", "Intereses", "Fecha del consentimiento", "Versión del texto", "Finalidad"])
    for f in filas:
        w.writerow([f.get("nombre") or "", f.get("empresa") or "", f["email"], ", ".join(nombres.get(i, i) for i in f.get("intereses") or []),
                    str(f.get("creado_at") or "")[:16].replace("T", " "), f.get("texto_version") or "", f.get("finalidad") or ""])
    return "﻿" + b.getvalue()


def main():
    ap = argparse.ArgumentParser(description="Ediciones especiales co-branded de MOTICIAS")
    ap.add_argument("orden", choices=["validar", "piezas", "html", "publicar"])
    ap.add_argument("slug", nargs="?")
    ap.add_argument("--hoy")
    a = ap.parse_args()
    v = vertical()
    err = validar(v)
    if a.orden == "validar" or err:
        print("\n".join(err) or "OK: %d ediciones" % len(ediciones(v)))
        sys.exit(1 if err else 0)
    if a.orden == "publicar":
        url, key = os.environ.get("GHOST_URL"), os.environ.get("GHOST_ADMIN_KEY")
        if not url or not key:
            sys.exit("Faltan GHOST_URL y GHOST_ADMIN_KEY")
        print(json.dumps(al_dia(url, key, v, a.hoy, forzar=True), ensure_ascii=False, indent=1))
        return
    e = edicion(v, a.slug)
    if not e:
        sys.exit("No existe la edición %r" % a.slug)
    piezas = indice_piezas()
    if a.orden == "piezas":
        for p in piezas_de(e, piezas):
            print(p["d"], p["t"])
        return
    print(construir(e, piezas, a.hoy)["html"])


if __name__ == "__main__":
    main()
