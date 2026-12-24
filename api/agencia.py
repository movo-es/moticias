"""MOTICIAS · Puerta de la agencia digital del grupo (función de Vercel, Python, solo biblioteca estándar).
Cambio puerta-de-la-agencia (23-12-2026). Contrato: docs/prensa/contratos/moticias-agencia.v1.yaml.

  GET  /api/v1/agencia/sensores/titulares?desde=&limite=   posibles grandes noticias, con «tragedia» (src/tragedia.py)
  GET  /api/v1/agencia/emisores/{emisor}/huella            última batería semanal en los asistentes de IA
  GET  /api/v1/agencia/emisores/{emisor}/repercusion       recuentos de publicaciones comprobadas
  POST /api/v1/agencia/emisores/{emisor}/notas             nota de prensa, solo en ensayo (cabecera Clave-Repeticion)
  POST /api/v1/agencia/emisores/{emisor}/patrocinados      petición de contenido patrocinado: oportunidad en el CRM

No publica ni envía nada. Nunca devuelve nombres de medios (tampoco su enlace, que los delata: «url» va vacía),
periodistas, correos ni tarifas. Emisores, en verticals → agencia. La llave, MOXO_LLAVE, solo en Vercel.
"""
import datetime, hashlib, hmac, json, os, re, sys, urllib.parse
from http.server import BaseHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import bd as BD  # noqa: E402
from pedidos_ensayo import V, valorar  # noqa: E402
from sensores_titulares import es_grande  # noqa: E402
from tragedia import es_tragedia  # noqa: E402

NOTAS, PETICIONES = "prensa_pedidos_ensayo", "agencia_peticiones"
EMISORES = {e["id"]: e for e in V["agencia"]["emisores"]}
QUIEN = "agencia digital"
TOPE = 100000  # bytes por petición
PAGINA = 1000  # filas por lectura de la base
UUID = re.compile(r"^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$")


def error(st, codigo, mensaje):
    return st, {"codigo": codigo, "mensaje": mensaje}


def limpia(llave):
    """La llave se pega a mano en Vercel: fuera espacios y saltos de línea (también en medio) y comillas de los extremos."""
    return re.sub(r"\s+", "", llave or "").strip("\"'“”«»`")


def autorizada(cab):
    """None si la llave vale; si no, la respuesta de error. Sin llave configurada la puerta está cerrada."""
    llave = limpia(os.environ.get("MOXO_LLAVE"))
    if len(llave) < 32:
        return error(503, "sin_configurar", "La puerta no está abierta todavía en MOTICIAS.")
    dada = str(cab.get("Authorization") or "")
    if not dada.startswith("Bearer ") or not hmac.compare_digest(limpia(dada[7:]).encode("utf-8"), llave.encode("utf-8")):
        return error(401, "sin_credencial", "Credencial no válida.")
    return None


def _texto(d, k, minimo, maximo):
    v = d.get(k)
    if not isinstance(v, str) or not minimo <= len(v.strip()) or len(v) > maximo:
        raise ValueError("«%s» debe ser un texto de %d a %d caracteres." % (k, minimo, maximo))
    return v.strip()


def _huella(emisor, d):
    return hashlib.sha256(json.dumps([emisor, d], sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


# ---------- titulares ----------
def tipo_de(titular, tragedia):
    s, ag = V["sensores"], V["agencia"]
    for regla, tipo in zip(s["grandes"], ag["tipos"]):
        if es_grande(titular, [regla]):
            return tipo
    return "accidente" if tragedia else "otro"


def titulares(q):
    try:
        desde = datetime.datetime.fromisoformat((q.get("desde") or "").strip().replace(" ", "+").replace("Z", "+00:00"))
        if desde.tzinfo is None:
            desde = desde.replace(tzinfo=datetime.timezone.utc)
        desde = desde.astimezone(datetime.timezone.utc)
        limite = int(q.get("limite") or 100)
        if not 1 <= limite <= 500:
            raise ValueError
    except (ValueError, OverflowError):
        return error(400, "parametros_no_validos", "«desde» es obligatorio (fecha y hora) y «limite» va de 1 a 500.")
    sal, salto = [], 0
    while len(sal) < limite:
        # Los medios de fuera (id «int-») no cuentan, como en los avisos de la redacción.
        filas = BD.leer("sensores_titulares", select="id,titulo,grande,visto_at", visto_at="gte." + desde.isoformat(),
                        medio="not.like.int-*", order="visto_at.asc,id.asc", limit=str(PAGINA), offset=str(salto))
        for f in filas:
            tr = es_tragedia(f["titulo"])
            # Una tragedia sale siempre, aunque el titular no casara con las reglas de «gran noticia».
            if (f["grande"] or tr) and len(sal) < limite:
                sal.append({"id": str(f["id"]), "titular": f["titulo"][:400], "url": None, "tipo": tipo_de(f["titulo"], tr),
                            "tragedia": tr, "visto_at": f["visto_at"]})
        if len(filas) < PAGINA:
            break
        salto += PAGINA
    return 200, {"titulares": sal}


# ---------- huella y repercusión ----------
def huella(em):
    vacia = {"semana": None, "preguntas": 0, "citas": 0}
    if not em.get("huella"):
        return 200, vacia
    # la ronda de esta semana se va haciendo cada día (cambio rendimiento-diario): se da la última que ya está entera
    entera = (datetime.date.today() - datetime.timedelta(days=6)).isoformat()
    ult = BD.leer("seo_llm", select="ronda", error="is.null", ronda="lte." + entera, order="ronda.desc", limit="1")
    if not ult:
        return 200, vacia
    filas = BD.leer("seo_llm", select="marcas,cita_moticias", ronda="eq." + ult[0]["ronda"], error="is.null", limit="1000")
    citas = sum(1 for f in filas if ((f.get("marcas") or {}).get(em["huella"]) or {}).get("mencion")
                or (em["huella"] == "moticias" and f.get("cita_moticias")))
    d = datetime.date.fromisoformat(ult[0]["ronda"][:10])
    return 200, {"semana": (d - datetime.timedelta(days=d.weekday())).isoformat(), "preguntas": len(filas), "citas": citas}


def _dominio(web):
    web = str(web or "").strip().lower()
    d = urllib.parse.urlparse(web if "://" in web else "https://" + web).hostname or ""
    return d[4:] if d.startswith("www.") else d


def repercusion(em):
    suyas = []
    for n in BD.leer("prensa_notas", select="id,titulo,nota,actualizado", estado="eq.publicada", order="actualizado.desc", limit="1000"):
        no = n.get("nota") or {}
        if (_dominio(no.get("web")) or None) == _dominio(em["web"]) or str(no.get("organizacion") or "").strip().lower() == em["nombre"].lower():
            suyas.append(n)
    sal = []
    for n in suyas[:100]:
        cob = BD.leer("prensa_coberturas", select="cuenta_id,dominio,medio_texto,url,at", nota_id="eq." + n["id"], estado="eq.verificado", limit="1000")
        medios = {c.get("cuenta_id") or c.get("dominio") or c.get("medio_texto") or _dominio(c.get("url")) for c in cob}
        sal.append({"id": n["id"], "titulo": n["titulo"][:300], "impactos": len(cob), "medios": len(medios),
                    "actualizada_at": max([n["actualizado"]] + [c["at"] for c in cob if c.get("at")])})
    return 200, {"notas": sal}


# ---------- lo que la agencia manda ----------
def _repetida(tabla, clave, hu, **filtro):
    f = BD.leer(tabla, select="*", clave_repeticion="eq." + clave, limit="1", **filtro)
    if not f:
        return None, None
    if f[0]["huella"] != hu:
        return f[0], error(409, "clave_repetida", "Esa Clave-Repeticion ya se usó con otro contenido.")
    return f[0], (200, {"id": f[0]["id"]})


def nota(em, d, clave):
    if d.get("modo") != "ensayo":
        return error(400, "modo_no_valido", "De momento solo se admite el modo «ensayo».")
    titulo, texto, idioma = _texto(d, "titulo", 1, 200), _texto(d, "texto", 1, 8000), _texto(d, "idioma", 2, 5)
    enlace, hecho, pieza, version = d.get("enlace"), d.get("hecho_con"), d.get("pieza"), d.get("version")
    if enlace is not None and (not isinstance(enlace, str) or len(enlace) > 600):
        raise ValueError("«enlace» debe ser una dirección.")
    if hecho not in (None, "persona", "ia"):
        raise ValueError("«hecho_con» es «persona» o «ia».")
    if pieza is not None and not (isinstance(pieza, str) and UUID.match(pieza)):
        raise ValueError("«pieza» no es una referencia válida.")
    if version is not None and (isinstance(version, bool) or not isinstance(version, int) or version < 1):
        raise ValueError("«version» es un número desde 1.")
    hu = _huella(em["id"], d)
    _, ya = _repetida(NOTAS, clave, hu, origen="eq.agencia")
    if ya:
        return ya
    p = {"referencia": (pieza or clave)[:80], "organizacion": em["nombre"], "web": em["web"], "ficticio": False, "titulo": titulo,
         "nota": {"subtitulo": "", "cuerpo": texto, "idioma": idioma, "enlace": enlace or None, "hecho_con": hecho, "version": version},
         "objetivo": "noticia", "alcance": "difusion"}
    asesor, rec = valorar(p)
    pid = "pe-" + hashlib.sha256(("agencia|" + clave).encode("utf-8")).hexdigest()[:24]
    try:
        BD.insertar(NOTAS, dict(p, id=pid, origen="agencia", clave_repeticion=clave, huella=hu, asesor=asesor, recomendacion=rec))
    except BD.ErrorBD:
        _, ya = _repetida(NOTAS, clave, hu, origen="eq.agencia")  # dos entregas a la vez
        if ya:
            return ya
        raise
    BD.registrar(QUIEN, "pedido_ensayo", pid, {"emisor": em["id"], "puntuacion": asesor["puntuacion"]})
    return 201, {"id": pid}


def _oportunidad(em, fila):
    """La petición, en el CRM: la cuenta del emisor (se crea la primera vez), lo que pide y un siguiente paso para hoy."""
    dom = _dominio(em["web"])
    r = BD.leer("crm_cuentas", select="id,tipo", producto="eq.moticias", dominio="eq." + dom, archivada_at="is.null", limit="10")
    r = sorted((x for x in r if x["tipo"] in ("patrocinador", "anunciante", "empresa")), key=lambda x: ("patrocinador", "anunciante", "empresa").index(x["tipo"]))
    if r:
        cid = r[0]["id"]
    else:
        cid = BD.insertar("crm_cuentas", {"producto": "moticias", "tipo": "patrocinador", "nombre": em["nombre"], "web": em["web"], "dominio": dom,
                                          "origen": "agencia", "etiquetas": ["agencia"], "creada_por": QUIEN})[0]["id"]
        BD.insertar("crm_estados", {"cuenta_id": cid, "estado": "contactado", "quien": QUIEN, "motivo": "pidió un contenido patrocinado"})
    BD.insertar("crm_pasos", {"cuenta_id": cid, "que": ("Contestar a la agencia: " + fila["asunto"])[:200], "fecha": datetime.date.today().isoformat(),
                              "responsable": "comercial", "creado_por": QUIEN})
    BD.insertar("crm_actividades", {"cuenta_id": cid, "tipo": "nota", "quien": QUIEN,
                                    "notas": ("Contenido patrocinado que pide la agencia (%s): %s. %s" % (fila["id"], fila["asunto"], fila["detalle"]))[:2000]})
    BD.actualizar(PETICIONES, {"id": "eq." + fila["id"]}, {"cuenta_id": cid})


def patrocinado(em, d, clave):
    asunto, detalle = _texto(d, "asunto", 5, 160), _texto(d, "detalle", 20, 2000)
    hu = _huella(em["id"], d)
    fila, ya = _repetida(PETICIONES, clave, hu)
    if ya and (ya[0] == 409 or fila.get("cuenta_id")):
        return ya
    if not fila:
        pid = "pa-" + hashlib.sha256(("agencia|" + clave).encode("utf-8")).hexdigest()[:24]
        try:
            fila = BD.insertar(PETICIONES, {"id": pid, "clave_repeticion": clave, "huella": hu, "emisor": em["id"], "asunto": asunto, "detalle": detalle})[0]
        except BD.ErrorBD:
            _, ya = _repetida(PETICIONES, clave, hu)  # dos entregas a la vez: la otra apunta la oportunidad
            if ya:
                return ya
            raise
        BD.registrar(QUIEN, "patrocinado_pedido", pid, {"emisor": em["id"]})
    _oportunidad(em, fila)  # si el CRM falló la vez anterior, la repetición lo termina
    return (200 if ya else 201), {"id": fila["id"]}


def atender(metodo, ruta, q, cab, cuerpo):
    """(estado, objeto). `ruta`, lo que va detrás de /api/v1/agencia/."""
    no = autorizada(cab)
    if no:
        return no
    ruta = (ruta or "").strip("/")
    try:
        if ruta == "sensores/titulares":
            return titulares(q) if metodo == "GET" else error(405, "metodo_no_valido", "Esa dirección solo se lee.")
        m = re.match(r"^emisores/([^/]{2,120})/(huella|repercusion|notas|patrocinados)$", ruta)
        if not m:
            return error(404, "no_existe", "No existe esa dirección.")
        em, que = EMISORES.get(m.group(1)), m.group(2)
        if not em:
            return error(403, "emisor_no_autorizado", "Ese emisor no está en esta conexión.")
        if metodo != ("POST" if que in ("notas", "patrocinados") else "GET"):
            return error(405, "metodo_no_valido", "Método no válido para esa dirección.")
        if metodo == "GET":
            return huella(em) if que == "huella" else repercusion(em)
        clave = str(cab.get("Clave-Repeticion") or "").strip().lower()
        if not UUID.match(clave):
            return error(400, "falta_clave", "Falta la cabecera Clave-Repeticion (un identificador UUID).")
        try:
            d = json.loads(cuerpo or b"")
        except ValueError:
            return error(400, "json_no_valido", "El cuerpo no es un JSON válido.")
        if not isinstance(d, dict):
            return error(400, "cuerpo_no_valido", "El cuerpo debe ser un objeto.")
        try:
            return (nota if que == "notas" else patrocinado)(em, d, clave)
        except ValueError as e:
            return error(400, "cuerpo_no_valido", str(e))
    except BD.ErrorBD:
        return error(503, "sin_base", "La base de MOTICIAS no contesta; vuelva a intentarlo.")  # 503: quien llama reintenta


class handler(BaseHTTPRequestHandler):
    def _enviar(self, st, obj):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(st)
        for k, v in (("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store"), ("X-Robots-Tag", "noindex"), ("Content-Length", str(len(b)))):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def _pide(self):
        u = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        return q.get("ruta") or u.path.split("/api/v1/agencia/", 1)[-1], q  # «ruta» la pone la regla de vercel.json

    def do_GET(self):
        self._enviar(*atender("GET", *self._pide(), self.headers, None))

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        if n > TOPE:
            return self._enviar(*error(413, "demasiado_grande", "La petición es demasiado grande."))
        self._enviar(*atender("POST", *self._pide(), self.headers, self.rfile.read(n) if n > 0 else b""))
