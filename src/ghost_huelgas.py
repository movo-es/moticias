#!/usr/bin/env python3
"""Página fija de huelgas del transporte: moticias.com/huelgas/ (cambio pagina-de-huelgas, 25-12-2026, sí de Rainer por tarjeta).

Los datos viven en `data/huelgas/huelgas.json` (un elemento por convocatoria, cada una con su fuente y su fecha de comprobación).
La revisa cada día la redacción (`.claude/commands/huelgas-revisar.md`) y la publica el cron `ghost_al_dia`, que la rehace cuando
cambian los datos y una vez al día, porque el calendario avanza y lo que termina baja solo a «Terminadas». Nunca se borra una huelga.

  python3 -I src/ghost_huelgas.py validar              # comprueba los datos; sale con error si algo no cuadra
  python3 -I src/ghost_huelgas.py toca                 # ¿falta la revisión de hoy?
  python3 -I src/ghost_huelgas.py vista [AAAA-MM-DD]   # vista previa en work/huelgas/huelgas.html
"""
import datetime
import hashlib
import html
import json
import os
import re
import sys
import zoneinfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ghost_legales import MESES, fecha_larga  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA = os.path.join(ROOT, "data", "huelgas", "huelgas.json")
BASE = "https://www.moticias.com"
SLUG = "huelgas"
TITULO = "Huelgas del transporte en España"
GUIA = "huelgas-en-el-transporte-quien-fija-los-servicios-minimos-q7hm"
FOTO = "panel-informacion-estacion.jpg"
FOTO_ALT = "Panel de salidas de una estación con horarios y destinos (imagen de archivo)"
FOTO_CREDITO = "Foto: VicunaR, CC BY-SA 2.0"
FOTO_ORIGEN = "https://www.flickr.com/photos/144510328@N03/37403629930"
DIAS = 42  # seis semanas en el calendario
HORA_TOPE = 13  # a esta hora de Madrid la revisión del día ya tiene que estar hecha
E = html.escape

MEDIOS = {"tierra": "Por tierra", "aire": "En los aeropuertos", "mar": "En los puertos"}
ESTADOS = {"pendiente": "Sin ratificar", "convocada": "Convocada", "suspenso": "En suspenso", "anunciada": "Sin fecha", "desconvocada": "Desconvocada"}
ORDEN = {"en_marcha": 0, "convocada": 1, "pendiente": 2, "suspenso": 3, "anunciada": 4}
ROTULOS = dict(ESTADOS, en_marcha="En marcha", terminada="Terminada")
TIPOS_FUENTE = ("oficial", "sindicato", "empresa", "prensa")
# A qué servicios y a qué sitios toca. La página no lo enseña: lo lee el calendario de imprevistos de Conocimiento (cambio `huelgas-que-afectan`).
SERVICIOS = ("metro", "tranvia", "tren", "autobus_urbano", "autobus_interurbano", "autobus_discrecional", "taxi", "avion", "equipajes",
             "seguridad_aeropuerto", "barco", "mercancias", "carretera")

PREGUNTAS = [
    ("¿Quién fija los servicios mínimos?", "La autoridad de la que depende el servicio: el Ministerio de Transportes en los vuelos y en los trenes de competencia estatal, y la "
     "comunidad autónoma o el ayuntamiento en los suyos. No los fija el sindicato ni la empresa."),
    ("¿Con cuánta antelación se avisa de una huelga?", "Con cinco días naturales como mínimo, y con diez si la empresa presta un servicio público. Lo dice el Real Decreto-ley 17/1977."),
    ("¿Cómo sé si sale mi autobús, mi tren o mi vuelo?", "Pregunta a la empresa con tu billete delante: es quien sabe qué servicios circulan. Aquí tienes los días, "
     "las horas y los mínimos de cada convocatoria, no la lista de servicios que salen."),
    ("¿Qué quiere decir «sin ratificar» o «en suspenso»?", "«Sin ratificar»: los sindicatos la han acordado, pero falta el sí de sus órganos. «En suspenso»: hay un acuerdo y los paros "
     "solo vuelven si no se cumple. En los dos casos puede no haber huelga."),
    ("¿Cada cuánto se revisa esta página?", "Todos los días. Arriba está la fecha de la última revisión y, en cada huelga, el día en que se comprobó en su fuente."),
]

CSS = (
    ".mtx-hu{--b:#12329b;--r:#f8b0c9;--t:#10182f;--s:#4c5670;--l:#d6dcec;--f:#f4f6fc;color:var(--t);font:17px/1.5 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif}"
    ".mtx-hu *{box-sizing:border-box}.mtx-hu p{margin:0 0 10px;font:inherit}.mtx-hu h1,.mtx-hu h2,.mtx-hu h3{font-family:inherit;color:inherit;letter-spacing:-.02em;text-transform:none;margin:0}"
    ".mtx-hu a{color:var(--b);text-decoration:underline;text-underline-offset:2px}"
    ".mtx-hu .h-top{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);background:var(--b);color:#fff;border-radius:18px;overflow:hidden}"
    ".mtx-hu .h-tx{padding:clamp(24px,4.4vw,52px)}.mtx-hu h1.h-t{font-size:clamp(36px,5.6vw,64px);line-height:1;font-weight:800;color:#fff;margin:0 0 18px}"
    ".mtx-hu .h-tx p{font-size:19px;line-height:1.45;color:#e6ebfb;max-width:32em}.mtx-hu .h-rev{display:inline-block;background:var(--r);color:#3a0a1e;font-size:14px;font-weight:800;line-height:1.2;padding:8px 13px;border-radius:999px;margin:0 0 18px}"
    ".mtx-hu .h-top figure{margin:0;position:relative;min-height:260px}.mtx-hu .h-top img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;margin:0}"
    ".mtx-hu .h-top figcaption{position:absolute;right:0;bottom:0;margin:0;padding:3px 8px;background:rgba(16,24,47,.72);font-size:12px;line-height:1.4}.mtx-hu .h-top figcaption a{color:#fff;text-decoration:none}"
    ".mtx-hu .h-ojo{border-left:5px solid #b3261e;background:#fdeeed;padding:14px 18px;margin:22px 0 0;font-weight:600}"
    ".mtx-hu .h-sec{font-size:clamp(26px,3.4vw,36px);line-height:1.1;font-weight:800;margin:52px 0 8px}.mtx-hu .h-sub{color:var(--s);margin:0 0 18px}"
    ".mtx-hu .h-cal{border-top:3px solid var(--b)}.mtx-hu .h-f{display:grid;grid-template-columns:minmax(0,250px) minmax(0,1fr);gap:0 18px;align-items:center;border-bottom:1px solid var(--l);padding:9px 0;color:var(--t);text-decoration:none!important}"
    ".mtx-hu a.h-f:hover{background:var(--f)}.mtx-hu .h-f b{display:block;font-size:16px;line-height:1.25}.mtx-hu .h-f small{display:block;font-size:14px;line-height:1.3;color:var(--s)}"
    ".mtx-hu .h-g{display:grid;grid-template-columns:repeat(42,minmax(0,1fr));height:26px;background:linear-gradient(90deg,#e8edf9 50%,transparent 50%) 0 0/33.3333% 100%}"
    ".mtx-hu .h-g i{display:block;height:18px;margin:4px 1px;border-radius:3px;background:var(--b)}"
    ".mtx-hu .h-g i.d{background:repeating-linear-gradient(45deg,#7288cf 0 3px,#e4e9f8 3px 6px);box-shadow:inset 0 0 0 1px #7288cf}.mtx-hu .h-g i.p{opacity:.32}"
    ".mtx-hu .h-m{padding:8px 0 4px}.mtx-hu .h-m .h-g{height:auto;background:none;font-size:14px;line-height:1.3;color:var(--s)}.mtx-hu .h-m span{white-space:nowrap}.mtx-hu .h-m strong{color:var(--t)}"
    ".mtx-hu .h-ley{display:flex;flex-wrap:wrap;gap:6px 22px;font-size:14px;color:var(--s);margin:12px 0 0}.mtx-hu .h-ley i{display:inline-block;width:22px;height:12px;border-radius:3px;background:var(--b);margin-right:7px;vertical-align:-1px}"
    ".mtx-hu .h-ley i.d{background:repeating-linear-gradient(45deg,#7288cf 0 3px,#e4e9f8 3px 6px);box-shadow:inset 0 0 0 1px #7288cf}"
    ".mtx-hu .h-c{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin:18px 0 0}"
    ".mtx-hu article{border:1px solid var(--l);border-radius:14px;padding:22px;margin:0;scroll-margin-top:90px;display:flex;flex-direction:column}"
    ".mtx-hu .h-e{align-self:flex-start;font-size:14px;line-height:1.2;font-weight:800;padding:6px 11px;border-radius:999px;background:var(--b);color:#fff;margin:0 0 14px}"
    ".mtx-hu .h-e.convocada{background:#dfe6fb;color:#0d2470}.mtx-hu .h-e.pendiente,.mtx-hu .h-e.suspenso{background:#fdeac2;color:#4d3300}.mtx-hu .h-e.anunciada{background:#e9ecf3;color:#333d56}"
    ".mtx-hu article h3{font-size:23px;line-height:1.15;font-weight:800}.mtx-hu .h-lu{color:var(--s);margin:3px 0 12px}.mtx-hu .h-cu{font-size:19px;line-height:1.3;font-weight:700;margin:0 0 10px}"
    ".mtx-hu article ul{list-style:none;margin:0 0 12px;padding:0}.mtx-hu article li{margin:0;padding:3px 0;font-size:16px}.mtx-hu article li.x{color:var(--s);text-decoration:line-through}"
    ".mtx-hu dl{margin:0;font-size:16px}.mtx-hu dt{font-size:14px;color:var(--s);margin:8px 0 0;font-weight:600}.mtx-hu dd{margin:0}"
    ".mtx-hu .h-pie{margin:auto 0 0;padding-top:16px;font-size:14px;color:var(--s)}"
    ".mtx-hu details{border-top:1px solid var(--l);padding:14px 0}.mtx-hu details:last-of-type{border-bottom:1px solid var(--l)}.mtx-hu summary{cursor:pointer;font-weight:700;font-size:18px}.mtx-hu details p,.mtx-hu details ul{margin:10px 0 0;max-width:44em}"
    ".mtx-hu .h-nota{color:var(--s);font-size:15px;margin:26px 0 0}"
    "@media(max-width:760px){.mtx-hu .h-top{grid-template-columns:minmax(0,1fr)}.mtx-hu .h-top figure{min-height:170px;order:-1}.mtx-hu .h-c{grid-template-columns:minmax(0,1fr)}"
    ".mtx-hu .h-f{grid-template-columns:minmax(0,1fr);gap:5px}.mtx-hu .h-g i{margin:4px .5px}.mtx-hu article{padding:18px}}"
)


def hoy_madrid():
    return datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Madrid")).date()


def leer(ruta=None):
    with open(ruta or RUTA, encoding="utf-8") as f:
        return json.load(f)


def _f(iso):
    return datetime.date.fromisoformat(iso) if iso else None


def _url(u):
    return isinstance(u, str) and re.match(r"https://[^\s\"'<>]+$", u) is not None


def _num(x, a, b):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and a <= x <= b


def mal_afecta(a):
    """Qué falla en `afecta`, o None. Gravedad: 1, más tiempo de espera; 2, servicio reducido; 3, puede no haber servicio."""
    if not isinstance(a, dict) or not a.get("servicios") or any(x not in SERVICIOS for x in a["servicios"]):
        return "servicios desconocidos o sin poner"
    if a.get("gravedad") not in (1, 2, 3):
        return "la gravedad es 1, 2 o 3"
    if (a.get("todo") == "espana") == bool(a.get("lugares")):
        return "o «todo»: «espana» o una lista de lugares"
    if any(not x.get("nombre") or not _num(x.get("lat"), -90, 90) or not _num(x.get("lon"), -180, 180) or not _num(x.get("radio_km"), 1, 300) for x in a.get("lugares") or []):
        return "cada lugar lleva nombre, lat, lon y radio_km"
    return None


def sin_afecta(d):
    """Las huelgas que no dicen a quién tocan. No para la página; lo dice `validar` en pantalla."""
    return [h.get("id") for h in d.get("huelgas") or [] if "afecta" not in h and h.get("estado") != "desconvocada"]


def validar(d, hoy=None):
    """Lista de errores. Sin fuente, sin fecha de comprobación o con fechas que no cuadran, la página no se publica."""
    hoy, err, vistos = hoy or hoy_madrid(), [], set()
    try:
        if _f(d["revisada_el"]) > hoy:
            err.append("revisada_el está en el futuro")
    except (KeyError, TypeError, ValueError):
        err.append("falta revisada_el (AAAA-MM-DD)")
    for h in d.get("huelgas") or []:
        i = h.get("id") or "(sin id)"
        if not re.match(r"[a-z0-9-]+$", i) or i in vistos:
            err.append("%s: id repetido o con caracteres raros" % i)
        vistos.add(i)
        for k in ("nombre", "lugar", "cuando", "para", "convocan"):
            if not h.get(k):
                err.append("%s: falta «%s»" % (i, k))
        if h.get("medio") not in MEDIOS:
            err.append("%s: medio desconocido" % i)
        if h.get("estado") not in ESTADOS:
            err.append("%s: estado desconocido" % i)
        fuentes = h.get("fuentes") or []
        if not fuentes or any(not _url(x.get("url")) or not x.get("nombre") or x.get("tipo") not in TIPOS_FUENTE for x in fuentes):
            err.append("%s: hace falta al menos una fuente con nombre, tipo y enlace https" % i)
        elif h.get("estado") not in ("desconvocada", None) and all("transportes.gob.es" in x["url"] for x in fuentes):
            err.append("%s: la resolución del Ministerio fija los mínimos, no prueba que la huelga siga; falta quien convoca o la prensa" % i)
        try:
            ini, fin, comp = _f(h.get("inicio")), _f(h.get("fin")), _f(h.get("comprobada_el"))
            dias = [_f(x) for x in h.get("dias") or []]
            if not comp or comp > hoy:
                err.append("%s: falta comprobada_el o está en el futuro" % i)
            if ini and fin and fin < ini:
                err.append("%s: termina antes de empezar" % i)
            if dias and (not ini or not fin or min(dias) < ini or max(dias) > fin or dias != sorted(set(dias))):
                err.append("%s: los días no cuadran con inicio y fin" % i)
            if h.get("estado") == "anunciada" and (ini or dias):
                err.append("%s: «sin fecha» no lleva fechas" % i)
            if h.get("estado") in ("convocada", "pendiente", "suspenso", "desconvocada") and not ini:
                err.append("%s: falta la fecha de inicio" % i)
        except (TypeError, ValueError):
            err.append("%s: una fecha no es AAAA-MM-DD" % i)
        if "afecta" in h and mal_afecta(h["afecta"]):
            err.append("%s: afecta: %s" % (i, mal_afecta(h["afecta"])))
        m = h.get("minimos")
        if m and (not m.get("texto") or not _url(m.get("url")) or not m.get("fuente")):
            err.append("%s: los servicios mínimos llevan texto, fuente y enlace" % i)
        if h.get("pieza") and not os.path.exists(os.path.join(ROOT, "data", "articles", h["pieza"] + ".json")):
            err.append("%s: la pieza enlazada no existe" % i)
    if not d.get("huelgas"):
        err.append("no hay ninguna huelga")
    return err


def estado(h, hoy):
    """El estado que se enseña. Lo que acabó baja solo y lo que empieza pasa solo a «en marcha»; lo que está sin ratificar o en
    suspenso no cambia hasta que alguien lo compruebe: que llegue el día no quiere decir que haya huelga."""
    if h["estado"] == "desconvocada":
        return "desconvocada"
    if h.get("fin") and _f(h["fin"]) < hoy:
        return "terminada"
    if h["estado"] == "convocada" and _f(h["inicio"]) <= hoy:
        return "en_marcha"
    return h["estado"]


def para_el(h, dia):
    """¿Hay paro ese día?"""
    if h["estado"] in ("anunciada", "desconvocada") or not h.get("inicio"):
        return False
    if dia < _f(h["inicio"]) or (h.get("fin") and dia > _f(h["fin"])):
        return False
    if h.get("dias"):
        return dia.isoformat() in h["dias"]
    return not h.get("dias_semana") or dia.weekday() in h["dias_semana"]


def _lista(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " y " + xs[-1]


def _corto(h):
    return h.get("lugar_corto") or h["lugar"]


def _dia_mes(d):
    return "%d de %s" % (d.day, MESES[d.month - 1])


def respuesta(vivas, hoy):
    """Respuesta directa: cuántas hay, en qué estado y cuál es la próxima en empezar. Todo sale de los datos."""
    n = {k: sum(1 for _, e in vivas if e == k) for k in ORDEN}
    partes = [t % n[k] if n[k] > 1 else u for k, t, u in (
        ("en_marcha", "%d en marcha", "una en marcha"), ("convocada", "%d convocadas con fecha", "una convocada con fecha"),
        ("pendiente", "%d sin ratificar", "una sin ratificar"), ("suspenso", "%d en suspenso", "una en suspenso"),
        ("anunciada", "%d anunciadas sin fecha", "una anunciada sin fecha")) if n[k]]
    if not vivas:
        return "A %s no consta ninguna huelga del transporte convocada en España. Esta página se revisa todos los días y cada convocatoria lleva sus fechas, sus servicios mínimos y el enlace a su fuente." % fecha_larga(hoy.isoformat())
    t = "A %s seguimos %s que afectan al transporte en España: %s." % (fecha_larga(hoy.isoformat()), "una huelga" if len(vivas) == 1 else "%d huelgas" % len(vivas), _lista(partes))
    prox = sorted((h["inicio"], h["nombre"], _corto(h), e) for h, e in vivas if e in ("convocada", "pendiente") and _f(h["inicio"]) > hoy)
    if prox:
        t += " La próxima en empezar: %s (%s), el %s%s." % (prox[0][1][0].lower() + prox[0][1][1:], prox[0][2], _dia_mes(_f(prox[0][0])), ", si se ratifica" if prox[0][3] == "pendiente" else "")
    return t + " Cada una lleva sus días, sus servicios mínimos y el enlace a su fuente."


def _tramos(h, lunes, hoy):
    """Días seguidos con paro dentro del calendario, partidos en hoy para atenuar lo pasado: [(columna, largo, pasado)]."""
    r = []
    for n in range(DIAS):
        dia = lunes + datetime.timedelta(days=n)
        if not para_el(h, dia):
            continue
        pasado = dia < hoy
        if r and r[-1][0] + r[-1][1] == n and r[-1][2] == pasado:
            r[-1][1] += 1
        else:
            r.append([n, 1, pasado])
    return r


def calendario(vivas, hoy):
    lunes = hoy - datetime.timedelta(days=hoy.weekday())
    fin = lunes + datetime.timedelta(days=DIAS - 1)
    semanas = "".join('<span style="grid-column:%d/span 7">%s</span>' % (s * 7 + 1, "%d %s" % (x.day, "<strong>%s</strong>" % MESES[x.month - 1][:3] if s == 0 or x.day <= 7 else ""))
                      for s in range(DIAS // 7) for x in [lunes + datetime.timedelta(days=s * 7)])
    filas = ""
    for h, e in vivas:
        tr = _tramos(h, lunes, hoy)
        if not tr:
            continue
        duda = " d" if e in ("pendiente", "suspenso") else ""
        filas += ('<a class="h-f" href="#%s"><span><b>%s</b><small>%s</small></span><span class="h-g" aria-hidden="true">%s</span></a>'
                  % (h["id"], E(h["nombre"]), E(_corto(h)),
                     "".join('<i class="%s" style="grid-column:%d/span %d"></i>' % ((("p" if pas else "") + duda).strip(), c + 1, n) for c, n, pas in tr)))
    if not filas:
        return ""
    return ('<h2 class="h-sec" id="calendario">Qué días hay paros</h2><p class="h-sub">Del %s al %s. Cada columna es una semana, de lunes a domingo. Toca una huelga para ver sus horas.</p>'
            '<div class="h-cal"><div class="h-f h-m" aria-hidden="true"><span></span><span class="h-g">%s</span></div>%s</div>'
            '<div class="h-ley"><span><i></i>Día con paro convocado</span><span><i class="d"></i>Puede no hacerse: sin ratificar o en suspenso</span></div>'
            % (_dia_mes(lunes), _dia_mes(fin), semanas, filas))


def _titulo_pieza(pid):
    try:
        with open(os.path.join(ROOT, "data", "articles", pid + ".json"), encoding="utf-8") as f:
            a = json.load(f)
        return a["title"] if a.get("status") == "publicado" else None
    except (OSError, ValueError, KeyError):
        return None


def _enlace(u, t):
    fuera = "" if u.startswith(BASE) else ' target="_blank" rel="noopener"'
    return '<a href="%s"%s>%s</a>' % (E(u), fuera, E(t))


def _minimos(h, e, hoy):
    m = h.get("minimos")
    if not m:
        return "Todavía no nos constan."
    caduca = " Ese plazo ya ha pasado: hace falta una resolución nueva." if m.get("hasta") and _f(m["hasta"]) < hoy else ""
    return "%s%s %s" % (E(m["texto"]), caduca, _enlace(m["url"], "Resolución oficial" if m.get("oficial") else "Según " + m["fuente"]))


def ficha(h, e, hoy):
    datos = [("Quién para", E(h["para"]) + "."), ("Quién convoca", E(h["convocan"]) + "."), ("Por qué", E(h["motivo"]) if h.get("motivo") else ""),
             ("Servicios mínimos", _minimos(h, e, hoy)), ("Qué falta por saber", E(h["falta"]) if h.get("falta") else "")]
    t = _titulo_pieza(h["pieza"]) if h.get("pieza") else None
    if t:
        datos.append(("Nuestra noticia", _enlace("%s/%s/" % (BASE, h["pieza"]), t)))
    return ('<article id="%s"><span class="h-e %s">%s</span><h3>%s</h3><p class="h-lu">%s</p><p class="h-cu">%s</p>%s<dl>%s</dl><p class="h-pie">Comprobada el %s en: %s</p></article>'
            % (h["id"], e, ROTULOS[e], E(h["nombre"]), E(h["lugar"]), E(h["cuando"]), "<ul>%s</ul>" % "".join("<li>%s</li>" % E(x) for x in h["horario"]) if h.get("horario") else "",
               "".join("<dt>%s</dt><dd>%s</dd>" % (a, b) for a, b in datos if b), _dia_mes(_f(h["comprobada_el"])), _lista([_enlace(x["url"], x["nombre"]) for x in h["fuentes"]])))


def construir(d, hoy=None, foto=None):
    from ediciones_especiales import CSS_CABECERA, JS_CABECERA, _ld
    hoy = hoy or hoy_madrid()
    todas = [(h, estado(h, hoy)) for h in d["huelgas"]]
    vivas = sorted((x for x in todas if x[1] in ORDEN), key=lambda x: (x[0]["lugar"] != "Toda España", ORDEN[x[1]], x[0].get("fin") or "9999", x[0].get("inicio") or "9999", x[0]["nombre"]))
    pasadas = sorted((x for x in todas if x[1] not in ORDEN), key=lambda x: x[0].get("fin") or x[0].get("inicio") or "", reverse=True)
    rev, resp = _f(d["revisada_el"]), respuesta(vivas, hoy)
    ojo = ('<p class="h-ojo">La última revisión es del %s. Antes de viajar, comprueba el estado de la huelga en su fuente.</p>' % fecha_larga(d["revisada_el"])) if (hoy - rev).days > 1 else ""
    img = ('<figure><img src="%s" alt="%s" width="1024" height="576" fetchpriority="high"><figcaption>%s</figcaption></figure>' % (E(foto), E(FOTO_ALT), _enlace(FOTO_ORIGEN, FOTO_CREDITO))) if foto else ""
    fichas = ""
    for m, nombre in MEDIOS.items():
        suyas = [ficha(h, e, hoy) for h, e in vivas if h["medio"] == m]
        if suyas:
            nota = (d.get("notas") or {}).get(m)
            fichas += '<h2 class="h-sec" id="%s">%s</h2>%s<div class="h-c">%s</div>' % (m, nombre, '<p class="h-sub">%s</p>' % E(nota) if nota else "", "".join(suyas))
    ya = "".join("<li><b>%s</b>, %s: %s. %s. %s</li>" % (E(h["nombre"]), E(h["lugar"]), E(h["cuando"]), ROTULOS[e], _enlace(h["fuentes"][0]["url"], h["fuentes"][0]["nombre"])) for h, e in pasadas)
    tg = _titulo_pieza(GUIA)
    cuerpo = ('<section class="h-top"><div class="h-tx"><span class="h-rev">Revisada el %s</span><h1 class="h-t">%s</h1><p>%s</p></div>%s</section>%s'
              % (fecha_larga(d["revisada_el"]), E(TITULO), E(resp), img, ojo)
              + calendario(vivas, hoy) + fichas
              + ("<h2 class=\"h-sec\">Las que ya no siguen</h2><details><summary>Terminadas y desconvocadas (%d)</summary><ul>%s</ul></details>" % (len(pasadas), ya) if pasadas else "")
              + '<h2 class="h-sec">Preguntas</h2>' + "".join("<details><summary>%s</summary><p>%s</p></details>" % (E(a), E(b)) for a, b in PREGUNTAS)
              + ('<p class="h-nota">%s</p>' % E(d["notas"]["fuentes"]) if (d.get("notas") or {}).get("fuentes") else "")
              + '<p class="h-nota">%sDónde miramos cada día: los servicios mínimos del Ministerio de Transportes en %s y en %s, y las páginas de los sindicatos y las empresas. '
                'Recogemos las huelgas de las que tenemos una fuente comprobada; puede haber otras locales que no estén aquí.</p>'
              % ("Para saber más: %s. " % _enlace("%s/%s/" % (BASE, GUIA), tg) if tg else "",
                 _enlace("https://www.transportes.gob.es/aviacion-civil/informacion-util-al-pasajero/huelga-servicios-minimos", "aviación"),
                 _enlace("https://www.transportes.gob.es/transporte-terrestre/resoluciones-de-servicios-minimos-ferroviarios", "ferrocarril")))
    datos = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": TITULO, "url": "%s/%s/" % (BASE, SLUG), "description": resp, "inLanguage": "es-ES", "dateModified": d["revisada_el"],
              "publisher": {"@type": "Organization", "name": "MOTICIAS", "url": BASE + "/"},
              "mainEntity": {"@type": "ItemList", "numberOfItems": len(vivas), "itemListElement": [
                  {"@type": "ListItem", "position": n + 1, "name": "%s, %s: %s" % (h["nombre"], h["lugar"], h["cuando"]), "url": "%s/%s/#%s" % (BASE, SLUG, h["id"])} for n, (h, _) in enumerate(vivas)]}},
             {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                 {"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in PREGUNTAS]}]
    ld = "".join(_ld(x) for x in datos)
    huella = hashlib.sha1((TITULO + CSS + cuerpo + ld).encode("utf-8")).hexdigest()[:12]
    return {"title": TITULO, "slug": SLUG,
            "html": '<!--kg-card-begin: html--><div class="mtx-edicion mtx-hu" data-huella="%s" data-titulo="%s"><style>%s</style>%s%s</div><!--kg-card-end: html-->' % (huella, E(TITULO), CSS, cuerpo, JS_CABECERA),
            "custom_excerpt": resp.rsplit(" Cada una", 1)[0][:300], "codeinjection_head": CSS_CABECERA + ld, "feature_image": foto or None,
            "meta_title": "Huelgas de transporte: calendario y servicios mínimos",
            "meta_description": "Autobús, tren, tranvía, aeropuertos y puertos: qué huelgas hay en España, qué días, con qué servicios mínimos y en qué estado está cada una. Revisada a diario.",
            "_huella": huella}


def sin_revisar(d, ahora):
    """El aviso de que hoy no se ha revisado, o None. Hasta las 13 h de Madrid hay margen."""
    rev = _f(d["revisada_el"])
    if rev >= ahora.date() or ((ahora.date() - rev).days == 1 and ahora.hour < HORA_TOPE):
        return None
    return "la página de huelgas no se revisa desde el %s" % fecha_larga(d["revisada_el"])


def al_dia(base_url, admin_key, d=None, hoy=None):
    from ediciones_especiales import _fotos, _html_en_ghost, _upsert_pagina
    d = d or leer()
    err = validar(d, hoy)
    if err:
        return {"ok": False, "error": "; ".join(err)[:300]}
    pag = construir(d, hoy, _fotos().get(FOTO))
    if 'data-huella="%s"' % pag["_huella"] in _html_en_ghost(pag["slug"], base_url, admin_key):
        return {"ok": True, "al_dia": True}
    st, r = _upsert_pagina(pag, base_url, admin_key)
    return {"ok": st in (200, 201), "estado": st, "error": None if st in (200, 201) else str(r)[:300]}


def main():
    orden = sys.argv[1] if len(sys.argv) > 1 else "validar"
    d = leer()
    if orden == "toca":
        toca = _f(d["revisada_el"]) < hoy_madrid()
        print("Falta la revisión de hoy (la última, %s)" % d["revisada_el"] if toca else "Revisada hoy")
        return 0
    err = validar(d)
    print("\n".join(err) if err else "ok: %d huelgas, revisada el %s" % (len(d["huelgas"]), d["revisada_el"]))
    if sin_afecta(d):
        print("sin `afecta` (la página sale, pero el calendario de imprevistos no sabe a quién avisar): " + ", ".join(sin_afecta(d)))
    if orden == "vista" and not err:
        from ediciones_especiales import _fotos
        pag = construir(d, _f(sys.argv[2]) if len(sys.argv) > 2 else None, _fotos().get(FOTO))
        ruta = os.path.join(ROOT, "work", "huelgas", "huelgas.html")
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(pag["html"])
        print(pag["custom_excerpt"], "\n", pag["_huella"], len(pag["html"]), "caracteres →", ruta)
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main())
