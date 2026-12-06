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
        if e.get("foto_portada") and not str(e["foto_portada"]).startswith("https://"):
            err.append("%s: foto_portada tiene que ser https" % s)
        if not isinstance((e.get("filtro") or {}).get("primero") or [], list):
            err.append("%s: filtro.primero tiene que ser una lista de territorios" % s)
        if e.get("color") and not COLOR_OK.match(str(e["color"])):
            err.append("%s: el color tiene que ser #rrggbb" % s)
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
COLOR_OK = re.compile(r"^#[0-9a-fA-F]{6}$")
ACENTO = "#f26b1d"   # naranja de MOTICIAS; cada edición puede traer el suyo («color»)

CSS = (
    ".mtx-edicion{--n:#0d1b2a;--o:#f26b1d;--g:#5d6b82;--l:#e5e7eb;--f:#f4f6f9;font-family:inherit;color:#111827}"
    ".mtx-edicion *{box-sizing:border-box}.mtx-edicion a{color:inherit}"
    ".mtx-edicion .ed-sans{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif}"
    # portada
    ".mtx-edicion .ed-hero{position:relative;border-radius:18px;overflow:hidden;background:var(--n);color:#fff;min-height:520px;display:flex;flex-direction:column;justify-content:space-between;margin:0 0 22px}"
    ".mtx-edicion .ed-hero>img.ed-fondo{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;margin:0;max-width:none;z-index:0}"
    ".mtx-edicion .ed-hero::before{content:'';position:absolute;inset:0;z-index:1;background:linear-gradient(90deg,rgba(13,27,42,.94) 0%,rgba(13,27,42,.78) 42%,rgba(13,27,42,.25) 80%,rgba(13,27,42,.1) 100%),linear-gradient(180deg,rgba(13,27,42,.55) 0%,rgba(13,27,42,0) 30%,rgba(13,27,42,0) 60%,rgba(13,27,42,.85) 100%)}"
    ".mtx-edicion .ed-hero::after{content:'';position:absolute;z-index:1;right:-90px;top:-90px;width:300px;height:300px;border-radius:50%;background:radial-gradient(circle,var(--o),transparent 70%);opacity:.35}"
    ".mtx-edicion .ed-hero>*:not(img){position:relative;z-index:2}"
    ".mtx-edicion .ed-arriba{padding:26px 28px 0}"
    ".mtx-edicion .ed-marcas{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:0 0 22px}"
    ".mtx-edicion .ed-mot{font:800 22px/1 system-ui,sans-serif;letter-spacing:.06em}.mtx-edicion .ed-mot span{color:#f26b1d}"
    ".mtx-edicion .ed-x{font:300 22px/1 system-ui,sans-serif;opacity:.7}"
    ".mtx-edicion a.ed-socio{color:#fff;text-decoration:none}.mtx-edicion .ed-socio img{height:38px;width:auto;display:block;margin:0}.mtx-edicion .ed-socio b{font:800 22px/1 system-ui,sans-serif;letter-spacing:.04em}"
    ".mtx-edicion .ed-socio img+b{display:none}"
    ".mtx-edicion .ed-sello{display:inline-block;background:var(--o);color:#fff;font:800 11px/1 system-ui,sans-serif;letter-spacing:.14em;text-transform:uppercase;padding:7px 10px;border-radius:4px;margin:0 0 14px}"
    ".mtx-edicion h2.ed-t{color:#fff;font-size:clamp(34px,6vw,58px);line-height:1.02;letter-spacing:-.01em;margin:0 0 12px;max-width:760px;text-shadow:0 2px 18px rgba(0,0,0,.35)}"
    ".mtx-edicion .ed-st{color:#e2e8f0;font-size:18px;line-height:1.45;margin:0 0 18px;max-width:620px}"
    ".mtx-edicion .ed-chips{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0}"
    ".mtx-edicion .ed-chip{font:600 13px/1 system-ui,sans-serif;border:1px solid rgba(255,255,255,.35);border-radius:999px;padding:9px 13px;color:#fff;text-decoration:none;background:rgba(13,27,42,.35);backdrop-filter:blur(4px)}"
    ".mtx-edicion .ed-chip b{font-size:16px;color:var(--od);margin-right:4px}"
    ".mtx-edicion a.ed-chip-cta{background:#fff;color:var(--n)!important;border-color:#fff;font-weight:800}"
    ".mtx-edicion a.ed-abre{display:block;margin:26px 18px 18px;padding:18px 20px;border-radius:12px;background:rgba(255,255,255,.96);color:var(--n)!important;text-decoration:none;max-width:720px;border-left:6px solid var(--o)}"
    ".mtx-edicion .ed-abre small{display:block;font:700 11px/1.4 system-ui,sans-serif;letter-spacing:.1em;text-transform:uppercase;color:var(--g);margin:0 0 6px}"
    ".mtx-edicion .ed-abre strong{display:block;font-size:clamp(20px,2.6vw,26px);line-height:1.2;margin:0 0 6px}"
    ".mtx-edicion .ed-abre span{display:block;font-size:15px;line-height:1.45;color:#374151}"
    ".mtx-edicion .ed-resp{font-size:19px;line-height:1.55;margin:0 0 26px;padding:0 0 0 16px;border-left:4px solid var(--o)}"
    # destacadas + ficha del evento
    ".mtx-edicion .ed-top{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:22px;margin:0 0 34px}"
    ".mtx-edicion .ed-card{display:flex;flex-direction:column;text-decoration:none;color:inherit}"
    ".mtx-edicion .ed-card .ed-img{position:relative;border-radius:12px;overflow:hidden;aspect-ratio:16/10;background:var(--n);margin:0 0 12px}"
    ".mtx-edicion .ed-card .ed-img img{position:absolute;inset:0;z-index:1;width:100%;height:100%;object-fit:cover;display:block;margin:0;max-width:none;transition:transform .4s}"
    ".mtx-edicion a.ed-card:hover .ed-img img{transform:scale(1.04)}"
    ".mtx-edicion .ed-card .ed-img .ed-mk{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font:800 18px system-ui,sans-serif;letter-spacing:.1em;color:#fff}"
    ".mtx-edicion .ed-card .ed-img .ed-mk span{color:#f26b1d}"
    # ilustración propia (pieza sin foto): fondo del medio, pictograma, modo y cifra del titular
    ".mtx-edicion .ed-ilu{position:absolute;inset:0;background:radial-gradient(circle at 1px 1px,rgba(255,255,255,.09) 1px,transparent 0) 0 0/14px 14px,linear-gradient(135deg,var(--c1),var(--c2));color:#fff;overflow:hidden}"
    ".mtx-edicion .ed-ilu::after{content:'';position:absolute;left:16px;bottom:14px;width:34px;height:4px;border-radius:2px;background:#f26b1d}"
    ".mtx-edicion .ed-ilu svg{position:absolute;right:-4%;bottom:-12%;width:58%;height:auto;fill:none;stroke:#fff;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round;opacity:.42}"
    ".mtx-edicion .ed-ilu-k{position:absolute;left:16px;top:14px;right:16px;max-width:70%;font:800 11px/1.3 system-ui,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:#ffb27d}"
    ".mtx-edicion .ed-ilu-n{position:absolute;left:16px;bottom:26px;right:26%;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font:800 clamp(20px,3.2vw,30px)/1.05 system-ui,sans-serif;letter-spacing:-.01em;color:#fff}"
    ".mtx-edicion .ed-ilu-t{font-size:clamp(16px,2.2vw,21px);line-height:1.15;letter-spacing:0}"
    ".mtx-edicion .ed-ilu-m{position:absolute;right:12px;bottom:12px;font:800 10px/1 system-ui,sans-serif;letter-spacing:.12em;color:rgba(255,255,255,.55)}.mtx-edicion .ed-ilu-m i{font-style:normal;color:rgba(242,107,29,.8)}"
    ".mtx-edicion .ed-k{font:700 11px/1.4 system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:var(--g);margin:0 0 6px}.mtx-edicion .ed-k b{color:var(--o)}"
    ".mtx-edicion .ed-card h4{font-size:19px;line-height:1.25;margin:0 0 6px}"
    ".mtx-edicion .ed-top .ed-card h4{font-size:23px}"
    ".mtx-edicion .ed-card p.ed-r{margin:0;color:#374151;font-size:15px;line-height:1.45;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}"
    ".mtx-edicion .ed-top .ed-card p.ed-r{-webkit-line-clamp:5}"
    ".mtx-edicion .ed-lado{display:flex;flex-direction:column;gap:12px}"
    ".mtx-edicion .ed-evento{background:var(--o);color:#fff;border-radius:14px;padding:20px;display:flex;flex-direction:column;gap:10px}"
    ".mtx-edicion .ed-evento .ed-dia{font:800 44px/1 system-ui,sans-serif;letter-spacing:-.02em}.mtx-edicion .ed-evento .ed-dia small{display:block;font:700 12px/1.6 system-ui,sans-serif;letter-spacing:.12em;text-transform:uppercase;opacity:.9}"
    ".mtx-edicion .ed-evento p{margin:0;font-size:15px;line-height:1.45}.mtx-edicion .ed-evento p b{font-size:19px;display:block}"
    ".mtx-edicion .ed-btn{display:inline-block;background:var(--n);color:#fff!important;border-radius:999px;padding:11px 18px;font:700 14px system-ui,sans-serif;text-decoration:none;text-align:center}"
    ".mtx-edicion .ed-enlaces a{display:block;border:1px solid var(--l);border-radius:12px;padding:12px 14px;color:var(--n)!important;text-decoration:none;font:700 15px system-ui,sans-serif;background:#fff}"
    ".mtx-edicion .ed-enlaces{display:flex;flex-direction:column;gap:10px}.mtx-edicion .ed-enlaces a small{display:block;font-weight:400;font-size:13px;color:var(--g)}"
    ".mtx-edicion .ed-enlaces a.ed-sus-cta{background:var(--n);color:#fff!important;border-color:var(--n)}.mtx-edicion .ed-enlaces a.ed-sus-cta small{color:#cbd5e1}"
    # infografía
    ".mtx-edicion .ed-info{background:var(--n);color:#fff;border-radius:18px;padding:26px 24px 18px;margin:0 0 36px;position:relative;overflow:hidden}"
    ".mtx-edicion .ed-info::after{content:'';position:absolute;left:-80px;bottom:-120px;width:280px;height:280px;border-radius:50%;background:radial-gradient(circle,var(--o),transparent 70%);opacity:.18}"
    ".mtx-edicion .ed-info>*{position:relative;z-index:1}"
    ".mtx-edicion .ed-info .ed-k{color:var(--od)}"
    ".mtx-edicion .ed-info h3{color:#fff;font-size:26px;line-height:1.15;margin:0 0 18px}"
    ".mtx-edicion .ed-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:0 0 22px}"
    ".mtx-edicion .ed-kpi{background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.12);border-radius:12px;padding:14px 16px}"
    ".mtx-edicion .ed-kpi b{display:block;font:800 44px/1 system-ui,sans-serif;color:#fff;letter-spacing:-.02em}"
    ".mtx-edicion .ed-kpi span{display:block;font:500 13px/1.35 system-ui,sans-serif;color:#cbd5e1;margin-top:6px}"
    ".mtx-edicion .ed-kpi.ed-kpi-o b{color:var(--od)}"
    ".mtx-edicion .ed-graf{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:22px;margin:0 0 16px}"
    ".mtx-edicion .ed-graf h5{font:700 12px/1.4 system-ui,sans-serif;letter-spacing:.1em;text-transform:uppercase;color:#cbd5e1;margin:0 0 10px}"
    ".mtx-edicion .ed-barra{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 10px;align-items:center;margin:0 0 9px;font:500 14px/1.3 system-ui,sans-serif}"
    ".mtx-edicion .ed-barra i{grid-column:1/-1;display:block;height:8px;border-radius:99px;background:rgba(255,255,255,.1);overflow:hidden}"
    ".mtx-edicion .ed-barra i s{display:block;height:100%;border-radius:99px;background:var(--od);text-decoration:none}"
    ".mtx-edicion .ed-barra em{font-style:normal;font-weight:800;color:#fff}"
    ".mtx-edicion .ed-semanas{display:flex;align-items:flex-end;gap:6px;height:110px;padding:0 0 4px;border-bottom:1px solid rgba(255,255,255,.2)}"
    ".mtx-edicion .ed-semanas div{flex:1;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;height:100%;font:700 11px system-ui,sans-serif;color:#fff}"
    ".mtx-edicion .ed-semanas s{display:block;width:100%;background:var(--od);border-radius:4px 4px 0 0;min-height:2px;text-decoration:none;margin-top:3px}"
    ".mtx-edicion .ed-semanas-x{display:flex;gap:6px;font:500 10px/1.6 system-ui,sans-serif;color:#94a3b8}.mtx-edicion .ed-semanas-x span{flex:1;text-align:center}"
    ".mtx-edicion .ed-copy{font:400 11px/1.5 system-ui,sans-serif;color:#94a3b8;margin:14px 0 0;padding-top:10px;border-top:1px solid rgba(255,255,255,.12)}"
    # rejilla
    ".mtx-edicion h3.ed-h{font:800 13px/1.4 system-ui,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--n);margin:0 0 16px;padding-bottom:8px;border-bottom:3px solid var(--n);display:flex;justify-content:space-between}"
    ".mtx-edicion h3.ed-h span{color:var(--o)}"
    ".mtx-edicion .ed-rejilla{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:26px 22px;margin:0 0 38px}"
    # suscripción
    ".mtx-edicion .ed-sus{background:linear-gradient(135deg,var(--n) 0%,#1b2d45 100%);color:#fff;border-radius:18px;padding:28px 24px;margin:0 0 34px;border-top:6px solid var(--o)}"
    ".mtx-edicion .ed-sus h3{margin:0 0 6px;font-size:28px;color:#fff}.mtx-edicion .ed-sus>p{margin:0 0 16px;color:#cbd5e1}"
    ".mtx-edicion .ed-campos{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:0 0 12px}"
    ".mtx-edicion .ed-campos input{width:100%;padding:12px 13px;border:1px solid transparent;border-radius:10px;font:15px system-ui,sans-serif;background:#fff;color:#111827}"
    ".mtx-edicion fieldset{border:0;margin:0 0 12px;padding:0}.mtx-edicion legend{font:600 14px system-ui,sans-serif;margin:0 0 6px;padding:0;color:#fff}"
    ".mtx-edicion .ed-ck{display:flex;gap:8px;align-items:flex-start;margin:5px 0;font:14px/1.45 system-ui,sans-serif;cursor:pointer;color:#e2e8f0}.mtx-edicion .ed-ck input{margin-top:3px;flex:none;accent-color:var(--o)}"
    ".mtx-edicion .ed-cesion{border-top:1px solid rgba(255,255,255,.2);padding-top:10px;margin-top:10px}"
    ".mtx-edicion .ed-enviar{background:var(--o);color:#fff;border:0;border-radius:999px;padding:13px 26px;font:800 15px system-ui,sans-serif;cursor:pointer;margin-top:6px}"
    ".mtx-edicion .ed-legal{font-size:12px;line-height:1.5;color:#94a3b8;margin:12px 0 0}.mtx-edicion .ed-legal a{color:#cbd5e1}"
    ".mtx-edicion [data-members-success],.mtx-edicion [data-members-error]{display:none;margin:10px 0 0;font-weight:600}"
    ".mtx-edicion form.success [data-members-success]{display:block;color:#86efac}.mtx-edicion form.error [data-members-error]{display:block;color:#fca5a5}"
    ".mtx-edicion details{border-bottom:1px solid var(--l);padding:13px 0}.mtx-edicion summary{font-weight:700;cursor:pointer}.mtx-edicion details p{margin:8px 0 0;color:#374151}"
    ".mtx-edicion .ed-pie{font-size:13px;color:var(--g);margin:26px 0 0}"
    "@media(max-width:640px){.mtx-edicion .ed-hero{min-height:560px;border-radius:14px}.mtx-edicion .ed-hero::before{background:linear-gradient(180deg,rgba(13,27,42,.9) 0%,rgba(13,27,42,.7) 50%,rgba(13,27,42,.9) 100%)}"
    ".mtx-edicion .ed-rejilla{grid-template-columns:1fr 1fr;gap:20px 14px}.mtx-edicion .ed-rejilla .ed-card h4{font-size:16px}.mtx-edicion .ed-rejilla .ed-card p.ed-r{display:none}"
    ".mtx-edicion .ed-arriba{padding:20px 18px 0}.mtx-edicion a.ed-abre{margin:20px 10px 10px;padding:14px 16px}"
    ".mtx-edicion .ed-socio img{height:30px}.mtx-edicion .ed-mot{font-size:19px}.mtx-edicion .ed-st{font-size:16px}.mtx-edicion .ed-campos{grid-template-columns:1fr}"
    ".mtx-edicion .ed-ilu-k{left:12px;top:11px;font-size:9.5px}.mtx-edicion .ed-ilu-n{left:12px;bottom:22px;font-size:19px}.mtx-edicion .ed-ilu-t{font-size:14px}"
    ".mtx-edicion .ed-ilu::after{left:12px;bottom:11px;width:26px;height:3px}.mtx-edicion .ed-ilu-m{display:none}"
    ".mtx-edicion .ed-kpi b{font-size:36px}.mtx-edicion .ed-info{padding:22px 16px 14px}.mtx-edicion .ed-resp{font-size:17px}}"
)

# Oculta la cabecera que pinta el tema (título y entradilla de la página): la portada de la edición ya lleva la suya.
# En CSS para el tema de hoy (.article-head) y, por si cambia, un guion que esconde el bloque del <h1> con el mismo título.
CSS_CABECERA = "<style>.article-head,.article-hero,.page-head,.gh-article-header,.post-full-header{display:none!important}</style>"
JS_CABECERA = ("<script>(function(){var s=document.currentScript,r=s&&s.closest('.mtx-edicion');if(!r)return;var t=(r.getAttribute('data-titulo')||'').trim();"
               "[].forEach.call(document.querySelectorAll('h1'),function(h){if(r.contains(h)||h.textContent.trim()!==t)return;var c=h;"
               "while(c.parentElement&&!c.parentElement.contains(r)&&c.parentElement!==document.body)c=c.parentElement;"
               "if(c.querySelector('nav'))return;var x=c;while(x&&!x.contains(r)){if(!x.querySelector('nav'))x.style.display='none';x=x.nextElementSibling}});})();</script>")


_FOTOS = None


def _fotos():
    """Foto de portal/img → su URL en Ghost (ghost-urls.json, del disco o del repositorio). En Vercel el gestor no lleva
    `portal/` y el índice llegaba sin `gi`: todas las tarjetas salían con la caja «MOTICIAS» (6-12-2026)."""
    global _FOTOS
    if _FOTOS is None:
        try:
            import ghost_publish as GP
            _FOTOS = GP.urls_fotos()
        except Exception:  # noqa: BLE001  (sin lista, la ilustración propia)
            _FOTOS = {}
    return _FOTOS


def _estandar(u):
    try:
        import ghost_publish as GP
        return GP.miniatura_estandar(u)
    except Exception:  # noqa: BLE001
        return u


def _img(p):
    if p.get("gi"):
        return _estandar(p["gi"])
    s = str(p.get("img") or "")
    if s.startswith("https://"):
        return _estandar(s)
    if s.startswith("img/"):
        return _fotos().get(s[4:])
    if s.startswith("/_blob/"):
        return _fotos().get("b-%s.jpg" % s[7:])
    return None


def _marca_vacia():
    return '<span class="ed-mk" aria-hidden="true">MO<span>TICIAS</span></span>'


# Ilustración propia para la pieza sin foto (o con una foto ya usada en la página: nunca la misma foto dos veces).
# Mismo estilo siempre: fondo del medio, pictograma de línea, el modo arriba y, si el titular la trae, su cifra.
PICTO = {
    "bus": '<rect x="9" y="12" width="46" height="36" rx="7"/><rect x="14" y="18" width="36" height="13" rx="2"/><path d="M14 40h6M44 40h6"/><circle cx="20" cy="51" r="4"/><circle cx="44" cy="51" r="4"/>',
    "tren": '<rect x="16" y="6" width="32" height="42" rx="11"/><rect x="21" y="13" width="22" height="13" rx="2"/><circle cx="24" cy="37" r="2.5"/><circle cx="40" cy="37" r="2.5"/><path d="M20 48l-7 11M44 48l7 11M17 55h30"/>',
    "tranvia": '<path d="M12 5h40M26 14l6-9 6 9"/><rect x="11" y="14" width="42" height="32" rx="8"/><path d="M11 30h42M25 14v16M39 14v16"/><circle cx="21" cy="51" r="4"/><circle cx="43" cy="51" r="4"/>',
    "camion": '<rect x="5" y="16" width="34" height="28" rx="2"/><path d="M39 25h11l8 10v9H39z"/><circle cx="15" cy="49" r="5"/><circle cx="48" cy="49" r="5"/>',
    "carretera": '<path d="M24 6L10 58M40 6l14 52M32 10v7M32 25v8M32 41v10"/>',
    "barco": '<path d="M7 38h50l-8 13H15z"/><rect x="20" y="25" width="20" height="13"/><rect x="33" y="14" width="6" height="11"/><path d="M5 58c5-3 9-3 14 0s9 3 14 0 9-3 14 0 9 3 14 0"/>',
    "avion": '<path d="M32 5c3 0 4 4 4 8v12l20 12v5l-20-6v13l7 5v4l-11-3-11 3v-4l7-5V36L8 42v-5l20-12V13c0-4 1-8 4-8z"/>',
    "dron": '<rect x="24" y="26" width="16" height="12" rx="3"/><path d="M24 28L13 17M40 28l11-11M24 36L13 47M40 36l11 11"/><circle cx="12" cy="16" r="6"/><circle cx="52" cy="16" r="6"/><circle cx="12" cy="48" r="6"/><circle cx="52" cy="48" r="6"/>',
    "red": '<circle cx="14" cy="16" r="5"/><circle cx="50" cy="14" r="5"/><circle cx="32" cy="34" r="6"/><circle cx="12" cy="50" r="5"/><circle cx="52" cy="50" r="5"/><path d="M18 19l10 11M46 18L36 30M28 38l-12 9M36 38l12 9"/>',
}
MODO_PICTO = {"tren-viajeros": "tren", "tren-mercancias": "tren", "autobus": "bus", "transporte-demanda": "bus", "metro-tranvia": "tranvia",
              "carretera": "carretera", "taxi-vtc": "carretera", "bici-movilidad-personal": "carretera", "mercancias-carretera": "camion",
              "pasaje-ferris": "barco", "puertos": "barco", "carga-maritima": "barco", "aerolineas": "avion", "aeropuertos": "avion",
              "carga-aerea": "avion", "drones": "dron", "lanzadores-satelites": "avion"}
MEDIO_PICTO = {"tierra": "tren", "mar": "barco", "aire": "avion", "logistica": "camion"}
FONDO_MEDIO = {"tierra": ("#12344d", "#0d1b2a"), "mar": ("#0f4c5c", "#0b2530"), "aire": ("#24386b", "#111a33"),
               "logistica": ("#3a3326", "#17140f"), "espacio": ("#2c2350", "#120e22")}
FONDO_OTRO = ("#2b3442", "#121821")
CIFRA_TITULAR = re.compile(r"(?<![\w.,])(\d{1,3}(?:\.\d{3})*(?:,\d+)?|\d+(?:,\d+)?)\s*(%|millones|millón|euros|kilómetros|km|rutas|trenes|autobuses|"
                           r"buques|vuelos|plazas|pasajeros|viajeros|toneladas|estaciones|paradas|años|meses|días)\b", re.I)
_NOMBRES_MODO = None


def _nombre_modo(m):
    global _NOMBRES_MODO
    if _NOMBRES_MODO is None:
        try:
            tx = vertical().get("taxonomia") or {}
            _NOMBRES_MODO = {x["id"]: x["nombre"] for x in (tx.get("modos_transporte") or []) + (tx.get("temas") or [])}
        except Exception:  # noqa: BLE001
            _NOMBRES_MODO = {}
    return _NOMBRES_MODO.get(m) or ""


def cifra_titular(t):
    """La primera cifra con su unidad que trae el titular («73 millones», «695 rutas»), tal cual: nunca se calcula."""
    m = CIFRA_TITULAR.search(str(t or ""))
    if not m:
        return ""
    n, u = m.group(1), m.group(2)
    if re.fullmatch(r"(19|20)\d\d", n) and u.lower() not in ("%", "euros"):
        return ""
    return n + ("\u00a0%" if u == "%" else " " + u.lower())


def ilustracion(p):
    """Imagen generada, de estilo homogéneo, para una pieza sin foto propia (o con una foto ya usada en la página)."""
    mos = [x for x in (p.get("mo") or []) if x in MODO_PICTO]
    medio = p.get("md") or ""
    picto = MODO_PICTO[mos[0]] if mos else MEDIO_PICTO.get(medio) or MEDIO_PICTO.get(p.get("m") or "") or "red"
    c1, c2 = FONDO_MEDIO.get(medio) or FONDO_MEDIO.get(p.get("m") or "") or FONDO_OTRO
    etq = _nombre_modo(mos[0]) if mos else {"tierra": "Tierra", "mar": "Mar", "aire": "Aire", "logistica": "Logística"}.get(medio, "Movilidad")
    cifra = cifra_titular(p.get("t"))
    tema = "" if cifra else next((_nombre_modo(t) for t in p.get("te") or [] if t != "analisis" and _nombre_modo(t)), "")
    return ('<div class="ed-ilu" style="--c1:%s;--c2:%s" role="img" aria-label="Ilustración de MOTICIAS: %s">'
            '<svg viewBox="0 0 64 64" aria-hidden="true">%s</svg><span class="ed-ilu-k">%s</span>%s<span class="ed-ilu-m">MO<i>TICIAS</i></span></div>'
            % (c1, c2, E(etq), PICTO[picto], E(etq), ('<b class="ed-ilu-n">%s</b>' % E(cifra)) if cifra
               else ('<b class="ed-ilu-n ed-ilu-t">%s</b>' % E(tema)) if tema else ""))


def _tarjeta(p, resumen=True, usadas=None):
    img = _img(p)
    if img and usadas is not None:
        img = None if img in usadas else img
        if img:
            usadas.add(img)
    foto = ('<img src="%s" alt="%s" loading="lazy" onerror="this.remove()">' % (E(img), E(p.get("alt") or ""))) if img else ""
    return ('<a class="ed-card" href="%s"><div class="ed-img">%s%s</div><p class="ed-k"><b>%s</b> · %s</p><h4>%s</h4>%s</a>'
            % (E(p["url"]), ilustracion(p), foto, E(p.get("mc") or "MOTICIAS"), E(corta(p.get("d"))), E(p.get("t")),
               ('<p class="ed-r">%s</p>' % E(p["r"])) if resumen and p.get("r") else ""))


def _pieza_html(p):
    """Compatibilidad: una pieza como tarjeta de la rejilla."""
    return _tarjeta(p)


def dias_para(e, hoy=None):
    a = _fecha((e.get("evento") or {}).get("inicio"))
    return (a - _hoy(hoy)).days if a else None


def cifras(e, todas, hoy=None, v=None):
    """Lo que cuenta la infografía: total, últimos 30 días, ritmo de 8 semanas, temas y regiones más tratados."""
    h = _hoy(hoy)
    tx = (v or vertical()).get("taxonomia") or {}
    nt = {t["id"]: t["nombre"] for t in tx.get("temas") or []}
    nr = {t["id"]: t.get("nombre_corto") or t["nombre"] for t in tx.get("territorios") or []}
    fechas = [_fecha(p.get("d")) for p in todas]
    fechas = [f for f in fechas if f and f <= h]
    ult30 = sum(1 for f in fechas if (h - f).days < 30)
    semanas = []
    for i in range(7, -1, -1):
        fin = h - datetime.timedelta(days=7 * i)
        ini = fin - datetime.timedelta(days=6)
        semanas.append((ini, sum(1 for f in fechas if ini <= f <= fin)))

    def top(clave, nombres):
        c = {}
        for p in todas:
            for x in p.get(clave) or []:
                if x in nombres:
                    c[x] = c.get(x, 0) + 1
        return [(nombres[k], n) for k, n in sorted(c.items(), key=lambda kv: (-kv[1], nombres[kv[0]]))[:5]]
    return {"total": len(fechas), "ult30": ult30, "semanas": semanas, "temas": top("te", nt), "regiones": top("tr", nr),
            "dias": dias_para(e, hoy), "fase": fase(e, hoy), "hoy": h.isoformat()}


def infografia(e, c):
    if not c["total"]:
        return ""
    ev = e.get("evento") or {}
    kp = ['<div class="ed-kpi"><b>%d</b><span>noticias publicadas en esta edición</span></div>' % c["total"],
          '<div class="ed-kpi"><b>%d</b><span>en los últimos 30 días</span></div>' % c["ult30"]]
    if ev and c["fase"] == "antes":
        kp.append('<div class="ed-kpi ed-kpi-o"><b>%d</b><span>%s para %s</span></div>' % (c["dias"], "día" if c["dias"] == 1 else "días", E(ev["nombre"])))
    elif ev and c["fase"] == "durante":
        kp.append('<div class="ed-kpi ed-kpi-o"><b>Hoy</b><span>%s, en %s</span></div>' % (E(ev["nombre"]), E(ev.get("ciudad") or "")))

    def barras(t, filas):
        if not filas:
            return ""
        mx = max(n for _, n in filas)
        return '<div><h5>%s</h5>%s</div>' % (t, "".join('<div class="ed-barra"><span>%s</span><em>%d</em><i><s style="width:%d%%"></s></i></div>'
                                                      % (E(nom), n, max(4, round(100 * n / mx))) for nom, n in filas))
    mx = max([n for _, n in c["semanas"]] + [1])
    sem = ('<div><h5>Ritmo: noticias por semana</h5><div class="ed-semanas">%s</div><div class="ed-semanas-x">%s</div></div>'
           % ("".join('<div title="Semana del %s: %d">%s<s style="height:%d%%"></s></div>' % (E(corta(i.isoformat())), n, n or "", max(2, round(86 * n / mx)))
                      for i, n in c["semanas"]),
              "".join("<span>%d %s</span>" % (i.day, MES_C[i.month - 1]) for i, _ in c["semanas"])))
    anio = c["hoy"][:4]
    return ('<section class="ed-info ed-sans" aria-label="La edición en cifras"><p class="ed-k">La edición en cifras</p><h3>Lo que cuenta %s</h3>'
            '<div class="ed-kpis">%s</div><div class="ed-graf">%s%s%s</div>'
            '<p class="ed-copy">© %s Avionline S.L. y moticias.com · Fuente: las %d piezas de MOTICIAS publicadas hasta el %s que entran en esta edición. '
            'Una pieza puede tratar varios temas y regiones.</p></section>'
            % (E(e["nombre"]), "".join(kp), barras("De qué hablan", c["temas"]), barras("Dónde pasa", c["regiones"]), sem,
               anio, c["total"], E(fecha_larga(c["hoy"]))))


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
        '<section class="ed-sus ed-sans" id="suscribete"><h3>Recibe %s</h3><p>Gratis. Las noticias de esta edición en los boletines de MOTICIAS. Te das de baja en cada correo.</p>'
        '<form class="mtx-ed-form" data-members-form="signup" data-edicion="%s" data-version="%s">'
        '<input type="hidden" data-members-label value="%s">'
        '<div class="ed-campos"><input data-members-name type="text" autocomplete="name" placeholder="Nombre" aria-label="Nombre">'
        '<input data-members-email type="email" required autocomplete="email" placeholder="Correo electrónico *" aria-label="Correo electrónico">'
        '<input class="ed-empresa" type="text" autocomplete="organization" placeholder="Empresa (opcional)" aria-label="Empresa" style="grid-column:1/-1"></div>'
        '%s%s'
        '<button class="ed-enviar" type="submit">Suscribirme gratis</button>'
        '<p data-members-success>Revisa tu correo: te hemos mandado un enlace para confirmar.</p><p data-members-error>No se ha podido enviar. Prueba otra vez en un momento.</p>'
        '<p class="ed-legal">Al suscribirte, Avionline S.L., editora de MOTICIAS, trata tu correo y lo que marques para mandarte los boletines y saber qué te interesa. '
        'No cedemos tus datos a nadie salvo que marques la casilla de la cesión. Puedes acceder, corregir o borrar tus datos escribiendo a privacidad@moticias.com. '
        '<a href="%s/privacidad/">Política de privacidad</a>.</p></form></section>'
        % (E(e["titulo"]), E(s), E(c.get("version") or ""), E(ETQ_ORIGEN % s),
           ('<fieldset><legend>¿Qué te interesa? <small>(opcional)</small></legend>%s</fieldset>' % ints) if ints else "", ces, BASE))


def _ld(obj):
    return '<script type="application/ld+json">%s</script>' % json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def _reparto(lista, primero=None, hoy=None):
    """Abre (la más reciente con foto), dos destacadas (las siguientes, mejor con foto) y el resto por fecha.
    Con `primero` (territorios de `filtro.primero`), abre la más reciente de esos territorios de los últimos 10 días, tenga
    foto o no: la edición de un socio abre con lo suyo, y la portada pone entonces su `foto_portada`."""
    if not lista:
        return None, [], []
    h = _hoy(hoy)
    cerca = [p for p in lista if primero and set(primero) & set(p.get("tr") or []) and _fecha(p.get("d")) and 0 <= (h - _fecha(p.get("d"))).days <= 10]
    abre = cerca[0] if cerca else next((p for p in lista[:6] if _img(p)), lista[0])
    resto = [p for p in lista if p is not abre]
    dest = [p for p in resto[:8] if _img(p)][:2]
    dest += [p for p in resto if p not in dest][:2 - len(dest)]
    return abre, dest, [p for p in resto if p not in dest]


def construir(e, piezas, hoy=None, v=None):
    """La página completa como diccionario de Ghost (title, slug, html, metadatos). Portada de revista: foto grande con la
    noticia que abre, dos destacadas con la ficha del evento, la infografía del día, la rejilla, la suscripción y las preguntas."""
    s, so, ev = e["slug"], e.get("socio") or {}, e.get("evento") or {}
    todas = [p for p in piezas if cumple(e, p)]
    lista = piezas_de(e, piezas)
    fa = fase(e, hoy)
    c = cifras(e, todas, hoy, v)
    url = "%s/%s/" % (BASE, s)
    color = e.get("color") if COLOR_OK.match(str(e.get("color") or "")) else ACENTO
    claro = color if color == ACENTO else "#%02x%02x%02x" % tuple(round(int(color[i:i + 2], 16) * .5 + 255 * .5) for i in (1, 3, 5))  # el acento sobre fondo oscuro
    abre, dest, resto = _reparto(lista, (e.get("filtro") or {}).get("primero"), hoy)
    logo = ('<img src="%s" alt="%s" onerror="this.remove()">' % (E(so["logo"]), E(so["nombre"]))) if so.get("logo") else ""
    chips = []
    if ev:
        if fa == "antes":
            chips.append('<span class="ed-chip"><b>%d</b>%s para %s</span>' % (c["dias"], "día" if c["dias"] == 1 else "días", E(ev["nombre"])))
        elif fa == "durante":
            chips.append('<span class="ed-chip"><b>Hoy</b>%s</span>' % E(ev["nombre"]))
        chips.append('<span class="ed-chip">%s · %s</span>' % (E(fechas_evento(ev)), E(ev.get("ciudad") or "")))
    chips.append('<a class="ed-chip ed-chip-cta" href="#suscribete">Suscríbete gratis →</a>')
    foto = (_img(abre) if abre else None) or e.get("foto_portada")  # sin foto en la pieza que abre, la ilustración del socio
    fondo = ('<img class="ed-fondo" src="%s" alt="" fetchpriority="high" onerror="this.remove()">' % E(foto)) if foto else ""
    abre_h = ('<a class="ed-abre" href="%s"><small>Abre la edición · %s · %s</small><strong>%s</strong>%s</a>'
              % (E(abre["url"]), E(abre.get("mc") or "MOTICIAS"), E(corta(abre.get("d"))), E(abre.get("t")),
                 ('<span>%s</span>' % E(abre.get("s") or abre.get("r"))) if (abre.get("s") or abre.get("r")) else "")) if abre else ""
    cab = ('<header class="ed-hero">%s<div class="ed-arriba"><div class="ed-marcas"><span class="ed-mot" translate="no">MO<span>TICIAS</span></span><span class="ed-x">×</span>'
           '<a class="ed-socio" href="%s" rel="noopener" target="_blank">%s<b translate="no">%s</b></a></div>'
           '<p class="ed-sello">Edición especial%s</p><h2 class="ed-t">%s</h2><p class="ed-st">%s</p><div class="ed-chips ed-sans">%s</div></div>%s</header>'
           % (fondo, E(so["web"]), logo, E(so["nombre"].upper()), (" · " + E(ev["nombre"])) if ev else "", E(e["titulo"]), E(e.get("subtitulo") or ""),
              "".join(chips), abre_h))
    lado = []
    if ev:
        a = _fecha(ev["inicio"])
        dia = "%d%s" % (a.day, "–%d" % _fecha(ev["fin"]).day if ev.get("fin") and ev["fin"] != ev["inicio"] else "")
        txt = {"antes": "Inscripción gratuita", "durante": "Hoy en %s" % ev.get("ciudad", ""), "despues": "Ver la feria"}.get(fa, "Ver la feria")
        lado.append('<aside class="ed-evento ed-sans"><div class="ed-dia">%s<small>%s %d · %s</small></div><p><b>%s</b>%s</p><p>%s</p>'
                    '<a class="ed-btn" href="%s" rel="noopener" target="_blank">%s →</a></aside>'
                    % (E(dia), E(MESES[a.month - 1]), a.year, E(ev.get("ciudad") or ""), E(ev["nombre"]), E(ev.get("lema") or ""), E(ev.get("lugar")),
                       E(ev.get("inscripcion") if fa == "antes" and ev.get("inscripcion") else ev["fuente"]), E(txt)))
    enl = [x for x in (e.get("enlaces") or []) if x.get("texto") and x.get("url")]
    enl_h = "".join('<a href="%s">%s%s</a>' % (E(x["url"]), E(x["texto"]), ('<small>%s</small>' % E(x["nota"])) if x.get("nota") else "") for x in enl)
    enl_h += '<a class="ed-sus-cta" href="#suscribete">Recíbela en tu correo<small>Gratis, sin compromiso</small></a>'
    lado.append('<nav class="ed-enlaces">%s</nav>' % enl_h)
    usadas = {_img(abre)} if abre and _img(abre) else set()  # la misma foto, nunca dos veces en la página
    top = ('<section class="ed-top">%s<div class="ed-lado">%s</div></section>' % ("".join(_tarjeta(p, usadas=usadas) for p in dest), "".join(lado)))
    if resto:
        rejilla = '<h3 class="ed-h">Más noticias <span>%d</span></h3><div class="ed-rejilla">%s</div>' % (len(resto), "".join(_tarjeta(p, usadas=usadas) for p in resto))
    elif not lista:
        rejilla = '<h3 class="ed-h">Las noticias</h3><p>Las primeras piezas de esta edición se publican en la edición diaria de MOTICIAS de mañana.</p>'
    else:
        rejilla = ""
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
    hu = huella(e, lista, hoy, c)
    # Todo el cuerpo va como UNA tarjeta HTML de Ghost (kg-card-begin/end): sin ella, Ghost convierte el HTML a su editor y se
    # pierden el <style>, las clases y las fotos (pasó el 5-12-2026). Los datos estructurados y el CSS de cabecera, en la
    # inyección de código de la página.
    cuerpo = ('<!--kg-card-begin: html--><div class="mtx-edicion" data-edicion="%s" data-huella="%s" data-titulo="%s" style="--o:%s;--od:%s"><style>%s</style>'
              '%s<p class="ed-resp">%s</p>%s%s%s%s%s%s%s</div><!--kg-card-end: html-->'
              % (E(s), hu, E(e["nombre"]), color, claro, CSS, cab, E(respuesta(e, len(lista), hoy)), top, infografia(e, c), rejilla, formulario(e), faqh, pie, JS_CABECERA))
    return {"title": e["nombre"], "slug": s, "html": cuerpo, "custom_excerpt": respuesta(e, len(lista), hoy)[:300],
            "codeinjection_head": CSS_CABECERA + "".join(_ld(x) for x in datos),
            "feature_image": foto or None,
            "meta_title": "%s · noticias del autobús y el autocar" % e["nombre"] if "autobus" in ((e.get("filtro") or {}).get("modos") or []) else e["nombre"],
            "meta_description": (e.get("subtitulo") or respuesta(e, len(lista), hoy))[:155], "tags": [{"name": "#edicion-especial"}], "_huella": hu}


def huella(e, lista, hoy=None, c=None):
    """Cambia si cambia la edición, sus piezas, la fase del evento o las cifras de la infografía (la cuenta atrás cambia cada
    día): así el cron solo republica cuando hace falta."""
    h = hashlib.sha1()
    h.update(("v3|" + json.dumps(c or {}, sort_keys=True, ensure_ascii=False, default=str)).encode())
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
