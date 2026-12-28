"""MOTICIAS · Respuestas de los medios: lee el buzón de la redacción y trae al gestor lo que contesta a un envío de prensa.

Petición de Rainer (28-12-2026), cambio `envios-de-prensa-a-mano`. Es el único fichero que habla con el buzón (API de correo de
Hostinger) y solo lee: nunca contesta, mueve, borra ni marca un mensaje como leído. Solo se guarda lo que contesta a un envío; del resto
del buzón no se guarda ni el remitente.

Variables (solo en Vercel): PRENSA_BUZON_LLAVE, una llave de la API de correo limitada al buzón de la redacción; PRENSA_BUZON, si
no es redaccion@moticias.com. Sin llave no se lee y el gestor lo dice.
"""
import datetime, html, json, os, re, sys, unicodedata, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bd as BD  # noqa: E402

API = "https://api.mail.hostinger.com/api/v1"
CAMPOS = "id,correo,nombre,asunto,extracto,recibido_at,automatica,envio_id,cuenta_id,persona_id,atendida_at"
TOPE = 40          # mensajes por pasada
PAGINAS = 20       # de 100 mensajes, buscando el último leído
DIAS = 60          # hasta cuándo un correo de un destinatario cuenta como respuesta aunque no la enlace
AUTO = re.compile(r"respuesta automatica|automatic reply|auto ?-?reply|autoreply|out of office|fuera de (la )?oficina|ausencia|ausente|"
                  r"undeliver|delivery (status|failure)|returned mail|no se ha podido entregar|mail delivery", re.I)
AUTO_DE = re.compile(r"^(mailer-daemon|postmaster|no-?reply|noreply)@", re.I)
CORTE = re.compile(r"^\s*(>|-{2,}\s*(original|mensaje original|forwarded)|_{10,}|(de|from):\s.+@|(el|on|le|am)\s.{5,200}(escribio|escribió|wrote|a écrit|schrieb)\s*:?\s*$)", re.I)


class ErrorBuzon(Exception):
    pass


def buzon():
    return (os.environ.get("PRENSA_BUZON") or "redaccion@moticias.com").strip().lower()


def llave():
    return (os.environ.get("PRENSA_BUZON_LLAVE") or "").strip().strip("\"'").strip()


def _get(ruta):
    req = urllib.request.Request(API + ruta, headers={"Authorization": "Bearer " + llave(), "Accept": "application/json", "User-Agent": "gestor/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise ErrorBuzon({401: "la llave del buzón no vale", 403: "la llave no da permiso para leer este buzón", 429: "el buzón pide esperar"}
                         .get(e.code, "el buzón respondió %s" % e.code))
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        raise ErrorBuzon("el buzón no contesta (%s)" % type(e).__name__)


def _plano(t):
    return unicodedata.normalize("NFD", (t or "").lower()).encode("ascii", "ignore").decode()


def _asunto(t):
    t = _plano(t).strip()
    while True:
        n = re.sub(r"^(re|rv|fwd?|aw|wg|respuesta)\s*(\[\d+\])?\s*:\s*", "", t)
        if n == t:
            return re.sub(r"\s+", " ", t)
        t = n


def es_automatica(m):
    de = ((m.get("from") or {}).get("address") or "")
    return bool(AUTO_DE.match(de) or AUTO.search(_plano(m.get("subject"))))


def extracto(cuerpo):
    """Lo que ha escrito quien contesta, sin el correo nuestro citado debajo."""
    t = cuerpo.get("text") or ""
    if not t.strip():
        t = re.sub(r"(?is)<(style|script|blockquote)\b.*?</\1>", " ", cuerpo.get("html") or "")
        t = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?i)<br\s*/?>|</(p|div|li|tr)>", "\n", t)))
    out = []
    for ln in t.replace("\r", "").split("\n"):
        if CORTE.match(ln):
            break
        out.append(re.sub(r"[ \t\xa0]+", " ", ln).strip())
    t = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()
    return t[:1500] + ("…" if len(t) > 1500 else "")


def casar(m, desde):
    """El destinatario al que corresponde el mensaje, o None si no contesta a un envío nuestro."""
    campos = "id,envio_id,cuenta_id,persona_id,correo,estado,prensa_envios(asunto)"
    ref = (m.get("inReplyTo") or "").strip()
    if ref:
        x = BD.leer("prensa_destinatarios", select=campos, detalle="eq." + ref[:300], limit="1")
        if x:
            return x[0]
    de = ((m.get("from") or {}).get("address") or "").strip().lower()
    if "@" not in de or AUTO_DE.match(de):
        return None
    base = {"select": campos, "quitado_at": "is.null", "estado": "in.(enviado,abierto,clic,respondido)", "at": "gte." + desde, "order": "id.desc"}
    x = BD.leer("prensa_destinatarios", correo="eq." + de, limit="20", **base)
    if x:
        a = _asunto(m.get("subject"))
        return next((y for y in x if a and _asunto((y.get("prensa_envios") or {}).get("asunto")) == a), x[0])
    # Contesta un compañero: mismo dominio del medio y el asunto es el de nuestro envío.
    import prensa as PR
    dom, a = de.split("@")[1], _asunto(m.get("subject"))
    if dom in PR.GENERICOS or len(a) < 8:
        return None
    for y in BD.leer("prensa_destinatarios", correo="ilike.*@" + dom, limit="50", **base):
        if _asunto((y.get("prensa_envios") or {}).get("asunto")) == a:
            return y
    return None


def guardar(m, d, cuerpo):
    """Una respuesta, una sola vez. Las automáticas se guardan marcadas y no cuentan como respuesta."""
    clave = (m.get("messageId") or "%s:%s" % (buzon(), m["uid"]))[:400]
    if BD.leer("prensa_respuestas", select="id", clave="eq." + clave):
        return False
    auto, de = es_automatica(m), m.get("from") or {}
    correo = (de.get("address") or "sin-remitente@desconocido.invalid").strip().lower()[:200]
    txt = extracto(cuerpo)
    BD.insertar("prensa_respuestas", {
        "clave": clave, "correo": correo, "nombre": (de.get("name") or "").strip()[:160] or None, "asunto": (m.get("subject") or "")[:300] or None,
        "extracto": txt or None, "recibido_at": m.get("date") or datetime.datetime.now(datetime.timezone.utc).isoformat(), "automatica": auto,
        "envio_id": d["envio_id"], "destinatario_id": d["id"], "cuenta_id": d.get("cuenta_id"), "persona_id": d.get("persona_id")})
    if auto:
        return False
    if d["estado"] != "baja":
        BD.actualizar("prensa_destinatarios", {"id": "eq.%d" % d["id"], "estado": "neq.baja"},
                      {"estado": "respondido", "at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")})
    if d.get("cuenta_id"):
        BD.insertar("crm_actividades", {"cuenta_id": d["cuenta_id"], "persona_id": d.get("persona_id"), "tipo": "correo_entrante",
                                        "notas": ("Respuesta a «%s»: %s" % ((d.get("prensa_envios") or {}).get("asunto") or "un envío", txt))[:2000],
                                        "quien": "buzón de la redacción"})
    return True


def _nuevos(mid, ultimo):
    """Mensajes posteriores al último leído, del más viejo al más nuevo."""
    out = []
    for p in range(1, PAGINAS + 1):
        r = _get("/mailboxes/%s/folders/INBOX/messages?page=%d&perPage=100&sort=-uid" % (mid, p))
        filas = r.get("data") or []
        out += [m for m in filas if int(m["uid"]) > ultimo]
        if not filas or int(filas[-1]["uid"]) <= ultimo or p >= int((r.get("pagination") or {}).get("totalPages") or 1):
            break
    return sorted(out, key=lambda m: int(m["uid"]))


def pasar():
    """Una lectura del buzón. Nunca lanza: lo que falla se guarda y se dice en el gestor."""
    if not llave():
        return {"conectado": False, "nuevas": 0}
    b, r, fila, ultimo = buzon(), {"conectado": True, "nuevas": 0}, None, 0
    try:
        ant = BD.leer("prensa_buzon", select="ultimo_uid", buzon="eq." + b)
        mio = [x for x in (_get("/me").get("data") or {}).get("mailboxes") or [] if (x.get("address") or "").lower() == b]
        if not mio:
            raise ErrorBuzon("la llave no es de %s" % b)
        mid = mio[0]["resourceId"]
        if not ant:  # primera vez: se empieza desde hoy, sin traer correo antiguo
            u = _get("/mailboxes/%s/folders/INBOX/messages?page=1&perPage=1&sort=-uid" % mid).get("data") or []
            ultimo = int(u[0]["uid"]) if u else 0
        else:
            ultimo = int(ant[0]["ultimo_uid"])
            desde = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=DIAS)).isoformat(timespec="seconds")
            for m in _nuevos(mid, ultimo)[:TOPE]:
                d = casar(m, desde)
                if d:
                    r["nuevas"] += guardar(m, d, _get("/mailboxes/%s/folders/INBOX/messages/%d/text" % (mid, int(m["uid"]))).get("data") or {})
                ultimo = int(m["uid"])
        fila = {"error": None}
    except (ErrorBuzon, BD.ErrorBD, KeyError, TypeError, ValueError) as e:
        r["error"] = str(e)[:300] if isinstance(e, (ErrorBuzon, BD.ErrorBD)) else "el buzón ha contestado algo que no se entiende"
        fila = {"error": r["error"]}
    try:
        if fila["error"] is None or ultimo:
            fila["ultimo_uid"] = ultimo
        if fila["error"] is None:
            fila["leido_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        if BD.leer("prensa_buzon", select="buzon", buzon="eq." + b):
            BD.actualizar("prensa_buzon", {"buzon": "eq." + b}, fila)
        elif fila["error"] is None:  # sin fila no se ha empezado: un fallo no fija el punto de partida
            BD.insertar("prensa_buzon", dict(fila, buzon=b))
        if r["nuevas"]:
            import prensa as PR
            PR.recalcular()
    except BD.ErrorBD as e:
        r["error"] = str(e)[:300]
    return r


def estado():
    f = BD.leer("prensa_buzon", select="leido_at,error", buzon="eq." + buzon())
    f = f[0] if f else {}
    return {"leido_at": f.get("leido_at"), "error": f.get("error"), "buzon": buzon(), "conectado": bool(llave())}
