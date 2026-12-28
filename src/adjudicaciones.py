#!/usr/bin/env python3
"""Adjudicaciones valoradas (encargo de Rainer, 28-12-2026, cambio adjudicaciones-valoradas).

Cada adjudicación o recurso resuelto tiene dos partes, y viven en sitios distintos a propósito:

  · La NOTICIA es pública: órgano, objeto, resultado, adjudicatario e importe, tal como salen en el documento oficial que se enlaza.
    Un JSON por caso en data/adjudicaciones/. El repositorio es público: aquí solo va lo que ya es público.
  · La VALORACIÓN («Qué enseña este concurso») es de la suscripción: qué funcionó, qué errores hubo y qué habría sido mejor hacer.
    Sin nombres de empresas ni de personas. Va en la base privada (iq_valoraciones) y solo sale con sesión por api/iq.py.

Nada sale sin la segunda comprobación con otro modelo (docs/doble-comprobacion.md). Ninguna IA calcula una cifra: las cifras son las del
documento oficial. Nace apagado: `verticals/movilidad.json → adjudicaciones.activa` y `adjudicaciones.valoracion`.

  python3 -I src/adjudicaciones.py validar                         # revisa data/adjudicaciones/ entero
  python3 -I src/adjudicaciones.py listar                          # qué hay, lo más nuevo primero
  python3 -I src/adjudicaciones.py valorar work/valoraciones.json  # comprueba las valoraciones y las guarda en la base privada
  python3 -I src/adjudicaciones.py exportar work/valoraciones.json # casos para la biblioteca de Conocimiento, en work/adjudicaciones/
"""
import datetime
import glob
import json
import os
import re
import sys
import unicodedata
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA = os.path.join(ROOT, "data", "adjudicaciones")
TABLA = "iq_valoraciones"
CLASES = {"adjudicacion": "Adjudicación", "recurso": "Recurso resuelto", "sentencia": "Sentencia", "desierto": "Concurso desierto"}
MEDIOS = ("tierra", "mar", "aire", "varios")
TIPOS_ERROR = ("formal", "funcional", "tecnico")
USOS = ("recomendar", "valorar", "preparar", "impugnar")
ID = re.compile(r"^[a-z0-9][a-z0-9-]{2,119}$")
FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# Formas societarias: en una valoración delatan que se está nombrando a una empresa.
SOCIEDAD = re.compile(r"\b(S\.\s?A\.(\s?U\.)?|S\.\s?L\.(\s?U\.)?|S\.\s?COOP\.?|SAU|SLU|S\.\s?A\.\s?L\.)(?=[\s,.;)]|$)")


def vertical():
    with open(os.path.join(ROOT, "verticals", "movilidad.json"), encoding="utf-8") as f:
        return json.load(f)


def config(v=None):
    return (v or vertical())["adjudicaciones"]


def activa(c=None):
    """La página pública. Solo `true` enciende: cualquier otra cosa es apagado."""
    return (c or config()).get("activa") is True


def con_valoracion(c=None):
    """La valoración del suscriptor. Necesita además que la página esté encendida: sin noticia no hay nada que valorar."""
    c = c or config()
    return c.get("activa") is True and c.get("valoracion") is True


def plano(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return re.sub(r"\s+", " ", "".join(ch for ch in s if unicodedata.category(ch) != "Mn")).strip()


def oficial(url, c):
    try:
        u = urllib.parse.urlparse(url or "")
    except ValueError:
        return False
    casa = (u.hostname or "").lower()
    return u.scheme == "https" and any(casa == d or casa.endswith("." + d) for d in c["dominios_oficiales"])


def _fecha(s):
    if not isinstance(s, str) or not FECHA.match(s):
        return None
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        return None


def validar(caso, c=None, hoy=None):
    """Lista de fallos de la parte pública de un caso; vacía si puede salir. Sin fuente oficial leída y comprobada dos veces, no sale."""
    c, hoy, f = c or config(), hoy or datetime.date.today(), []
    if not isinstance(caso, dict):
        return ["no es un objeto"]
    if not ID.match(str(caso.get("id") or "")):
        f.append("id: minúsculas, cifras y guiones")
    if caso.get("clase") not in CLASES:
        f.append("clase: una de %s" % ", ".join(CLASES))
    if caso.get("medio") not in MEDIOS:
        f.append("medio: uno de %s" % ", ".join(MEDIOS))
    for k, n in (("titulo", 12), ("organo", 3), ("objeto", 12), ("resultado", 12), ("territorio", 3)):
        if len(str(caso.get(k) or "").strip()) < n:
            f.append("falta %s" % k)
    d = _fecha(caso.get("fecha"))
    if not d or d > hoy:
        f.append("fecha: la del documento oficial, AAAA-MM-DD, nunca futura")
    fu = caso.get("fuente") or {}
    if not oficial(fu.get("url"), c):
        f.append("fuente.url: https y de un dominio oficial de la lista")
    if not str(fu.get("nombre") or "").strip():
        f.append("falta fuente.nombre")
    if not _fecha(fu.get("leida")):
        f.append("fuente.leida: el día en que se abrió la fuente")
    co = caso.get("comprobado") or {}
    if co.get("resultado") != "conforme" or not _fecha(co.get("dia")) or not str(co.get("por") or "").strip():
        f.append("comprobado: falta la segunda comprobación conforme, con su día y quién la hizo")
    if caso.get("importe") is not None and (isinstance(caso["importe"], bool) or not isinstance(caso["importe"], (int, float)) or caso["importe"] <= 0):
        f.append("importe: el del documento oficial, en euros, o nada")
    if caso.get("ofertas") is not None and (isinstance(caso["ofertas"], bool) or not isinstance(caso["ofertas"], int) or caso["ofertas"] < 0):
        f.append("ofertas: cuántas se presentaron, o nada")
    if caso.get("clase") == "adjudicacion" and not str(caso.get("adjudicatario") or "").strip():
        f.append("adjudicatario: el que dice el anuncio oficial")
    r = caso.get("resumen")
    if not isinstance(r, list) or not r or any(not isinstance(p, str) or len(p.strip()) < 20 for p in r):
        f.append("resumen: de uno a cuatro párrafos")
    elif len(r) > 4:
        f.append("resumen: como mucho cuatro párrafos")
    if caso.get("estado", "publicado") not in ("publicado", "retirado"):
        f.append("estado: publicado o retirado (nada se borra)")
    if "valoracion" in caso or "errores" in caso or "lecciones" in caso:
        f.append("la valoración no va en el repositorio, que es público: va en la base privada")
    return f


def leer(carpeta=None):
    """Todos los casos, lo más nuevo primero. Un fichero roto no tumba la lista: se dice y se salta."""
    casos, rotos = [], []
    for ruta in sorted(glob.glob(os.path.join(carpeta or CARPETA, "*.json"))):
        try:
            with open(ruta, encoding="utf-8") as fh:
                casos.append(json.load(fh))
        except (ValueError, OSError) as e:
            rotos.append((os.path.basename(ruta), str(e)))
    casos.sort(key=lambda k: (str(k.get("fecha")), str(k.get("id"))), reverse=True)
    return casos, rotos


def publicables(casos=None, c=None, hoy=None):
    """Los que pueden salir: válidos y no retirados."""
    c = c or config()
    if casos is None:
        casos, _ = leer()
    return [k for k in casos if k.get("estado", "publicado") == "publicado" and not validar(k, c, hoy)]


# ---------------------------------------------------------------- la valoración (privada)
def _frases(x, minimo=0, maximo=6):
    return isinstance(x, list) and minimo <= len(x) <= maximo and all(isinstance(s, str) and 20 <= len(s.strip()) <= 600 for s in x)


def _textos(v):
    yield from v.get("ensena") or []
    yield from v.get("mejor") or []
    for e in v.get("errores") or []:
        if isinstance(e, dict):
            yield e.get("que") or ""
    yield from (v.get("lecciones") or {}).values()


def validar_valoracion(v, caso, c=None):
    """Lista de fallos de «Qué enseña este concurso». Lo que más importa: no señala a nadie."""
    f = []
    if not isinstance(v, dict):
        return ["no es un objeto"]
    if not _frases(v.get("ensena"), 1, 5):
        f.append("ensena: de una a cinco frases")
    if not _frases(v.get("mejor"), 0, 5):
        f.append("mejor: hasta cinco frases con lo que se podría haber hecho mejor")
    errores = v.get("errores") or []
    if not isinstance(errores, list) or any(not isinstance(e, dict) or e.get("tipo") not in TIPOS_ERROR or not 20 <= len(str(e.get("que") or "").strip()) <= 600 for e in errores):
        f.append("errores: cada uno con tipo (%s) y qué pasó" % ", ".join(TIPOS_ERROR))
    lec = v.get("lecciones") or {}
    if not isinstance(lec, dict) or not lec or any(k not in USOS or not isinstance(t, str) or len(t.strip()) < 20 for k, t in lec.items()):
        f.append("lecciones: al menos una de %s" % ", ".join(USOS))
    if f:
        return f
    nombres = [plano(caso.get("adjudicatario"))] + [plano(n) for n in caso.get("no_nombrar") or []]
    for t in _textos(v):
        if SOCIEDAD.search(t):
            f.append("nombra a una empresa (forma societaria): «%s»" % t[:70])
        elif any(n and len(n) > 3 and n in plano(t) for n in nombres):
            f.append("nombra a una empresa del concurso: «%s»" % t[:70])
        elif re.search(r"\d\s?€|\beuros\b", t):
            f.append("lleva un importe: las cifras van en la noticia, con su fuente: «%s»" % t[:70])
    return f


def guardar_valoracion(caso, v, bd=None, c=None, hoy=None):
    """Guarda la valoración de un caso publicable. Devuelve la lista de fallos; vacía si se guardó."""
    f = validar(caso, c, hoy) or validar_valoracion(v, caso, c)
    if f:
        return f
    if bd is None:
        import bd as BD
        bd = BD
    bd.upsert(TABLA, [{"caso": caso["id"], "cuerpo": {k: v[k] for k in ("ensena", "errores", "mejor", "lecciones") if v.get(k)},
                       "revisado_at": datetime.datetime.now(datetime.timezone.utc).isoformat()}], conflicto="caso")
    return []


def valoraciones(bd=None):
    if bd is None:
        import bd as BD
        bd = BD
    return {r["caso"]: r["cuerpo"] for r in bd.leer(TABLA, select="caso,cuerpo")}


PUBLICO = ("id", "clase", "fecha", "titulo", "organo", "territorio", "medio", "modo", "objeto", "resultado", "adjudicatario", "importe", "importe_nota", "ofertas", "resumen", "noticia")


def ficha(caso):
    """Lo que se enseña de un caso, en la web y en la zona de suscriptores. Nada interno."""
    d = {k: caso[k] for k in PUBLICO if caso.get(k) not in (None, "", [])}
    d["clase_nombre"] = CLASES[caso["clase"]]
    d["fuente"] = {"url": caso["fuente"]["url"], "nombre": caso["fuente"]["nombre"], "leida": caso["fuente"]["leida"]}
    return d


def para_suscriptor(c=None, bd=None, casos=None, hoy=None, tope=60):
    """Lo que recibe la zona de suscriptores: None si está apagado. La valoración solo viaja con su interruptor encendido."""
    c = c or config()
    if not activa(c):
        return None
    lista = [ficha(k) for k in publicables(casos, c, hoy)[:tope]]
    r = {"casos": lista, "valoracion": con_valoracion(c)}
    if r["valoracion"]:
        vs = valoraciones(bd)
        for k in lista:
            if k["id"] in vs:
                k["valoracion"] = vs[k["id"]]
        r["aviso_pago"], r["aviso_legal"] = c["aviso_pago"], c["aviso_legal"]
    return r


# ---------------------------------------------------------------- hacia la biblioteca de Conocimiento
def para_biblioteca(caso, v):
    """El caso en el formato de `16-ofertas/casos.json` de movo-es/conocimiento. Sin adjudicatario: la biblioteca no guarda nombres."""
    return {"id": "MOTICIAS " + caso["id"], "fecha": caso["fecha"], "tribunal": caso.get("tribunal") or "—", "contratante": caso["organo"], "territorio": caso["territorio"],
            "modo": caso.get("modo") or caso["medio"], "contrato": caso.get("contrato") or "servicios", "fase": caso["clase"], "resultado": caso["resultado"],
            "valor": caso.get("importe"), "mercado": True, "paso": " ".join(caso["resumen"][:2]),
            "errores": [{"tipo": e["tipo"], "de": e.get("de") or "licitador", "que": e["que"]} for e in v.get("errores") or []],
            "lecciones": dict(v["lecciones"]),
            "fuente": {"url": caso["fuente"]["url"], "tipo": "oficial", "leida": caso["fuente"]["leida"]},
            "nota": "Propuesto por MOTICIAS (adjudicaciones valoradas); comprobado por segunda vez el %s." % caso["comprobado"]["dia"]}


def exportar(vs, casos=None, c=None, hoy=None):
    """Casos listos para proponer a Conocimiento y los que se quedan fuera, con su motivo."""
    van, fuera = [], []
    for k in publicables(casos, c, hoy):
        v = vs.get(k["id"])
        if not v:
            fuera.append((k["id"], "sin valoración"))
            continue
        f = validar_valoracion(v, k, c)
        if f:
            fuera.append((k["id"], "; ".join(f)))
        else:
            van.append(para_biblioteca(k, v))
    return van, fuera


def main():
    orden = sys.argv[1] if len(sys.argv) > 1 else "validar"
    casos, rotos = leer()
    c, mal = config(), 0
    for nombre, e in rotos:
        print("ROTO:", nombre, "·", e)
    if orden in ("validar", "listar"):
        for k in casos:
            f = validar(k, c)
            mal += bool(f)
            if orden == "listar" or f:
                print(" · ".join([str(k.get("fecha")), CLASES.get(k.get("clase"), "?"), str(k.get("titulo"))[:90], str(k.get("organo"))[:40], "MAL: " + "; ".join(f) if f else k.get("estado", "publicado")]))
        print("%d casos, %d con fallos, %d ficheros rotos · página %s · valoración %s" % (len(casos), mal, len(rotos), "encendida" if activa(c) else "apagada", "encendida" if con_valoracion(c) else "apagada"))
        return 1 if mal or rotos else 0
    if orden in ("valorar", "exportar") and len(sys.argv) > 2:
        with open(sys.argv[2], encoding="utf-8") as fh:
            vs = json.load(fh)
        por_id = {k["id"]: k for k in casos}
        if orden == "valorar":
            for cid, v in vs.items():
                f = guardar_valoracion(por_id[cid], v, c=c) if cid in por_id else ["no hay caso con ese id en data/adjudicaciones/"]
                mal += bool(f)
                print(cid, "·", "MAL: " + "; ".join(f) if f else "guardada")
            return 1 if mal else 0
        van, fuera = exportar(vs, casos, c)
        ruta = os.path.join(ROOT, "work", "adjudicaciones", "para-conocimiento.json")
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as fh:
            json.dump({"casos": van}, fh, ensure_ascii=False, indent=1)
        for cid, motivo in fuera:
            print("FUERA:", cid, "·", motivo)
        print("%d casos →" % len(van), ruta)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
