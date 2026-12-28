#!/usr/bin/env python3
"""MOTICIAS · Notas de prensa de clientes, por dos puertas (cambios remitente-por-cliente y encargos-de-moticias).

Decisión de Rainer, 28-12-2026:
· MOTICIAS, «Agencia de noticias de movilidad y transporte»: envíos por encargo. Salen de redaccion@moticias.com y el pie dice
  por encargo de quién, que ese cliente responde de la información y sus datos (columna `encargo`).
· Amarantia: sala de prensa de los clientes de gestión reputacional. Salen de prensa.<cliente>@amarantia.net o de un dominio
  del cliente autenticado en Brevo (columnas `remite_*`).
Mientras `verticals → prensa.remite_cliente.real` sea false, cualquiera de los dos solo sale a direcciones de prueba."""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import bd as BD  # noqa: E402
import prensa_buzon as PB  # noqa: E402
import prensa_comun as P  # noqa: E402

_V = json.load(open(os.path.join(ROOT, "verticals", "movilidad.json"), encoding="utf-8"))["prensa"]
CFG, AGENCIA = _V["remite_cliente"], _V["encargo"]
CORREO = re.compile(r"[^@\s<>,;\"']+@[^@\s<>,;\"']+\.[^@\s<>,;\"']+")
FORMAS = {"sl", "slu", "sa", "sau", "sll", "scoop", "coop", "sociedad", "limitada", "anonima"}


def propuesta(cuenta_id, organizacion):
    """Nombre y dirección para un cliente: los del último envío suyo o, si es el primero, prensa.<cliente>@<dominio>."""
    if cuenta_id:
        ya = BD.leer("prensa_envios", select="remite_nombre,remite_correo", por_cuenta_de="eq.%s" % cuenta_id, remite_correo="not.is.null", order="id.desc", limit="1")
        if ya:
            return {"nombre": ya[0]["remite_nombre"], "correo": ya[0]["remite_correo"]}
    limpio = re.sub(r"\b(s)\.\s?(l|a)\.?(\s?u\.?)?(?=\W|$)", " ", organizacion or "", flags=re.I)
    partes = [x for x in P.slug(limpio, 80).split("-") if x not in FORMAS]
    return {"nombre": (organizacion or "").strip()[:120], "correo": "%s%s@%s" % (CFG["prefijo"], "".join(partes)[:40] or "cliente", CFG["dominio"])}


def validar(cuenta_id, nombre, correo):
    nombre, correo = re.sub(r"[\r\n<>\"]", " ", nombre or "").strip()[:120], (correo or "").strip().lower()
    if len(nombre) < 2:
        raise ValueError("falta el nombre del remitente")
    m = re.fullmatch(r"([a-z0-9][a-z0-9._-]{1,60}[a-z0-9])@([a-z0-9.-]+\.[a-z]{2,})", correo)
    if not m:
        raise ValueError("la dirección del remitente no parece válida: sin espacios, tildes ni eñes")
    if m.group(2) not in CFG["dominios"]:
        raise ValueError("todavía no se puede enviar desde @%s: antes hay que autorizar ese dominio. Hoy: %s" % (m.group(2), ", ".join("@" + x for x in CFG["dominios"])))
    if not m.group(1).startswith("prensa"):
        raise ValueError("la dirección del remitente empieza por «prensa», por ejemplo prensa.cliente@%s" % CFG["dominio"])
    if m.group(2) == CFG["dominio"] and not re.fullmatch(re.escape(CFG["prefijo"]) + r"[a-z0-9._-]+", m.group(1)):
        raise ValueError("en @%s la dirección lleva el nombre del cliente: %scliente@%s" % (CFG["dominio"], CFG["prefijo"], CFG["dominio"]))
    for x in BD.leer("prensa_envios", select="por_cuenta_de", remite_correo="eq." + correo, limit="500"):
        if x.get("por_cuenta_de") != cuenta_id:
            raise ValueError("%s ya la usa otro cliente: elige otra" % correo)
    return nombre, correo


def de_cliente(e):
    return bool(e.get("remite_correo") or e.get("encargo"))


def nombre_cliente(e):
    return e.get("remite_nombre") or (e.get("encargo") or {}).get("nombre") or ""


def correo_valido(c):
    c = (c or "").strip().lower()
    if len(c) > 200 or not CORREO.fullmatch(c):
        raise ValueError("ese correo no parece válido")
    return c


def validar_encargo(nombre, datos):
    """Quién encarga el envío y sus datos, que salen en el pie."""
    nombre, datos = " ".join((nombre or "").split())[:120], " ".join((datos or "").split())[:300]
    if len(nombre) < 2:
        raise ValueError("falta el nombre del cliente")
    if len(datos) < 5:
        raise ValueError("faltan los datos del cliente que salen en el pie: su web, su correo o su teléfono")
    return {"nombre": nombre, "datos": datos}


def datos_de(nota):
    return " · ".join(x for x in ((nota.get("web") or "").strip(), (nota.get("responder_a") or "").strip()) if x)


def buzon():
    """Donde se leen las respuestas cuando el cliente no indica un correo suyo: el buzón que ya lee el gestor."""
    return (os.environ.get("PRENSA_RESPONDER_CLIENTES") or PB.buzon()).strip()


def respuestas(e):
    """El «responder a» de un envío de cliente: el correo que indique o el buzón general, con la etiqueta del envío."""
    if e.get("responder_a"):
        return {"email": e["responder_a"], "name": nombre_cliente(e)}
    return {"email": buzon(), "name": "%s · envío %s" % (nombre_cliente(e) if e.get("remite_correo") else "MOTICIAS", e["id"])}


def es_prueba(x):
    return not x.get("persona_id") and not x.get("cuenta_id")


def puerta(pendientes):
    """Mientras el envío real esté cerrado, para el envío entero si hay alguien que no sea una dirección de prueba."""
    if CFG["real"]:
        return
    if len(pendientes) > CFG["pruebas_max"]:
        raise ValueError("en pruebas, como mucho %d direcciones por envío" % CFG["pruebas_max"])
    for x in pendientes:
        if not es_prueba(x) or en_la_base(x["correo"]):
            raise ValueError("los envíos de clientes están en pruebas: solo salen a direcciones propias, y %s es de la base de prensa. No se ha enviado nada" % x["correo"])


def en_la_base(correo):
    c = correo.strip().lower()
    return bool(BD.leer("periodistas_hoy", select="id", correo="eq." + c, limit="1")
                or BD.leer("medios_hoy", select="id", limit="1", **{"or": '(correo_notas.eq."%s",correo_redaccion.eq."%s")' % ((c.replace('"', ""),) * 2)}))


def recibidas():
    """Últimas notas del formulario, para la pestaña «Prensa»."""
    out = []
    for n in BD.leer("prensa_notas", select="id,titulo,nota,plan,asesor,estado,recibida_at,envio_id,verificacion,grupo", order="recibida_at.desc", limit="15"):
        x, a, v = n.get("nota") or {}, n.get("asesor") or {}, n.get("verificacion") or {}
        out.append({"id": n["id"], "titulo": n["titulo"], "organizacion": x.get("organizacion"), "plan": n["plan"], "estado": n["estado"], "recibida_at": n["recibida_at"],
                    "puntuacion": a.get("puntuacion"), "envio_id": n.get("envio_id"), "verificada": bool(v.get("dominio_corporativo") or v.get("correo_confirmado"))})
    return out


def nota(nid):
    n = P.leer_pedido(nid)
    if not n:
        return None
    x = n.get("nota") or {}
    return {"id": n["id"], "titulo": n["titulo"], "subtitulo": x.get("subtitulo"), "cuerpo": x.get("cuerpo"), "organizacion": x.get("organizacion"), "web": x.get("web"),
            "plan": n["plan"], "estado": n["estado"], "recibida_at": n["recibida_at"], "grupo": bool(n.get("grupo")), "asesor": n.get("asesor") or {},
            "verificada": bool((n.get("verificacion") or {}).get("dominio_corporativo") or (n.get("verificacion") or {}).get("correo_confirmado")),
            "remite": propuesta(n.get("cuenta_id"), x.get("organizacion")), "agencia": AGENCIA["nombre"], "datos": datos_de(x), "responder_a": x.get("responder_a") or "", "buzon": buzon(), "dominios": CFG["dominios"], "real": CFG["real"],
            "envios": BD.leer("prensa_envios", select="id,estado,remite_correo,encargo,creado_at", nota_id="eq." + n["id"], order="id.desc", limit="10")}


def preparar_prueba(quien, nid, d):
    """Borrador con la nota tal como la recibiría un medio y una sola dirección de prueba. No publica ni cambia la nota.
    `d`: correo, canal (moticias · amarantia), nombre, datos o direccion, y responder_a."""
    import prensa_asesor as A
    import prensa_difusion as D
    import prensa_publicar as PP
    from taxonomia import Taxonomia
    ped = P.leer_pedido(nid)
    if not ped:
        raise ValueError("nota no encontrada")
    correo = correo_valido(d.get("correo"))
    if en_la_base(correo):
        raise ValueError("%s es de la base de prensa: pon una dirección tuya" % correo)
    if d.get("canal") == "amarantia":
        sale = dict(zip(("remite_nombre", "remite_correo"), validar(ped.get("cuenta_id"), d.get("nombre"), d.get("direccion"))))
    else:
        sale = {"encargo": validar_encargo(d.get("nombre"), d.get("datos"))}
    sale["responder_a"] = correo_valido(d["responder_a"]) if (d.get("responder_a") or "").strip() else None
    x = ped.get("nota") or {}
    n = PP.montar(PP.texto_de(ped), x.get("organizacion") or nombre_cliente(sale), x.get("web") or "", ped.get("grupo"), ped.get("embargo_hasta"), nid)
    an = A.analizar({"titulo": n["titulo"], "subtitulo": n.get("subtitulo"), "organizacion": n["organizacion"]["nombre"], "cuerpo": x.get("cuerpo") or ""})
    tx = Taxonomia()
    e = BD.insertar("prensa_envios", {"tipo": "nota_de_prensa", "por_cuenta_de": ped.get("cuenta_id"), "nota_id": nid, "asunto": D.asunto(n, tx),
                                      "cuerpo": D.cuerpo_cliente(n, ped.get("por_que") or D.por_que(n, an, tx)), "filtro": {"prueba_de_nota": nid},
                                      "creado_por": quien, **sale})[0]
    BD.insertar("prensa_destinatarios", {"envio_id": e["id"], "persona_id": None, "cuenta_id": None, "correo": correo, "anadido_por": quien})
    BD.registrar(quien, "prensa_envio_prueba", str(e["id"]), {"nota": nid})
    return e["id"]
