#!/usr/bin/env python3
"""Informe en profundidad de MOTICIAS: un tema por edición (tierra, mar, aire o logística) y las noticias del mes.

    python3 -I src/informe.py 2026-12-tierra      → work/revista/informe-moticias-2026-12-tierra.pdf
    python  -I src/revista_epub.py 2026-12-tierra → el mismo informe en EPUB (después del PDF: de él sale la portada)

El texto está en revista/informes/<id>.md y lo demás (portada, gráficos, fuentes) en <id>.json.
Cada [[clave]] del texto es una fuente del JSON; se numeran solas, en el orden en que salen.
No envía ni publica nada. Reglas: openspec/specs/revista/spec.md.
"""
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import revista as R  # noqa: E402
from revista import E  # noqa: E402

EDICIONES = {
    "tierra": ("Tierra", "tierra", lambda a: R.medio(a) == "tierra" and not es_logistica(a)),
    "mar": ("Mar", "", lambda a: R.medio(a) == "mar"),
    "aire": ("Aire", "aire", lambda a: R.medio(a) == "aire"),
    "comunes": ("Comunes", "", lambda a: R.medio(a) not in ("tierra", "mar", "aire")),
    "logistica": ("Logística", "logistica", lambda a: es_logistica(a)),
}
ID = re.compile(r"^(\d{4})-(\d\d)-(%s)(?:-\d)?$" % "|".join(x for x in EDICIONES if x != "comunes"))
REF = re.compile(r"\[\[([^\]]+)\]\]")
AVISO = ("Este informe es información periodística, no asesoría legal ni fiscal. Antes de decidir con lo que dice de una norma o de un contrato, "
         "conviene consultarlo con un profesional.")
HECHO = ("La investigación, el texto, los gráficos y la ilustración se han hecho con IA, con cada cifra leída en la fuente que se cita. "
         "Una persona no los ha revisado todavía.")


LOGISTICA = ("tren-mercancias", "mercancias-carretera", "puertos", "carga-maritima", "carga-aerea")
DE_CARGA = re.compile(r"mercanc|cami[oó]n|carga|contenedor|gas[oó]leo|buque|naviera|log[ií]stic|vag[oó]n", re.I)


NOMBRES = {"tren-mercancias": "Tren", "mercancias-carretera": "Camión", "puertos": "Puertos", "carga-maritima": "Carga marítima", "carga-aerea": "Carga aérea"}


def modo_logistico(a):
    """El modo de mercancías de una pieza, o None. Una pieza de varios modos solo cuenta si su título o su resumen hablan de carga."""
    suyos = [m for m in a.get("modos") or [] if m in LOGISTICA]
    if not suyos or (a["modos"][0] not in LOGISTICA or suyos == ["puertos"]) and not DE_CARGA.search("%s %s" % (a.get("title"), a.get("summary"))):
        return None
    return suyos[0]


def es_logistica(a):
    return modo_logistico(a) is not None


SEMANAS = 4  # con `hasta` en el plan, el informe recoge las cuatro semanas anteriores a ese día (Rainer, 28-12-2026: uno cada semana, por turno)


def periodo(anio, mes, hasta=None):
    """De cuándo a cuándo son las noticias: el mes natural o, si el plan dice `hasta`, las cuatro semanas que acaban ese día."""
    if hasta:
        d1 = datetime.datetime.combine(R.fecha(hasta), datetime.time(23, 59, 59), R.T_Z)
        return d1 - datetime.timedelta(weeks=SEMANAS) + datetime.timedelta(seconds=1), d1
    d1 = datetime.datetime(anio + mes // 12, mes % 12 + 1, 1, tzinfo=R.T_Z)
    return datetime.datetime(anio, mes, 1, tzinfo=R.T_Z), d1 - datetime.timedelta(seconds=1)


def del_mes(anio, mes, ed, hasta=None):
    """Todo lo publicado en el periodo en la edición, en el orden de MOTICIAS."""
    d0, d1 = periodo(anio, mes, hasta)
    hasta = min(d1, datetime.datetime.now(R.T_Z))
    r = R.ordenar([a for a in R.publicadas(R.GE_vertical(), d0, hasta) if EDICIONES[ed][2](a)])
    return sorted(r, key=lambda a: LOGISTICA.index(modo_logistico(a))) if ed == "logistica" else r


def capitulos(t):
    out = []
    for trozo in re.split(r"(?m)^# ", t)[1:]:
        cab, _, resto = trozo.partition("\n")
        i, k, ti = [x.strip() for x in cab.split("|")]
        m = re.match(r"\s*> (.+)\n", resto)
        out.append({"id": i, "k": k, "titulo": ti, "entradilla": m[1].strip() if m else "", "md": resto[m.end():] if m else resto})
    return out


def carga(i):
    m = ID.match(i) or sys.exit("El informe se pide así: 2026-12-tierra")
    inf = R._json("revista", "informes", i + ".json")
    with open(os.path.join(R.REV, "informes", i + ".md"), encoding="utf-8") as f:
        inf["capitulos"] = capitulos(f.read())
    inf.update(id=i, anio=int(m[1]), mes=int(m[2]), ed=m[3], nombre=EDICIONES[m[3]][0], cls=EDICIONES[m[3]][1])
    inf["fecha_mes"] = "%s de %d" % (R.MESES[inf["mes"] - 1], inf["anio"])
    inf["pie"] = "MOTICIAS · Informe %s · %s" % (inf["nombre"], inf["fecha_mes"])
    inf["piezas"] = del_mes(inf["anio"], inf["mes"], inf["ed"], inf.get("hasta"))
    inf["comunes"] = del_mes(inf["anio"], inf["mes"], "comunes", inf.get("hasta"))
    inf["rot"] = ("las últimas cuatro semanas", "Cuatro semanas, pieza a pieza", "Las noticias de cuatro semanas") if inf.get("hasta") else (R.MESES[inf["mes"] - 1], "El mes, pieza a pieza", "Las noticias del mes")
    todas = {a["id"]: a for a in R.publicadas(R.GE_vertical(), datetime.datetime(2026, 11, 1, tzinfo=R.T_Z), datetime.datetime.now(R.T_Z))}
    for k, f in inf["fuentes"].items():
        if "pieza" in f:  # una pieza nuestra: título, fecha y dirección salen de ella
            c = [a for x, a in todas.items() if x.startswith(f["pieza"])]
            if len(c) != 1:
                sys.exit("La pieza %s de la fuente «%s» da %d resultados" % (f["pieza"], k, len(c)))
            f.update(titulo=c[0]["title"], quien="MOTICIAS", fecha=c[0]["date"], url=R.url(c[0]))
    numera(inf)
    fallos = comprueba(inf)
    if fallos:
        sys.exit("\n".join(fallos))
    return inf


def claves(t):
    return [k.strip() for g in REF.findall(t) for k in g.split(",") if k.strip() != "-"]


def graficos(c, inf):
    return [g for g in (inf["graficos"].get(c["id"]) or {}).values() if isinstance(g, dict)]


def numera(inf):
    orden = []
    for t in [x for c in inf["capitulos"] for x in [c["entradilla"], c["md"]] + ["[[%s]]" % ",".join(g["fuentes"]) for g in graficos(c, inf)]]:
        for k in claves(t):
            if k not in orden:
                orden.append(k)
    inf["orden"] = orden
    inf["num"] = {k: n for n, k in enumerate(orden, 1)}


def comprueba(inf):
    """Ninguna cifra sin fuente, ninguna fuente que falte y ninguna de adorno."""
    mal = ["No está en las fuentes: " + k for k in inf["orden"] if k not in inf["fuentes"]]
    mal += ["Fuente que nadie cita: " + k for k in inf["fuentes"] if k not in inf["num"]]
    mal += ["Fuente incompleta: " + k for k, f in inf["fuentes"].items() if not all(f.get(x) for x in ("titulo", "quien", "fecha", "url"))]
    for c in inf["capitulos"]:
        for l in c["md"].split("\n"):
            if l.strip() and not l.startswith("#") and re.search(r"\d", REF.sub("", l)) and not REF.search(l):
                mal.append("Cifra sin fuente en «%s»: %s" % (c["id"], l[:90]))
        for g in graficos(c, inf):
            if not g.get("fuentes"):
                mal.append("Gráfico sin fuente: " + g["titulo"])
    sobra = set(inf["graficos"]) - {c["id"] for c in inf["capitulos"]}
    return mal + ["Gráficos de un capítulo que no existe: " + x for x in sobra]


def refs(h, inf, destino):
    def una(m):
        ks = [k.strip() for k in m[1].split(",")]
        if ks == ["-"]:  # cálculo propio, ya explicado en el texto
            return ""
        return "<sup>%s</sup>" % " ".join('<a href="%s">%d</a>' % (E(destino(k)), inf["num"][k]) for k in ks)
    return re.sub(r"\s*" + REF.pattern, una, h)


def texto(c, inf, destino):
    """El Markdown del capítulo; «+ A | B | C» es una ficha: título, texto y remate."""
    out, trozo = [], []

    def suelta():
        if any(x.strip() for x in trozo):
            h = R.cuerpo({"body_md": "\n".join(trozo)})
            out.append(h if not out else h.replace(' class="capital"', ""))
        trozo.clear()
    for l in c["md"].split("\n"):
        if l.startswith("+ "):
            suelta()
            q = [R.linea(x.strip()) for x in l[2:].split(" | ")]
            if len(q) > 2 and not REF.sub("", q[2]).strip():  # solo trae la fuente: va con el texto
                q[1:] = [q[1] + " " + q[2]]
            out.append('<div class="ficha"><p class="ft">%s</p><p>%s</p>%s</div>' % (q[0], q[1], '<p class="fr">%s</p>' % q[2] if len(q) > 2 else ""))
        else:
            trozo.append(l)
    suelta()
    return refs("".join(out), inf, destino)


def con_fuente(g, inf):
    return dict(g, fuente="%s Fuentes: %s." % (g.get("nota", ""), ", ".join(str(inf["num"][k]) for k in g["fuentes"])))


def otras(inf):
    """Las noticias del mes: las de más peso, con su resumen; las demás, con su título; por modo, en el orden de MOTICIAS."""
    grupos = []
    for a in inf["piezas"]:
        x = R.apartado(a)
        n = (x["modo"] or x["medio"])["nombre"]
        if inf["ed"] == "logistica":
            n = NOMBRES[modo_logistico(a)]
        if not grupos or grupos[-1][0] != n:
            grupos.append((n, [], []))
        grupos[-1][1 if R.peso(a) >= 4 else 2].append(a)
    comunes = [a for a in inf["comunes"] if a not in inf["piezas"]]
    return grupos + ([("Para todos los medios", [], comunes)] if comunes else [])


def capitulo(c, inf, ultimo=False):
    g = inf["graficos"].get(c["id"]) or {}
    sec = "%s · %s" % (inf["nombre"], c["k"])
    cab = '<header class="cab"><span class="k">%s</span><h1>%s</h1><p class="sub">%s</p></header>' % (
        E(c["k"]), E(c["titulo"]), refs(R.linea(c["entradilla"]), inf, lambda k: inf["fuentes"][k]["url"]))
    if g.get("arriba"):
        cab = '<div class="panel">%s</div>' % R.grafico(con_fuente(g["arriba"], inf)) + cab
    fin = (R.grafico(con_fuente(g["abajo"], inf)) if g.get("abajo") else "") + (
        '<div class="porque"><span class="k">%s</span><p>%s</p></div>' % (E(g.get("rotulo", "Lo que hay que retener")), E(g["porque"])) if g.get("porque") else "")
    return articulo(inf, c["id"], sec, cab, texto(c, inf, lambda k: inf["fuentes"][k]["url"]), fin)


def articulo(inf, i, sec, cab, cuerpo, fin, mas=""):
    cls = ("pag informe %s %s" % (inf["cls"], mas)).strip()
    otra = '<template class="otra"><section class="%s">%s<div class="texto"></div>%s</section></template>' % (cls, R.carril(sec), R.pie(inf["pie"]))
    return '<article class="art" data-id="%s" data-hojas="40"><section class="%s">%s%s<div class="texto"></div>%s</section>%s<template class="cuerpo">%s</template><template class="fin"><div class="cierre">%s</div></template></article>' % (
        E(i), cls, R.carril(sec), cab, R.pie(inf["pie"]), otra, cuerpo, fin)


def pdf(i):
    inf = carga(i)
    pt = inf["portada"]
    with open(os.path.join(R.REV, "portadas", i + ".svg"), encoding="utf-8") as f:
        arte = f.read()
    out = ['<section class="pag portada %s">%s<div class="arte">%s</div>%s<div class="sobre"><span>%s</span></div><div class="llamada"><span class="k">%s</span><h1>%s</h1><p>%s</p></div><div class="otras">%s</div></section>' % (
        inf["cls"], R.carril("Informe · %s · %s%s" % (inf["nombre"], inf["fecha_mes"], " · prueba" if inf.get("prueba") else "")), arte, R.MARCA_NEG,
        E("Informe %s · %s" % (inf["nombre"], inf["fecha_mes"])), E(pt["antetitulo"]), "<br>".join(E(x) for x in pt["titular"]), E(pt["texto"]),
        "".join('<div><span class="k">%s</span>%s</div>' % (E(x["k"]), E(x["texto"])) for x in pt["llamadas"]))]
    filas = "".join('<a href="#%s"><span class="n" data-pag="%s"></span><b>%s</b></a>' % (E(x), E(x), E(t)) for x, t, k in indice(inf))
    minuto = inf["capitulos"][0]
    out.append('<section class="pag informe minuto %s" data-id="%s">%s<header class="cab"><span class="k">%s</span><h1>%s</h1></header><div class="dos"><div class="texto final">%s</div><div class="ind"><span class="k">En este informe</span>%s</div></div><div class="grandes">%s</div>%s</section>' % (
        inf["cls"], E(minuto["id"]), R.carril("%s · En un minuto" % inf["nombre"]), E(minuto["k"]), E(minuto["titulo"]),
        texto(minuto, inf, lambda k: inf["fuentes"][k]["url"]), filas,
        "".join('<div><b>%s</b><span>%s</span></div>' % (E(x["n"]), refs(R.linea(x["t"]), inf, lambda k: inf["fuentes"][k]["url"])) for x in inf["cifras"]), R.pie(inf["pie"])))
    out += [capitulo(c, inf) for c in inf["capitulos"][1:]]
    h = ""
    for n, altas, bajas in otras(inf):
        h += "<h3>%s</h3>" % E(n)
        h += "".join('<div class="bv"><a href="%s"><b>%s</b></a><p>%s</p>%s</div>' % (E(R.url(a)), E(a["title"]), E(R.frases(a["summary"], 240)), R.compartir(a)) for a in altas)
        h += "".join('<p class="tit"><a href="%s">%s</a></p>' % (E(R.url(a)), E(a["title"])) for a in bajas)
    out.append(articulo(inf, "noticias", "%s · %s" % (inf["nombre"], inf["rot"][2]),
                        '<header class="cab"><span class="k">%s</span><h1>Las %d noticias de %s</h1><p class="sub">%s</p></header>' % (inf["rot"][1], len(inf["piezas"]), inf["rot"][0], ENTRADA_MES),
                        h, leer("%s/" % R.WEB, "Todas, enteras y con sus fuentes, en<br><a href=\"%s/\">moticias.com</a>" % R.WEB), "noticias"))
    fs = "".join('<p class="fu"><b>%d</b> <a href="%s">%s</a>. %s, %s.</p>' % (n, E(f["url"]), E(f["titulo"]), E(f["quien"]), E(cuando(f["fecha"]))) for n, f in lista_fuentes(inf))
    out.append(articulo(inf, "fuentes", "%s · Fuentes" % inf["nombre"],
                        '<header class="cab"><span class="k">Fuentes y método</span><h1>De dónde sale cada dato</h1><p class="sub">%s</p></header>' % E(inf["metodo"]), fs,
                        '<div class="creditos"><p>%s</p><p>%s</p><p>%s</p><p>Rainer Uphoff, editor jefe. G. Jordan, redactor responsable. Edita Avionline S.L. © %d Avionline S.L. y moticias.com</p></div>' % (E(HECHO), E(AVISO), E(pt["credito"]), inf["anio"])
                        + leer(R.WEB + "/", "MOTICIAS, con M de Movilidad: el medio digital de la movilidad y los transportes en España.<br><a href=\"%s/\">moticias.com</a>" % R.WEB), "lfuentes"))
    return R.a_pdf("informe-moticias-" + i, "MOTICIAS · Informe %s · %s" % (inf["nombre"], inf["fecha_mes"]), "".join(out))


ENTRADA_MES = "Primero, dentro de cada modo, las de más peso, con su resumen; después, las demás. Cada título abre la noticia en moticias.com."


def indice(inf):
    return [(c["id"], c["titulo"], c["k"]) for c in inf["capitulos"][1:]] + [
        ("noticias", "Las %d noticias de %s" % (len(inf["piezas"]), inf["rot"][0]), inf["rot"][1]), ("fuentes", "De dónde sale cada dato", "Fuentes y método")]


def lista_fuentes(inf):
    return [(n, inf["fuentes"][k]) for k, n in inf["num"].items()]


def cuando(f):
    return R.larga(R.fecha(f), False) if re.match(r"\d{4}-\d\d-\d\d$", f) else f


def leer(u, t):
    return '<div class="leer"><span data-qr="%s"></span><div>%s</div></div>' % (E(u), t)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(pdf(sys.argv[1]))
