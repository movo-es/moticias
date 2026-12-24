"""MOTICIAS · Transport IQ, sección «Suscriptores» (cambio transport-iq-suscriptores, 22-12-2026; petición de Rainer).

Tres casas: la biblioteca de Conocimiento lee cada mañana los indicadores, los concursos y las normas; MOVO es la marca y el
sitio donde se interpretan; MOTICIAS es la puerta. Aquí está la puerta: guardar la última lectura, dar de alta a quien se
suscribe, dejarle entrar y contar qué se usa.

Todo nace apagado (`verticals/movilidad.json → transport_iq.activo`). Con el interruptor apagado solo entra la lectura
diaria y la vista previa del editor jefe (`/api/gestor?a=iq_previa`).

  python3 -I src/iq.py semanal            # el informe de la semana, por pantalla
"""
import base64
import datetime
import hashlib
import hmac
import html
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

COOKIE = "iq_sesion"
DIAS_SESION = 30
MINUTOS = {"entrar": 30, "clave": 60, "confirmar": 72 * 60}
ESPERA_ENTRE_ENLACES = 120      # segundos
FALLOS_MAXIMOS, MINUTOS_BLOQUEO = 5, 15
_ORIGEN = {}


class Error(Exception):
    """Algo que se le dice a la persona, con su código HTTP."""

    def __init__(self, estado, texto):
        super().__init__(texto)
        self.estado, self.texto = estado, texto


def vertical():
    with open(os.path.join(ROOT, "verticals", "movilidad.json"), encoding="utf-8") as f:
        return json.load(f)


def config(v=None):
    return (v or vertical())["transport_iq"]


def activo(c=None):
    return (c or config()).get("activo") is True


def _bd(bd):
    if bd is None:
        import bd as modulo
        bd = modulo
    if not bd.configurada():
        raise Error(503, "Transport IQ no está disponible ahora mismo. Prueba dentro de unos minutos.")
    return bd


def ahora():
    return datetime.datetime.now(datetime.timezone.utc)


def marca(t=None):
    return (t or ahora()).isoformat(timespec="seconds")


def _instante(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


# ---------- la lectura del día ----------
def recibir(token, paquete, c=None, bd=None, comprobar=None):
    """La entrega diaria de Conocimiento. Solo vale firmada por el flujo de su rama principal."""
    import oidc_github as O
    c = c or config()
    try:
        datos = (comprobar or O.comprobar)(token, c["entrega"]["audiencia"], c["entrega"]["repositorio"])
    except O.NoValido as e:
        raise Error(401, "Entrega no admitida: %s." % e)
    if not isinstance(paquete, dict) or paquete.get("version") != 1 or not re.fullmatch(r"\d{4}-\d\d-\d\d", str(paquete.get("dia"))):
        raise Error(400, "El paquete no tiene la forma acordada (versión 1).")
    if len(paquete.get("indicadores") or []) < c["entrega"]["minimo_indicadores"]:
        raise Error(400, "El paquete trae menos indicadores de los que tiene que traer: no se guarda.")
    bd = _bd(bd)
    bd.upsert("iq_paquete", [{"id": 1, "dia": paquete["dia"], "generado": paquete.get("generado"), "commit": datos.get("sha"),
                              "paquete": paquete, "recibido": marca()}])
    return {"ok": True, "dia": paquete["dia"]}


def paquete(bd=None):
    filas = _bd(bd).leer("iq_paquete", id="eq.1", select="dia,recibido,paquete")
    if not filas:
        raise Error(503, "Todavía no ha llegado la primera lectura.")
    return filas[0]["paquete"]


def atrasada(momento, bd=None, desde=17):
    """Frase si a media tarde aún no ha llegado la lectura de hoy; None si está. GitHub arranca tarde a menudo: antes de las 17 no se avisa."""
    if momento.hour < desde:
        return None
    dia = paquete(bd)["dia"]
    return None if dia >= momento.date().isoformat() else "la lectura de hoy no ha llegado; la última es del %s (GitHub, movo-es/conocimiento, «Transport IQ · lectura diaria»)" % dia


def para_suscriptor(p, c=None):
    """Lo que ve quien se suscribe: todo menos los modelos que aún están en el laboratorio de MOVO.
    «Para quién es» cada concurso solo sale con `transport_iq.para_quien` encendido."""
    q, ve = dict(p), (c or config()).get("para_quien") is True
    q["concursos"] = [k if ve else {a: b for a, b in k.items() if a not in ("para_quien", "parecidos")} for k in p.get("concursos") or []]
    q["modelos"] = [m for m in p.get("modelos") or [] if m.get("fase") == "suscriptor"]
    return q


def formulario(c):
    """Lo que necesita la pantalla del alta."""
    return dict({k: c["formulario"][k] for k in ("funciones", "tipos_empresa", "plantilla", "flota", "provincias", "segmentos", "intereses", "permisos")},
                aviso_prueba=c["aviso_prueba"])


def previa(c=None, bd=None):
    """Todo, también los modelos del laboratorio y aunque esté apagado. Solo la pide el gestor, con la sesión del superadministrador."""
    p = paquete(bd)
    return {"paquete": p, "muestra": muestra(p), "formulario": formulario(c or config())}


def para_la_web(c=None, ver=False):
    """Recuadro de la portada y entrada del menú de moticias.com. Apagados no salen, salvo en la vista previa (?previa=iq)."""
    c = c or config()
    enciende = {k: ver or (activo(c) and c.get(k) is True) for k in ("portada", "menu")}
    return dict(enciende, pagina="/%s/" % c["pagina"], recuadro=c["recuadro"]) if any(enciende.values()) else None


def muestra(p):
    """Lo que se enseña sin cuenta, en la página pública y en la portada: recuentos y tres cifras."""
    ind = {i["id"]: i for i in p["indicadores"]}
    claves = ("gasoleo", "v_discrecional", "una_oferta")
    return {"dia": p["dia"], "indicadores": len(p["indicadores"]), "concursos": len(p["concursos"]), "normas": len(p["normas"]),
            "cifras": [{k: ind[i][k] for k in ("id", "nombre", "unidad", "decimales", "valor", "variacion", "variacion_en", "fecha", "fuente")}
                       for i in claves if i in ind]}


# ---------- sesión y enlaces ----------
def _llave():
    return hashlib.sha256(("transport-iq|" + os.environ.get("MOTICIAS_BD_CLAVE", "")).encode()).digest()


def _firmar(partes):
    cuerpo = base64.urlsafe_b64encode(json.dumps(partes, separators=(",", ":")).encode()).decode().rstrip("=")
    return cuerpo + "." + hmac.new(_llave(), cuerpo.encode(), hashlib.sha256).hexdigest()


def _abrir(valor):
    try:
        cuerpo, firma = (valor or "").split(".")
        if not hmac.compare_digest(firma, hmac.new(_llave(), cuerpo.encode(), hashlib.sha256).hexdigest()):
            return None
        return json.loads(base64.urlsafe_b64decode(cuerpo + "=" * (-len(cuerpo) % 4)))
    except ValueError:
        return None


def galleta(s=None):
    if not s:
        return "%s=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax" % COOKIE
    valor = _firmar({"t": "sesion", "id": s["id"], "v": s["version"], "x": int(time.time()) + DIAS_SESION * 86400})
    return "%s=%s; Path=/; Max-Age=%d; HttpOnly; Secure; SameSite=Lax" % (COOKIE, valor, DIAS_SESION * 86400)


def sesion(valor, bd=None):
    d = _abrir(valor)
    if not d or d.get("t") != "sesion" or d["x"] <= time.time():
        return None
    filas = _bd(bd).leer("iq_suscriptores", id="eq." + d["id"], select="*")
    s = filas[0] if filas else None
    return s if s and s["estado"] == "activo" and s["version"] == d["v"] else None


def _enlace(s, tipo, c, bd):
    """Un enlace de un solo uso: vale el último que se ha mandado, y al usarlo deja de valer."""
    en = marca()
    bd.actualizar("iq_suscriptores", {"id": "eq." + s["id"]}, {"enlace_at": en})
    return "%s/suscriptores/#enlace=%s" % (c["aplicacion"], _firmar({"t": tipo, "id": s["id"], "e": en}))


def _de_enlace(valor, tipos, bd):
    d = _abrir(valor)
    s = None
    if d and d.get("t") in tipos:
        filas = bd.leer("iq_suscriptores", id="eq." + d["id"], select="*")
        s = filas[0] if filas else None
    vale = (s and s["estado"] != "baja" and s.get("enlace_at") and _instante(s["enlace_at"]) == _instante(d["e"])
            and ahora() - _instante(d["e"]) < datetime.timedelta(minutes=MINUTOS[d["t"]]))
    if not vale:
        raise Error(400, "Este enlace ya se ha usado o ha caducado. Pide otro con tu correo.")
    return s, d["t"]


# ---------- correos ----------
def _correo(para, asunto, parrafos, boton=None, enviar=None):
    E = html.escape
    cuerpo = "".join("<p>%s</p>" % p for p in parrafos)
    if boton:
        cuerpo += ('<p style="margin:22px 0"><a href="%s" style="background:#12329b;color:#fff;text-decoration:none;padding:12px 20px;'
                   'border-radius:999px;font-weight:700">%s</a></p>') % (E(boton[1]), E(boton[0]))
    cuerpo = ('<div style="font-family:Arial,sans-serif;font-size:16px;line-height:1.5;color:#14202e;max-width:560px">'
              '<p style="font-size:13px;color:#5b6675;margin:0 0 18px"><b style="color:#12329b">Transport IQ</b> <i>by movo</i> · en MOTICIAS</p>'
              + cuerpo + '<p style="font-size:12px;color:#5b6675;border-top:1px solid #d9dfe8;padding-top:12px;margin-top:26px">Avionline S.L. · MOTICIAS · '
              '<a href="https://www.moticias.com/privacidad/" style="color:#5b6675">Privacidad</a>. Si no has sido tú, no hagas nada.</p></div>')
    if enviar:
        return enviar(asunto, cuerpo, [para])
    import menciones as M
    return M.enviar_correo(asunto, cuerpo, [para], M.remitentes_avisos(vertical()))


# ---------- alta ----------
def _t(d, k, n):
    return " ".join(str(d.get(k) or "").split())[:n]


def _si(x):
    return x is True or str(x).lower() in ("1", "true", "on", "si", "sí")


def _del_catalogo(valor, lista):
    return valor if valor in {x["id"] for x in lista} else ""


def leer_formulario(d, c):
    """Limpia y comprueba el alta. Devuelve la ficha; si falta algo, lo dice todo de una vez."""
    f = c["formulario"]
    ficha = {k: _t(d, k, n) for k, n in (("nombre", 120), ("correo", 200), ("telefono", 40), ("cargo", 120), ("empresa", 160), ("nif", 20), ("web", 200))}
    ficha["correo"] = ficha["correo"].lower()
    ficha["nif"] = re.sub(r"[\s.-]", "", ficha["nif"]).upper()
    ficha["funcion"] = _del_catalogo(d.get("funcion"), f["funciones"])
    ficha["tipo_empresa"] = _del_catalogo(d.get("tipo_empresa"), f["tipos_empresa"])
    ficha["plantilla"] = _del_catalogo(d.get("plantilla"), f["plantilla"])
    ficha["flota"] = _del_catalogo(d.get("flota"), f["flota"])
    ficha["provincia"] = d.get("provincia") if d.get("provincia") in f["provincias"] else ""
    ficha["segmentos"] = [x["id"] for x in f["segmentos"] if x["id"] in (d.get("segmentos") or [])]
    ficha["intereses"] = [x["id"] for x in f["intereses"] if x["id"] in (d.get("intereses") or [])]
    if ficha["web"] and "://" not in ficha["web"]:
        ficha["web"] = "https://" + ficha["web"]
    nombres = {"nombre": "tu nombre y apellidos", "correo": "tu correo", "telefono": "tu teléfono", "cargo": "tu cargo", "funcion": "a qué te dedicas",
               "empresa": "el nombre de la empresa", "nif": "el NIF de la empresa", "tipo_empresa": "qué tipo de empresa es", "plantilla": "cuántas personas sois",
               "provincia": "la provincia", "segmentos": "qué transporte os interesa", "intereses": "qué quieres encontrar"}
    faltan = [t for k, t in nombres.items() if not ficha[k]]
    if ficha["tipo_empresa"] == "operador" and not ficha["flota"]:
        faltan.append("cuántos vehículos tenéis")
    if faltan:
        raise Error(400, "Falta: " + ", ".join(faltan) + ".")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", ficha["correo"]):
        raise Error(400, "Tu correo no parece válido.")
    if not 9 <= len(re.sub(r"\D", "", ficha["telefono"])) <= 15:
        raise Error(400, "Tu teléfono no parece válido.")
    if not re.fullmatch(r"[A-Z0-9]{8,15}", ficha["nif"]):
        raise Error(400, "El NIF no parece válido. Escríbelo sin espacios ni guiones, por ejemplo B12345678.")
    return ficha


def alta(d, ip, c=None, bd=None, enviar=None):
    """Alta en Transport IQ. La respuesta es la misma exista o no el correo: quien ya tiene cuenta recibe un enlace para entrar.
    La contraseña no se pide aquí sino al abrir el correo: así nadie deja puesta la suya en la cuenta de otra persona."""
    c = c or config()
    if not activo(c):
        raise Error(503, "Transport IQ todavía no está abierto.")
    f = c["formulario"]
    if _t(d, "web2", 50):       # campo trampa: solo lo rellena un robot
        return {"ok": True, "mensaje": f["mensaje_alta"]}
    ficha = leer_formulario(d, c)
    if not _si(d.get("condiciones")):
        raise Error(400, "Para darte de alta hace falta que aceptes las condiciones de la prueba.")
    huella = hashlib.sha256(("%s|%s" % (ip or "?", datetime.date.today())).encode()).hexdigest()
    _ORIGEN[huella] = [t for t in _ORIGEN.get(huella, []) if time.time() - t < 86400] + [time.time()]
    if len(_ORIGEN[huella]) > f["maximo_por_origen_dia"]:
        raise Error(429, "Hay demasiadas altas desde tu conexión hoy. Prueba mañana o escríbenos a redaccion@moticias.com.")
    bd = _bd(bd)
    filas = bd.leer("iq_suscriptores", correo="eq." + ficha["correo"], select="*")
    ya = filas[0] if filas else None
    if ya and ya["estado"] == "activo":
        _correo(ficha["correo"], "Ya tienes cuenta en Transport IQ", ["Alguien (seguramente tú) ha pedido darse de alta con este correo, que ya tiene cuenta.",
                "Entra con este enlace. Vale media hora y una sola vez."], ("Entrar en Transport IQ", _enlace(ya, "entrar", c, bd)), enviar)
        return {"ok": True, "mensaje": f["mensaje_alta"]}
    ficha.update(sal=None, huella=None, estado="pendiente", origen=_t(d, "origen", 60) or None, baja_at=None)
    if ya:
        s = bd.actualizar("iq_suscriptores", {"id": "eq." + ya["id"]}, dict(ficha, version=ya["version"] + 1, fallos=0, bloqueado_hasta=None))[0]
    else:
        s = bd.insertar("iq_suscriptores", [ficha])[0]
    bd.insertar("iq_permisos", [{"suscriptor": s["id"], "permiso": k, "dado": _si(d.get(k)), "texto": f["permisos"][k], "version": c["version"]}
                                for k in ("condiciones", "novedades")])
    _evento(bd, s["id"], "alta", s["tipo_empresa"])
    deseo(s, d.get("deseo"), bd=bd, obligatorio=False)
    ok, _ = _correo(s["correo"], "Confirma tu correo y entra en Transport IQ",
                    ["Hola, %s:" % html.escape(s["nombre"].split()[0]), "Ya casi está. Pulsa este botón, elige tu contraseña y estarás dentro. El enlace vale tres días y una sola vez.",
                     html.escape(c["aviso_prueba"])], ("Confirmar y entrar", _enlace(s, "confirmar", c, bd)), enviar)
    if not ok:
        raise Error(502, "Tu alta está guardada, pero no hemos podido mandarte el correo. Pide otro enlace dentro de unos minutos en «Entrar con un enlace».")
    return {"ok": True, "mensaje": f["mensaje_alta"]}


# ---------- entrar ----------
RESPUESTA_ENLACE = "Si ese correo tiene cuenta, en un minuto recibirá un enlace. Mira también en correo no deseado."


def entrar(correo, clave, bd=None):
    import equipo as EQ
    bd = _bd(bd)
    correo = str(correo or "").strip().lower()[:200]
    filas = bd.leer("iq_suscriptores", correo="eq." + correo, select="*") if EQ.email_valido(correo) else []
    s = filas[0] if filas else None
    if s and s.get("bloqueado_hasta") and _instante(s["bloqueado_hasta"]) > ahora():
        raise Error(429, "Demasiados intentos. Espera %d minutos o entra con un enlace por correo." % MINUTOS_BLOQUEO)
    if not s or s["estado"] != "activo" or not EQ.comprobar(s, str(clave or "")):
        if s and s["estado"] == "activo":
            n = s["fallos"] + 1
            tope = n >= FALLOS_MAXIMOS
            bd.actualizar("iq_suscriptores", {"id": "eq." + s["id"]},
                          {"fallos": 0 if tope else n, "bloqueado_hasta": marca(ahora() + datetime.timedelta(minutes=MINUTOS_BLOQUEO)) if tope else None})
        raise Error(401, "El correo o la contraseña no coinciden, o te falta confirmar el correo. Puedes entrar con un enlace.")
    return _entra(s, bd)


def _entra(s, bd, cambios=None):
    s = bd.actualizar("iq_suscriptores", {"id": "eq." + s["id"]}, dict({"fallos": 0, "bloqueado_hasta": None, "ultima_entrada_at": marca()}, **(cambios or {})))[0]
    _evento(bd, s["id"], "entrada")
    return s


def pedir_enlace(correo, tipo, c=None, bd=None, enviar=None):
    """«Entrar con un enlace» y «¿Has olvidado tu contraseña?». Contesta siempre lo mismo."""
    import equipo as EQ
    c, bd = c or config(), _bd(bd)
    correo = str(correo or "").strip().lower()[:200]
    filas = bd.leer("iq_suscriptores", correo="eq." + correo, select="*") if EQ.email_valido(correo) else []
    s = filas[0] if filas else None
    reciente = s and s.get("enlace_at") and (ahora() - _instante(s["enlace_at"])).total_seconds() < ESPERA_ENTRE_ENLACES
    if s and s["estado"] != "baja" and not reciente:
        if s["estado"] == "pendiente":
            tipo = "confirmar"
        textos = {"entrar": ("Tu enlace para entrar en Transport IQ", "Entra con este botón. Vale media hora y una sola vez.", "Entrar en Transport IQ"),
                  "confirmar": ("Confirma tu correo y entra en Transport IQ", "Pulsa este botón, elige tu contraseña y estarás dentro. Vale tres días y una sola vez.", "Confirmar y entrar"),
                  "clave": ("Pon una contraseña nueva en Transport IQ", "Con este botón eliges una contraseña nueva. Vale una hora y una sola vez. Si no lo has pedido tú, la de ahora sigue valiendo.", "Elegir contraseña nueva")}
        asunto, texto, boton = textos[tipo]
        _correo(s["correo"], asunto, [texto], (boton, _enlace(s, tipo, c, bd)), enviar)
    return {"ok": True, "mensaje": RESPUESTA_ENLACE}


def usar_enlace(valor, clave=None, bd=None):
    """Abre un enlace del correo. El de confirmar y el de contraseña la piden antes de gastarse."""
    import equipo as EQ
    bd = _bd(bd)
    s, tipo = _de_enlace(valor, ("entrar", "confirmar", "clave"), bd)
    cambios = {"enlace_at": None}
    if tipo in ("clave", "confirmar"):
        if clave is None:
            return None, {"pide_clave": True, "nueva": tipo == "confirmar"}
        if not EQ.clave_valida(clave):
            raise Error(400, "La contraseña necesita al menos 10 caracteres.")
        cambios["sal"], cambios["huella"] = EQ.huella(clave)
        cambios["version"] = s["version"] + 1       # cierra las demás sesiones
    if s["estado"] == "pendiente":
        cambios.update(estado="activo", verificado_at=marca())
        _evento(bd, s["id"], "verificacion")
    return _entra(s, bd, cambios), {"ok": True}


# ---------- dentro ----------
VISIBLE = ("nombre", "correo", "telefono", "cargo", "funcion", "empresa", "nif", "web", "tipo_empresa", "plantilla", "flota", "provincia", "segmentos", "intereses", "creado_at")


def mis_datos(s):
    return {k: s.get(k) for k in VISIBLE}


def _evento(bd, quien, tipo, objeto=None):
    bd.insertar("iq_eventos", [{"suscriptor": quien, "tipo": tipo, "objeto": (objeto or None)}])


def evento(s, tipo, objeto, bd=None):
    if tipo not in ("vista", "indicador", "concurso", "norma", "modelo", "informe", "filtro") or not re.fullmatch(r"[\w:.,-]{1,120}", str(objeto or "")):
        raise Error(400, "Apunte no válido.")
    _evento(_bd(bd), s["id"], tipo, objeto)
    return {"ok": True}


def deseo(s, texto, bd=None, obligatorio=True):
    texto = " ".join(str(texto or "").split())[:1500]
    if len(texto) < 4:
        if obligatorio:
            raise Error(400, "Cuéntanos con una frase qué te gustaría encontrar aquí.")
        return None
    bd = _bd(bd)
    bd.insertar("iq_deseos", [{"suscriptor": s["id"], "tipo_empresa": s["tipo_empresa"], "texto": texto}])
    _evento(bd, s["id"], "deseo")
    return {"ok": True, "mensaje": "Apuntado. Lo leemos cada semana y, si tiene sentido y se puede hacer, lo proponemos como mejora."}


def baja(s, bd=None):
    bd = _bd(bd)
    bd.actualizar("iq_suscriptores", {"id": "eq." + s["id"]}, {"estado": "baja", "baja_at": marca(), "version": s["version"] + 1})
    _evento(bd, s["id"], "baja")
    return {"ok": True, "mensaje": "Hecho: ya no tienes cuenta. Tus datos se borran en 30 días como mucho."}


# ---------- el informe de cada semana ----------
def semana(bd=None, hasta=None):
    """Altas, uso y deseos de los últimos siete días, para el editor jefe. Las altas de prueba del equipo (origen «prueba») no cuentan."""
    bd = _bd(bd)
    hasta = hasta or ahora()
    desde = marca(hasta - datetime.timedelta(days=7))
    todos = bd.leer("iq_suscriptores", select="id,estado,nombre,empresa,cargo,tipo_empresa,provincia,creado_at,verificado_at,baja_at,origen", limit="5000")
    ev = bd.leer("iq_eventos", creado_at="gte." + desde, select="suscriptor,tipo,objeto", limit="20000")
    deseos = bd.leer("iq_deseos", creado_at="gte." + desde, select="suscriptor,tipo_empresa,texto,estado", order="creado_at", limit="200")
    prueba = {s["id"] for s in todos if s.get("origen") == "prueba"}
    todos = [s for s in todos if s["id"] not in prueba]
    ev, deseos = ([x for x in lista if x.get("suscriptor") not in prueba] for lista in (ev, deseos))
    corte = _instante(desde)
    nuevos = [s for s in todos if _instante(s["creado_at"]) >= corte and s["estado"] != "baja"]
    cuenta = {}
    for e in ev:
        if e["tipo"] in ("vista", "indicador", "concurso", "norma", "modelo", "informe"):
            cuenta[(e["tipo"], e["objeto"])] = cuenta.get((e["tipo"], e["objeto"]), 0) + 1
    return {"desde": desde[:10], "hasta": marca(hasta)[:10], "activos": sum(s["estado"] == "activo" for s in todos),
            "nuevos": nuevos, "sin_confirmar": sum(s["estado"] == "pendiente" for s in nuevos),
            "bajas": sum(bool(s["baja_at"]) and _instante(s["baja_at"]) >= corte for s in todos),
            "han_entrado": len({e["suscriptor"] for e in ev if e["tipo"] == "entrada"}), "entradas": sum(e["tipo"] == "entrada" for e in ev),
            "lo_mas_visto": sorted(([t, o, n] for (t, o), n in cuenta.items()), key=lambda x: (-x[2], x[1]))[:12], "deseos": deseos}


NOMBRE_EVENTO = {"vista": "Pantalla", "indicador": "Indicador", "concurso": "Concurso", "norma": "Norma", "modelo": "Modelo", "informe": "Informe"}


def informe_semanal(r, c=None):
    """El correo de cada miércoles. Devuelve (asunto, html)."""
    c = c or config()
    E = html.escape
    tipos = {x["id"]: x["nombre"] for x in c["formulario"]["tipos_empresa"]}
    p = ["<h2 style='margin:0 0 4px'>Transport IQ, del %s al %s</h2>" % (r["desde"], r["hasta"]),
         "<p><b>Altas nuevas: %d</b> (sin confirmar el correo: %d). Bajas: %d. Suscriptores activos en total: %d. Esta semana han entrado %d personas, %d veces.</p>"
         % (len(r["nuevos"]), r["sin_confirmar"], r["bajas"], r["activos"], r["han_entrado"], r["entradas"])]
    if r["nuevos"]:
        p.append("<h3>Quién se ha dado de alta</h3><table cellpadding='6' style='border-collapse:collapse;font-size:14px'><tr align='left'><th>Empresa</th><th>Persona</th><th>Tipo</th><th>Provincia</th></tr>"
                 + "".join("<tr style='border-top:1px solid #d9dfe8'><td>%s</td><td>%s, %s</td><td>%s</td><td>%s</td></tr>"
                           % (E(s["empresa"] or ""), E(s["nombre"] or ""), E(s["cargo"] or ""), E(tipos.get(s["tipo_empresa"], s["tipo_empresa"])), E(s["provincia"] or "")) for s in r["nuevos"]) + "</table>")
    if r["lo_mas_visto"]:
        p.append("<h3>Lo que más han mirado</h3><ol>" + "".join("<li>%s: %s (%d)</li>" % (NOMBRE_EVENTO[t], E(str(o).replace("_", " ")), n) for t, o, n in r["lo_mas_visto"]) + "</ol>")
    if r["deseos"]:
        p.append("<h3>«Me gustaría encontrar aquí…»</h3><ul>" + "".join("<li>%s <span style='color:#5b6675'>(%s)</span></li>" % (E(d["texto"]), E(tipos.get(d["tipo_empresa"], "sin tipo"))) for d in r["deseos"])
                 + "</ul><p>Los que tengan sentido y se puedan hacer te llegan como propuesta de mejora, para que los apruebes.</p>")
    n = len(r["nuevos"])
    return "Transport IQ · %s esta semana" % ("1 alta" if n == 1 else "%d altas" % n), "<div style='font-family:Arial,sans-serif;color:#14202e;max-width:640px'>%s</div>" % "".join(p)


if __name__ == "__main__":
    if sys.argv[1:] == ["semanal"]:
        print(informe_semanal(semana())[1])
    else:
        print(__doc__)
