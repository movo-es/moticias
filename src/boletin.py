#!/usr/bin/env python3
"""El boletín de licitaciones de Transport IQ (Rainer, 2-1-2027): solo novedades, primero las que son para quien lo lee, con una primera valoración, y
debajo todas, por sector, comunidad, provincia y de quien más manda a quien menos.

Las novedades y su orden llegan hechos de movo-es/conocimiento (`50-ingesta/novedades.py`, clave `boletin` del paquete diario). Si encajan lo decide
`src/perfilador.py`; aquí solo se cuenta con palabras. Reglas fijas: ninguna IA y ninguna cifra que no esté en el anuncio o en la ficha de la empresa.
Con quién ir se dice siempre por tipo de empresa, nunca con nombres."""
import html
import urllib.parse

import perfilador

BORRADOR = "https://movo.es/ofertas/licitacion?u=%s&de=moticias&hueco=lista"
CASA = "https://movo.es/consola?v=ofertas&u=%s"      # la valoración y el borrador del equipo; solo sale en la vista previa del gestor
COMPRA = ("suministro", "adquisicion", "compra de", "fabricacion", "subministrament", "renting", "arrendamiento de autobus")
# Quien no presta el servicio, pero vende lo que se pide: {tipo de empresa del alta: {clase de licitación: por qué}}
VENDE = {"proveedor": {"sistemas": "Pide tecnología o sistemas", "trafico": "Pide equipos o sistemas de tráfico", "recarga": "Pide puntos de recarga",
                       "aparcamiento": "Un aparcamiento suele pedir control de accesos y pagos", "activa": "Pide equipos o servicios de bicicleta"},
         "fabricante": {}}
CON_QUIEN = {"trafico": "Un instalador con la clasificación que pida el pliego y quien mantenga los equipos.",
             "aparcamiento": "Un proveedor de control de accesos y pagos y quien lleve el mantenimiento.",
             "activa": "Un fabricante de bicicletas o aparcabicis y quien haga el mantenimiento en la calle.",
             "sistemas": "Un integrador que instale los equipos a bordo o en parada, si tú pones solo el programa.",
             "recarga": "Un instalador eléctrico autorizado y quien tramite la conexión con la distribuidora."}


def _llano(t):
    return (t or "").lower().translate(str.maketrans("áéíóúüñàèòç", "aeiouunaeoc"))


def _euros(x):
    return format(round(x), ",").replace(",", ".") + " €"


def es_compra(o):
    return any(x in _llano(o["titulo"]) for x in COMPRA)


def que_es(o, b):
    """Una frase: clase de licitación, quién la saca y dónde."""
    donde = o.get("provincia") or o.get("comunidad")
    return "%s. Convoca: %s%s." % ("Compra de vehículos o material de autobús" if o["grupo"] == "autobus" and es_compra(o) else b["grupos"][o["grupo"]],
                                  o["organo"].rstrip(".") or "un organismo que el anuncio no nombra", " (%s)" % donde if donde else "")


def que_piden(o, hoy):
    n, l = o["necesita"], []
    k = n.get("capacidad")
    if k and not es_compra(o):
        cuantos = str(k["min"]) if k["min"] == k["max"] else "entre %d y %d" % (k["min"], k["max"])
        l.append("%s %s%s." % (cuantos.capitalize(), "vehículo" if cuantos == "1" else "vehículos", ", según el anuncio" if k.get("de") == "anuncio" else ", estimados por el importe"))
    if (n.get("lotes") or 1) > 1:
        l.append("%d lotes, según el anuncio." % n["lotes"])
    if n.get("anos"):
        l.append("Dura %s." % (("%g" % n["anos"]).replace(".", ",") + (" año" if n["anos"] == 1 else " años")))
    if n.get("adaptados"):
        l.append("Vehículos adaptados.")
    l.append("Importe: %s." % _euros(o["importe"]) if o.get("importe") else "El anuncio no da importe.")
    return l + ["La solvencia, la garantía y los criterios están en el pliego."]


def con_quien(o, s):
    """Qué ayuda de otros podría hacer falta, por tipo de empresa. Lista vacía: nada que diga el anuncio."""
    n, e, l = o["necesita"], o["encaje"], []
    if e["faltan"]:
        l.append("Otro operador que sume al menos %s." % perfilador._uno(e["faltan"], "vehículo", "vehículos"))
    elif e["veredicto"] == "ute":
        l.append("Un operador que ponga los vehículos, el personal y la autorización.")
    if e["veredicto"] == "lejos":
        l.append("Un operador o una cochera de la zona, para no mover vehículos y personal cada día.")
    if n.get("adaptados") and not s.get("adaptados"):
        l.append("Un operador con vehículos adaptados, si los tuyos no bastan.")
    if (n.get("a_demanda") or n.get("actividad") == "demanda") and e["veredicto"] != "ute":
        l.append("Quien ponga el sistema de reservas y de reparto de viajes, si el pliego lo pide.")
    if o["grupo"] == "planes" and any(x in _llano(o["titulo"]) for x in ("plan", "pla ", "pmus", "pmst", "estudio", "estudi ", "aforo", "encuesta")):
        l.append("Una empresa de encuestas y aforos, si pide trabajo de campo, y un equipo de participación ciudadana, si lo exige el pliego.")
    if o["grupo"] in CON_QUIEN:
        l.append(CON_QUIEN[o["grupo"]])
    if l and s.get("ute") is False:
        l.append("Nos dijiste que no vas en UTE: mira si el pliego deja subcontratar.")
    return l


def _punto(t):
    return t if t.endswith(".") else t + "."


def valora(o, b, s, hoy):
    """La primera valoración, [{t, l: [frases]}]: qué es, qué piden, por qué podría encajar y con quién ir."""
    e = o["encaje"]
    return [{"t": "Qué es", "l": [que_es(o, b)]}, {"t": "Qué piden", "l": que_piden(o, hoy)},
            {"t": "Por qué podría encajarte", "l": [_punto(m) for m in e["motivos"]] + ["Mira antes: %s%s" % (d[0].lower(), _punto(d[1:])) for d in e["dudas"]]},
            {"t": "Con quién podrías ir", "l": con_quien(o, s) or ["Por lo que dice el anuncio, podrías ir por tu cuenta. Confírmalo con la solvencia del pliego."]}]


def _lo_que_vende(s, filas):
    """Fabricantes y proveedores: no los mide el perfilador, porque no prestan el servicio. Encaja lo que se compra y ellos venden."""
    tipo, sal = s.get("tipo_empresa"), []
    if tipo not in VENDE:
        return None
    for o in filas:
        por = "Compra vehículos o material de autobús" if o["grupo"] == "autobus" and es_compra(o) else None
        if tipo == "proveedor":
            por = VENDE[tipo].get(o["grupo"])
        if por:
            sal.append(dict(o, encaje={"veredicto": "para_ti", "motivos": [por], "dudas": ["No sabemos qué productos vendes: comprueba que lo que piden es lo tuyo"], "faltan": 0, "cerca": 0}))
    return sal


def suyas(s, filas):
    """Las que podrían interesarle y puede afrontar, de mejor a peor. `None` si por el tipo de empresa no se presenta a nada."""
    perfil = perfilador.de_suscriptor(s)
    if perfil is None:
        return _lo_que_vende(s, filas)
    return perfilador.para(perfil, [o for o in filas if not (o["grupo"] == "autobus" and es_compra(o))])      # quien presta un servicio o asesora no vende autobuses


def compone(p, s, hoy, casa=None):
    """El boletín de esta persona, o `None` si la lectura no lo trae. `casa`: perfil del equipo, solo en la vista previa."""
    b = p.get("boletin")
    if not b:
        return None
    filas = [o for o in b["concursos"] if o["cierre"] >= hoy]
    limpia = lambda o, **mas: dict({k: v for k, v in o.items() if k not in ("necesita", "para_quien", "parecidos", "encaje")}, **mas)
    van, premium = suyas(s, filas) if s else None, bool((s or {}).get("premium"))
    q = {"dia": b["dia"], "sectores": b["sectores"], "grupos": b["grupos"], "niveles": b["niveles"], "concursos": [limpia(o) for o in filas], "suyas": None}
    if van is not None:
        q["suyas"] = [limpia(o, veredicto=o["encaje"]["veredicto"], valoracion=valora(o, b, s, hoy), **({"borrador": BORRADOR % urllib.parse.quote(o["url"], safe="")} if premium else {})) for o in van]
    if casa:
        q["casa"] = [limpia(o, valoracion=valora(o, b, casa, hoy), ficha=CASA % urllib.parse.quote(o["url"], safe="")) for o in perfilador.para(casa, [o for o in filas if not (o["grupo"] == "autobus" and es_compra(o))])]
    return q


# ---------- el correo ----------

SUYAS_POR_CORREO = 6


def dia(x):
    return "%d-%d-%s" % (int(x[8:10]), int(x[5:7]), x[:4])


def parrafos(q, desde):
    """El mismo boletín en párrafos de correo, con lo visto desde `desde`. `None` si no hay nada nuevo."""
    E = html.escape
    nuevas = [o for o in q["concursos"] if o["visto"] >= desde]
    suyas_ = [o for o in q["suyas"] or [] if o["visto"] >= desde]
    if not nuevas:
        return None
    titulo = lambda o: '<a href="%s" style="color:#12329b">%s</a>' % (E(o["url"]), E(o["titulo"]))
    pie = lambda o: " · ".join(E(x) for x in (o["organo"], o["provincia"] or None, _euros(o["importe"]) if o.get("importe") else None, "cierra el " + dia(o["cierre"])) if x)
    l = []
    if suyas_:
        l.append('<b style="font-size:19px">Para tu empresa</b>')
        for o in suyas_[:SUYAS_POR_CORREO]:
            l.append("<b>%s</b><br><span style=\"color:#5b6675\">%s</span>%s%s" % (titulo(o), pie(o), "".join("<br><b>%s.</b> %s" % (E(x["t"]), E(" ".join(x["l"]))) for x in o["valoracion"]),
                                                                                 '<br><a href="%s">Pedir el borrador de la oferta</a>' % E(o["borrador"]) if o.get("borrador") else ""))
        if len(suyas_) > SUYAS_POR_CORREO:
            l.append("Y %d más para ti en tu panel." % (len(suyas_) - SUYAS_POR_CORREO))
    for s in dict.fromkeys(o["sector"] for o in nuevas):      # el orden es el de la lista: la base no guarda el de `sectores`
        van, sitio = [o for o in nuevas if o["sector"] == s], None
        l.append('<b style="font-size:19px">%s (%d)</b>' % (E(q["sectores"][s]), len(van)))
        for g in dict.fromkeys(o["grupo"] for o in van):
            trozos = ["<b>%s</b>" % E(q["grupos"][g])]
            for o in (x for x in van if x["grupo"] == g):
                aqui = " · ".join(x for x in (o["comunidad"], o["provincia"]) if x)
                if aqui != sitio:
                    trozos.append('<br><span style="color:#5b6675"><b>%s</b></span>' % E(aqui or "Lugar sin precisar"))
                    sitio = aqui
                trozos.append("<br>%s<br><span style=\"font-size:13px;color:#5b6675\">%s</span>" % (titulo(o), pie(o)))
            sitio = None
            l.append("".join(trozos))
    return l
