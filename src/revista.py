#!/usr/bin/env python3
"""Revista MOTICIAS en PDF: el diario de dos páginas y la revista semanal, hechos solo con lo ya publicado.

  python3 -I src/revista.py diario  [--fecha AAAA-MM-DD] [--hora 07:45]   # laborables; en festivo dice «festivo» y no hace nada
  python3 -I src/revista.py semanal [--fecha AAAA-MM-DD]                 # la de esa semana; el plan está en revista/numeros/2026-s53.json
  python3 -I src/revista.py semanal --fecha … --portada ilustrada        # la portada de antes (por defecto, la de verticals → revista.portada)
  python3 -I src/revista.py laborable [--fecha AAAA-MM-DD]               # ¿sale hoy el diario?

Escribe en work/revista/ (HTML y PDF). No envía nada ni publica nada. Ninguna cifra se calcula ni se redacta aquí: todas salen
de `key_data` y del texto de cada pieza; los datos de los gráficos están escritos en el plan, con su fuente, y
`comprobar_graficos` rechaza el número que no esté en la pieza. Reglas: openspec/specs/revista/spec.md.
"""
import argparse
import datetime
import hashlib
import html
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ghost_agenda as GA  # noqa: E402
import ghost_edicion as GE  # noqa: E402
from orden import apartado, clave, ordenar  # noqa: E402
import tipos as T  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REV = os.path.join(ROOT, "revista")
SALIDA = os.path.join(ROOT, "work", "revista")
WEB = "https://www.moticias.com"
MAS_INFO = "Más información en moticias.com"  # al pie de cada página del PDF y de cada capítulo del EPUB (Rainer, 26-12-2026)
UA = "fotos/1.0 (python-urllib)"
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
DIAS = "lunes martes miércoles jueves viernes sábado domingo".split()
MEDIOS = {"tierra": ("Tierra", "#0b1b3f"), "mar": ("Mar", "#0033a1"), "aire": ("Aire", "#2e9be6"), "varios": ("Todos los medios", "#f26a1b")}


def E(s):
    """Escapa y no deja que una cifra se separe de su unidad al final de una línea."""
    return html.escape(re.sub(r"(\d) (%|€|M€|km|millones|euros)", "\\1\u00a0\\2", str(s if s is not None else "")), quote=True)


# ---------- datos ----------
def _json(*r):
    with open(os.path.join(ROOT, *r), encoding="utf-8") as f:
        return json.load(f)


def _carpeta(n):
    d = os.path.join(ROOT, "data", n)
    return [_json("data", n, f) for f in sorted(os.listdir(d)) if f.endswith(".json")]


def fecha(iso):
    return datetime.date.fromisoformat(iso[:10])


def larga(d, dia=True):
    return ("%s, " % DIAS[d.weekday()] if dia else "") + "%d de %s de %d" % (d.day, MESES[d.month - 1], d.year)


def semana(d):
    """La semana del año en que sale la revista, con la cuenta oficial (ISO 8601: de lunes a domingo). Es su número (Rainer, 27-12-2026)."""
    a, n, _ = d.isocalendar()
    return "%d-s%02d" % (a, n)


def rotulo_semana(s):
    """«2026-s53» → «Semana 53 · 2026»."""
    a, n = s.split("-s")
    return "Semana %d · %s" % (int(n), a)


def pascua(a):  # algoritmo de Butcher
    b, c = divmod(a, 100)
    g = a % 19
    d, e = divmod(b, 4)
    h = (19 * g + b - d - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    i, k = divmod(c, 4)
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (g + 11 * h + 22 * m) // 451
    mes, dia = divmod(h + m - 7 * n + 114, 31)
    return datetime.date(a, mes, dia + 1)


def festivo(d):
    """Fiestas de toda España. Las autonómicas y las que cada comunidad traslada al lunes no cuentan."""
    fijas = {(1, 1), (1, 6), (5, 1), (8, 15), (10, 12), (11, 1), (12, 6), (12, 8), (12, 25)}
    return (d.month, d.day) in fijas or d == pascua(d.year) - datetime.timedelta(days=2)


def laborable(d):
    return d.weekday() < 5 and not festivo(d)


def hora(a):
    try:
        h = datetime.datetime.fromisoformat((a.get("published_at") or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return h if h.tzinfo else h.replace(tzinfo=T_Z)


import zoneinfo  # noqa: E402
T_Z = zoneinfo.ZoneInfo("Europe/Madrid")


def publicadas(v, desde, hasta):
    """Noticias y piezas editoriales visibles entre dos instantes: nunca comunicados, contenido patrocinado ni lo retirado."""
    out = []
    for a in _carpeta("articles"):
        h = hora(a)
        if a.get("status") == "publicado" and h and desde < h <= hasta and T.en_boletin(a, "articles", v):
            out.append(a)
    return out


def peso(a):
    return a.get("importancia") or a.get("importancia_agente") or 0


def medio(a):
    m = a.get("medio") or a.get("section")
    return m if m in MEDIOS else "varios"


def url(a):
    return "%s/%s/" % (WEB, a["id"])


ICONOS = {
    "compartir": '<circle cx="6" cy="12" r="3"/><circle cx="18" cy="5.5" r="3"/><circle cx="18" cy="18.5" r="3"/><path d="M8.6 10.6l6.8-3.7M8.6 13.4l6.8 3.7"/>',
    "Correo": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7.5l9 6 9-6"/>',
    "LinkedIn": '<rect x="3" y="3" width="18" height="18" rx="2.5"/><path d="M8 11v5.5M8 7.4v.1M12 16.5V11M16 16.5v-3.3a2 2 0 0 0-4 0"/>',
    "X": '<path d="M4 4l11.7 16H20L8.3 4zM4 20l6.8-7.5M13.2 10.8L19.5 4"/>',
    "Facebook": '<path d="M7 10v4h3v7h4v-7h3l1-4h-4V8a1 1 0 0 1 1-1h3V3h-3a5 5 0 0 0-5 5v2z"/>',
    "WhatsApp": '<path d="M3 21l1.65-3.8a9 9 0 1 1 3.4 2.9z"/><path d="M9 10a.5.5 0 0 0 1 0V9a.5.5 0 0 0-1 0v1a5 5 0 0 0 5 5h1a.5.5 0 0 0 0-1h-1a.5.5 0 0 0 0 1"/>',
}


def icono(n):
    return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg>' % ICONOS[n]


def enlaces_compartir(a):
    """Dónde se puede compartir una pieza: siempre su página de moticias.com, sin rastreadores. Quien comparte lo escribe y lo manda."""
    q = lambda s: urllib.parse.quote(s, safe="")  # noqa: E731
    u, t = q(url(a)), q(a["title"])
    return [("Correo", "mailto:?subject=%s&body=%s%%0A%%0A%s" % (q("MOTICIAS: ") + t, t, u)),
            ("LinkedIn", "https://www.linkedin.com/sharing/share-offsite/?url=" + u),
            ("X", "https://x.com/intent/post?text=%s&url=%s" % (t, u)),
            ("Facebook", "https://www.facebook.com/sharer/sharer.php?u=" + u),
            ("WhatsApp", "https://wa.me/?text=%s%%20%s" % (t, u))]


def compartir(a):
    """El icono de compartir y, a su lado, correo y redes: cada uno se pulsa en el PDF."""
    return '<span class="comp">%s%s</span>' % (icono("compartir"), "".join(
        '<a href="%s" title="Compartir por %s" aria-label="Compartir por %s">%s</a>' % (E(h), n, n, icono(n)) for n, h in enlaces_compartir(a)))


def _baja(s, intentos=4):
    """Los bytes de una foto, con la espera que pida el servidor si está ocupado; None si no llega."""
    for n in range(intentos):
        try:
            with urllib.request.urlopen(urllib.request.Request(s, headers={"User-Agent": UA}), timeout=40) as r:
                return r.read()
        except urllib.error.HTTPError as x:
            if x.code in (429, 503) and n < intentos - 1:
                e = x.headers.get("Retry-After") or ""
                time.sleep(min(60, int(e) + 2 if e.isdigit() else 10 * (n + 1)))
                continue
            print("Sin foto (%s): %s" % (x, s), file=sys.stderr)
            return None
        except OSError as x:
            print("Sin foto (%s): %s" % (x, s), file=sys.stderr)
            return None
    return None


def foto(a):
    """Ruta local de la foto de la pieza (la descarga una vez) o None. Sin crédito no hay foto."""
    im = a.get("image") or {}
    s = im.get("src")
    if not s or not im.get("credit"):
        return None
    if not s.startswith("http"):
        p = os.path.join(ROOT, "portal", s)
        if os.path.exists(p):
            return p
        s = _json("portal", "img", "ghost-urls.json").get(os.path.basename(s))
        if not s:
            return None
    p = os.path.join(SALIDA, "fotos", hashlib.md5(s.encode()).hexdigest()[:12] + ".jpg")
    if not os.path.exists(p) or not os.path.getsize(p):   # una descarga cortada deja el fichero vacío
        os.makedirs(os.path.dirname(p), exist_ok=True)
        b = _baja(s)
        if not b:
            return None
        with open(p, "wb") as f:
            f.write(b)
    return p


def credito(a):
    im = a["image"]
    return "Foto: %s · %s" % (im["credit"], im.get("license") or "")


def frases(t, n):
    """Las primeras frases enteras que caben en n caracteres; al menos una."""
    t = re.sub(r"\s+", " ", t or "").strip()
    out = ""
    for f in re.split(r"(?<=[.!?»])\s+(?=[A-ZÁÉÍÓÚÑ«¿¡0-9])", t):
        if out and len(out) + len(f) > n:
            break
        out = (out + " " + f).strip()
    return out


# ---------- texto ----------
def linea(t):
    t = E(t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    return re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", t)


def cuerpo(a, omitir=()):
    """El texto de la pieza, tal cual; `omitir` quita apartados enteros que la página ya da en un gráfico."""
    out, lista, salta, primero = [], [], False, True

    def cierra():
        if lista:
            out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % x for x in lista))
            lista.clear()
    for l in (a.get("body_md") or "").split("\n"):
        l = l.strip()
        if l.startswith("#"):
            cierra()
            t = l.lstrip("#").strip()
            salta = t in omitir
            if not salta:
                out.append("<h3>%s</h3>" % linea(t))
        elif salta or not l:
            cierra() if not l else None
        elif l.startswith("- "):
            lista.append(linea(l[2:]))
        elif l.startswith(">"):
            cierra()
            out.append("<blockquote>%s</blockquote>" % linea(l.lstrip("> ")))
        else:
            cierra()
            nota = l.startswith("*Corrección") or l.startswith("*Revisión")
            out.append('<p%s>%s</p>' % (' class="capital"' if primero else ' class="nota"' if nota else "", linea(l)))
            primero = False
    cierra()
    if a.get("interests_note"):
        out.append('<p class="nota">%s</p>' % linea(a["interests_note"]))
    return "".join(out)


def _marca(f):
    with open(os.path.join(REV, "marca", f), encoding="utf-8") as h:
        return '<div class="marca">%s</div>' % h.read()


# El logotipo oficial, tal cual está en moticias.com: ni se redibuja ni se recolorea. El negativo, para fondos oscuros.
MARCA, MARCA_NEG = _marca("moticias-logo-horizontal.svg"), _marca("moticias-logo-horizontal-negativo.svg")


def simbolo(marca):
    """La M sola, sacada del propio logotipo, para el pie de página."""
    return '<svg viewBox="8 19 104 88" aria-hidden="true">%s</svg>' % "".join(re.findall(r'<(?:path|circle)[^>]*stroke-width[^>]*/>', marca))


def carril(t):
    return '<div class="carril"><b>%s</b></div>' % E(t)


def pie(t, marca=MARCA):
    return '<div class="pie"><span>%s%s · <a href="%s/">%s</a></span><strong></strong></div>' % (simbolo(marca), E(t), WEB, MAS_INFO)


# ---------- gráficos (SVG con reglas fijas) ----------
def _n(x, dec=None):
    s = ("%.*f" % (dec, x)) if dec is not None else ("%g" % x if x < 1e5 else "%d" % x)
    e, _, d = s.partition(".")
    e = re.sub(r"(?<=\d)(?=(\d{3})+$)", ".", e)
    return e + ("," + d if d else "")


def _parte(t, n):
    out, l = [], ""
    for p in t.split():
        if l and len(l) + 1 + len(p) > n:
            out.append(l)
            l = p
        else:
            l = (l + " " + p).strip()
    return out + [l]


def _txt(x, y, t, tam, cls="", anc="start", color="", n=0, peso_=""):
    ls = _parte(t, n) if n else [t]
    return '<text class="%s" x="%.1f" y="%.1f" font-size="%s" text-anchor="%s"%s%s>%s</text>' % (
        cls, x, y, tam, anc, ' style="fill:%s"' % color if color else "", ' font-weight="%s"' % peso_ if peso_ else "",
        "".join('<tspan x="%.1f" dy="%.1f">%s</tspan>' % (x, 0 if i == 0 else tam * 1.22, E(s)) for i, s in enumerate(ls)))


def g_columnas(g, alto=150):
    d, w = g["datos"], 520
    mx, paso = max(x["valor"] for x in d), w / len(d)
    o = []
    for i, x in enumerate(d):
        h = (alto - 48) * x["valor"] / mx
        X, an, y = i * paso + paso * .09, paso * .82, alto - 26 - h
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"%s/>' % (
            X, y, an, h, "#f26a1b" if x.get("marca") else "currentColor", "" if x.get("marca") else ' opacity=".32"'))
        o.append(_txt(X, y - 6, _n(x["valor"], g.get("dec")) + g.get("sufijo", ""), 19, "s"))
        o.append(_txt(X, alto - 12, x["etiqueta"], 9.5, "", n=26))
    return '<svg viewBox="0 0 %d %d">%s</svg>' % (w, alto + 4, "".join(o))


def g_barras(g):
    d, w, f, x0 = g["datos"], 520, 27, g.get("margen", 170)
    mx = g.get("maximo") or max(x.get("hasta", x["valor"]) for x in d)
    o = []
    for i, x in enumerate(d):
        y, fin = i * f, x.get("hasta", x["valor"])
        a, b = (x["valor"] if "hasta" in x else 0) / mx, fin / mx
        an = w - x0 - 62
        o.append(_txt(0, y + 15, x["etiqueta"], 10, peso_="600"))
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="15" fill="%s"%s/>' % (
            x0 + a * an, y + 4, max(2, (b - a) * an), "#f26a1b" if x.get("marca") else "currentColor", "" if x.get("marca") else ' opacity=".55"'))
        t = _n(x["valor"], g.get("dec")) + ("–" + _n(x["hasta"], g.get("dec")) if "hasta" in x else "") + g.get("sufijo", "")
        o.append(_txt(x0 + b * an + 6, y + 17, t, 14, "s"))
    return '<svg viewBox="0 0 %d %d">%s</svg>' % (w, len(d) * f, "".join(o))


def g_linea(g):
    """Línea de tiempo a escala: cada hito, en su fecha; los rótulos alternan arriba y abajo."""
    d, w, y = g["datos"], 520, 74
    f0, f1 = fecha(d[0]["fecha"]).toordinal(), fecha(d[-1]["fecha"]).toordinal()
    o = ['<line x1="0" y1="%d" x2="%d" y2="%d" stroke="#2e9be6" stroke-width="7"/><line x1="4" y1="%d" x2="%d" y2="%d" stroke="#fff" stroke-width="1.2" stroke-dasharray="9 7"/>' % (y, w, y, y, w, y)]
    for i, x in enumerate(d):
        X = 6 + (w - 12) * (fecha(x["fecha"]).toordinal() - f0) / (f1 - f0)
        anc = x.get("ancla") or ("end" if X > w * .82 else "start")
        s = -1 if i % 2 == 0 else 1
        o.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="currentColor" stroke-width=".8"/><circle cx="%.1f" cy="%d" r="6" fill="%s" stroke="currentColor" stroke-width="2.4"/>' % (
            X, y, X, y + s * 30, X, y, "#f26a1b" if x.get("marca") else "#fff"))
        tx = X + (5 if anc == "start" else -5)
        ls = _parte(x["texto"], x.get("ancho", 27))
        if s < 0:
            o.append(_txt(tx, y - 30 - len(ls) * 10.5 + 2, x["rotulo"], 13, "s", anc))
            o.append(_txt(tx, y - 30 - (len(ls) - 1) * 10.5 + 2, x["texto"], 8.6, "", anc, n=x.get("ancho", 27)))
        else:
            o.append(_txt(tx, y + 32, x["rotulo"], 13, "s", anc))
            o.append(_txt(tx, y + 43, x["texto"], 8.6, "", anc, n=x.get("ancho", 27)))
    return '<svg viewBox="0 0 %d 152">%s</svg>' % (w, "".join(o))


def g_relojes(g):
    """Cada plazo, un reloj: el arco de color es su duración sobre el plazo más largo."""
    d, w = g["datos"], 540
    mx, paso = max(x["meses"] for x in d), w / len(d)
    o = []
    for i, x in enumerate(d):
        cx, cy, r = paso * i + paso / 2, 84, 62
        k = x["meses"] / mx
        o.append('<circle cx="%.1f" cy="%d" r="%d" fill="none" stroke="currentColor" stroke-width="17" opacity=".16"/>' % (cx, cy, r))
        if k >= 1:
            o.append('<circle cx="%.1f" cy="%d" r="%d" fill="none" stroke="#8fd0ff" stroke-width="17"/>' % (cx, cy, r))
        else:
            a = 2 * math.pi * k
            o.append('<path d="M%.1f %.1fA%d %d 0 %d 1 %.2f %.2f" fill="none" stroke="#8fd0ff" stroke-width="17"/>' % (
                cx, cy - r, r, r, 1 if k > .5 else 0, cx + r * math.sin(a), cy - r * math.cos(a)))
        for q in range(mx):
            a = 2 * math.pi * q / mx
            o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#0b1b3f" stroke-width="1"/>' % (
                cx + 54 * math.sin(a), cy - 54 * math.cos(a), cx + 70.5 * math.sin(a), cy - 70.5 * math.cos(a)))
        o.append(_txt(cx, cy + 9, str(x["meses"]), 42, "s", "middle"))
        o.append(_txt(cx, cy + 25, "MESES", 8, "m", "middle"))
        o.append(_txt(cx, 180, x["fecha"], 15, "s", "middle", "#ffb27a"))
        o.append(_txt(cx, 195, x["texto"], 9.4, "", "middle", n=30))
    return '<svg viewBox="0 0 %d 238">%s</svg>' % (w, "".join(o))


def g_nodo(g):
    """Un centro del que cuelga todo."""
    d, w = g["datos"], 520
    o, paso = [], w / len(d)
    for i, x in enumerate(d):
        cx = paso * i + paso / 2
        o.append('<path d="M260 58C260 100 %.1f 74 %.1f 118" fill="none" stroke="#8fd0ff" stroke-width="6"/><path d="M260 58C260 100 %.1f 74 %.1f 118" fill="none" stroke="#fff" stroke-width="1" stroke-dasharray="7 5"/>' % (cx, cx, cx, cx))
    for i, x in enumerate(d):
        cx = paso * i + paso / 2
        o.append('<circle cx="%.1f" cy="122" r="9" fill="#0b1b3f" stroke="currentColor" stroke-width="3"/><path d="M%.1f 118.5l7 7m0-7l-7 7" stroke="#8fd0ff" stroke-width="2"/>' % (cx, cx - 3.5))
        o.append(_txt(cx, 150, x["titulo"], 15, "s", "middle"))
        o.append(_txt(cx, 164, x["texto"], 8.6, "", "middle", n=25))
    o.append('<rect x="135" y="8" width="250" height="52" rx="26" fill="#f26a1b"/>' + _txt(260, 32, g["centro"], 16, "s", "middle", "#fff") + _txt(260, 47, g["centro_nota"], 8.6, "", "middle", "#fff"))
    return '<svg viewBox="0 0 %d 198">%s</svg>' % (w, "".join(o))


def g_apilada(g):
    """Una barra que suma el todo: cada tramo, con su nombre debajo y su cifra dentro."""
    d, w, y = g["datos"], 520, 8
    tot, x, o = sum(q["valor"] for q in d), 0, []
    op = [.95, .7, .5, .34, .2, .12]
    for i, q in enumerate(d):
        an = w * q["valor"] / tot
        o.append('<rect x="%.1f" y="%d" width="%.1f" height="44" fill="%s"%s/>' % (x, y, max(1, an - 1.5), "#f26a1b" if q.get("marca") else "currentColor", "" if q.get("marca") else ' opacity="%s"' % op[i % 6]))
        x += an
    for i, q in enumerate(d):  # la leyenda, en dos columnas: con tramos estrechos el rótulo no cabe encima
        X, Y = (i % 2) * 265, y + 66 + (i // 2) * 25
        o.append('<rect x="%d" y="%d" width="12" height="12" fill="%s"%s/>' % (X, Y - 10, "#f26a1b" if q.get("marca") else "currentColor", "" if q.get("marca") else ' opacity="%s"' % op[i % 6]))
        v = _n(q["valor"], g.get("dec")) + g.get("sufijo", "")
        o.append(_txt(X + 18, Y + 1, v, 16, "s") + _txt(X + 24 + 8.4 * len(v), Y, q["etiqueta"], 9.6))
    return '<svg viewBox="0 0 %d %d">%s</svg>' % (w, y + 62 + (len(d) + 1) // 2 * 25, "".join(o))


def g_pasos(g):
    """Una cadena: cada paso lleva al siguiente."""
    d, w, h = g["datos"], 520, g.get("alto_paso", 112)
    paso, o = w / len(d), []
    for i, q in enumerate(d):
        X = i * paso
        o.append('<path d="M%.1f 4h%.1fl9 16-9 16h-%.1f%s" fill="%s"%s/>' % (X, paso - 12, paso - 12, "l9-16z" if i else "z", "#f26a1b" if q.get("marca") else "currentColor", "" if q.get("marca") else ' opacity=".28"'))
        o.append(_txt(X + (15 if i else 8), 26, q["rotulo"], 14.5, "s", color="#fff" if q.get("marca") else ""))
        o.append(_txt(X + 2, 52, q["texto"], 9, n=int((paso - 10) / 4.7)))
    return '<svg viewBox="0 0 %d %d">%s</svg>' % (w, h, "".join(o))


def g_puntos(g):
    """El mapa de España con un círculo por lugar, de superficie proporcional a su valor."""
    sp = GA._spain()
    x0, y0, x1, y1 = sp["bbox"]
    mx = max(q["valor"] for q in g["datos"])
    o = ['<g fill="currentColor" opacity=".2" stroke="#fff" stroke-width=".8">%s</g>' % "".join('<path d="%s"/>' % p["d"] for p in sp["provinces"])]
    for q in sorted(g["datos"], key=lambda z: -z["valor"]):
        x, y = GA.proyectar(sp, q["lon"], q["lat"])
        r = max(4, 40 * math.sqrt(q["valor"] / mx))
        o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" fill-opacity=".82" stroke="#fff" stroke-width="1.5"/>' % (x, y, r, "#f26a1b" if q.get("marca") else "#2e9be6"))
        if q.get("etiqueta"):
            dx, dy = q.get("dx", 0), q.get("dy", 0)
            o.append(_txt(x + dx, y + dy + 5, q["etiqueta"] if q.get("solo") else "%s %s" % (q["etiqueta"], _n(q["valor"], g.get("dec"))), 17, "", q.get("ancla", "middle"), peso_="700"))
    return '<svg viewBox="%.0f %.0f %.0f %.0f">%s</svg>' % (x0 - 40, y0 - 30, x1 - x0 + 90, y1 - y0 + 60, "".join(o))


GRAFICOS = {"columnas": g_columnas, "barras": g_barras, "linea": g_linea, "relojes": g_relojes, "nodo": g_nodo, "apilada": g_apilada, "pasos": g_pasos, "puntos": g_puntos}


def grafico(g):
    return '<div class="graf"><h2>%s</h2>%s%s<p class="fuente" style="margin-top:2.5mm">%s</p></div>' % (
        E(g["titulo"]), '<p class="baj">%s</p>' % E(g["bajada"]) if g.get("bajada") else "", GRAFICOS[g["tipo"]](g, *([g["alto"]] if g.get("alto") else [])), E(g["fuente"]))


def comprobar_graficos(g, a):
    """Cada número del gráfico tiene que estar escrito en la pieza de la que sale."""
    t = json.dumps([a.get(k) for k in ("title", "subtitle", "summary", "body_md", "key_data", "timeline")], ensure_ascii=False)
    faltan = []
    for x in g["datos"]:
        for k in ("valor", "hasta"):
            if k in x and not re.search(r"(?<![\d.,])%s(?![\d]|[.,]\d)" % re.escape(_n(x[k])), t):
                faltan.append("%s (%s)" % (_n(x[k]), a["id"]))
    return faltan


def mapa(arts):
    sp = GA._spain()
    x0, y0, x1, y1 = sp["bbox"]
    o = ['<g fill="#1f3a78" stroke="#0b1b3f" stroke-width=".8">%s</g>' % "".join('<path d="%s"/>' % p["d"] for p in sp["provinces"])]
    for n, a in enumerate(arts, 1):
        x, y = GA.proyectar(sp, a["geo"]["lon"], a["geo"]["lat"])
        o.append('<circle cx="%.1f" cy="%.1f" r="15" fill="#8fd0ff" stroke="#0b1b3f" stroke-width="2"/><text x="%.1f" y="%.1f" text-anchor="middle" font-size="17" font-weight="700" font-family="Jakarta" fill="#0b1b3f">%d</text>' % (x, y, x, y + 6, n))
    return '<svg viewBox="%.0f %.0f %.0f %.0f" preserveAspectRatio="xMidYMin meet">%s</svg>' % (x0 - 8, y0 - 8, x1 - x0 + 16, y1 - y0 + 16, "".join(o))


# ---------- documento ----------
def documento(titulo, cuerpo_):
    base = "file://" + REV + "/"
    return ('<!doctype html><html lang="es"><head><meta charset="utf-8"><title>%s</title><base href="%s"><link rel="stylesheet" href="estilo.css">'
            '<script src="lib/qrcode.js"></script><script src="maqueta.js"></script></head><body>%s</body></html>' % (E(titulo), base, cuerpo_))


def a_pdf(nombre, titulo, cuerpo_):
    os.makedirs(SALIDA, exist_ok=True)
    h, p = os.path.join(SALIDA, nombre + ".html"), os.path.join(SALIDA, nombre + ".pdf")
    with open(h, "w", encoding="utf-8") as f:
        f.write(documento(titulo, cuerpo_))
    r = subprocess.run(["node", os.path.join(REV, "pdf.cjs"), h, p], capture_output=True, text=True)
    print((r.stdout or r.stderr).strip())
    print(p)
    return r.returncode


# ---------- semanal ----------
def cierre(a, g=None):
    kd = [k for k in a.get("key_data") or [] if k.get("value") and k.get("label")]
    kd = kd[:6 if len(kd) >= 6 else 3]
    datos = "".join('<div><b%s>%s</b><span>%s</span></div>' % (' class="largo"' if len(str(k["value"])) > 26 else "", E(k["value"]), E(k["label"])) for k in kd)
    porque = '<div class="porque"><span class="k">Por qué importa</span><p>%s</p></div>' % E(a["why"]) if a.get("why") else ""
    return ('<template class="fin"><div class="cierre">%s%s<div class="datos">%s</div><div class="leer"><span data-qr="%s"></span><div>'
            'Las fuentes de cada dato, con su enlace y su fecha, en<br><a href="%s">moticias.com</a></div></div></div></template>') % (grafico(g) if g else "", porque, datos, E(url(a)), E(url(a)))


def p_articulo(p, a, num):
    voz, m = p["tipo"] == "voz", medio(a)
    sec = "La voz del editor" if voz else MEDIOS[m][0]
    cls = "pag %s" % ("voz" if voz else m if m != "varios" else "")
    firma = '<div class="firma"><p>%s <span>· %s · %s</span></p>%s</div>' % (E(a["author"]), E(a.get("author_role") or ""), E(larga(fecha(a["date"]), False)), compartir(a))
    f = foto(a) if p.get("foto", True) else None
    if voz:
        cab = ('<header class="cab"><div class="sello">La voz del editor<span>Opinión</span></div><h1>%s</h1><p class="sub">%s</p>%s</header>' % (E(a["title"]), E(a["subtitle"]), firma))
        if f:
            cab += '<div class="foto fotovoz"><img src="file://%s" alt="%s"></div><p class="piefoto" style="margin:0 0 4mm">%s</p>' % (E(f), E(a["image"]["alt"]), E(credito(a)))
    else:
        cab = ('<header class="cab"><span class="k">%s</span><h1>%s</h1><p class="sub">%s</p>%s</header>' % (E(a["kicker"]), E(p.get("titular") or a["title"]), E(a["subtitle"]), firma))
        if p.get("grafico"):
            cab = '<div class="%s">%s</div>' % (p.get("fondo", "panel"), grafico(p["grafico"])) + cab
        elif f:
            cab = '<div class="foto sangre" style="height:%smm"><img src="file://%s" alt="%s"></div><p class="piefoto">%s</p>' % (p.get("alto", 104), E(f), E(a["image"]["alt"]), E(credito(a))) + cab
    otra = '<template class="otra"><section class="%s">%s<div class="texto"></div>%s</section></template>' % (cls, carril(sec), pie(num["pie"]))
    return '<article class="art" data-id="%s" data-paginas="%s"><section class="%s">%s%s<div class="texto"></div>%s</section>%s<template class="cuerpo">%s</template>%s</article>' % (
        E(a["id"]), p.get("paginas", ""), cls, carril(sec), cab, pie(num["pie"]), otra, cuerpo(a, p.get("omitir") or ()), cierre(a, p.get("grafico_final")))


def en_orden(num, arts):
    """Las páginas de un número en el orden de MOTICIAS (src/orden.py), venga como venga el plan: sumario y La voz del editor,
    artículos por medio, bloque y modo, y al final lo demás (cifras, breves, agenda y contra)."""
    q = num["paginas"]
    delante = [p for p in q if p["tipo"] in ("sumario", "voz")]
    artic = sorted((p for p in q if p["tipo"] == "articulo"), key=lambda p: clave(arts[p["pieza"]]))
    detras = [p for p in q if p not in delante and p not in artic]
    for p in detras:
        if p["tipo"] == "breves":
            p["piezas"] = sorted(p["piezas"], key=lambda x: clave(arts[x["pieza"]]))
    return delante + artic + detras


def rotulo(a, seccion=""):
    """Cómo se llama el apartado de una pieza en el sumario: su modo y, si el plan le puso otro nombre, también ese."""
    mo = apartado(a)["modo"]
    n = mo["nombre"] if mo else ""
    return " · ".join(x for x in (n, seccion if seccion in ("En portada", "Análisis") else "") if x) or seccion or MEDIOS[medio(a)][0]


# ---------- portada ----------
ESTILOS = ("sangre", "ilustrada")  # «sangre»: una gran foto llena la página (Rainer, 28-12-2026); «ilustrada»: la de antes, dibujo propio y carril azul
ESTILO = None  # lo que diga --portada; si no, lo del plan y, si tampoco, verticals → revista.portada
FOTO_MIN = (1654, 2339)  # un A4 a 200 puntos por pulgada: con menos, la foto sale borrosa


def medidas_jpeg(ruta):
    """(ancho, alto) de un JPEG, sin librerías."""
    with open(ruta, "rb") as f:
        b = f.read()
    i = 2
    while b[:2] == b"\xff\xd8" and i + 9 < len(b) and b[i] == 0xFF:
        if 0xC0 <= b[i + 1] <= 0xCF and b[i + 1] not in (0xC4, 0xC8, 0xCC):
            return int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")
        i += 2 + int.from_bytes(b[i + 2:i + 4], "big")
    sys.exit("No es un JPEG que se pueda leer: " + ruta)


def elige_portada(pt):
    """El plan de la portada con su estilo ya decidido y el crédito que le toca."""
    e = ESTILO or pt.get("estilo") or GE_vertical()["revista"]["portada"]
    if e not in ESTILOS:
        sys.exit("Estilo de portada desconocido: %s (hay %s)" % (e, " y ".join(ESTILOS)))
    if e == "ilustrada":
        return dict(pt, estilo=e)
    f = pt.get("foto") or {}
    falta = [k for k in ("src", "alt", "credito", "source") if not f.get(k)]
    if falta:
        sys.exit("La portada es a sangre y al plan le falta en portada.foto: %s. Si no hay foto que valga, pon \"estilo\": \"ilustrada\" con su dibujo y dilo al entregar." % ", ".join(falta))
    m = medidas_jpeg(os.path.join(REV, "portadas", f["src"]))
    if m[0] < FOTO_MIN[0] or m[1] < FOTO_MIN[1]:
        sys.exit("La foto de portada mide %d × %d y hacen falta al menos %d × %d" % (m + FOTO_MIN))
    return dict(pt, estilo=e, credito=f["credito"])


def semanal_cfg():
    """Nombre, ISSN y datos del semanario (verticals → revista.semanal; cambio moticias-semanal, 1-1-2027)."""
    return (_json("verticals", "movilidad.json").get("revista") or {}).get("semanal") or {}


def portada(pt, lomo, sobre, dibujo, cls="", nombre=""):
    """La primera página, igual para la semanal y los informes. `dibujo` es el SVG del estilo «ilustrada».
    `nombre`: la palabra que, con el logotipo, forma el título de la publicación («Semanal»)."""
    if pt["estilo"] == "sangre":
        f = pt["foto"]
        arte = '<img src="portadas/%s" alt="%s" style="object-position:%s">' % (E(f["src"]), E(f["alt"]), E(f.get("foco", "50% 50%")))
        cls = (cls + " gran-foto").strip()
    else:
        with open(os.path.join(REV, "portadas", dibujo), encoding="utf-8") as x:
            arte = x.read()
    return ('<section class="pag portada%s">%s<div class="arte">%s</div>%s' + ('<div class="nombre">%s</div>' % E(nombre) if nombre else "") + '<div class="sobre"><span>%s</span></div>'
            '<div class="llamada"><span class="k">%s</span><h1>%s</h1><p>%s</p></div><div class="otras">%s</div></section>') % (
        " " + cls if cls else "", carril(lomo), arte, MARCA_NEG, E(sobre), E(pt["antetitulo"]), "<br>".join(E(x) for x in pt["titular"]), E(pt["texto"]),
        "".join('<div><span class="k">%s</span>%s</div>' % (E(x["k"]), E(x["texto"])) for x in pt["llamadas"]))


def plan_semanal(s):
    num = _json("revista", "numeros", s + ".json")
    num["portada"] = elige_portada(num["portada"])
    if semana(fecha(num["fecha"])) != s:
        sys.exit("El plan %s dice que sale el %s, que es la %s" % (s, num["fecha"], semana(fecha(num["fecha"]))))
    return num


def semanal(sem):
    v = GE_vertical()
    num = plan_semanal(sem)
    d0, d1 = fecha(num["desde"]), fecha(num["hasta"])
    num["pie"] = "MOTICIAS · %s · %s" % (rotulo_semana(sem).split(" · ")[0], larga(fecha(num["fecha"]), False))
    ini = datetime.datetime.combine(d0, datetime.time(), T_Z)
    fin = min(datetime.datetime.combine(d1, datetime.time(23, 59, 59), T_Z), datetime.datetime.now(T_Z))
    arts = {a["id"]: a for a in publicadas(v, ini, fin)}
    errores, usadas, creditos = [], set(), []

    def pieza(i):
        c = [a for k, a in arts.items() if k == i]
        if not c:
            errores.append("No está publicada en la semana (o no puede ir): " + i)
            return None
        return c[0]
    for p in num["paginas"]:
        if p["tipo"] in ("articulo", "voz"):
            a = pieza(p["pieza"])
            for g in ("grafico", "grafico_final"):
                if a and p.get(g):
                    errores += ["Número que no está en la pieza: " + x for x in comprobar_graficos(p[g], a)]
            s = (a or {}).get("image", {}).get("src") if p.get("foto", True) and not p.get("grafico") else None
            if s and s in usadas:
                errores.append("Foto repetida: " + s)
            if s:
                usadas.add(s)
                creditos.append(a)
    for i in [x["pieza"] for p in num["paginas"] for x in p.get("cifras", []) + p.get("piezas", [])] + [x for p in num["paginas"] for x in p.get("mapa", [])]:
        pieza(i)
    if errores:
        sys.exit("\n".join(errores))
    num["paginas"] = en_orden(num, arts)
    pt = num["portada"]
    S = semanal_cfg()
    TIT = S.get("titulo") or "MOTICIAS · Revista"
    out = [portada(pt, "%s · %s%s" % (TIT, rotulo_semana(sem), " · prueba" if num.get("prueba") else ""), larga(fecha(num["fecha"]), False), pt.get("ilustracion"), nombre=S.get("palabra", ""))]
    for p in num["paginas"]:
        t = p["tipo"]
        if t == "sumario":
            filas, trio, grupo = "", "", None
            fila = [q for q in num["paginas"] if q["tipo"] == "articulo"]
            por = {}
            for q in fila:
                por.setdefault(medio(arts[q["pieza"]]), []).append(q)
            solas = [x[-1] for x in por.values() if len(x) % 2]  # la impar de cada medio ocupa el ancho entero
            for q in num["paginas"]:
                g = apartado(arts[q["pieza"]])["medio"] if q["tipo"] == "articulo" else {"id": "", "nombre": "Además"} if q["tipo"] == "cifras" or q.get("titulo") else None
                if g and g["id"] != grupo and q["tipo"] not in ("sumario", "voz", "contra"):
                    filas += '<h3 class="med %s">%s</h3>' % (g["id"], E(g["nombre"]))
                    grupo = g["id"]
                a_ = q["tipo"] in ("articulo", "voz")
                if q["tipo"] in ("articulo", "voz"):
                    a = arts[q["pieza"]]
                    k, ti, tx, cl, i = ("La voz del editor" if q["tipo"] == "voz" else rotulo(a, q.get("seccion"))), q.get("titular") or a["title"], q.get("resumen") or frases(a["summary"], 150), medio(a), a["id"]
                elif q.get("titulo"):
                    k, ti, tx, cl, i = q["seccion"], q["titulo"], q["entradilla"], "", q["tipo"]
                else:
                    continue
                una = '<a class="%s"><span class="n" data-pag="%s"></span><div><span class="k">%s</span><h2>%s</h2><p>%s</p></div></a>' % ("%s%s" % (cl, " voz" if q["tipo"] == "voz" else " sola" if q in solas else "") if a_ else "corta", E(i), E(k), E(ti), E(tx))
                if a_:
                    filas += una
                else:
                    trio += una
            filas += '<div class="trio">%s</div>' % trio
            out.append('<section class="pag sumario">%s<h1>En este número</h1><div class="sum">%s</div><div class="mancheta"><div><b>MOTICIAS, con M de Movilidad</b>Noticias, análisis y normas del transporte de personas y mercancías por tierra, mar y aire.</div>'
                       '<div><b>%s</b>Semanario · %s<br>Editor jefe: Rainer Uphoff<br>Redactor responsable: G. Jordan</div><div><b>Edita %s</b>%s · www.moticias.com/%s/<br>© %d Avionline S.L. y moticias.com</div></div>%s</section>' % (
                           carril("Sumario"), filas, E(TIT), E(S.get("issn", "")), E(S.get("editor", "Avionline S.L.")), E(S.get("direccion", "").replace("Calle ", "").replace(" (España)", "")), E(S.get("slug", "semanal")), d1.year, pie(num["pie"])))
        elif t in ("articulo", "voz"):
            out.append(p_articulo(p, arts[p["pieza"]], num))
        elif t == "cifras":
            c = ""
            for x in p["cifras"]:
                a = arts[x["pieza"]]
                if x["numero"] not in json.dumps([a["key_data"], a["title"], a["summary"], a["body_md"]], ensure_ascii=False):
                    sys.exit("La cifra %s no está en %s" % (x["numero"], a["id"]))
                c += '<a href="%s"><div class="cifra">%s<small> %s</small></div><p>%s</p><span class="fuente">%s</span></a>' % (E(url(a)), E(x["numero"]), E(x.get("unidad", "")), E(x["texto"]), E(x["fuente"]))
            ms = [arts[i] for i in p["mapa"]]
            lis = "".join('<li><b>%d</b><a href="%s">%s</a></li>' % (i, E(url(a)), E(p["rotulos"][i - 1])) for i, a in enumerate(ms, 1))
            out.append('<section class="pag oscura" data-id="cifras">%s<h1 class="titpag">%s</h1><p class="entr">%s</p><div class="cifras">%s</div><div class="mapa"><p class="k" style="color:var(--claro)">Dónde ha pasado</p>%s<ol>%s</ol></div>%s</section>' % (
                carril("La semana"), E(p["titulo"]), E(p["entradilla"]), c, mapa(ms), lis, pie(num["pie"], MARCA_NEG)))
        elif t == "breves":
            c = ""
            for m, (nom, col) in MEDIOS.items():
                ps = [x for x in p["piezas"] if medio(arts[x["pieza"]]) == m]
                if ps:
                    c += '<h3 style="--c:%s">%s</h3>' % (col, nom)
                for x in ps:
                    a = arts[x["pieza"]]
                    c += '<div class="bv" data-quitable="%d"><a href="%s"><b>%s</b><p>%s</p></a>%s</div>' % (x.get("orden", 1), E(url(a)), E(x.get("titular") or a["title"]), E(frases(a["summary"], x.get("largo", 230))), compartir(a))
            out.append('<section class="pag" data-id="breves">%s<h1 class="titpag">%s</h1><p class="entr">%s</p><div class="breves ajusta" data-nombre="breves">%s</div>%s</section>' % (carril("La semana en breve"), E(p["titulo"]), E(p["entradilla"]), c, pie(num["pie"])))
        elif t == "agenda":
            ag = {x["id"]: x for x in _carpeta("agenda")}
            ev = {x["id"]: x for x in _carpeta("eventos")}
            c = ""
            for x in p["citas"]:
                y = ag.get(x["id"]) or ev.get(x["id"])
                if not y or y.get("estado") in ("retirado", "propuesto"):
                    sys.exit("La cita no está en data/agenda ni en data/eventos: " + x["id"])
                d = fecha(y.get("date") or y["inicio"])
                en = y.get("url") or (y.get("fuentes") or [{}])[0].get("url") or WEB
                c += '<a href="%s"><div class="f">%d<small>%s</small></div><div><b>%s</b><p>%s</p></div></a>' % (E(en), d.day, MESES[d.month - 1][:3], E(x["titulo"]), E(x["texto"]))
            cr = "".join("<p>«%s»: %s</p>" % (E(a["image"]["alt"].split(" (imagen")[0]), E(credito(a)[6:])) for a in creditos)
            out.append('<section class="pag" data-id="agenda">%s<h1 class="titpag">%s</h1><p class="entr">%s</p><div class="agenda">%s</div><div style="margin-top:auto"><p class="k" style="margin-bottom:2.5mm">Cómo se ha hecho este número</p><div class="creditos"><p>%s</p><p>%s</p>%s</div></div>%s</section>' % (
                carril("Lo que viene"), E(p["titulo"]), E(p["entradilla"]), c, E(num["nota"]), E(pt["credito"]), cr, pie(num["pie"])))
        elif t == "contra":
            out.append('<section class="pag contra">%s%s<div><h1>%s</h1><p style="margin-top:7mm">%s</p></div><div class="qr"><span data-qr="%s/"></span><p style="font-size:12pt">%s</p></div></section>' % (
                carril(""), MARCA_NEG, "<br>".join(E(x) for x in p["titular"]), E(p["texto"]), WEB, E(p["pie"])))
    return a_pdf("revista-moticias-" + sem, "%s · %s" % (TIT, rotulo_semana(sem)), "".join(out))


def GE_vertical():
    return _json("verticals", "movilidad.json")


# ---------- diario ----------
def numero_diario(ed):
    """El diario lleva el número de la edición de la web; la semanal, el de la semana del año."""
    if not ed.get("number"):
        sys.exit("La edición no tiene número: el diario no sale sin él")
    return "MOTICIAS · Diario n.º %d" % ed["number"]


def diario(d, h):
    if not laborable(d):
        print("festivo: el %s no sale el diario" % larga(d))
        return 3
    v = GE_vertical()
    ayer = d - datetime.timedelta(days=1)
    while not laborable(ayer):
        ayer -= datetime.timedelta(days=1)
    hasta = datetime.datetime.combine(d, h, T_Z)
    arts = publicadas(v, datetime.datetime.combine(ayer, h, T_Z), hasta)
    f = os.path.join(ROOT, "data", "editions", d.isoformat() + ".json")
    if not os.path.exists(f):
        sys.exit("La edición de %s no está cerrada todavía: no hay diario" % d.isoformat())
    ed = _json("data", "editions", d.isoformat() + ".json")
    lead = next((a for a in arts if a["id"] == ed["lead_id"]), None) or max(arts, key=lambda a: (peso(a), a["date"], a["id"]), default=None) or sys.exit("No hay piezas publicadas para el diario")
    ana = next((a for a in arts if a["id"] == ed.get("analysis_id") and a is not lead), None) or next((a for a in ordenar(arts) if a is not lead and a["kind"] in ("analisis", "opinion", "reportaje")), None)
    resto = ordenar([a for a in arts if a is not lead])
    # las tres fotos, a las piezas más importantes; cada una sale en su sitio del orden
    vistas, fotos = {(lead.get("image") or {}).get("src")}, []
    for a in sorted(resto, key=lambda a: -peso(a)):
        s = (a.get("image") or {}).get("src")
        if len(fotos) < 3 and a is not ana and s not in vistas and foto(a):
            vistas.add(s)
            fotos.append(a)
    flujo, indice, m0, d0 = "", {}, None, None
    for a in resto:
        x = apartado(a)
        m, mo = x["medio"], x["modo"]
        if m["id"] != m0:
            flujo += '<h3 class="med" style="--c:%s">%s</h3>' % ("var(--gris)" if m["id"] == "varios" else MEDIOS[m["id"]][1], E(m["nombre"]))
            m0, d0 = m["id"], None
        k = (m["id"], mo["id"] if mo else "")
        if k != d0 and mo:
            flujo += '<h4 class="mod" data-m="%s-%s">%s</h4>' % (k[0], k[1], E(mo["nombre"]))
        d0 = k
        indice.setdefault(m["id"], []).append((k, mo["corto"] if mo else m["nombre"]))
        cita = re.search(r"^>>?\s*(.+)$", a["body_md"], re.M) if a is ana else None
        flujo += '<div class="np%s" data-imp="%d" data-m="%s-%s" data-id="%s">%s<a href="%s">%s<b class="t">%s<i>.</i></b> <span class="l">%s</span><span class="c">%s</span></a> %s%s</div>' % (
            " ana" if a is ana else "", peso(a), k[0], k[1], E(a["id"]),
            '<span class="k">%s · %s</span>' % ("La voz del editor" if a["kind"] == "opinion" else "El análisis", E(a["author"])) if a is ana else "",
            E(url(a)), '<img src="file://%s" alt="%s">' % (E(foto(a)), E(a["image"]["alt"])) if a in fotos else "",
            E(a["title"].rstrip(".")), E(frases(a["summary"], 215)), E(frases(a["summary"], 120)), compartir(a),
            '<p class="cita">%s</p>' % linea(cita.group(1)) if cita else "")
    fl = foto(lead)
    cif = GE.cifras_clave(lead)
    if len(cif) < 3:
        otro = max(arts, key=lambda a: (len(GE.cifras_clave(a)) >= 4, peso(a)))
        cif = GE.cifras_clave(otro)
    else:
        otro = lead
    unidad = lambda c: c["texto"] if len(c["texto"]) <= 13 else c["numero"]  # noqa: E731
    tira = "".join('<div><div class="cifra">%s</div><p>%s</p></div>' % (E(unidad(c)), E(c["etiqueta"])) for c in cif[:3])
    if tira:
        tira = '<a class="k" href="%s">En cifras · %s</a>%s' % (E(url(otro)), E((otro.get("kicker") or "").split(" · ")[-1]), tira)
    doc = ed.get("document") or {}
    col = lambda nom, c, filas: '<div style="--c:%s"><b>%s</b>%s</div>' % (c, E(nom), "".join('<a href="#%s"><span>%s</span><i data-ir="%s"></i></a>' % (E(k), E(t), E(k)) for k, t in filas))  # noqa: E731
    toc = "".join(col(MEDIOS[m][0], MEDIOS[m][1], dict.fromkeys(("%s-%s" % k, t) for k, t in indice[m])) for m in ("tierra", "mar", "aire") if m in indice)
    toc += col("Además", "var(--gris)", [("%s-%s" % k, t) for k, t in dict.fromkeys(indice.get("varios", []))] + [("documento", "Documento del día")] * bool(doc.get("title")) + [("fechas", "Fechas que vienen")])
    # La portada sigue el modelo que eligió Rainer (1-1-2027, cambio portada-del-diario): la noticia del día con foto y texto a dos columnas;
    # a la derecha, cuatro llamadas con su apartado y su página, y el análisis en caja oscura; debajo, tres cifras.
    parr, n = [], 0
    for q in re.split(r"\n\s*\n", lead.get("body_md") or ""):
        q = q.strip()
        if not q or q[0] in "#>|-*" or q.startswith("!["):
            if parr:
                break
            continue
        if parr and n + len(q.split()) > 150:
            break
        parr.append(q)
        n += len(q.split())
    texto = "".join("<p>%s</p>" % linea(re.sub(r"\s+", " ", q)) for q in parr)
    llam = [a for a in sorted(resto, key=lambda a: (-peso(a), a["date"], a["id"])) if a is not ana][:4]
    rot = lambda a: (apartado(a)["modo"] or apartado(a)["medio"])["nombre"]  # noqa: E731
    der1 = "".join('<a class="ll" href="%s"><span class="k">%s</span><b>%s</b>%s<i data-pg="%s"></i></a>' % (
        E(url(a)), E(rot(a)), E(a["title"].rstrip(".")), '<span class="r">%s</span>' % E(frases(a["summary"], 105)) if i < 1 else "", E(a["id"])) for i, a in enumerate(llam))
    if ana:
        der1 += '<a class="ll osc" href="%s"><span class="k">%s · %s</span><b>%s</b><i data-pg="%s"></i></a>' % (
            E(url(ana)), "La voz del editor" if ana["kind"] == "opinion" else "El análisis", E(ana["author"]), E(ana["title"].rstrip(".")), E(ana["id"]))
    p1 = ('<section class="pag diario">%s<header class="dcab">%s<div><b>El diario de la mañana</b>%s<br>Edición n.º %s · cierre %s</div></header>'
          '<div class="pmod"><div class="pmi"><div class="fk"><span class="k">%s</span>%s</div><h1><a href="%s">%s</a></h1><p class="en">%s</p>%s<div class="ptx">%s</div>'
          '<p class="sigue"><a href="%s">Sigue en moticias.com, con sus fuentes</a></p></div><div class="pmd">%s</div></div>'
          '<div class="tira tres">%s</div><nav class="hoy"><h2>Hoy</h2>%s</nav><div class="flujo"></div>%s</section>') % (
        carril(DIAS[d.weekday()]), MARCA, E(larga(d)), E(ed.get("number")), E(ed.get("closed_at") or h.strftime("%H:%M")),
        E(lead["kicker"]), compartir(lead), E(url(lead)), E(lead["title"]), E((lead.get("subtitle") or "").strip() or frases(lead["summary"], 200)),
        '<figure class="foto"><img src="file://%s" alt="%s"><figcaption>%s</figcaption></figure>' % (E(fl), E(lead["image"]["alt"]), E(credito(lead))) if fl else "",
        texto, E(url(lead)), der1, tira, toc, pie(numero_diario(ed)))
    der = ""
    if doc.get("title"):
        der += '<div class="boe" id="documento" data-ancla="documento"><span class="k">El documento del día</span><p style="font:600 11pt/1.16 Newsreader;margin:1.2mm 0 1.6mm"><a href="%s">%s</a></p><p style="font-size:7.8pt;line-height:1.36">%s</p></div>' % (E(doc["url"]), E(doc["title"]), E(frases((doc.get("summary") or "").replace("\n", " "), 330)))
    pz = [x for x in _carpeta("agenda") if d.isoformat() <= x["date"] <= (d + datetime.timedelta(days=30)).isoformat()]
    pz.sort(key=lambda x: (x["date"], x.get("kind") != "vigor"))
    vis, fil = set(), []
    for x in pz:
        if x["date"] not in vis and not re.match(r"Retirad", x["title"]):
            vis.add(x["date"])
            fil.append(x)
    der += '<div class="pz" id="fechas" data-ancla="fechas"><h4>Fechas que vienen</h4><div class="ajusta" data-nombre="fechas">%s</div></div>' % "".join('<a class="it" data-quitable="%d" href="%s"><b>%d<small>%s</small></b><span>%s</span></a>' % (100 + i, E(x.get("url") or WEB), fecha(x["date"]).day, MESES[fecha(x["date"]).month - 1][:3], E(x["title"])) for i, x in enumerate(fil[:8]))
    tk = ed.get("ticker") or []
    abajo = '<div style="flex:none;margin-top:4mm"><h4 style="font:700 12.5pt/1 Newsreader;border-bottom:.35mm solid;padding-bottom:1.4mm;margin-bottom:2mm">En el BOE</h4><div style="columns:3;column-gap:5mm">%s</div></div>' % "".join('<a class="it" style="display:block;break-inside:avoid;font-size:7.6pt;line-height:1.36;margin-bottom:2mm" href="%s">%s</a>' % (E(x["url"]), E(x["text"])) for x in tk[:4]) if tk else ""
    cr = "Fotos: " + "; ".join("%s (%s)" % (a["image"]["credit"], a["image"].get("license") or "") for a in fotos) + "." if fotos else ""
    p2 = ('<section class="pag diario">%s<div class="flujo"></div><div class="fin">%s</div>%s'
          '<p class="fuente" style="margin-top:3mm;flex:none"><span data-mas></span>Hecho con lo publicado en moticias.com; cada titular lleva a su pieza, con sus fuentes. %s © %d Avionline S.L. y moticias.com</p>%s</section><template id="flujo">%s</template>') % (
        carril("con M de Movilidad"), der, abajo, E(cr), d.year, pie("%s · %s" % (numero_diario(ed), larga(d))), flujo)
    return a_pdf("diario-moticias-" + d.isoformat(), "%s · %s" % (numero_diario(ed), larga(d)), p1 + p2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("que", choices=["diario", "semanal", "laborable"])
    ap.add_argument("--fecha", default=datetime.datetime.now(T_Z).date().isoformat())
    ap.add_argument("--hora", default="07:45")
    ap.add_argument("--portada", choices=ESTILOS, help="solo la semanal: para probar o rehacer un número con el otro estilo")
    a = ap.parse_args()
    global ESTILO
    ESTILO = a.portada
    if a.que == "laborable":
        s = laborable(fecha(a.fecha))
        print("sí" if s else "no")
        return 0 if s else 3
    if a.que == "semanal":
        return semanal(semana(fecha(a.fecha)))
    return diario(fecha(a.fecha), datetime.time.fromisoformat(a.hora))


if __name__ == "__main__":
    sys.exit(main())
