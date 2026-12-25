"""MOTICIAS · Rendimiento: qué se lee, qué sube, qué cae y qué hacer (cambio OpenSpec `rendimiento-diario`, 24-12-2026;
petición de Rainer). Solo biblioteca estándar y sin red salvo `leer_bing` y `leer_google`.

- `visita`: apunta una lectura (página y origen) sin nada que diga quién lee.
- `leer_bing`, `leer_google`: clics, veces que sale y posición de cada página y de cada búsqueda.
- `calcular`: la foto de la semana frente a la anterior, con lo que sube, lo que cae y lo que conviene hacer.
- `elegir_arreglos`: qué títulos, descripciones y enlaces toca el repaso de hoy, y a qué piezas que triunfan se refuerza.
- `correo_semanal`: el informe por correo, con un enlace para intervenir en cada cosa.

El repaso lo lleva `api/gestor.py → repaso_diario`. Ajustes en `verticals/<v>.json → seo.rendimiento`.
"""
import base64, datetime, hashlib, html, json, math, re, time, urllib.error, urllib.parse, urllib.request

import bd as BD
import seo as SEO

GESTOR = "https://app.moticias.com/gestor/"
SITIO = "https://www.moticias.com"
ROBOT = re.compile(r"bot|crawl|spider|slurp|headless|lighthouse|preview|facebookexternalhit|curl|wget|python|monitor", re.I)
PAGINA_OK = re.compile(r"^/[a-z0-9/_-]{0,180}$")
QUIEN = "Repaso diario"

# Dominio de procedencia (o utm_source) → origen. El orden importa: gemini.google.com es IA, no buscador.
ORIGENES = [
    ("chatgpt", r"(^|\.)chatgpt\.com$|(^|\.)openai\.com$|^chatgpt"), ("perplexity", r"perplexity"), ("gemini", r"^gemini\.google|^bard\."),
    ("claude", r"(^|\.)claude\.ai$"), ("copilot", r"^copilot\."), ("otra-ia", r"(^|\.)(mistral\.ai|deepseek\.com|grok\.com|you\.com|phind\.com)$"),
    ("google", r"(^|\.)google\.[a-z.]+$|^com\.google"), ("bing", r"(^|\.)bing\.com$"), ("duckduckgo", r"duckduckgo"),
    ("otro-buscador", r"(^|\.)(ecosia\.org|yahoo\.[a-z.]+|qwant\.com|yandex\.[a-z.]+|startpage\.com|search\.brave\.com)$"),
    ("linkedin", r"linkedin|^lnkd\.in$"), ("x", r"^(t\.co|x\.com|twitter\.com|twitter)$"),
    ("otra-red", r"facebook|instagram|whatsapp|telegram|^t\.me$|bsky|mastodon|threads|reddit|^compartido$"),
    ("correo", r"^(newsletter|boletin|email|mail|moticias)|brevo|^mail\.|outlook|^ghost"), ("directo", r"^directo$"), ("interno", r"^interno$"),
]
NOMBRES = {"chatgpt": "ChatGPT", "perplexity": "Perplexity", "gemini": "Gemini", "claude": "Claude", "copilot": "Copilot", "otra-ia": "Otra IA",
           "google": "Google", "bing": "Bing", "duckduckgo": "DuckDuckGo", "otro-buscador": "Otros buscadores", "linkedin": "LinkedIn", "x": "X",
           "otra-red": "Otras redes", "correo": "Boletín y correo", "directo": "Directo", "interno": "Otra página de MOTICIAS", "otra-web": "Otras webs"}
IA = {"chatgpt", "perplexity", "gemini", "claude", "copilot", "otra-ia"}
BUSCADORES = {"google", "bing", "duckduckgo", "otro-buscador"}
TIPOS = {"seo_title": "título para buscadores", "seo_description": "descripción para buscadores", "relacionadas": "enlaces a otras piezas"}


def ajustes(v):
    r = ((v or {}).get("seo") or {}).get("rendimiento") or {}
    return {"activo": r.get("activo", True), "textos_dia": int(r.get("textos_dia", 6)), "enlaces_dia": int(r.get("enlaces_dia", 15)),
            "refuerzos_dia": int(r.get("refuerzos_dia", 4)), "reposo_dias": int(r.get("reposo_dias", 28)),
            "minimo": int(r.get("minimo", 10)), "cambio_pct": int(r.get("cambio_pct", 30))}


# ---------- lecturas ----------
def origen(pr):
    pr = re.sub(r"^www\.", "", str(pr or "directo").strip().lower())[:80] or "directo"
    return next((o for o, patron in ORIGENES if re.search(patron, pr)), "otra-web")


def pagina(p):
    p = (urllib.parse.urlparse(str(p or "/")[:400]).path or "/").lower()
    p = p if p.endswith("/") else p + "/"
    return p if PAGINA_OK.match(p) and "//" not in p else None


def visita(d, ua):
    """Suma una lectura. Devuelve True si contó."""
    p = pagina(d.get("p"))
    if not p or ROBOT.search(ua or "") or not BD.configurada():
        return False
    try:
        BD.peticion("POST", "rpc/web_visita", cuerpo={"p_pagina": p, "p_origen": origen(d.get("pr"))})
        return True
    except BD.ErrorBD:
        return False


# ---------- buscadores ----------
def fecha_bing(s):
    """«/Date(1399100400000-0700)/» → date. Los milisegundos son UTC y el desfase, el del día que cuenta Bing."""
    m = re.search(r"Date\((-?\d+)([+-]\d{4})?\)", str(s or ""))
    if not m:
        return None
    t = datetime.datetime.fromtimestamp(int(m.group(1)) / 1000, datetime.timezone.utc)
    if m.group(2):
        t += datetime.timedelta(minutes=int(m.group(2)[0] + "1") * (int(m.group(2)[1:3]) * 60 + int(m.group(2)[3:5])))
    return t.date()


def _json(req, timeout=40):
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def juntar(filas):
    """Una fila por (fuente, clase, día, clave): si la fuente repite una, se suman (la base no admite la misma dos veces)."""
    out = {}
    for f in filas:
        k = (f["fuente"], f["clase"], f["dia"], f["clave"])
        x = out.get(k)
        if not x:
            out[k] = dict(f)
            continue
        tot = x["apariciones"] + f["apariciones"]
        if x["posicion"] is not None and f["posicion"] is not None and tot:
            x["posicion"] = round((x["posicion"] * x["apariciones"] + f["posicion"] * f["apariciones"]) / tot, 1)
        x["clics"] += f["clics"]
        x["apariciones"] = tot
    return list(out.values())


def filas_bing(clase, j):
    out = []
    for x in (j or {}).get("d") or []:
        dia = fecha_bing(x.get("Date"))
        clave = {"sitio": "sitio"}.get(clase) or str(x.get("Query") or "").strip()
        if clase == "pagina":
            clave = pagina(clave)
        if not dia or not clave:
            continue
        pos = x.get("AvgImpressionPosition")
        out.append({"fuente": "bing", "clase": clase, "dia": dia.isoformat(), "clave": clave[:400], "clics": int(x.get("Clicks") or 0),
                    "apariciones": int(x.get("Impressions") or 0), "posicion": pos if isinstance(pos, (int, float)) and pos > 0 else None})
    return juntar(out)


def leer_bing(clave, sitio):
    """Filas de Bing. La clave nunca sale en un error."""
    out = []
    for clase, metodo in (("sitio", "GetRankAndTrafficStats"), ("pagina", "GetPageStats"), ("consulta", "GetQueryStats")):
        url = "https://ssl.bing.com/webmaster/api.svc/json/%s?siteUrl=%s&apikey=%s" % (metodo, urllib.parse.quote(sitio, safe=""), clave)
        try:
            out += filas_bing(clase, _json(urllib.request.Request(url, headers={"User-Agent": "moticias-gestor/1.0"})))
        except urllib.error.HTTPError as e:
            raise RuntimeError("Bing %s: HTTP %s %s" % (metodo, e.code, e.read().decode("utf-8", "replace")[:200].replace(clave, "***"))) from None
        except (urllib.error.URLError, ValueError, OSError) as e:
            raise RuntimeError("Bing %s: %s" % (metodo, str(e).replace(clave, "***")[:200])) from None
    return out


def _der(b, i=0):
    """(etiqueta, contenido, siguiente) de un elemento DER."""
    n, j = b[i + 1], i + 2
    if n & 0x80:
        k = n & 0x7F
        n, j = int.from_bytes(b[j:j + k], "big"), j + k
    return b[i], b[j:j + n], j + n


def clave_rsa(pem):
    """(módulo, exponente privado) de la clave PEM de una cuenta de servicio (PKCS#8 o PKCS#1)."""
    cuerpo = re.sub(r"-----[^-]+-----|\s|\\n", "", str(pem or ""))
    _, sec, _ = _der(base64.b64decode(cuerpo))
    partes, i = [], 0
    while i < len(sec):
        t, c, i = _der(sec, i)
        partes.append((t, c))
    if len(partes) >= 3 and partes[1][0] == 0x30 and partes[2][0] == 0x04:  # PKCS#8: la clave va dentro
        _, sec, _ = _der(partes[2][1])
        partes, i = [], 0
        while i < len(sec):
            t, c, i = _der(sec, i)
            partes.append((t, c))
    return int.from_bytes(partes[1][1], "big"), int.from_bytes(partes[3][1], "big")


def firmar_rs256(mensaje, pem):
    n, d = clave_rsa(pem)
    k = (n.bit_length() + 7) // 8
    t = bytes.fromhex("3031300d060960864801650304020105000420") + hashlib.sha256(mensaje).digest()
    em = b"\x00\x01" + b"\xff" * (k - len(t) - 3) + b"\x00" + t
    return pow(int.from_bytes(em, "big"), d, n).to_bytes(k, "big")


def _b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=")


def leer_google(correo, pem, sitio, hoy=None, dias=12):
    """Filas de Google Search Console, solo de lectura, con la cuenta de servicio. Google tarda dos o tres días en dar cifras."""
    hoy = hoy or datetime.date.today()
    ahora = int(time.time())
    cab = _b64(b'{"alg":"RS256","typ":"JWT"}')
    cuerpo = _b64(json.dumps({"iss": correo, "scope": "https://www.googleapis.com/auth/webmasters.readonly",
                              "aud": "https://oauth2.googleapis.com/token", "iat": ahora, "exp": ahora + 3000}).encode())
    jwt = cab + b"." + cuerpo + b"." + _b64(firmar_rs256(cab + b"." + cuerpo, pem))
    try:
        tok = _json(urllib.request.Request("https://oauth2.googleapis.com/token", method="POST", data=urllib.parse.urlencode(
            {"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": jwt.decode()}).encode()))["access_token"]
        out = []
        for clase, dims in (("sitio", ["date"]), ("pagina", ["date", "page"]), ("consulta", ["date", "query"])):
            desde = 0
            while desde < 50000:
                j = _json(urllib.request.Request(
                    "https://searchconsole.googleapis.com/webmasters/v3/sites/%s/searchAnalytics/query" % urllib.parse.quote(sitio, safe=""),
                    method="POST", headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"},
                    data=json.dumps({"startDate": (hoy - datetime.timedelta(days=dias)).isoformat(), "endDate": hoy.isoformat(),
                                     "dimensions": dims, "rowLimit": 5000, "startRow": desde}).encode()))
                filas = j.get("rows") or []
                for x in filas:
                    ks = x["keys"]
                    clave = "sitio" if clase == "sitio" else pagina(ks[1]) if clase == "pagina" else ks[1].strip()[:400]
                    if clave:
                        out.append({"fuente": "google", "clase": clase, "dia": ks[0], "clave": clave, "clics": int(x.get("clicks") or 0),
                                    "apariciones": int(x.get("impressions") or 0), "posicion": round(x["position"], 1) if x.get("position") else None})
                desde += 5000
                if len(filas) < 5000:
                    break
        return juntar(out)
    except urllib.error.HTTPError as e:
        raise RuntimeError("Google: HTTP %s %s" % (e.code, e.read().decode("utf-8", "replace")[:200])) from None
    except (urllib.error.URLError, ValueError, KeyError, OSError) as e:
        raise RuntimeError("Google: %s" % str(e)[:200]) from None


# ---------- la foto ----------
def _pct(a, b):
    return None if not b else round((a - b) * 100 / b)


def _pid(p, arts):
    x = p.strip("/")
    return x if x in arts else None


def _nombre(p, arts):
    if p == "/":
        return "Portada"
    a = arts.get(p.strip("/"))
    return (a or {}).get("title") or p


def _perenne(a):
    return a.get("tipo_contenido") == "editorial" or a.get("kind") in ("analisis", "reportaje", "opinion")


def _edad(a, hoy):
    try:
        return (hoy - datetime.date.fromisoformat(str(a.get("date"))[:10])).days
    except ValueError:
        return None


def ventanas(primer, hoy):
    """Días que se comparan: los últimos completos frente a los anteriores; una semana, o menos si se empezó a contar hace poco.
    El primer día está a medias y no cuenta. (n, inicio de ahora, fin de ahora, inicio de antes, fin de antes); n=0, aún no hay con qué comparar."""
    fin = hoy - datetime.timedelta(days=1)
    if not primer or primer >= hoy:
        return 0, hoy, hoy, None, None
    n = min(7, (fin - primer).days // 2)
    if n < 2:
        return 0, max(primer, hoy - datetime.timedelta(days=6)), hoy, None, None
    d = datetime.timedelta
    return n, fin - d(days=n - 1), fin, fin - d(days=2 * n - 1), fin - d(days=n)


def _buscadores(filas, clase, fuente, clave_ok=lambda k: True):
    """{clave: {clics, clics_antes, apariciones, apariciones_antes, posicion, posicion_antes}} de una fuente. Bing da cada página
    y cada búsqueda en semanas (una fecha por semana); Google, por días: siete contra siete."""
    fs = [f for f in filas if f[0] == fuente and f[1] == clase]
    dias = sorted({f[2] for f in fs}, reverse=True)
    semanal = fuente == "bing" and clase != "sitio"
    ahora, antes = (set(dias[:1]), set(dias[1:2])) if semanal else (set(dias[:7]), set(dias[7:14]))
    out = {}
    for _, _, dia, clave, clics, ap, pos in fs:
        if not clave_ok(clave) or dia not in ahora | antes:
            continue
        x = out.setdefault(clave, {"clics": 0, "clics_antes": 0, "apariciones": 0, "apariciones_antes": 0, "_p": 0, "_pn": 0, "_q": 0, "_qn": 0})
        s = "" if dia in ahora else "_antes"
        x["clics" + s] += clics
        x["apariciones" + s] += ap
        if pos is not None:
            a, b = ("_p", "_pn") if not s else ("_q", "_qn")
            x[a] += float(pos) * max(ap, 1)
            x[b] += max(ap, 1)
    for x in out.values():
        x["posicion"] = round(x["_p"] / x["_pn"], 1) if x["_pn"] else None
        x["posicion_antes"] = round(x["_q"] / x["_qn"], 1) if x["_qn"] else None
        for k in ("_p", "_pn", "_q", "_qn"):
            x.pop(k)
    return out, (max(ahora) if ahora else None), bool(antes)


def calcular(datos, arts, aj, hoy=None, rondas=None, conexiones=None):
    """La foto del rendimiento. `datos` es lo que devuelve rendimiento_datos()."""
    hoy = hoy or datetime.date.today()
    vis, bus = datos.get("visitas") or [], datos.get("buscadores") or []
    primer = datetime.date.fromisoformat(datos["primer_dia"]) if datos.get("primer_dia") else None
    n, a1, a2, b1, b2 = ventanas(primer, hoy)
    en = lambda dia, x, y: x is not None and x.isoformat() <= dia <= y.isoformat()  # noqa: E731
    pag, ori, dias = {}, {}, {}
    for dia, p, o, k in vis:
        dias[dia] = dias.get(dia, 0) + k
        s = 0 if en(dia, a1, a2) else 1 if en(dia, b1, b2) else None
        if s is None:
            continue
        x = pag.setdefault(p, {"n": [0, 0], "bus": [0, 0], "ia": [0, 0], "ori": {}})
        x["n"][s] += k
        if o in BUSCADORES:
            x["bus"][s] += k
        if o in IA:
            x["ia"][s] += k
        if s == 0:
            x["ori"][o] = x["ori"].get(o, 0) + k
        ori.setdefault(o, [0, 0])[s] += k

    fila = lambda p, x: {"pagina": p, "pieza": _pid(p, arts), "titulo": _nombre(p, arts), "lecturas": x["n"][0], "antes": x["n"][1] if n else None,  # noqa: E731
                         "pct": _pct(x["n"][0], x["n"][1]) if n else None, "origen": NOMBRES.get(max(x["ori"], key=x["ori"].get), "Otras webs") if x["ori"] else None}
    piezas = {p: x for p, x in pag.items() if _pid(p, arts)}
    orden = sorted(piezas.items(), key=lambda t: -t[1]["n"][0])
    triunfan = [fila(p, x) for p, x in orden[:10] if x["n"][0]]
    suben, caen = [], []
    if n:
        for p, x in pag.items():
            ahora, antes = x["n"]
            if max(ahora, antes) < aj["minimo"]:
                continue
            f = fila(p, x)
            a = arts.get(f["pieza"] or "")
            if ahora > antes and (not antes or f["pct"] >= aj["cambio_pct"]):
                suben.append(f)
            elif antes > ahora and f["pct"] <= -aj["cambio_pct"]:
                edad = _edad(a, hoy) if a else None
                f["normal"] = bool(a and not _perenne(a) and edad is not None and edad > 3)  # una noticia deja de leerse sola
                caen.append(f)
        suben.sort(key=lambda f: -(f["lecturas"] - f["antes"]))
        caen.sort(key=lambda f: (f["normal"], f["lecturas"] - f["antes"]))

    fuentes, busq_paginas, consultas = {}, {}, []
    for fte in ("google", "bing"):
        sitio, ultimo, hay_antes = _buscadores(bus, "sitio", fte)
        if not sitio:
            continue
        s = dict(sitio["sitio"], hasta=ultimo, comparable=hay_antes)
        s["pct"] = _pct(s["clics"], s["clics_antes"]) if hay_antes else None
        s["pct_apariciones"] = _pct(s["apariciones"], s["apariciones_antes"]) if hay_antes else None
        ps, _, comp = _buscadores(bus, "pagina", fte)
        sube, cae = [], []
        for p, x in ps.items():
            y = busq_paginas.setdefault(p, {"clics": 0, "apariciones": 0, "posicion": None})
            y["clics"] += x["clics"]
            y["apariciones"] += x["apariciones"]
            y["posicion"] = x["posicion"] if y["posicion"] is None else y["posicion"]
            if comp and max(x["apariciones"], x["apariciones_antes"]) >= aj["minimo"]:
                q = _pct(x["apariciones"], x["apariciones_antes"])
                f = dict(x, pagina=p, pieza=_pid(p, arts), titulo=_nombre(p, arts), pct=q)
                if q is None or q >= aj["cambio_pct"]:
                    sube.append(f)
                elif q <= -aj["cambio_pct"]:
                    cae.append(f)
        s["suben"] = sorted(sube, key=lambda f: -(f["apariciones"] - f["apariciones_antes"]))[:8]
        s["caen"] = sorted(cae, key=lambda f: f["apariciones"] - f["apariciones_antes"])[:8]
        fuentes[fte] = s
        cs, _, _ = _buscadores(bus, "consulta", fte)
        consultas += [dict(x, consulta=k, fuente=fte) for k, x in cs.items()]
    consultas.sort(key=lambda c: (-c["clics"], -c["apariciones"]))

    tot, tot_antes = sum(x["n"][0] for x in pag.values()), sum(x["n"][1] for x in pag.values())
    origenes = sorted(({"id": o, "nombre": NOMBRES.get(o, "Otras webs"), "lecturas": x[0], "antes": x[1] if n else None, "pct": _pct(*x) if n else None,
                        "ia": o in IA} for o, x in ori.items() if x[0] or x[1]), key=lambda f: -f["lecturas"])
    r = {"dia": hoy.isoformat(), "desde": primer.isoformat() if primer else None, "dias_comparados": n,
         "periodo": [a1.isoformat(), a2.isoformat()], "lecturas": tot, "lecturas_antes": tot_antes if n else None, "pct": _pct(tot, tot_antes) if n else None,
         "por_dia": [{"dia": d, "n": dias[d]} for d in sorted(dias)][-28:], "triunfan": triunfan, "suben": suben[:10], "caen": caen[:10],
         "origenes": origenes, "ia_lecturas": sum(x["ia"][0] for x in pag.values()), "buscadores": fuentes,
         "consultas": consultas[:20], "asistentes": rondas, "conexiones": conexiones or {}}
    r["recomendaciones"] = recomendar(r, busq_paginas, arts, aj, hoy)
    r["_paginas"] = {p: {"lecturas": (pag.get(p) or {"n": [0]})["n"][0], **(busq_paginas.get(p) or {"clics": 0, "apariciones": 0, "posicion": None})}
                     for p in set(pag) | set(busq_paginas)}
    return r


def enlace(pieza=None, accion=None):
    q = {"pieza": pieza} if pieza else {"vista": "seo"}
    if accion:
        q["accion"] = accion
    return GESTOR + "?" + urllib.parse.urlencode(q)


def recomendar(r, busq, arts, aj, hoy):
    """Qué conviene hacer, por reglas fijas y sin IA. Cada una dice en qué se apoya y lleva su enlace para intervenir."""
    out = []
    for f in [f for f in r["caen"] if not f["normal"]][:3]:
        if f["pieza"] and not f["normal"]:
            a = arts[f["pieza"]]
            out.append({"peso": 90, "titulo": "Refresca «%s»" % f["titulo"], "motivo": "Ha pasado de %d a %d lecturas y %s." % (
                f["antes"], f["lecturas"], "es una pieza que no caduca" if _perenne(a) else "es una noticia de hace tres días o menos"),
                "enlace": enlace(f["pieza"], "ia"), "boton": "Darle otro enfoque"})
    for f in r["suben"][:3]:
        if f["pieza"]:
            out.append({"peso": 80, "titulo": "Sigue el tema de «%s»" % f["titulo"], "motivo": "Sube de %d a %d lecturas; una segunda pieza aprovecha el tirón." % (f["antes"], f["lecturas"]),
                        "enlace": GESTOR + "?vista=noticia", "boton": "Encargar la segunda pieza"})
    flojas = [(x["apariciones"], p, x) for p, x in busq.items() if _pid(p, arts) and x["apariciones"] >= 50 and x["clics"] * 100 < x["apariciones"]]
    for ap, p, x in sorted(flojas, reverse=True)[:3]:
        out.append({"peso": 70, "titulo": "Cambia el título de «%s»" % _nombre(p, arts), "motivo": "Sale %d veces en los buscadores y casi nadie lo pulsa (%d clics). El repaso lo corrige solo; si no te convence, tócalo tú." % (ap, x["clics"]),
                    "enlace": enlace(p.strip("/"), "editar"), "boton": "Editar la pieza"})
    for c in [c for c in r["consultas"] if c["apariciones"] >= 30 and c["posicion"] and c["posicion"] > 10][:3]:
        out.append({"peso": 60, "titulo": "Escribe una guía sobre «%s»" % c["consulta"], "motivo": "Nos buscan por ahí (%d veces) y salimos en la posición %s: falta una pieza que lo conteste." % (
            c["apariciones"], _num(c["posicion"])), "enlace": GESTOR + "?vista=noticia", "boton": "Encargar la guía"})
    asis = r.get("asistentes") or {}
    if asis.get("preguntas") and not asis.get("citan"):
        out.append({"peso": 50, "titulo": "Los asistentes de IA todavía no nos citan", "motivo": "Ninguna de las %d respuestas de esta ronda enlaza a moticias.com. Lo que más ayuda son guías de referencia y que nos enlacen otras webs." % asis["preguntas"],
                    "enlace": enlace(), "boton": "Ver las respuestas"})
    if not (r.get("conexiones") or {}).get("google"):
        out.append({"peso": 40, "titulo": "Falta conectar Google", "motivo": "Sin eso no sé qué clics nos llegan de Google ni con qué búsquedas.", "enlace": enlace(), "boton": "Ver los pasos"})
    out.sort(key=lambda x: -x["peso"])
    return out[:8]


# ---------- el repaso ----------
def elegir_arreglos(arts, r, cambios, aj, hoy=None):
    """[{pieza, tipo, motivo, valor?}] de hoy. `cambios` son las filas de seo_cambios. No se toca lo que una persona deshizo o
    escribió a mano, ni lo cambiado hace menos de `reposo_dias`. Las columnas de opinión no se tocan."""
    hoy = hoy or datetime.date.today()
    vetadas, recientes = set(), set()
    limite = (hoy - datetime.timedelta(days=aj["reposo_dias"])).isoformat()
    for c in cambios:
        k = (c["pieza"], c["tipo"])
        if c.get("estado") == "deshecho" or c.get("nota") == "editado a mano" or str(c.get("nota") or "").startswith("deshace"):
            vetadas.add(k)
        if str(c.get("creado_at") or "")[:10] >= limite:
            recientes.add(k)
    libre = lambda p, t: (p, t) not in vetadas and (p, t) not in recientes  # noqa: E731
    pags = r.get("_paginas") or {}
    dato = lambda pid: pags.get("/%s/" % pid) or {"lecturas": 0, "clics": 0, "apariciones": 0}  # noqa: E731
    tocables = {k: a for k, a in arts.items() if a.get("status") == "publicado" and a.get("kind") != "opinion"}
    out, vistos = [], set()

    def poner(pid, tipo, motivo, valor=None):
        if (pid, tipo) in vistos or not libre(pid, tipo):
            return False
        vistos.add((pid, tipo))
        out.append({"pieza": pid, "tipo": tipo, "motivo": motivo, **({"valor": valor} if valor else {})})
        return True

    # 1. Reforzar lo que triunfa: las piezas más parecidas pasan a enlazar a la que sube.
    quedan = aj["refuerzos_dia"]
    for f in [x for x in (r.get("suben") or []) + (r.get("triunfan") or [])[:3] if x.get("pieza") in tocables][:4]:
        gana = f["pieza"]
        for h in SEO.relacionadas(gana, tocables, 4):
            if quedan <= 0:
                break
            ya = [x for x in tocables[h["id"]].get("relacionadas") or [] if isinstance(x, dict) and x.get("id")]
            if any(x["id"] == gana for x in ya):
                continue
            base = ya or SEO.relacionadas(h["id"], tocables, 3)
            valor = [{"id": gana, "titulo": tocables[gana].get("title")}] + [x for x in base if x["id"] != gana][:2]
            if poner(h["id"], "relacionadas", "Enlaza a «%s», que está funcionando" % tocables[gana].get("title"), valor):
                quedan -= 1

    # 2. Arreglar lo que no funciona: primero lo que más sale en buscadores o más se lee.
    cands = {}
    for p in SEO.propuestas(tocables, 100000):
        if p["tipo"] == "seo_title" and tocables[p["pieza"]].get("seo_title") and len(tocables[p["pieza"]]["seo_title"]) <= 66:
            continue  # ya tiene un título pensado para buscadores y casi cabe: cambiarlo lo empeora (24-12-2026)
        d = dato(p["pieza"])
        cands[(p["pieza"], p["tipo"])] = (p["impacto"] * (1 + math.log1p(d["apariciones"]) + math.log1p(d["lecturas"])), p["problema"])
    for pid in tocables:
        d = dato(pid)
        if d["apariciones"] >= 50 and d["clics"] * 100 < d["apariciones"]:
            cands[(pid, "seo_title")] = (1000 + d["apariciones"], "Sale %d veces en los buscadores y solo la pulsan %d." % (d["apariciones"], d["clics"]))
    textos, enlaces = aj["textos_dia"], aj["enlaces_dia"]
    for (pid, tipo), (_, motivo) in sorted(cands.items(), key=lambda t: (-t[1][0], t[0])):
        if tipo == "relacionadas":
            if enlaces > 0:
                valor = SEO.relacionadas(pid, tocables)
                if valor and poner(pid, tipo, motivo, valor):
                    enlaces -= 1
        elif textos > 0 and poner(pid, tipo, motivo):
            textos -= 1
    return out


# ---------- el correo ----------
def _num(x):
    if x is None:
        return "—"
    s = "{:,.1f}".format(x) if isinstance(x, float) and x != int(x) else "{:,}".format(int(x))
    return s.replace(",", "·").replace(".", ",").replace("·", ".")


def _cambio(p):
    if p is None:
        return ""
    return ' <span style="color:%s;white-space:nowrap">%s%s %%</span>' % ("#1c6b4a" if p >= 0 else "#a12b2b", "+" if p > 0 else "", _num(p))


def _boton(url, texto):
    return '<a href="%s" style="display:inline-block;padding:9px 14px;border:1px solid #141414;border-radius:8px;color:#141414;text-decoration:none;font-size:14px;margin:6px 6px 0 0">%s</a>' % (
        html.escape(url, quote=True), html.escape(texto))


def correo_semanal(r, hechos, ahora=None):
    """(asunto, cuerpo) del informe de la semana. `hechos` son los arreglos aplicados: {id, pieza, tipo, titulo, motivo, estado}."""
    e = html.escape
    pie = "color:#6b6f6c;font-size:13px;line-height:1.45"
    h2 = lambda t: '<h2 style="font:700 18px Georgia,serif;margin:28px 0 8px;border-top:1px solid #e3e4e1;padding-top:18px">%s</h2>' % e(t)  # noqa: E731

    def lista(fs, vacio, botones=lambda f: "", num=lambda f: "%s lecturas%s" % (_num(f["lecturas"]), _cambio(f["pct"]))):
        if not fs:
            return '<p style="%s">%s</p>' % (pie, e(vacio))
        return "".join('<div style="padding:10px 0;border-bottom:1px solid #eee"><b>%s</b><br><span style="font-size:14px">%s</span>%s</div>' % (
            e(f["titulo"]), num(f), ("<br>" + botones(f)) if botones(f) else "") for f in fs)

    ver = lambda f: _boton(SITIO + f["pagina"], "Leer")  # noqa: E731
    n = r["dias_comparados"]
    corto = "MOTICIAS esta semana: %s lecturas%s" % (_num(r["lecturas"]), "" if r["pct"] is None else " (%s%s %%)" % ("+" if r["pct"] > 0 else "", _num(r["pct"])))
    h = ['<div style="font:16px/1.5 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;color:#141414;max-width:640px;margin:0 auto">',
         '<p style="font:700 26px Georgia,serif;margin:0 0 4px">Cómo va MOTICIAS</p>']
    if n:
        h.append('<p style="margin:0"><b>%s lecturas</b>%s en %d días, frente a %s en los %d anteriores. Desde asistentes de IA, %s.</p>' % (
            _num(r["lecturas"]), _cambio(r["pct"]), n, _num(r["lecturas_antes"]), n, _num(r["ia_lecturas"])))
    else:
        h.append('<p style="margin:0"><b>%s lecturas</b> desde que las contamos%s. Las subidas y caídas saldrán cuando haya cinco días completos.</p>' % (
            _num(r["lecturas"]), " (%s)" % _fecha(r["desde"]) if r["desde"] else ""))
    h.append("<p>%s</p>" % _boton(enlace(), "Abrir el panel completo"))

    h.append(h2("Qué te propongo hacer"))
    h.append("".join('<div style="padding:10px 0;border-bottom:1px solid #eee"><b>%s</b><br><span style="font-size:14px">%s</span><br>%s</div>' % (
        e(x["titulo"]), e(x["motivo"]), _boton(x["enlace"], x["boton"])) for x in r["recomendaciones"][:6]) or '<p style="%s">Nada urgente esta semana.</p>' % pie)

    h.append(h2("Lo que está triunfando"))
    h.append(lista(r["triunfan"][:5], "Todavía no hay lecturas que contar.", lambda f: ver(f) + _boton(enlace(f["pieza"]), "Abrir en el gestor")))
    if n:
        h.append(h2("Lo que sube"))
        h.append(lista(r["suben"][:5], "Nada ha subido con claridad.", ver))
        h.append(h2("Lo que ha caído"))
        caen = [f for f in r["caen"] if not f["normal"]]
        h.append(lista(caen[:5], "Ninguna caída que preocupe.", lambda f: _boton(enlace(f["pieza"], "ia"), "Darle otro enfoque") + ver(f) if f["pieza"] else ver(f)))
        normales = len(r["caen"]) - len(caen)
        if normales:
            h.append('<p style="%s">Además, %d noticias de días pasados se leen menos, que es lo normal.</p>' % (pie, normales))

    h.append(h2("Buscadores"))
    for fte, nom in (("google", "Google"), ("bing", "Bing")):
        s = r["buscadores"].get(fte)
        if s:
            h.append('<p style="margin:6px 0"><b>%s:</b> %s clics%s y %s apariciones%s <span style="%s">(datos hasta el %s)</span></p>' % (
                nom, _num(s["clics"]), _cambio(s["pct"]), _num(s["apariciones"]), _cambio(s["pct_apariciones"]), pie, _fecha(s["hasta"])))
            for f in s["caen"][:3]:
                h.append('<p style="margin:2px 0 2px 12px;font-size:14px">Cae: %s (de %s a %s apariciones)%s</p>' % (
                    e(f["titulo"]), _num(f["apariciones_antes"]), _num(f["apariciones"]), " " + _boton(enlace(f["pieza"], "editar"), "Editar") if f["pieza"] else ""))
        else:
            h.append('<p style="margin:6px 0"><b>%s:</b> %s</p>' % (nom, "sin conectar todavía." if not (r["conexiones"] or {}).get(fte) else "todavía sin cifras."))

    a = r.get("asistentes") or {}
    h.append(h2("Asistentes de IA"))
    h.append('<p style="margin:6px 0">%s</p>' % ("%d de %d respuestas citan moticias.com (ronda del %s)." % (a["citan"], a["preguntas"], _fecha(a["ronda"])) if a.get("preguntas") else "Sin ronda de preguntas esta semana."))

    h.append(h2("Lo que he arreglado yo"))
    if hechos:
        cuenta = {}
        for c in hechos:
            cuenta[c["tipo"]] = cuenta.get(c["tipo"], 0) + 1
        h.append('<p style="margin:6px 0">%s.</p>' % e(" · ".join("%s: %d" % ({"seo_title": "títulos para buscadores", "seo_description": "descripciones", "relacionadas": "piezas con enlaces nuevos"}.get(t, t).capitalize(), k) for t, k in cuenta.items())))
        textos = [c for c in hechos if c["tipo"] != "relacionadas"][:8]
        h.append("".join('<div style="padding:10px 0;border-bottom:1px solid #eee"><b>%s</b><br><span style="font-size:14px">%s: %s</span><br>%s</div>' % (
            e(c["titulo"]), e(TIPOS.get(c["tipo"], c["tipo"]).capitalize()), e(str(c.get("despues") or "")), _boton(GESTOR + "?vista=seo&cambio=%s" % c["id"], "Deshacer o editar")) for c in textos))
        h.append('<p style="%s">El texto de las noticias no se toca nunca.</p>' % pie)
    else:
        h.append('<p style="%s">Ningún arreglo esta semana.</p>' % pie)
    ahora = ahora or datetime.datetime.now(datetime.timezone.utc)
    h.append('<p style="%s;margin-top:28px">Informe automático de los miércoles · %s. Los botones abren tu gestor; nada cambia hasta que tú lo confirmas allí.</p></div>' % (pie, _fecha(ahora.date().isoformat())))
    return corto, "\n".join(h)


def _fecha(d):
    y, m, dd = str(d)[:10].split("-")
    return "%d-%d-%s" % (int(dd), int(m), y)
