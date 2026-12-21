"""MOTICIAS · Puerta de la sala de prensa para Amarantia (función de Vercel, Python, solo biblioteca estándar).
Cambio pedidos-de-amarantia (22-12-2026). Contrato: docs/prensa/contratos/sala-de-prensa-difusion.v1.yaml.

  POST /api/amarantia/v1/pedidos               deposita una nota (cabecera Clave-Repeticion)
  GET  /api/amarantia/v1/pedidos/{id}          estado, valoración del asesor y destinatarios posibles
  GET  /api/amarantia/v1/pedidos/{id}/informe  repercusión (en ensayo, siempre vacía: no se ha difundido nada)
  POST /api/amarantia/v1/pedidos/{id}/retirar  la retira (nunca se borra)

Solo modo «ensayo»: se valora y se cuenta; NO se publica ni se crea ningún envío. El modo «real» contesta 403: no está
construido, y pide una decisión escrita de Rainer y la revisión del abogado (docs/prensa/legal-contactos.md).
Nunca devuelve nombres de medios, periodistas, correos ni tarifas. La llave, AMARANTIA_LLAVE, solo en Vercel.
"""
import datetime, hashlib, hmac, json, os, re, sys, urllib.parse
from http.server import BaseHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import bd as BD  # noqa: E402
import prensa_asesor as A  # noqa: E402
import prensa_valor as PV  # noqa: E402
from taxonomia import Taxonomia  # noqa: E402

V = A.cfg_vertical()
TX = Taxonomia()
TABLA = "prensa_pedidos_ensayo"
ALCANCES = ("publicacion", "difusion", "difusion_amplia")
OBJETIVOS = ("noticia", "lanzamiento", "marca", "venta")
TOPE = 200000  # bytes por petición
METODO = "Solo publicaciones comprobadas una a una; sin valor publicitario equivalente. En ensayo no se difunde nada, así que no hay repercusión."


def error(st, codigo, mensaje):
    return st, {"codigo": codigo, "mensaje": mensaje}


def autorizada(cab):
    """None si la llave vale; si no, la respuesta de error. Sin llave configurada la puerta está cerrada."""
    llave = os.environ.get("AMARANTIA_LLAVE", "").strip()
    if len(llave) < 32:
        return error(503, "sin_configurar", "La puerta no está abierta todavía en MOTICIAS.")
    dada = str(cab.get("Authorization") or "")
    if not dada.startswith("Bearer ") or not hmac.compare_digest(dada[7:].strip().encode("utf-8"), llave.encode("utf-8")):
        return error(401, "sin_credencial", "Credencial no válida.")
    return None


def _texto(d, k, minimo, maximo):
    v = d.get(k)
    if v is None and not minimo:
        return ""
    if not isinstance(v, str) or not minimo <= len(v.strip()) <= maximo:
        raise ValueError("«%s» debe ser un texto de %d a %d caracteres." % (k, minimo, maximo))
    return v.strip()


def leer_pedido(d):
    """Valida el cuerpo según el contrato (PedidoNuevo). ValueError con la frase del fallo."""
    if not isinstance(d, dict) or not isinstance(d.get("emisor"), dict) or not isinstance(d.get("nota"), dict):
        raise ValueError("Faltan el emisor o la nota.")
    em, no = d["emisor"], d["nota"]
    p = {"referencia": _texto(d, "referencia_amarantia", 1, 80), "organizacion": _texto(em, "organizacion", 1, 200),
         "web": _texto(em, "web", 1, 300), "ficticio": em.get("ficticio") is True, "titulo": _texto(no, "titulo", 3, 300),
         "nota": {"subtitulo": _texto(no, "subtitulo", 0, 400), "cuerpo": _texto(no, "cuerpo", 200, 20000)},
         "objetivo": d.get("objetivo") or "noticia", "alcance": d.get("alcance_solicitado")}
    if not re.match(r"^https?://[^\s/]+", p["web"]):
        raise ValueError("La web del emisor debe ser una dirección completa.")
    if p["objetivo"] not in OBJETIVOS:
        raise ValueError("Objetivo no válido.")
    if p["alcance"] not in ALCANCES:
        raise ValueError("Alcance no válido.")
    return p


def valorar(p):
    """El asesor de siempre (reglas fijas, sin IA) y el recuento de destinatarios; frases propias, sin precios."""
    an = A.analizar({"titulo": p["titulo"], "subtitulo": p["nota"]["subtitulo"], "cuerpo": p["nota"]["cuerpo"],
                     "organizacion": p["organizacion"]}, V, TX, p["objetivo"])
    ej = an["ejes"]
    asesor = {"puntuacion": int(an["puntuacion"]), "veredicto": an["veredicto"], "tipo": "publicidad" if an["tipo"] == "promocion" else "nota",
              "avisos": [{"frase": a.get("frase") or p["titulo"], "problema": a["que"], "arreglo": a.get("arreglo") or None} for a in an["avisos"][:20]],
              "ejes": {"modo": ej.get("submodo") or ej.get("modo") or "", "tema": (ej.get("temas") or [""])[0], "territorio": (ej.get("territorios") or [""])[0]}}
    aud = PV.recuento({k: ej[k] for k in ("submodo", "modo", "territorios", "temas")}, "difusion", TX)
    planes = {x["id"]: x.get("requiere") or {} for x in V["prensa"]["planes"]}
    minimo, plus, s = planes["difusion"]["destinatarios_min"], planes["difusion-plus"], asesor["puntuacion"]
    n = aud["individual"] if aud else None
    if asesor["tipo"] == "publicidad" or p["objetivo"] == "venta":
        alc, por = "no_procede", "El texto presenta un producto, no un hecho noticiable: como nota de prensa no procede."
    elif s < 60:
        alc, por = "publicacion", "Con %d de 100 la nota no pasa el filtro para enviarla a periodistas (60): conviene arreglar antes los avisos." % s
    elif n is None:
        alc, por = "publicacion", "La nota está en %d de 100, pero ahora no se han podido contar los destinatarios." % s
    elif n < minimo:
        alc, por = "publicacion", "La nota está en %d de 100, pero solo hay %d destinatarios de su sector y hacen falta %d." % (s, n, minimo)
    elif s >= plus["puntuacion_min"] and n >= plus["destinatarios_min"]:
        alc, por = "difusion_amplia", "Nota sólida, con %d de 100, y %d destinatarios de su sector." % (s, n)
    else:
        alc, por = "difusion", "La nota está en %d de 100 y hay %d destinatarios de su sector." % (s, n)
    rec = {"alcance": alc, "por_que": por}
    if aud:
        rec["destinatarios_posibles"] = {"periodistas": aud["periodistas"], "redacciones": aud["redacciones"]}
    return asesor, rec


def publico(f):
    """La fila, con la forma «Pedido» del contrato."""
    return {"id": f["id"], "referencia_amarantia": f["referencia"], "modo": "ensayo", "estado": f["estado"], "motivo": f.get("motivo"),
            "asesor": f.get("asesor") or None, "recomendacion": f.get("recomendacion") or None,
            "difusion": {"estado": "no_procede", "destinatarios": 0, "aprobada_at": None, "enviada_at": None},
            "url_publicada": None, "recibido_at": f["recibido_at"]}


def _fila(**filtro):
    r = BD.leer(TABLA, select="*", origen="eq.amarantia", limit="1", **filtro)
    return r[0] if r else None


def crear(d, clave):
    if not re.match(r"^[A-Za-z0-9._:-]{8,128}$", clave or ""):
        return error(400, "falta_clave", "Falta la cabecera Clave-Repeticion (de 8 a 128 letras, cifras o guiones).")
    if isinstance(d, dict) and d.get("modo") == "real":
        return error(403, "modo_real_no_autorizado", "Modo real no autorizado: de momento, solo «ensayo».")
    if not isinstance(d, dict) or d.get("modo") != "ensayo":
        return error(400, "modo_no_valido", "El modo debe ser «ensayo».")
    try:
        p = leer_pedido(d)
    except ValueError as e:
        return error(400, "cuerpo_no_valido", str(e))
    huella = hashlib.sha256(json.dumps(d, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()

    def repetida():
        f = _fila(clave_repeticion="eq." + clave)
        if not f:
            return None
        return (202, publico(f)) if f["huella"] == huella else error(409, "clave_repetida", "Esa Clave-Repeticion ya se usó con otra nota.")

    ya = repetida()
    if ya:
        return ya
    asesor, rec = valorar(p)
    pid = "pe-" + hashlib.sha256(("amarantia|" + clave).encode("utf-8")).hexdigest()[:24]
    try:
        f = BD.insertar(TABLA, dict(p, id=pid, origen="amarantia", clave_repeticion=clave, huella=huella, asesor=asesor, recomendacion=rec))[0]
    except BD.ErrorBD:
        ya = repetida()  # dos entregas a la vez: la segunda contesta lo mismo que la primera
        if ya:
            return ya
        raise
    BD.registrar("Amarantia", "pedido_ensayo", pid, {"puntuacion": asesor["puntuacion"]})
    return 202, publico(f)


def retirar(pid, d, clave):
    if not re.match(r"^[A-Za-z0-9._:-]{8,128}$", clave or ""):
        return error(400, "falta_clave", "Falta la cabecera Clave-Repeticion.")
    motivo = d.get("motivo") if isinstance(d, dict) else None
    if not isinstance(motivo, str) or not 3 <= len(motivo.strip()) <= 500:
        return error(400, "falta_motivo", "Falta el motivo (de 3 a 500 caracteres).")
    f = _fila(id="eq." + pid)
    if not f:
        return error(404, "no_existe", "No existe ese pedido.")
    if f["estado"] != "retirada":  # repetirlo no cambia nada
        f = BD.actualizar(TABLA, {"id": "eq." + pid}, {"estado": "retirada", "motivo": motivo.strip(),
                                                       "retirado_at": datetime.datetime.now(datetime.timezone.utc).isoformat()})[0]
        BD.registrar("Amarantia", "pedido_ensayo_retirado", pid)
    return 200, publico(f)


def informe(pid):
    f = _fila(id="eq." + pid)
    if not f:
        return error(404, "no_existe", "No existe ese pedido.")
    return 200, {"pedido_id": pid, "hasta": datetime.date.today().isoformat(), "impactos": [], "alcance_potencial": None,
                 "medios_sin_audiencia": 0, "impactos_estimados": None,
                 "metricas_medidas": {"aperturas": 0, "clics": 0, "respuestas": 0, "rebotes": 0, "bajas": 0}, "metodo": METODO}


def atender(metodo, ruta, cab, cuerpo):
    """(estado, objeto). `ruta`, lo que va detrás de /api/amarantia/v1/."""
    no = autorizada(cab)
    if no:
        return no
    m = re.match(r"^pedidos(?:/(pe-[a-f0-9]{24})(?:/(informe|retirar))?)?$", (ruta or "").strip("/"))
    if not m:
        return error(404, "no_existe", "No existe esa dirección o ese pedido.")
    pid, que = m.groups()
    d = None
    if metodo == "POST":
        try:
            d = json.loads(cuerpo or b"")
        except ValueError:
            return error(400, "json_no_valido", "El cuerpo no es un JSON válido.")
    clave = str(cab.get("Clave-Repeticion") or "").strip()
    try:
        if metodo == "POST" and not pid:
            return crear(d, clave)
        if metodo == "POST" and que == "retirar":
            return retirar(pid, d, clave)
        if metodo == "GET" and pid and que == "informe":
            return informe(pid)
        if metodo == "GET" and pid and not que:
            f = _fila(id="eq." + pid)
            return (200, publico(f)) if f else error(404, "no_existe", "No existe ese pedido.")
    except BD.ErrorBD:
        return error(503, "sin_base", "La base de MOTICIAS no contesta; vuelva a intentarlo.")  # 503: quien llama reintenta
    return error(405, "metodo_no_valido", "Método no válido para esa dirección.")


class handler(BaseHTTPRequestHandler):
    def _enviar(self, st, obj):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(st)
        for k, v in (("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store"), ("X-Robots-Tag", "noindex"), ("Content-Length", str(len(b)))):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def _ruta(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query).get("ruta")  # la pone la regla de vercel.json
        return q[0] if q else u.path.split("/api/amarantia/v1/", 1)[-1]

    def do_GET(self):
        self._enviar(*atender("GET", self._ruta(), self.headers, None))

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        if n > TOPE:
            return self._enviar(*error(413, "demasiado_grande", "La petición es demasiado grande."))
        self._enviar(*atender("POST", self._ruta(), self.headers, self.rfile.read(n) if n > 0 else b""))
