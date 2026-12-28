#!/usr/bin/env python3
"""Doble comprobación antes de publicar (petición de Rainer, 28-12-2026, cambio `doble-comprobacion`).

Lo escribe un modelo (Opus) y lo comprueba otro (Fable), que abre las fuentes por su cuenta buscando el error.
Este guion no llama a ninguna IA: dice qué piezas pasan, valida el resultado y lo resume para el aviso.

  python3 -I src/comprobado.py lista [--fecha AAAA-MM-DD] [--dir data/articles] [--lead <id>] [--solo id,id] [--todas]
  python3 -I src/comprobado.py validar [--fecha AAAA-MM-DD] [--dir data/articles] [--solo id,id]
  python3 -I src/comprobado.py resumen [--fecha AAAA-MM-DD]

El resultado, uno por día, en data/comprobado/AAAA-MM-DD.json. Lo leen también la revista y Conocimiento.
"""
import argparse, datetime, glob, json, os, re, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTADOS = ("conforme", "no coincide", "sin comprobar")
DECISIONES = ("publicada", "corregida", "retenida")
SECCIONES = ("licitaciones", "regulacion")
TIPOS = ("licitacion", "norma", "norma europea", "gran noticia")
MINIMA = 4  # importancia desde la que una noticia es «gran noticia»


def hoy():
    from zoneinfo import ZoneInfo
    return datetime.datetime.now(ZoneInfo("Europe/Madrid")).strftime("%Y-%m-%d")


def importancia(a):
    v = a.get("importancia") or a.get("importancia_agente")
    if v:
        return int(v)
    return 5 if a.get("motivo_importante") else {"ALTA": 4, "MEDIA": 3, "BAJA": 2}.get(str(a.get("relevance") or "").upper(), 3)


def le_toca(a, lead=None):
    """Licitaciones, leyes y regulación (también europea), grandes noticias y la apertura. La opinión, no."""
    if a.get("kind") == "opinion" or a.get("status") == "retirada":
        return False
    return a.get("id") == lead or a.get("section") in SECCIONES or importancia(a) >= MINIMA


def piezas(fecha, carpeta):
    r = []
    for f in sorted(glob.glob(os.path.join(carpeta, "*.json"))):
        with open(f, encoding="utf-8") as h:
            a = json.load(h)
        if isinstance(a, dict) and a.get("date") == fecha:
            r.append(a)
    return r


def ruta(fecha):
    return os.path.join(RAIZ, "data", "comprobado", fecha + ".json")


def lee(fecha):
    try:
        with open(ruta(fecha), encoding="utf-8") as h:
            return json.load(h)
    except FileNotFoundError:
        return {"fecha": fecha, "piezas": []}


def lista(arts, hecho, lead=None):
    """Las que faltan, la apertura primero y después por importancia. Una pieza revisada después se vuelve a mirar."""
    ya = {p.get("id"): p.get("consultado") or "" for p in hecho.get("piezas", [])}
    faltan = [a for a in arts if le_toca(a, lead) and (a["id"] not in ya or str(a.get("revised_at") or "")[:10] > ya[a["id"]][:10])]
    return sorted(faltan, key=lambda a: (a["id"] != lead, -importancia(a), a["id"]))


def fallos(doc, fecha=None):
    e = []
    if fecha and doc.get("fecha") != fecha:
        e.append("la fecha del documento no es %s" % fecha)
    vistos = set()
    for p in doc.get("piezas", []):
        i = p.get("id") or "(sin id)"
        if i in vistos:
            e.append("%s: repetida" % i)
        vistos.add(i)
        for c in ("id", "titular", "consultado", "modelo"):
            if not p.get(c):
                e.append("%s: falta «%s»" % (i, c))
        if p.get("tipo") not in TIPOS:
            e.append("%s: tipo «%s» no vale (%s)" % (i, p.get("tipo"), ", ".join(TIPOS)))
        if p.get("resultado") not in RESULTADOS:
            e.append("%s: resultado «%s» no vale (%s)" % (i, p.get("resultado"), ", ".join(RESULTADOS)))
        if p.get("decision") not in DECISIONES:
            e.append("%s: decisión «%s» no vale (%s)" % (i, p.get("decision"), ", ".join(DECISIONES)))
        datos = p.get("datos") or []
        for d in datos:
            if not d.get("dato") or d.get("resultado") not in RESULTADOS:
                e.append("%s: un dato sin texto o sin resultado" % i)
            elif d["resultado"] == "conforme" and not str(d.get("fuente") or "").startswith("https://") and not str(d.get("fuente") or "").startswith("http://"):
                e.append("%s: «%s» conforme sin enlace a su fuente" % (i, d["dato"][:60]))
        if p.get("resultado") == "conforme" and (not any(d.get("resultado") == "conforme" for d in datos) or any(d.get("resultado") == "no coincide" for d in datos)):
            e.append("%s: conforme con un dato que no coincide, o sin ningún dato conforme" % i)
        if p.get("resultado") == "no coincide" and p.get("decision") == "publicada":
            e.append("%s: no coincide y se publica igual" % i)
        if p.get("resultado") != "conforme" and not p.get("motivo"):
            e.append("%s: falta el motivo" % i)
    if re.search(r"[\w.+-]+@[\w-]+\.\w", json.dumps(doc, ensure_ascii=False)):
        e.append("hay una dirección de correo: aquí no van datos de personas")
    return e


def resumen(doc):
    ps = doc.get("piezas", [])
    if not ps:
        return "Doble comprobación: sin hacer"
    n = {r: [p for p in ps if p.get("resultado") == r] for r in RESULTADOS}
    t = "Doble comprobación: %d %s, %d %s" % (len(ps), "pieza" if len(ps) == 1 else "piezas", len(n["conforme"]), "conforme" if len(n["conforme"]) == 1 else "conformes")
    corregidas = [p for p in ps if p.get("decision") == "corregida"]
    if corregidas:
        t += ", %d %s" % (len(corregidas), "corregida" if len(corregidas) == 1 else "corregidas")
    for r in ("no coincide", "sin comprobar"):
        for p in n[r]:
            t += "; %s: «%s» (%s; %s)" % (r, p.get("titular"), p.get("motivo"), p.get("decision"))
    return t


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("orden", choices=("lista", "validar", "resumen"))
    ap.add_argument("--fecha", default=None)
    ap.add_argument("--dir", default=os.path.join(RAIZ, "data", "articles"), help="dónde están los borradores")
    ap.add_argument("--lead", help="id de la apertura")
    ap.add_argument("--solo", help="solo estas piezas, separadas por comas (redacción horaria)")
    ap.add_argument("--todas", action="store_true", help="también las ya comprobadas")
    a = ap.parse_args(argv)
    fecha = a.fecha or hoy()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha):
        ap.error("la fecha va como AAAA-MM-DD")
    doc = lee(fecha)
    if a.orden == "resumen":
        print(resumen(doc))
        return 0
    faltan = lista(piezas(fecha, a.dir), {} if a.todas else doc, a.lead)
    if a.solo:
        faltan = [p for p in faltan if p["id"] in a.solo.split(",")]
    if a.orden == "lista":
        for p in faltan:
            print("%s\t%d\t%s\t%s" % (p["id"], importancia(p), p.get("section"), p.get("title")))
        return 0
    e = fallos(doc, fecha)
    for x in e:
        print("FALLO " + x)
    for p in faltan:
        print("FALTA %s" % p["id"])
    if not e and not faltan:
        print("Todo en orden: %d comprobadas" % len(doc["piezas"]))
    return 1 if e or faltan else 0


if __name__ == "__main__":
    sys.exit(main())
