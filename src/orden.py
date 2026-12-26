"""El orden de MOTICIAS: tierra, mar y aire; en cada medio, personas y después logística; luego por modo y por grupo
(infraestructura, servicios, gestión y resto); a igualdad, lo más importante. Encargo de Rainer, 26-12-2026.

  from orden import clave, apartado, ordenar
  sorted(piezas, key=clave)      # o ordenar(piezas)
  apartado(pieza)                # {"medio": {"id", "nombre"}, "bloque": …, "modo": …, "grupo": …}
  python3 -I src/orden.py AAAA-MM-DD   # enseña cómo quedan las piezas de un día

Entrada: un dict con los campos de una pieza (medio, modos, submodo, temas, importancia, importancia_agente, title); puede faltar
cualquiera. Las listas y los nombres están en verticals/movilidad.json → taxonomia.orden. Sin red y sin importar nada del proyecto.
"""
import functools, json, os, re, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOQUES = {"personas": "Transporte de personas", "logistica": "Logística"}


@functools.lru_cache(maxsize=1)
def _regla():
    with open(os.path.join(RAIZ, "verticals", "movilidad.json"), encoding="utf-8") as f:
        t = json.load(f)["taxonomia"]
    o, modos = t["orden"], {m["id"]: m for m in t["modos_transporte"]}
    sitio = {}
    for m in o["medios"]:
        for b in BLOQUES:
            for i in m.get(b, []):
                sitio[i] = (m["id"], b)
    return {"medios": o["medios"], "modos": modos, "sitio": sitio, "grupos": o["grupos"], "corto": o["nombres"],
            "servicios": re.compile(o["servicios_en_el_titular"], re.I),
            "submodo": {s: m["id"] for m in t["modos_transporte"] for s in m.get("desde_submodo") or []}}


def _partes(a):
    r = _regla()
    medios = [m["id"] for m in r["medios"]]
    medio = a.get("medio") or a.get("modo")
    modos = [m for m in a.get("modos") or [] if m in r["sitio"]]
    logistica = a.get("modo") == "logistica" or str(a.get("submodo") or "").startswith("logistica")
    if medio not in medios:   # sin medio escrito, el de su primer modo
        medio = r["sitio"][modos[0]][0] if modos and a.get("medio") is None and a.get("modo") in (None, "logistica") else medios[-1]
    propios = [m for m in modos if r["sitio"][m][0] == medio]
    if logistica:   # lo que la redacción clasificó como logística va a logística, aunque su primer modo sea de personas o común
        propios = [m for m in propios if r["sitio"][m][1] == "logistica"]
        fila = next(m for m in r["medios"] if m["id"] == medio).get("logistica") or [None]
        modo = propios[0] if propios else fila[0]
    else:
        modo = propios[0] if propios else r["submodo"].get(a.get("submodo"))
    if modo not in r["sitio"] or r["sitio"][modo][0] != medio:
        modo = None
    bloque = r["sitio"][modo][1] if modo else ("logistica" if logistica else None)
    temas = set(a.get("temas") or [])
    ids = [g["id"] for g in r["grupos"]]
    if "infraestructuras" in temas:
        grupo = "infraestructura"
    elif "servicios" in temas or not temas & {"regulacion", "concesiones", "seguridad"} and r["servicios"].search(a.get("title") or ""):
        grupo = "servicios"
    else:
        grupo = next((g["id"] for g in r["grupos"] if temas & set(g["temas"])), ids[-1])
    return medio, bloque, modo, grupo


def clave(a):
    """Tupla para sorted(). Sin modo reconocible, al final de su medio; «varios», detrás de todos."""
    r = _regla()
    medio, bloque, modo, grupo = _partes(a)
    im = next(i for i, m in enumerate(r["medios"]) if m["id"] == medio)
    fila = r["medios"][im].get(bloque) or []
    g = next(i for i, x in enumerate(r["grupos"]) if x["id"] == grupo)
    temas = a.get("temas") or []
    interno = min([r["grupos"][g]["temas"].index(t) for t in temas if t in r["grupos"][g]["temas"]] or [99])
    imp = a.get("importancia") or a.get("importancia_agente") or 0
    return (im, list(BLOQUES).index(bloque) if bloque else len(BLOQUES), fila.index(modo) if modo else 99, g, interno, -imp, str(a.get("id") or ""))


def apartado(a):
    """Dónde va, con el nombre que se lee. `modo` y `bloque` son None si no se reconocen o si es común a todos los medios."""
    r = _regla()
    medio, bloque, modo, grupo = _partes(a)
    return {"medio": {"id": medio, "nombre": next(m["nombre"] for m in r["medios"] if m["id"] == medio)},
            "bloque": {"id": bloque, "nombre": BLOQUES[bloque]} if bloque else None,
            "modo": {"id": modo, "nombre": r["modos"][modo]["nombre"], "corto": r["corto"].get(modo, r["modos"][modo]["nombre"])} if modo else None,
            "grupo": {"id": grupo, "nombre": next(g["nombre"] for g in r["grupos"] if g["id"] == grupo)}}


def ordenar(piezas):
    return sorted(piezas, key=clave)


if __name__ == "__main__":
    import glob
    ps = []
    for f in glob.glob(os.path.join(RAIZ, "data", "articles", "*.json")):
        with open(f, encoding="utf-8") as g:
            a = json.load(g)
        if a.get("date") == sys.argv[1] and a.get("status") == "publicado":
            ps.append(a)
    for a in ordenar(ps):
        x = apartado(a)
        print(" · ".join([x["medio"]["nombre"], (x["modo"] or {}).get("nombre", "—"), x["grupo"]["nombre"], str(-clave(a)[5]), a["title"][:80]]))
