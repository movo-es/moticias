"""La revista semanal y el diario de MOTICIAS en EPUB 3 de texto adaptable (cambio OpenSpec `revista-en-epub`), con la misma selección que sus PDF.

  python3 -I src/revista_epub.py 2026-s53   → work/revista/revista-moticias-2026-s53.epub (antes, el PDF: de él sale la portada)
  python3 -I src/revista_epub.py 2026-12-28 → work/revista/diario-moticias-2026-12-28.epub
  python3 -I src/revista_epub.py 2026-12-tierra → work/revista/informe-moticias-2026-12-tierra.epub (antes, su PDF)

No envía ni publica nada. Mismos textos, titulares y cifras que el PDF; los gráficos se redibujan para una columna estrecha.
Necesita Pillow, Playwright y pdftoppm. Sin los tres, falla y lo dice: nunca escribe un libro a medias.
"""
import datetime, io, json, math, os, re, subprocess, sys, uuid, zipfile
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, "src"))
import informe as I  # noqa: E402
import revista as R  # noqa: E402
from PIL import Image  # noqa: E402
E = R.E; T = R.SALIDA + "/epub"; TOPE = 7000000   # por encima, el correo no lo admite

# ---------- gráficos: HTML de 400 px a 1600, legibles en 6 pulgadas y en gris ----------
def alt_g(g):
    s = []
    for x in g["datos"]:
        if g["tipo"] == "relojes": s.append("%d meses, %s: %s" % (x["meses"], x["fecha"], x["texto"]))
        elif g["tipo"] == "nodo": s.append("%s: %s" % (x["titulo"], x["texto"]))
        elif g["tipo"] in ("linea", "pasos"): s.append("%s: %s" % (x["rotulo"], x["texto"]))
        else: s.append("%s: %s" % (x["etiqueta"], valor(g, x)))
    return g["titulo"] + ". " + "; ".join(s) + "."
def valor(g, x):
    return R._n(x["valor"], g.get("dec")) + ("–" + R._n(x["hasta"], g.get("dec")) if "hasta" in x else "") + g.get("sufijo", "")
def g_html(g):
    t, o = g["tipo"], ""
    if t in ("columnas", "barras"):
        mx = g.get("maximo") or max(x.get("hasta", x["valor"]) for x in g["datos"])
        for x in g["datos"]:
            a, b = (x["valor"] if "hasta" in x else 0) / mx * 100, x.get("hasta", x["valor"]) / mx * 100
            o += '<div class="b"><p><span>%s</span><b>%s</b></p><i><u class="%s" style="left:%.2f%%;width:%.2f%%"></u></i></div>' % (E(x["etiqueta"]), E(valor(g, x)), "m" if x.get("marca") else "", a, b - a)
    elif t == "relojes":
        mx = max(x["meses"] for x in g["datos"])
        for x in g["datos"]:
            k = x["meses"] / mx; c = 2 * math.pi * 42
            tk = "".join('<line x1="60" y1="8" x2="60" y2="28" stroke="#fff" stroke-width="1.6" transform="rotate(%.2f 60 60)"/>' % (360 * q / mx) for q in range(mx))
            o += '<div class="r"><svg viewBox="0 0 120 120"><circle cx="60" cy="60" r="42" fill="none" stroke="#c9d2e6" stroke-width="16"/><circle cx="60" cy="60" r="42" fill="none" stroke="#0033a1" stroke-width="16" stroke-dasharray="%.2f %.2f" transform="rotate(-90 60 60)"/>%s<text x="60" y="68" text-anchor="middle" font-size="30" font-family="NR" font-weight="700" fill="#0b1b3f">%d</text><text x="60" y="80" text-anchor="middle" font-size="9.5" font-family="JK" font-weight="700" fill="#0b1b3f">MESES</text></svg><div><b>%s</b><p>%s</p></div></div>' % (c * k, c, tk, x["meses"], E(x["fecha"]), E(x["texto"]))
    elif t == "nodo":
        o = '<div class="n0"><b>%s</b>%s</div><div class="n">%s</div>' % (E(g["centro"]), E(g["centro_nota"]), "".join('<div><b>%s</b>%s</div>' % (E(x["titulo"]), E(x["texto"])) for x in g["datos"]))
    elif t == "apilada":   # cada tramo, con la parte que ocupa del total
        tot = sum(x["valor"] for x in g["datos"]); y = 0
        for x in g["datos"]:
            p = x["valor"] / tot * 100
            o += '<div class="b"><p><span>%s</span><b>%s</b></p><i><u class="%s" style="left:%.2f%%;width:%.2f%%"></u></i></div>' % (E(x["etiqueta"]), E(valor(g, x)), "m" if x.get("marca") else "", y, p); y += p
    elif t == "puntos":   # el mapa con números y, debajo, cada lugar con su cifra
        ds = sorted(g["datos"], key=lambda q: -q["valor"])
        m = R.g_puntos(dict(g, datos=[dict(q, etiqueta=str(n), dx=0, dy=1, ancla="middle", solo=True) for n, q in enumerate(ds, 1)]))
        o = '<div style="color:#0b1b3f">%s</div>' % m.replace("<svg ", '<svg style="width:100%;display:block" ')
        o += "".join('<div class="b" style="margin:7px 0 0"><p><span>%d. %s</span><b>%s</b></p></div>' % (n, E(q.get("etiqueta") or q.get("nombre")), E(valor(g, q))) for n, q in enumerate(ds, 1))
    elif t in ("linea", "pasos"):   # en una columna, los hitos van de arriba abajo
        o = '<div class="n l">%s</div>' % "".join('<div%s><b>%s</b>%s</div>' % (' class="m"' if x.get("marca") else "", E(x["rotulo"]), E(x["texto"])) for x in g["datos"])
    else: sys.exit("Gráfico sin versión EPUB: " + t)
    return o
FF = "file://%s/revista/fuentes/" % REPO
CSSG = """@font-face{font-family:NR;src:url(%snewsreader-latin-standard-normal.woff2);font-weight:200 800}@font-face{font-family:JK;src:url(%splus-jakarta-sans-latin-wght-normal.woff2);font-weight:200 800}
*{box-sizing:border-box;margin:0;padding:0}body{width:400px;background:#fff;color:#0b1b3f;font:500 16px/1.32 JK}#g{padding:4px 2px 6px}
.b{margin-bottom:13px}.b p{display:flex;justify-content:space-between;align-items:baseline;gap:12px;font-weight:600}.b b{font:700 25px/1 NR;white-space:nowrap}.b i{display:block;position:relative;height:17px;background:#e8ecf5;margin-top:5px}.b u{position:absolute;top:0;bottom:0;background:#0033a1}.b u.m{background:#f26a1b}
.r{display:flex;align-items:center;gap:16px;padding:5px 0;border-top:1.5px solid #0b1b3f}.r svg{width:98px;flex:none}.r b{font:700 25px/1.1 NR;display:block;margin-bottom:4px}
.n0{background:#0033a1;color:#fff;padding:14px 16px;font-size:15px}.n0 b{display:block;font:700 25px/1.08 NR;margin-bottom:4px}.n{margin-left:22px;border-left:6px solid #0033a1;padding-top:6px}.n div{padding:9px 0 9px 26px;position:relative}.n div::before{content:"×";position:absolute;left:-17px;top:11px;width:28px;height:28px;border-radius:50%%;background:#f26a1b;color:#fff;font:700 24px/26px JK;text-align:center}.n b{display:block;font:700 23px/1.1 NR}.l div::before{content:"";background:#fff;border:6px solid #0b1b3f}.l .m::before{background:#f26a1b}
""" % (FF, FF)
def mapa_html(ms):
    return '<div style="background:#0b1b3f;padding:14px 8px">%s</div>' % re.sub(r'r="15"', 'r="24"', R.mapa(ms)).replace('font-size="17"', 'font-size="30"').replace("<svg ", '<svg style="width:100%;display:block" ')


def hacer(que):
    INF = I.carga(que) if I.ID.match(que) else None; DIA = not INF and "-s" not in que; os.makedirs(T, exist_ok=True)
    v = R.GE_vertical(); F = {}; docs = []; creditos = []   # ficheros, documentos en orden, fotos
    gr = []
    def png(nom, h, alt):
        gr.append((nom, h)); return '<img class="ancho" src="img/%s.png" alt="%s"/>' % (nom, E(alt))

    def grafico(g, nom):
        return '<div class="graf"><h2 class="tg">%s</h2>%s%s<p class="fuente">%s</p></div>' % (E(g["titulo"]), '<p class="baj">%s</p>' % E(g["bajada"]) if g.get("bajada") else "", png(nom, g_html(g), alt_g(g)), E(g["fuente"]))
    def foto(a, nom):
        p = R.foto(a)
        if not p: return ""
        im = Image.open(p)
        icc = im.info.get("icc_profile")
        im = im.convert("RGB"); im.thumbnail((1200, 1200) if DIA else (1600, 1600), Image.LANCZOS); b = io.BytesIO(); im.save(b, "JPEG", quality=84, **({"icc_profile": icc} if icc else {}))
        F["img/%s.jpg" % nom] = b.getvalue(); creditos.append(a)
        return '<div class="foto"><img class="ancho" src="img/%s.jpg" alt="%s"/><p class="piefoto">%s</p></div>' % (nom, E(a["image"]["alt"]), E(R.credito(a)))
    def x(s):  # en los títulos, espacios normales: con letra enorme tienen que poder partir
        return re.sub(r"<h1>.*?</h1>", lambda m: re.sub("[\u00a0\u202f]", " ", m[0]), s.replace("&nbsp;", "\u00a0"))
    VOLVER = '<p class="volver%s"><a href="sumario.xhtml#indice">‹ Volver al índice</a></p>'
    def comp(a, cls=""):   # el icono y, a su lado, cada sitio con su icono y su nombre: en tinta electrónica el dibujo solo no basta
        return '<p class="comp%s"><img class="ic" src="img/ic-compartir.png" alt="Compartir"/> %s</p>' % (cls, " ".join('<a href="%s"><img class="ic" src="img/ic-%s.png" alt=""/>\u00a0%s</a>' % (E(h), n.lower(), n) for n, h in R.enlaces_compartir(a)))
    def doc(i, titulo, cuerpo, k="", resumen="", cls="", tipo="chapter", art=None, grupo=None):
        if tipo == "chapter": cuerpo = VOLVER % "" + (comp(art) if art else "") + cuerpo + (comp(art, " pie") if art else '<p class="web"><a href="%s/">%s</a></p>' % (R.WEB, R.MAS_INFO)) + VOLVER % " fin"
        F[i + ".xhtml"] = x('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="es" xml:lang="es"><head><title>%s</title><link rel="stylesheet" type="text/css" href="estilo.css"/></head><body><section epub:type="%s" class="%s">%s</section></body></html>' % (E(titulo), tipo, cls, cuerpo)).encode()
        docs.append(dict(i=i, t=titulo, k=k, r=resumen, g=grupo))

    num = d1 = arts = PORT = None
    def articulo(i, a, p, voz):
        m = R.medio(a)
        sec = voz or p.get("seccion") or R.MEDIOS[m][0]; tit = p.get("titular") or a["title"]
        for g in ("grafico", "grafico_final"):
            if p.get(g) and R.comprobar_graficos(p[g], a): sys.exit("Número fuera de la pieza")
        firma = '<p class="firma"><b>%s</b> · %s · %s</p>' % (E(a["author"]), E(a.get("author_role") or ""), E(R.larga(R.fecha(a["date"]), False)))
        abre = foto(a, i) if p.get("foto", True) else ""
        c = ('<div class="cabvoz"><p class="sello">' + E(voz or "") + '</p>%s<h1>%s</h1><p class="sub">%s</p></div>%s' % (('<p class="k">Opinión</p>' if a["kind"] == "opinion" else ""), "%s", "%s", "%s") if voz else '<p class="sec %s">' % m + E(sec) + '</p><h1>%s</h1><p class="sub">%s</p>%s') % (E(tit), E(a["subtitle"]), firma)
        c = abre + c
        cu = R.cuerpo(a, p.get("omitir") or ())
        if p.get("grafico"):   # el gráfico, tras los dos primeros párrafos
            q = ([0] + [m.end() for m in re.finditer("</p>", cu)])[:3][-1]; cu = cu[:q] + '</div>' + grafico(p["grafico"], i + "-g") + '<div class="texto">' + cu[q:]
        c += '<div class="texto">%s</div>' % cu.replace("<h3>", "<h2>").replace("</h3>", "</h2>")
        if p.get("grafico_final"): c += grafico(p["grafico_final"], i + "-f")
        if a.get("why"): c += '<div class="porque"><p class="k">Por qué importa</p><p>%s</p></div>' % E(a["why"])
        kd = [q for q in a.get("key_data") or [] if q.get("value") and q.get("label")][:6]
        if kd: c += '<h2>Los datos</h2><dl class="datos">%s</dl>' % "".join('<dt>%s</dt><dd>%s</dd>' % (E(q["value"]), E(q["label"])) for q in kd)
        fs = [q for q in a.get("sources") or [] if q.get("url")]
        if fs: c += '<h2>Fuentes</h2><ul class="fuentes">%s</ul>' % "".join('<li><a href="%s">%s</a>%s</li>' % (E(q["url"]), E(q["title"]), E(". " + q["outlet"] if q.get("outlet") else "")) for q in fs)
        c += '<p class="web"><a href="%s">%s</a></p>' % (E(R.url(a)), R.MAS_INFO)
        doc(i, tit, c, sec, p.get("resumen") or R.frases(a["summary"], 150), "voz" if voz else "", art=a, grupo=p.get("grupo"))
    def semanal():
        nonlocal num, d1, arts
        num = R.plan_semanal(que); d0, d1 = R.fecha(num["desde"]), R.fecha(num["hasta"])
        arts = {a["id"]: a for a in R.publicadas(v, datetime.datetime.combine(d0, datetime.time(), R.T_Z), datetime.datetime.combine(d1, datetime.time(23, 59, 59), R.T_Z))}
        for n, p in enumerate(R.en_orden(num, arts), 1):
            t, i = p["tipo"], "p%02d" % n
            if t in ("articulo", "voz"):
                if t == "articulo": p = dict(p, seccion=R.rotulo(arts[p["pieza"]], p.get("seccion")), grupo=R.apartado(arts[p["pieza"]])["medio"])
                articulo(i, arts[p["pieza"]], p, "La voz del editor" if t == "voz" else "")
            elif t == "cifras":
                c = '<p class="sec">La semana</p><h1>%s</h1><p class="sub">%s</p>' % (E(p["titulo"]), E(p["entradilla"]))
                c += "".join('<div class="cifra"><p class="gran">%s <small>%s</small></p><p><a href="%s">%s</a></p><p class="fuente">%s</p></div>' % (E(q["numero"]), E(q["unidad"]), E(R.url(arts[q["pieza"]])), E(q["texto"]), E(q["fuente"])) for q in p["cifras"])
                ms = [arts[q] for q in p["mapa"]]
                c += '<h2 class="tg">Dónde ha pasado</h2>%s<ol class="lug">%s</ol>' % (png(i + "-mapa", mapa_html(ms), "Mapa de España con %d puntos numerados: " % len(ms) + "; ".join("%d, %s" % (q, r) for q, r in enumerate(p["rotulos"], 1)) + "."), "".join('<li><a href="%s">%s</a></li>' % (E(R.url(a)), E(r)) for a, r in zip(ms, p["rotulos"])))
                doc(i, p["titulo"], c, p["seccion"], p["entradilla"])
            elif t == "breves":
                c = '<p class="sec">La semana en breve</p><h1>%s</h1><p class="sub">%s</p>' % (E(p["titulo"]), E(p["entradilla"]))
                for m, (nom, _) in R.MEDIOS.items():
                    ps = [q for q in p["piezas"] if R.medio(arts[q["pieza"]]) == m]
                    if ps: c += '<h2 class="medio %s">%s</h2>' % (m, E(nom))
                    for q in ps:
                        a = arts[q["pieza"]]; c += '<h3><a href="%s">%s</a></h3><p>%s</p>' % (E(R.url(a)), E(q.get("titular") or a["title"]), E(R.frases(a["summary"], q.get("largo", 230)))) + comp(a, " peq")
                doc(i, p["titulo"], c, p["seccion"], p["entradilla"])
            elif t == "agenda":
                ag = {q["id"]: q for q in R._carpeta("agenda")}; ev = {q["id"]: q for q in R._carpeta("eventos")}
                c = '<p class="sec">Agenda</p><h1>%s</h1><p class="sub">%s</p>' % (E(p["titulo"]), E(p["entradilla"]))
                for q in p["citas"]:
                    y = ag.get(q["id"]) or ev.get(q["id"])
                    if not y or y.get("estado") in ("retirado", "propuesto"): sys.exit("Cita sin datos " + q["id"])
                    d = R.fecha(y.get("date") or y["inicio"]); u = y.get("url") or (y.get("fuentes") or [{}])[0].get("url") or R.WEB
                    c += '<div class="cita"><p class="dia">%d de %s</p><h3><a href="%s">%s</a></h3><p>%s</p></div>' % (d.day, R.MESES[d.month - 1], E(u), E(q["titulo"]), E(q["texto"]))
                doc(i, p["titulo"], c, "Agenda", p["entradilla"])
    def diario():
        nonlocal num, d1, arts, PORT
        d1 = R.fecha(que); h = datetime.time(7, 45); ed = R._json("data", "editions", que + ".json")
        ay = d1 - datetime.timedelta(days=1)
        while not R.laborable(ay): ay -= datetime.timedelta(days=1)
        A = R.publicadas(v, datetime.datetime.combine(ay, h, R.T_Z), datetime.datetime.combine(d1, h, R.T_Z))
        A.sort(key=lambda a: (a["id"] != ed["lead_id"], -R.peso(a), a["date"] != d1.isoformat(), a["id"]))   # la apertura, la primera
        ana = next((a for a in A if a["id"] == ed.get("analysis_id")), None); vis = set(); orden = [A[0]] + R.ordenar(A[1:])   # la apertura y, detrás, el orden de MOTICIAS
        corto = lambda a: (a.get("kicker") or "").split(" · ")[-1]
        num = dict(fecha=que, ed=ed, nota="Todas las piezas se han publicado antes en moticias.com, con la fuente de cada dato enlazada y su fecha. La selección y el orden son los del diario en PDF y los hace un programa.", portada=dict(credito="Portada: " + R.credito(A[0])[6:]))
        for n, a in enumerate(orden, 1):
            s = (a.get("image") or {}).get("src"); con = s not in vis; vis.add(s)
            articulo("p%02d" % n, a, dict(foto=con, seccion=R.rotulo(a, corto(a)), grupo=R.apartado(a)["medio"] if n > 1 else None), ("La voz del editor" if a["kind"] == "opinion" else "El análisis") if a is ana else "")
        dc = ed.get("document") or {}; c = '<p class="sec">Boletines</p><h1>En el BOE</h1>'
        if dc.get("title"): c += '<div class="porque largo"><p class="k">El documento del día</p><h2><a href="%s">%s</a></h2><p>%s</p><p class="fuente">%s</p></div>' % (E(dc["url"]), E(dc["title"]), E((dc.get("summary") or "").replace("\n", " ")), E(dc.get("ref") or ""))
        c += '<ul>%s</ul>' % "".join('<li><a href="%s">%s</a></li>' % (E(q["url"]), E(q["text"])) for q in ed.get("ticker") or [])
        doc("boe", "En el BOE", c, "Boletines", "El documento del día y lo que afecta al transporte.")
        pz = sorted((q for q in R._carpeta("agenda") if d1.isoformat() <= q["date"] <= (d1 + datetime.timedelta(days=30)).isoformat() and not re.match("Retirad", q["title"])), key=lambda q: (q["date"], q.get("kind") != "vigor"))
        fil = list({q["date"]: q for q in reversed(pz)}.values())[::-1][:9]
        c = '<p class="sec">Agenda</p><h1>Fechas que vienen</h1>' + "".join('<div class="cita"><p class="dia">%d de %s</p><h3><a href="%s">%s</a></h3></div>' % (R.fecha(q["date"]).day, R.MESES[R.fecha(q["date"]).month - 1], E(q.get("url") or R.WEB), E(q["title"])) for q in fil)
        doc("fechas", "Fechas que vienen", c, "Agenda", "Los plazos y las entradas en vigor de los próximos días.")
        l = A[0]; cif = R.GE.cifras_clave(l)[:3]; seg = ([ana] if ana else []) + [a for a in A[1:] if a is not ana][:3 - bool(ana)]
        with open(REPO + "/revista/marca/moticias-logo-horizontal.svg", encoding="utf-8") as f: lg = f.read()
        PORT = """<style>*{box-sizing:border-box;margin:0;padding:0}#g{width:800px;height:1131px;background:#fff;color:#0b1b3f;font:500 23px/1.3 JK;position:relative;padding:36px 40px 34px 104px;overflow:hidden;display:flex;flex-direction:column}#g>*{flex:none}.ca{position:absolute;left:0;top:0;bottom:0;width:64px;background:#0033a1}.ca i{position:absolute;left:28px;width:8px;height:64px;background:#fff}
#lg svg{width:470px;height:auto;display:block}.ed{display:flex;justify-content:space-between;align-items:baseline;border-bottom:5px solid;padding:16px 0 10px;margin-bottom:22px}.ed b{font:700 32px/1 NR}.ed span{font-size:21px;font-weight:600}#g>.f{width:100%;flex:1 1 0;min-height:0;object-fit:cover;display:block}.k{font-weight:700;font-size:19px;letter-spacing:.06em;text-transform:uppercase;margin:18px 0 8px;color:#0033a1}h1{font:700 45px/1.06 NR;letter-spacing:-.01em}
.t{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:18px;background:#0b1b3f;color:#fff;padding:18px 22px;margin:22px 0}.t b{display:block;font:700 38px/1 NR;color:#8fd0ff;margin-bottom:6px}.t span{font-size:18px;line-height:1.2;display:block}.s{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}.s div{border-top:5px solid var(--c);padding-top:10px;font:700 25px/1.12 NR}.mas{font:600 19px/1 JK;color:#0033a1;margin-top:20px}.s em{display:block;font:700 16px/1.2 JK;letter-spacing:.05em;text-transform:uppercase;margin-bottom:6px}</style>
""" + '<div class="ca">%s</div><div id="lg">%s</div><div class="ed"><b>Diario n.º %d</b><span>%s</span></div>%s<p class="k">%s</p><h1>%s</h1>%s<div class="s">%s</div><p class="mas">%s</p>' % (
            "".join('<i style="top:%dpx"></i>' % (q * 118 - 30) for q in range(11)), lg, ed["number"], E(R.larga(d1)), '<img class="f" src="file://%s">' % E(R.foto(l)) if R.foto(l) else "", E(l["kicker"]), E(l["title"]),
            '<div class="t">%s</div>' % "".join('<div><b>%s</b><span>%s</span></div>' % (E(q["texto"] if len(q["texto"]) <= 13 else q["numero"]), E(q["etiqueta"])) for q in cif) if len(cif) == 3 else "",
            "".join('<div style="--c:%s"><em>%s</em>%s</div>' % (R.MEDIOS[R.medio(a)][1], E(corto(a)), E(a["title"])) for a in seg), R.MAS_INFO)
    def informe():
        nonlocal num, d1
        d1 = max(R.fecha(a["date"][:10]) for a in INF["piezas"]); pt = INF["portada"]
        num = dict(nota=I.hecho(INF) + " " + I.AVISO, fecha=d1.isoformat(), portada=pt)
        a_fuente = lambda k: "fuentes.xhtml#f%d" % INF["num"][k]
        sep = lambda h: h.replace("</a> <a", "</a>, <a")   # sin la coma, en tinta electrónica «3 4» se lee «34»
        refs = lambda *q: sep(I.refs(*q))
        gi = {"id": INF["cls"], "nombre": "El informe"}
        for n, c in enumerate(INF["capitulos"]):
            g = INF["graficos"].get(c["id"]) or {}; i = "p%02d" % n
            h = '<p class="sec %s">%s</p><h1>%s</h1>' % (INF["cls"], E(c["k"]), E(c["titulo"]))
            if c["entradilla"]: h += '<p class="sub">%s</p>' % refs(R.linea(c["entradilla"]), INF, a_fuente)
            if g.get("arriba"): h += grafico(I.con_fuente(g["arriba"], INF), i + "-g")
            h += '<div class="texto">%s</div>' % sep(I.texto(c, INF, a_fuente)).replace("<h3>", "<h2>").replace("</h3>", "</h2>")
            if not n: h += "".join('<div class="cifra"><p class="gran">%s</p><p>%s</p></div>' % (E(q["n"]), refs(R.linea(q["t"]), INF, a_fuente)) for q in INF["cifras"])
            if g.get("abajo"): h += grafico(I.con_fuente(g["abajo"], INF), i + "-f")
            if g.get("porque"): h += '<div class="porque"><p class="k">%s</p><p>%s</p></div>' % (E(g.get("rotulo", "Lo que hay que retener")), E(g["porque"]))
            doc(i, c["titulo"], h, c["k"], I.REF.sub("", c["entradilla"]).replace(" .", ".") or "Lo esencial del informe y sus cifras.", grupo=gi)
        (_, tn, kn), (_, tf, kf) = I.indice(INF)[-2:]
        h = '<p class="sec %s">%s</p><h1>%s</h1><p class="sub">%s</p>' % (INF["cls"], E(kn), E(tn), E(I.ENTRADA_MES))
        for nom, altas, bajas in I.otras(INF):
            h += '<h2 class="medio %s">%s</h2>' % (INF["cls"], E(nom))
            h += "".join('<h3><a href="%s">%s</a></h3><p>%s</p>' % (E(R.url(a)), E(a["title"]), E(R.frases(a["summary"], 240))) + comp(a, " peq") for a in altas)
            h += "".join('<p class="tit"><a href="%s">%s</a></p>' % (E(R.url(a)), E(a["title"])) for a in bajas)
        doc("noticias", tn, h, kn, "Las de más peso, con su resumen; las demás, con su enlace.")
        h = '<p class="sec %s">%s</p><h1>%s</h1><p class="sub">%s</p>' % (INF["cls"], E(kf), E(tf), E(INF["metodo"]))
        h += "".join('<p class="fu" id="f%d"><b>%d</b> <a href="%s">%s</a>. %s, %s.</p>' % (n, n, E(f["url"]), E(f["titulo"]), E(f["quien"]), E(I.cuando(f["fecha"]))) for n, f in I.lista_fuentes(INF))
        doc("fuentes", tf, h, kf, "Cada número del texto lleva a su fuente, con su enlace y su fecha.")
    (informe if INF else diario if DIA else semanal)()
    c = '<h1>Créditos</h1><p>%s</p><p>%s</p>%s<h2>MOTICIAS, con M de Movilidad</h2><p>Rainer Uphoff, editor jefe. G. Jordan, redactor responsable.</p><p>Edita Avionline S.L. © %d Avionline S.L. y moticias.com</p><p class="web"><a href="%s/">%s</a></p>' % (
        E(num["nota"]), E(num["portada"]["credito"]), "<h2>Fotos</h2>" * bool(creditos) + "".join("<p>%s. %s</p>" % (E(a["image"]["alt"].split(" (imagen")[0].rstrip(".")), E(R.credito(a)[6:])) for a in creditos), d1.year, R.WEB, R.MAS_INFO)
    doc("creditos", "Créditos", c, "", "", "creditos", "colophon")
    DEMAS = {"id": "varios", "nombre": "Además"}
    for q in docs[1:]:   # todo lo que no es una pieza va al final, junto
        if not q["g"] and q["r"]: q["g"] = DEMAS
    filas, ult = "", None
    for n, q in enumerate(docs):
        if not q["r"]: continue
        if q["g"] and q["g"]["nombre"] != ult: ult = q["g"]["nombre"]; filas += '<h2 class="medio %s">%s</h2>' % (q["g"]["id"], E(ult))
        filas += '<div class="fila">%s<h3><a href="%s.xhtml">%s</a></h3>%s</div>' % ('<p class="k">%s</p>' % E(q["k"]) if q["k"] else "", q["i"], E(q["t"]), '<p>%s</p>' % E(q["r"]) if not DIA or n < 1 or not q["i"].startswith("p") else "")
    logo = '<img class="logo" src="img/logo.png" alt="MOTICIAS, con M de Movilidad"/>'
    QUE = '<div class="que"><p class="k">Qué es MOTICIAS</p><p>El medio digital de la movilidad y los transportes en España, para quienes deciden: noticias, análisis y normas del transporte de personas y mercancías por tierra, mar y aire, con la fuente de cada dato. </p><p><a href="%s/">%s</a></p></div>' % (R.WEB, R.MAS_INFO)
    arts_port = docs[0]["t"] if DIA else " ".join(num["portada"]["titular"]); CAB = "En este informe" if INF else "Hoy" if DIA else "En este número"; q = docs[:]; doc("sumario", CAB, '%s<p class="num">%s · %s</p>%s<h1 id="indice">%s</h1>%s' % (logo, "El diario de la mañana · edición n.º %s" % num["ed"].get("number") if DIA else "Informe %s%s" % (INF["nombre"], " · prueba" if INF.get("prueba") else "") if INF else "Revista · " + R.rotulo_semana(que), E(INF["fecha_mes"] if INF else R.larga(R.fecha(num["fecha"]), False)), QUE, CAB, filas), tipo="toc"); docs = [docs[-1]] + q
    doc("portada", "Portada", '<div class="port"><img src="img/cubierta.jpg" alt="%s"/></div>' % E("Portada de MOTICIAS: " + (arts_port or "")), tipo="frontmatter"); docs = [docs[-1]] + docs[:-1]

    # ---------- imágenes ----------
    with open(REPO + "/revista/marca/moticias-logo-horizontal.svg", encoding="utf-8") as f: gr.append(("logo", f.read()))
    if DIA: gr.append(("cub", PORT))
    for n in R.ICONOS: gr.append(("ic-" + n.lower(), '<style>#g{width:24px!important;height:24px;padding:0;background:#fff;color:#0b1b3f}#g svg{width:24px;height:24px;display:block}</style>' + R.icono(n)))
    for nom, h in gr:
        with open("%s/%s.html" % (T, nom), "w", encoding="utf-8") as f: f.write('<meta charset="utf-8"><style>%s</style><div id="g">%s</div>' % (CSSG + ("svg{width:100%;height:auto;display:block}" if nom == "logo" else ""), h))
    js = 'const{chromium}=require("playwright");(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:400,height:900},deviceScaleFactor:4});for(const n of %s){await p.goto("file://%s/"+n+".html");await p.evaluate(()=>document.fonts.ready);await p.locator("#g").screenshot({path:"%s/"+n+".png"})}await b.close()})()' % (json.dumps([g[0] for g in gr]), T, T)
    subprocess.run(["node", "-e", js], check=True)
    for nom, _ in gr:
        if nom == "cub": continue
        b = io.BytesIO(); Image.open("%s/%s.png" % (T, nom)).convert("RGB").quantize(128).save(b, "PNG"); F["img/%s.png" % nom] = b.getvalue()
    if not DIA: subprocess.run(["pdftoppm", "-f", "1", "-l", "1", "-scale-to-x", "1600", "-scale-to-y", "-1", "-png", "-singlefile", R.SALIDA + "/%s-moticias-%s.pdf" % ("informe" if INF else "revista", que), T + "/cub"], check=True)
    for nom, w in (("portada", 1600), ("cubierta", 1240)):   # la de la biblioteca y la primera página, en ficheros distintos: algunos lectores quitan la repetida
        im = Image.open(T + "/cub.png").convert("RGB"); im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        b = io.BytesIO(); im.save(b, "JPEG", quality=88); F["img/%s.jpg" % nom] = b.getvalue()

    for n in ("titular", "rotulo"):   # las letras de la web, ya en un solo grosor: los Kindle no leen las variables
        with open(REPO + "/revista/fuentes/epub-%s.ttf" % n, "rb") as f: F["fuentes/%s.ttf" % n] = f.read()
    with open(REPO + "/revista/epub.css", "rb") as f: F["estilo.css"] = f.read()

    # ---------- paquete ----------
    tit = "%s · %s" % (R.numero_diario(num["ed"]), E(R.larga(d1))) if DIA else "MOTICIAS · " + E("Informe %s · %s" % (INF["nombre"], INF["fecha_mes"])) if INF else (R.semanal_cfg().get("titulo") or "MOTICIAS · Revista") + " · " + R.rotulo_semana(que); uid = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, R.WEB + "/epub/%s" % que))
    indice, ult = "", None   # el índice del aparato, con un apartado por medio
    for q in docs:
        g = (q.get("g") or {}).get("nombre")
        if g != ult: indice += ("</ol></li>" if ult else "") + ("<li><span>%s</span><ol>" % E(g) if g else ""); ult = g
        indice += '<li><a href="%s.xhtml">%s</a></li>' % (q["i"], E(q["t"]))
    if ult: indice += "</ol></li>"
    F["nav.xhtml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="es" xml:lang="es"><head><title>Índice</title></head><body><nav epub:type="toc" id="toc"><h1>Índice</h1><ol>%s</ol></nav><nav epub:type="landmarks" hidden="hidden"><ol><li><a epub:type="cover" href="portada.xhtml">Portada</a></li><li><a epub:type="toc" href="sumario.xhtml">Sumario</a></li></ol></nav></body></html>' % indice).encode()
    F["toc.ncx"] = ('<?xml version="1.0" encoding="UTF-8"?>\n<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="es"><head><meta name="dtb:uid" content="%s"/><meta name="dtb:depth" content="1"/><meta name="dtb:totalPageCount" content="0"/><meta name="dtb:maxPageNumber" content="0"/></head><docTitle><text>%s</text></docTitle><navMap>%s</navMap></ncx>' % (uid, E(tit), "".join('<navPoint id="n%d" playOrder="%d"><navLabel><text>%s</text></navLabel><content src="%s.xhtml"/></navPoint>' % (k, k, E(q["t"]), q["i"]) for k, q in enumerate(docs, 1)))).encode()
    F = {"img/portada.jpg": F.pop("img/portada.jpg"), **F}
    MT = {"xhtml": "application/xhtml+xml", "css": "text/css", "png": "image/png", "jpg": "image/jpeg", "ttf": "font/ttf", "ncx": "application/x-dtbncx+xml"}
    man = "".join('<item id="%s" href="%s" media-type="%s"%s/>' % ("cover-image" if k == "img/portada.jpg" else re.sub(r"\W", "-", k), k, MT[k.rsplit(".", 1)[1]], ' properties="nav"' if k == "nav.xhtml" else ' properties="cover-image"' if k.endswith("portada.jpg") else "") for k in F)
    opf = ('<?xml version="1.0" encoding="UTF-8"?>\n<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="es"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">%s</dc:identifier><dc:title>%s</dc:title><dc:language>es</dc:language><dc:creator>MOTICIAS</dc:creator><dc:publisher>Avionline S.L.</dc:publisher><dc:date>%s</dc:date><dc:rights>© %d Avionline S.L. y moticias.com</dc:rights><meta property="dcterms:modified">%s</meta><meta name="cover" content="cover-image"/>'
           '<meta property="schema:accessMode">textual</meta><meta property="schema:accessMode">visual</meta><meta property="schema:accessibilityFeature">alternativeText</meta><meta property="schema:accessibilityFeature">tableOfContents</meta><meta property="schema:accessibilityHazard">none</meta></metadata><manifest>%s</manifest><spine toc="toc-ncx">%s</spine><guide><reference type="text" title="Portada" href="portada.xhtml"/><reference type="toc" title="Sumario" href="sumario.xhtml"/></guide></package>') % (
        uid, E(tit), num["fecha"], d1.year, datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), man, "".join('<itemref idref="%s-xhtml"/>' % q["i"] for q in docs))
    sal = R.SALIDA + ("/diario-moticias-%s.epub" % que if DIA else "/%s-moticias-%s.epub" % ("informe" if INF else "revista", que))
    def paquete():
        with zipfile.ZipFile(sal, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", zipfile.ZIP_STORED)
            z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
            z.writestr("OEBPS/content.opf", opf)
            for k, c in F.items(): z.writestr("OEBPS/" + k, c)
        return os.path.getsize(sal)
    if paquete() > TOPE:   # demasiadas fotos para un correo: se encogen todas por igual
        for k in [k for k in F if re.match(r"img/(p\d+)\.jpg$", k)]:
            im = Image.open(io.BytesIO(F[k])); icc = im.info.get("icc_profile"); im.thumbnail((900, 900), Image.LANCZOS)
            b = io.BytesIO(); im.save(b, "JPEG", quality=74, **({"icc_profile": icc} if icc else {})); F[k] = b.getvalue()
        if paquete() > TOPE: os.remove(sal); sys.exit("El EPUB no cabe en un correo")
    print(sal, os.path.getsize(sal), len(docs), "capítulos")


if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    hacer(sys.argv[1])
