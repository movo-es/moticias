#!/usr/bin/env python3
"""Licitaciones abiertas: moticias.com/licitaciones-abiertas/ (encargo de Rainer, 26-12-2026, cambio licitaciones-abiertas).

Reúne todo lo que hoy admite ofertas, en el mismo orden que el diario y la revista (src/orden.py). Sale de dos sitios que ya existen:
los plazos de `data/agenda/` y los concursos de viajeros que la biblioteca de Conocimiento manda cada mañana a Transport IQ. No lee
nada nuevo, no calcula importes y lo que cierra desaparece solo. La publica el cron `ghost_al_dia` si `licitaciones_abiertas.activa`.

  python3 -I src/ghost_licitaciones.py validar [paquete.json]              # qué entra y qué se queda fuera, con su motivo
  python3 -I src/ghost_licitaciones.py vista [paquete.json] [AAAA-MM-DD]   # vista previa en work/licitaciones/licitaciones.html
"""
import datetime
import glob
import hashlib
import html
import json
import os
import re
import sys
import unicodedata
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iq as IQ  # noqa: E402
import orden as OR  # noqa: E402
from ghost_huelgas import BASE, _enlace, _f, _lista, hoy_madrid  # noqa: E402
from ghost_iq import numero  # noqa: E402
from ghost_legales import fecha_larga  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG = "licitaciones-abiertas"
TITULO = "Licitaciones de transporte abiertas"
FOTO = "estacion-sur-autobuses-madrid.jpg"
FOTO_ALT = "Autocares aparcados en las dársenas de la Estación Sur de Madrid (imagen de archivo)"
FOTO_CREDITO = "Foto: Asqueladd, CC BY-SA 3.0"
FOTO_ORIGEN = "https://commons.wikimedia.org/w/index.php?curid=37644949"
A_LA_VISTA = 12  # por grupo; el resto, tras «Ver más»
OFERTA = "https://movo.es/ofertas/licitacion"
E = html.escape

PREGUNTAS = [
    ("¿Qué licitaciones salen aquí?", "Las que hemos encontrado con el plazo de ofertas abierto: obras, estudios, suministros y servicios de ferrocarril, carreteras, puertos y aeropuertos "
     "del Estado, y servicios de transporte de viajeros de cualquier administración. Puede haber otras que no estén."),
    ("¿En qué orden van?", "Primero tierra, después mar y después aire. En cada uno, primero el transporte de personas y después la logística, modo por modo. Dentro de cada modo, "
     "infraestructura, servicios y gestión. Y en cada grupo, primero lo que cierra antes."),
    ("¿El importe lleva impuestos?", "Depende del anuncio: unos dan el valor estimado del contrato y otros el presupuesto con impuestos. Míralo en el anuncio oficial antes de hacer números."),
    ("¿Puedo fiarme de la fecha de cierre?", "Es la que dice el anuncio que enlazamos. Un plazo se puede ampliar, suspender o corregir: antes de presentarte, compruébalo en el anuncio oficial, que es el que vale."),
    ("¿Cada cuánto se actualiza?", "Todos los días. Lo que cierra desaparece solo de la lista."),
]

CSS = (
    ".mtx-li .l-cifras{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0 28px;margin:26px 0 0}.mtx-li .l-cifras p{margin:0;color:var(--s);font-size:16px;line-height:1.35}"
    ".mtx-li .l-cifras b{display:block;font-size:clamp(30px,4.4vw,48px);line-height:1.05;letter-spacing:-.03em;color:var(--b);font-weight:800;white-space:nowrap}"
    ".mtx-li .l-mapa{margin:16px 0 0}.mtx-li .l-mapa a{display:grid;grid-template-columns:minmax(0,230px) minmax(0,1fr) 34px;gap:0 14px;align-items:center;padding:8px 0;border-bottom:1px solid var(--l);text-decoration:none;color:var(--t);font-size:17px;line-height:1.25}"
    ".mtx-li .l-mapa a:hover{background:var(--f)}.mtx-li .l-mapa i{display:block;height:18px;border-radius:3px;background:var(--b);min-width:4px}.mtx-li .l-mapa .log i{background:#7288cf}.mtx-li .l-mapa b{text-align:right}"
    ".mtx-li .l-mapa small{display:block;color:var(--s);font-size:14px}"
    ".mtx-li .l-filtro{display:none;gap:10px;flex-wrap:wrap;align-items:center;margin:44px 0 0;padding:16px;background:#fff;border:1px solid var(--l);border-radius:14px}.mtx-li.js .l-filtro{display:flex}"
    ".mtx-li .l-filtro input{flex:1 1 260px;min-width:0;min-height:46px;font:inherit;padding:8px 14px;border:1px solid #8d97b0;border-radius:8px;background:#fff;color:var(--t)}"
    ".mtx-li .l-filtro button{min-height:46px;font:inherit;font-size:16px;font-weight:700;padding:8px 14px;border:1px solid var(--b);border-radius:8px;background:#fff;color:var(--b);cursor:pointer}"
    ".mtx-li .l-filtro button[aria-pressed=true]{background:var(--b);color:#fff}.mtx-li .l-filtro p{flex:1 0 100%;margin:0;font-size:15px;color:var(--s)}"
    ".mtx-li h2.l-medio{font-size:clamp(30px,4.4vw,46px);line-height:1.05;font-weight:800;margin:56px 0 0;color:var(--b);scroll-margin-top:90px}"
    ".mtx-li h3.l-modo{font-size:25px;line-height:1.15;font-weight:800;margin:30px 0 0;padding:0 0 10px;border-bottom:3px solid var(--b);scroll-margin-top:90px}.mtx-li h3.l-modo span{color:var(--s);font-weight:400;font-size:17px;letter-spacing:0}"
    ".mtx-li h4.l-grupo{font:700 17px/1.3 inherit;font-family:inherit;color:var(--s);margin:20px 0 0;letter-spacing:0;text-transform:none}"
    ".mtx-li ul.l-l{list-style:none;margin:0;padding:0}.mtx-li li.l-f{display:grid;grid-template-columns:104px minmax(0,1fr) 132px;gap:2px 20px;margin:0;padding:14px 0;border-bottom:1px solid var(--l);font-size:16px;line-height:1.4}"
    ".mtx-li .l-c{font-weight:800;font-size:17px;line-height:1.25}.mtx-li .l-c small{display:block;font-weight:400;font-size:14px;color:var(--s)}.mtx-li .l-c.ya{color:#a3231b}"
    ".mtx-li .l-n{font-size:18px;line-height:1.3;font-weight:700}.mtx-li .l-n a{text-decoration-thickness:1px}.mtx-li .l-o{color:var(--s)}.mtx-li .l-i{text-align:right;font-weight:700;white-space:nowrap}"
    ".mtx-li .l-ojo{display:inline-block;background:#fdeac2;color:#4d3300;font-size:14px;font-weight:700;padding:2px 8px;border-radius:4px;margin:4px 0 0}"
    ".mtx-li .l-mas{border:0;padding:0}.mtx-li .l-mas:last-of-type{border:0}.mtx-li .l-mas>summary{color:var(--b);padding:14px 0;font-size:17px}"
    ".mtx-li li.l-f details{grid-column:2/-1;border:0;padding:6px 0 0}.mtx-li li.l-f details:last-of-type{border:0}.mtx-li li.l-f summary{font-size:15px;color:var(--b)}.mtx-li li.l-f summary small{font-weight:400;color:var(--s);font-size:14px}"
    ".mtx-li li.l-f details p{margin:6px 0 0;padding:12px 16px;background:#fff;border:1px solid var(--l);border-radius:8px}"
    ".mtx-li .l-hueco:empty{display:none}.mtx-li .l-hueco{margin:36px 0 0}.mtx-li .l-hueco a{text-decoration:none}.mtx-li .l-hueco b{font-family:inherit;font-weight:800}.mtx-li [hidden]{display:none!important}"
    "@media(max-width:760px){.mtx-li .l-cifras{gap:0 14px}.mtx-li .l-cifras p{font-size:14px}.mtx-li .l-mapa a{grid-template-columns:minmax(0,1.25fr) minmax(0,1fr) 28px;font-size:16px}"
    ".mtx-li li.l-f{grid-template-columns:minmax(0,1fr) auto}.mtx-li li.l-f .l-t{grid-column:1/-1;grid-row:2}.mtx-li .l-c small{display:inline}.mtx-li li.l-f details{grid-column:1/-1}}"
)

# Sin JavaScript se ve todo. Con él: filtro, y lo que cerró ayer no se enseña aunque la página aún no se haya rehecho.
JS = """<script>(function(){var r=document.querySelector(".mtx-li");if(!r)return;r.classList.add("js");
var f=[].slice.call(r.querySelectorAll("li.l-f")),q=r.querySelector(".l-filtro input"),b=[].slice.call(r.querySelectorAll(".l-filtro button")),n=r.querySelector(".l-filtro p"),v="";
function dia(x){return new Date(Date.now()+x*864e5).toLocaleDateString("en-CA",{timeZone:"Europe/Madrid"})}
function pl(t){return t.toLowerCase().normalize("NFD").replace(/[\\u0300-\\u036f]/g,"")}
f.forEach(function(x){x._t=pl(x.querySelector(".l-t").textContent)});
function pinta(){var h=dia(0),s=dia(7),p=pl(q.value).split(/\\s+/).filter(Boolean),c=0,on=p.length||v;
f.forEach(function(x){var d=x.getAttribute("data-c"),ok=d>=h&&(v!=="7"||d<=s)&&(v!=="v"||x.hasAttribute("data-v"))&&p.every(function(w){return x._t.indexOf(w)>=0});x.hidden=!ok;if(ok)c++});
[].forEach.call(r.querySelectorAll(".l-mas"),function(m){m.hidden=!m.querySelector("li.l-f:not([hidden])");if(on)m.open=true;else m.open=false});
[].forEach.call(r.querySelectorAll("[data-g]"),function(g){g.hidden=!g.querySelector("li.l-f:not([hidden])")});
n.textContent=c?(on?(c===1?"1 licitación":c+" licitaciones"):""):"Ninguna licitación abierta coincide. Prueba con otra palabra.";n.hidden=!n.textContent}
q.addEventListener("input",pinta);b.forEach(function(x){x.addEventListener("click",function(){v=x.getAttribute("data-f");b.forEach(function(y){y.setAttribute("aria-pressed",y===x)});pinta()})});pinta()})()</script>"""


def config(v=None):
    return (v or IQ.vertical())["licitaciones_abiertas"]


def activa(c=None):
    return (c or config()).get("activa") is True


def _oficial(u, c):
    h = (urllib.parse.urlparse(u or "").hostname or "").lower()
    return (u or "").startswith("https://") and any(h == d or h.endswith("." + d) for d in c["dominios_oficiales"])


def _liso(t):
    return "".join(x for x in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(x) != "Mn")


# Fórmulas con las que empiezan muchos anuncios y que no dicen nada.
PAJA = (r"^(?:el objeto del (?:presente )?contrato es (?:la )?(?:prestaci[oó]n|contrataci[oó]n)?|licitaci[oó]n (?:del contrato administrativo )?para la (?:adjudicaci[oó]n|contrataci[oó]n))"
        r"\s*(?:del|de los|de las|de la|de)?\s+|(?:ua)? kontratatzea$")
VACIAS = set("para como desde entre sobre este esta servicio servicios contrato transporte transportes publico publica plazo ofertas oferta euros millones".split())


def _palabras(t):
    return {w for w in re.findall(r"[a-z0-9]{4,}", _liso(t))} - VACIAS


def limpiar(t):
    """El titular del plazo, sin lo que ya dicen las otras columnas: (título, hora de cierre, aviso)."""
    hora = re.search(r"\((\d{1,2}:\d\d)", t)
    aviso = re.search(r"\((procedimiento suspendido[^)]*)\)", t)
    t = re.sub(r"\s*\((?:\d{1,2}:\d\d|procedimiento suspendido|[^)]*(?:€|dos meses desde))[^)]*\)", "", t)
    t = re.sub(r",?\s*(?:fin|final) del plazo de ofertas\s*$", "", t, flags=re.I)
    t = re.sub(r"(^|: )(?:fin(?: del plazo)? de (?:las )?ofertas|ofertas|fin de la(?= competencia))\s+(?:(?:del|de los|de las|de la|de|para el|para los|para las|para la|para)\s+(?=\S))?", r"\1", t, flags=re.I)
    t = re.sub(r"^(?:Adif(?: AV)?|APB|DGC|Carreteras|Transportes):\s+", "", t, flags=re.I)
    t = re.sub(r"^(\w+) y (?:el|la) ", r"\1 y ", re.sub(r"\s+de Adif$", "", t)).strip(" ,.")
    return t[:1].upper() + t[1:], hora.group(1) if hora else None, aviso.group(1) if aviso else None


def importe(x):
    """Euros del plazo: el número si consta; si no, lo que dice su texto («16.860.950,08 €», «30,1 M€»). None si no lo da."""
    if x.get("amount_eur"):
        return float(x["amount_eur"])
    m = re.search(r"(\d{1,3}(?:\.\d{3})*(?:,\d+)?|\d+(?:,\d+)?)\s*(M?)€", str(x.get("amount") or "").replace("\u00a0", " "))
    return float(m.group(1).replace(".", "").replace(",", ".")) * (1e6 if m.group(2) else 1) if m else None


def euros(n):
    if n is None:
        return "No consta"
    if n < 1e6:
        return numero(n) + " €"
    return re.sub(r",?0+$", "", numero(n / 1e6, 2)) + " M€"


def _noticias():
    """Noticias nuestras publicadas, por cada enlace que citan. Ni análisis ni opinión: suelen citar los anuncios de pasada."""
    r = {}
    for ruta in glob.glob(os.path.join(ROOT, "data", "articles", "*.json")):
        with open(ruta, encoding="utf-8") as f:
            a = json.load(f)
        if a.get("status") == "publicado" and a.get("kind") == "noticia":
            for s in a.get("sources") or []:
                if isinstance(s, dict) and s.get("url"):
                    r.setdefault(s["url"], []).append((a["id"], a["title"]))
    return r


def _noticia(url, titulo, noticias):
    p = _palabras(titulo)
    mejores = sorted(((len(p & _palabras(t)), i, t) for i, t in noticias.get(url, [])), reverse=True)
    return mejores[0][1:] if mejores and mejores[0][0] >= 2 else None


def _de_agenda(x, c, noticias):
    titulo, hora, aviso = limpiar(x["title"])
    medio = x.get("mode") if x.get("mode") in ("tierra", "mar", "aire") else "varios"
    regla = next((m for m in c["modos"] if m["medio"] == medio and re.search(m["patron"], x["title"] + " | " + (x.get("authority") or ""), re.I)), {})
    tema = "tecnologia" if re.search(c["gestion"], x["title"], re.I) else regla.get("tema", "infraestructuras")
    return {"titulo": titulo, "hora": hora, "aviso": aviso, "cierre": x["date"], "organo": re.sub(r"^ADIF", "Adif", x.get("authority") or ""), "comunidad": "",
            "importe": importe(x), "url": x["url"] if _oficial(x.get("url"), c) else None, "noticia": _noticia(x.get("url"), x["title"], noticias),
            "segmento": regla.get("segmento"), "medio": medio, "modos": [regla["modo"]] if regla.get("modo") else [], "temas": [tema], "nuestro": True}


def _de_paquete(x, c):
    t = re.sub(r"\.?\s*Exp\. .*$", "", re.sub(r"^[A-Z]{2,}-\d{4}-\d+\s+", "", x["titulo"])).strip(" .")
    t = re.sub(PAJA, "", t, flags=re.I)
    t = t if len(t) <= 180 else t[:180].rsplit(" ", 1)[0].rstrip(" ,;:(") + "…"
    s = x.get("segmento") or "otros"
    if s == "consultoria":
        lugar = {"medio": "tierra" if re.search(r"autob[uú]s", t, re.I) else "varios", "modos": ["autobus"] if re.search(r"autob[uú]s", t, re.I) else [], "temas": ["tecnologia"]}
    else:
        lugar = {"medio": "tierra", "temas": ["servicios"],
                 "modos": ["transporte-demanda" if s == "demanda" else "taxi-vtc" if re.search(r"\b(auto)?taxis?\b", t, re.I) else "autobus"]}
    return dict(lugar, titulo=t[:1].upper() + t[1:], hora=None, aviso=None, cierre=x["cierre"], organo=re.sub(r"\s*\((?:Junta de Gobierno|Direcci|Consejer|Alcald)[^)]*\)?$", "", x.get("organo") or ""),
                comunidad=x.get("comunidad") or "", importe=x.get("importe"), url=x["url"] if _oficial(x.get("url"), c) else None, noticia=None, segmento=s)


def reunir(concursos, hoy, c=None, agenda=None, noticias=None):
    """(licitaciones abiertas en su orden, lo que se queda fuera con su motivo)."""
    c = c or config()
    noticias = _noticias() if noticias is None else noticias
    if agenda is None:
        agenda = []
        for ruta in sorted(glob.glob(os.path.join(ROOT, "data", "agenda", "*.json"))):
            with open(ruta, encoding="utf-8") as f:
                agenda.append(json.load(f))
    iso, fuera, por_url = hoy.isoformat(), [], {}
    for x in agenda:
        if x.get("kind") != "plazo" or (x.get("date") or "") < iso:
            continue
        if re.search(c["no_entra"], x["title"], re.I) or not ("BOE-B" in (x.get("url") or "") or re.search(c["entra"], x["title"], re.I)):
            continue
        y = _de_agenda(x, c, noticias)
        if not y["url"] and not y["noticia"]:
            fuera.append((x["title"], "sin anuncio oficial ni noticia nuestra que enlazar"))
            continue
        k = x.get("url") or x["id"]
        if k not in por_url or por_url[k]["cierre"] < y["cierre"]:  # el mismo anuncio con dos fechas: la última
            por_url[k] = y
    items = list(por_url.values())
    for x in concursos:
        if (x.get("cierre") or "") < iso:
            continue
        y = _de_paquete(x, c)
        if not y["url"]:
            fuera.append((x["titulo"], "el enlace no es de una web oficial conocida: " + str(x.get("url"))))
            continue
        # El mismo concurso contado por los dos lados: manda el nuestro y del otro se aprovecha el enlace oficial.
        propias = _palabras(y["titulo"] + " " + y["organo"])
        gemelo = next((z for z in items if z.get("nuestro") and z["cierre"] == y["cierre"] and z["modos"] == y["modos"] == ["autobus"]
                       and len(propias & _palabras(z["titulo"] + " " + z["organo"])) >= 2), None)
        if gemelo:
            gemelo["url"] = gemelo["url"] or y["url"]
            continue
        items.append(y)
    # El mismo concurso, en el diario europeo sin importe y en la plataforma española con él: se queda el segundo.
    clave = lambda y: (_liso(y["organo"]), y["cierre"], y["segmento"])
    con = {clave(y) for y in items if y["importe"] and "//ted.europa.eu/" not in (y["url"] or "")}
    items = [y for y in items if y.get("nuestro") or y["importe"] or "//ted.europa.eu/" not in y["url"] or clave(y) not in con]
    # Hay portales que enseñan como importe solo el IVA (26-12-2026, Junta de Andalucía): su cifra no se da, se manda al anuncio.
    for y in items:
        if y["url"] and any(re.search(r"^https?://([\w-]+\.)*%s(/|$)" % re.escape(d), y["url"]) for d in c.get("importe_no_fiable", [])):
            y["importe"], y["importe_en_anuncio"] = None, True
    for n, y in enumerate(items):
        y["id"], y["title"] = "%s-%012d-%04d" % (y["cierre"], 10 ** 12 - int(y["importe"] or 0) - 1, n), y["titulo"]
    return OR.ordenar(items), fuera


def anuncio(c=None, hoy=None):
    """La caja de MOVO, solo si está activa. Un único interruptor apaga la caja y los enlaces de cada fila."""
    ruta = os.path.join(ROOT, "data", "ads", (c or config())["anuncio"] + ".json")
    if not os.path.exists(ruta):
        return None
    with open(ruta, encoding="utf-8") as f:
        a = json.load(f)
    d = (hoy or hoy_madrid()).isoformat()
    return a if a.get("status") == "activo" and (a.get("start") or "") <= d <= (a.get("end") or "9999") else None


def _fila(y, hoy, c, ad):
    dias = (_f(y["cierre"]) - hoy).days
    d = _f(y["cierre"])
    cuando = "Hoy" if dias == 0 else "Mañana" if dias == 1 else "%d-%d-%d" % (d.day, d.month, d.year)
    pista = ("a las " + y["hora"]) if y["hora"] else "" if dias < 2 else "en %d días" % dias
    seg = c["segmentos"].get(y["segmento"] or "", "")
    pie = " · ".join(E(x) for x in (y["organo"], y["comunidad"], seg) if x)
    if y["noticia"]:
        pie += '. Nuestra noticia: ' + _enlace("%s/%s/" % (BASE, y["noticia"][0]), y["noticia"][1])
    ayuda = ""
    if ad and y["segmento"] and y["url"]:
        u = OFERTA + "?" + urllib.parse.urlencode({"u": y["url"], "de": "moticias", "hueco": "lista"})
        ayuda = ('<details><summary>¿Te interesa presentarte? <small>%s</small></summary><p>%s <a href="%s" target="_blank" rel="sponsored noopener">Empezar con esta licitación</a></p></details>'
                 % (E(ad["label"]), E(ad["text"]), E(u)))
    return ('<li class="l-f" data-c="%s"%s><div class="l-c%s">%s <small>%s</small></div><div class="l-t"><div class="l-n">%s</div><div class="l-o">%s</div>%s</div><div class="l-i">%s</div>%s</li>'
            % (y["cierre"], " data-v" if y["segmento"] else "", " ya" if dias <= 7 else "", cuando, pista, _enlace(y["url"], y["titulo"]) if y["url"] else E(y["titulo"]), pie,
               '<span class="l-ojo">%s</span>' % E(y["aviso"][:1].upper() + y["aviso"][1:]) if y["aviso"] else "", "Ver anuncio" if y.get("importe_en_anuncio") else euros(y["importe"]), ayuda))


def _secciones(items):
    """[(medio, [(bloque, modo, [(grupo, [filas])])])] en el orden en que llegan."""
    r = []
    for y in items:
        a = OR.apartado(y)
        if not r or r[-1][0]["id"] != a["medio"]["id"]:
            r.append((a["medio"], []))
        k = (a["bloque"] or {}).get("id"), (a["modo"] or {}).get("id")
        if not r[-1][1] or r[-1][1][-1][0] != k:
            r[-1][1].append((k, a["modo"], []))
        gs = r[-1][1][-1][2]
        if not gs or gs[-1][0]["id"] != a["grupo"]["id"]:
            gs.append((a["grupo"], []))
        gs[-1][1].append(y)
    return r


def respuesta(items, secs, hoy):
    n = {m["id"]: sum(len(ys) for _, _, gs in mods for _, ys in gs) for m, mods in secs}
    if not items:
        return "A %s no nos consta ninguna licitación de transporte con el plazo de ofertas abierto. Esta página se actualiza todos los días." % fecha_larga(hoy.isoformat())
    t = "A %s hay %s de transporte con el plazo de ofertas abierto en España" % (fecha_larga(hoy.isoformat()), "una licitación" if len(items) == 1 else "%d licitaciones" % len(items))
    reparto = [s % n[k] for k, s in (("tierra", "%d por tierra"), ("mar", "%d en los puertos"), ("aire", "%d de aeropuertos y aviación"), ("varios", "%d de movilidad en general")) if n.get(k)]
    semana = sum(1 for y in items if (_f(y["cierre"]) - hoy).days <= 7)
    t += ": %s. " % _lista(reparto) + ("%s en los próximos siete días. " % ("Una cierra" if semana == 1 else "%d cierran" % semana) if semana else "")
    return t + "De cada una tienes el organismo, el importe, el día del cierre y el enlace al anuncio oficial."


def construir(items, hoy=None, foto=None, c=None, ad=None):
    from ediciones_especiales import CSS_CABECERA, JS_CABECERA, _ld
    from ghost_huelgas import CSS as CSS_COMUN
    hoy, c = hoy or hoy_madrid(), c or config()
    secs = _secciones(items)
    resp = respuesta(items, secs, hoy)
    img = ('<figure><img src="%s" alt="%s" width="1024" height="576" fetchpriority="high"><figcaption>%s</figcaption></figure>' % (E(foto), E(FOTO_ALT), _enlace(FOTO_ORIGEN, FOTO_CREDITO))) if foto else ""
    semana = sum(1 for y in items if (_f(y["cierre"]) - hoy).days <= 7)
    viajeros = sum(1 for y in items if y["segmento"])
    cifras = "".join("<p><b>%s</b>%s</p>" % x for x in (("%d" % len(items), "abiertas hoy"), ("%d" % semana, "cierran en siete días"), ("%d" % viajeros, "de servicios de viajeros")))
    mayor = max([sum(len(ys) for _, ys in gs) for _, mods in secs for _, _, gs in mods] or [1])
    mapa = lista = ""
    for m, mods in secs:
        filas = ""
        for (bloque, modo), nombre, gs in mods:
            ancla, n = "%s-%s" % (m["id"], modo or "otros"), sum(len(ys) for _, ys in gs)
            rotulo = nombre["nombre"] if nombre else "Otros"
            mapa += '<a href="#%s"%s><span>%s<small>%s</small></span><span aria-hidden="true"><i style="width:%d%%"></i></span><b>%d</b></a>' % (
                ancla, ' class="log"' if bloque == "logistica" else "", E(rotulo if nombre else m["nombre"]), E(m["nombre"]) + (", logística" if bloque == "logistica" else "") if nombre else "", max(2, round(100 * n / mayor)), n)
            cuerpo = ""
            for g, ys in gs:
                hechas = [_fila(y, hoy, c, ad) for y in ys]
                resto = hechas[A_LA_VISTA:] if len(hechas) > A_LA_VISTA + 3 else []
                cuerpo += '<div data-g>%s<ul class="l-l">%s</ul>%s</div>' % (
                    '<h4 class="l-grupo">%s</h4>' % E(g["nombre"]) if len(gs) > 1 else "", "".join(hechas[:len(hechas) - len(resto)]),
                    '<details class="l-mas"><summary>Ver %d más, que cierran después</summary><ul class="l-l">%s</ul></details>' % (len(resto), "".join(resto)) if resto else "")
            filas += '<section data-g>%s%s</section>' % ('<h3 class="l-modo" id="%s">%s <span>%d</span></h3>' % (ancla, E(rotulo), n) if nombre else '<span id="%s"></span>' % ancla, cuerpo)
        lista += '<section data-g><h2 class="l-medio">%s</h2>%s</section>' % (E(m["nombre"]), filas)
    cuerpo = ('<section class="h-top"><div class="h-tx"><span class="h-rev">Al día, %s</span><h1 class="h-t">%s</h1><p>%s</p></div>%s</section>' % (fecha_larga(hoy.isoformat()), E(TITULO), E(resp), img)
              + '<div class="l-cifras">%s</div>' % cifras
              + '<h2 class="h-sec">Dónde están</h2><p class="h-sub">Toca una línea para ir a sus licitaciones.</p><div class="l-mapa">%s</div>' % mapa
              + '<div class="l-hueco" data-hueco="licitaciones"></div>'
              + '<div class="l-filtro" role="search"><input type="search" placeholder="Busca por ciudad, organismo o palabra" aria-label="Buscar en las licitaciones abiertas"><button type="button" data-f="" aria-pressed="true">Todas</button>'
                '<button type="button" data-f="7" aria-pressed="false">Cierran en 7 días</button><button type="button" data-f="v" aria-pressed="false">Servicios de viajeros</button><p aria-live="polite" hidden></p></div>'
              + lista + '<h2 class="h-sec">Preguntas</h2>' + "".join("<details><summary>%s</summary><p>%s</p></details>" % (E(a), E(b)) for a, b in PREGUNTAS)
              + '<p class="h-nota">Fuentes: Boletín Oficial del Estado, Plataforma de Contratación del Sector Público, Diario Oficial de la UE y plataformas autonómicas. Vale siempre lo que diga el anuncio oficial. '
                'Las noticias sobre concursos y adjudicaciones están en %s.</p>' % _enlace(BASE + "/licitaciones/", "Licitaciones"))
    datos = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": TITULO, "url": "%s/%s/" % (BASE, SLUG), "description": resp, "inLanguage": "es-ES", "dateModified": hoy.isoformat(),
              "publisher": {"@type": "Organization", "name": "MOTICIAS", "url": BASE + "/"},
              "mainEntity": {"@type": "ItemList", "numberOfItems": len(items), "itemListElement": [
                  {"@type": "ListItem", "position": n + 1, "name": y["titulo"], "url": y["url"] or "%s/%s/" % (BASE, y["noticia"][0])} for n, y in enumerate(items)]}},
             {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in PREGUNTAS]}]
    ld, css = "".join(_ld(x) for x in datos), CSS_COMUN + CSS
    huella = hashlib.sha1((TITULO + css + JS + cuerpo + ld).encode("utf-8")).hexdigest()[:12]
    return {"title": TITULO, "slug": SLUG,
            "html": '<!--kg-card-begin: html--><div class="mtx-edicion mtx-hu mtx-li" data-huella="%s" data-titulo="%s"><style>%s</style>%s%s%s</div><!--kg-card-end: html-->' % (huella, E(TITULO), css, cuerpo, JS_CABECERA, JS),
            "custom_excerpt": resp.split(" De cada una")[0][:300], "codeinjection_head": CSS_CABECERA + ld, "feature_image": foto or None,
            "meta_title": "Licitaciones de transporte abiertas hoy en España",
            "meta_description": "Tren, autobús, carreteras, puertos y aeropuertos: qué concursos admiten ofertas hoy, de quién son, por cuánto y cuándo cierran, con enlace al anuncio.",
            "_huella": huella}


def al_dia(base_url, admin_key, bd=None, hoy=None, c=None):
    """Sin la lectura de Conocimiento no se rehace: antes la lista de ayer, que esconde sola lo cerrado, que media lista."""
    from ediciones_especiales import _fotos, _html_en_ghost, _upsert_pagina
    c, hoy = c or config(), hoy or hoy_madrid()
    if not activa(c):
        return {"ok": True, "apagada": True}
    try:
        concursos = IQ.paquete(bd)["concursos"]
    except (IQ.Error, KeyError) as e:
        return {"ok": False, "error": "sin la lista de concursos de Conocimiento: %s" % e}
    items, _ = reunir(concursos, hoy, c)
    pag = construir(items, hoy, _fotos().get(FOTO), c, anuncio(c, hoy))
    if 'data-huella="%s"' % pag["_huella"] in _html_en_ghost(pag["slug"], base_url, admin_key):
        return {"ok": True, "al_dia": True}
    st, r = _upsert_pagina(pag, base_url, admin_key)
    return {"ok": st in (200, 201), "estado": st, "error": None if st in (200, 201) else str(r)[:300]}


def main():
    orden = sys.argv[1] if len(sys.argv) > 1 else "validar"
    concursos = []
    if len(sys.argv) > 2:
        with open(sys.argv[2], encoding="utf-8") as f:
            concursos = json.load(f)["concursos"]
    hoy = _f(sys.argv[3]) if len(sys.argv) > 3 else hoy_madrid()
    items, fuera = reunir(concursos, hoy)
    print("%d licitaciones abiertas; %d fuera" % (len(items), len(fuera)))
    for t, motivo in fuera:
        print("  FUERA:", t, "·", motivo)
    if orden == "validar":
        for y in items:
            a = OR.apartado(y)
            print(" · ".join([y["cierre"], a["medio"]["nombre"], (a["modo"] or {}).get("corto", "—"), a["grupo"]["nombre"], y["titulo"][:110], y["organo"][:30], euros(y["importe"]), "N" if y["noticia"] else ""]))
    if orden == "vista":
        from ediciones_especiales import _fotos
        pag = construir(items, hoy, _fotos().get(FOTO), ad=anuncio())
        ruta = os.path.join(ROOT, "work", "licitaciones", "licitaciones.html")
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(pag["html"])
        print(pag["custom_excerpt"], "\n", len(pag["html"]), "caracteres →", ruta)
    return 0


if __name__ == "__main__":
    sys.exit(main())
