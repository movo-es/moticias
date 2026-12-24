"""Puerta de la agencia (api/agencia.py) y regla de tragedia, sin red y con la base imitada. python3 -I tests/test_agencia.py"""
import importlib.util, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sp = importlib.util.spec_from_file_location("agencia_api", os.path.join(ROOT, "api", "agencia.py"))
M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
import prensa_valor as PV
from tragedia import es_tragedia

B, REG, FALLA = {}, [], set()
def leer(tabla, **f):
    if tabla in FALLA: raise M.BD.ErrorBD("x")
    r = [dict(x) for x in B.get(tabla, [])]
    for k, v in f.items():
        if k in ("select", "order", "limit", "offset"): continue
        if v.startswith("eq."): r = [x for x in r if str(x.get(k)) == v[3:]]
        elif v.startswith("gte."): r = [x for x in r if x[k] >= v[4:]]
        elif v.startswith("lte."): r = [x for x in r if x[k] <= v[4:]]
        elif v == "is.null": r = [x for x in r if x.get(k) is None]
        elif v == "not.like.int-*": r = [x for x in r if not x[k].startswith("int-")]
        else: raise AssertionError(v)
    if f.get("order"):
        c, s = f["order"].split(",")[0].split("."); r.sort(key=lambda x: x[c], reverse=s == "desc")
    o = int(f.get("offset") or 0); return r[o:o + int(f.get("limit") or 1000)]
def insertar(tabla, x):
    if tabla in FALLA: raise M.BD.ErrorBD("x")
    if any(x.get("clave_repeticion") and y.get("clave_repeticion") == x["clave_repeticion"] for y in B.get(tabla, [])): raise M.BD.ErrorBD("duplicate key")
    x = dict({"id": "00000000-0000-0000-0000-%012d" % (len(B.get(tabla, [])) + 1), "archivada_at": None}, **x); B.setdefault(tabla, []).append(x); return [dict(x)]
def actualizar(tabla, f, c):
    x = [y for y in B[tabla] if y["id"] == f["id"][3:]][0]; x.update(c); return [dict(x)]
M.BD.leer, M.BD.insertar, M.BD.actualizar, M.BD.registrar = leer, insertar, actualizar, lambda *a, **k: REG.append(a)
PV.recuento = lambda *a, **k: {"individual": 40, "periodistas": 30, "redacciones": 10, "medios": 12, "nombres_medios": ["Medio Secreto"]}
LLAVE = "x" * 40
os.environ["MOXO_LLAVE"] = LLAVE
K = "0b9d3c1e-1111-4222-8333-%012d"
def pide(met, ruta, d=None, clave=None, q=None, cab=None):
    c = {"Authorization": "Bearer " + LLAVE} if cab is None else cab
    if clave is not None: c = dict(c, **{"Clave-Repeticion": K % clave})
    r = M.atender(met, ruta, q or {}, c, json.dumps(d).encode() if d is not None else b"")
    assert "Medio Secreto" not in json.dumps(r, ensure_ascii=False) and "via-libre" not in json.dumps(r)  # nunca un medio
    return r
NOTA = {"modo": "ensayo", "titulo": "Movenbus abre 40 rutas", "texto": "Movenbus abre el 15 de enero de 2027 cuarenta rutas. " * 8, "idioma": "es",
        "enlace": "https://movenbus.com", "hecho_con": "ia", "pieza": K % 9, "version": 2}
PAT = {"asunto": "Serie sobre viajes de grupo", "detalle": "Tres piezas patrocinadas en febrero sobre el autobús discrecional."}

SI = ["Se eleva a 69 el número de fallecidos en el accidente en Urda", "Tres muertos al chocar un autobús y un camión en Lugo",
      "Al menos 12 personas mueren al hundirse un ferri en Grecia", "Mueren dos maquinistas en un choque de trenes en Teruel",
      "Dos trabajadores fallecen en las obras del AVE", "Un accidente de autobús deja cinco muertos y 20 heridos",
      "La cifra de muertos en el descarrilamiento sube a 24", "El accidente ferroviario causa varios muertos",
      "Atentado en el metro de Bruselas", "Ataque terrorista en el aeropuerto de Estambul", "Un alud mata a cuatro esquiadores en un autobús",
      "Catástrofe aérea en Corea", "Se estrella un avión con 180 pasajeros a bordo", "Decenas de heridos al descarrilar un tren en Italia",
      "Dos personas muertas en un accidente de autocar", "Los fallecidos en el naufragio son ya 31", "Fallecen el piloto y dos pasajeros de un helicóptero"]
NO = ["Un carguero se hunde al noreste de Ibiza y deja un tripulante muerto", "Un tren arrolla a un camión en Aragón y fallece su conductora",
      "Fallece un trabajador en las obras de la Terminal Norte de Valencia", "Un mes de la tragedia de Urda", "Fallece Antonio Poveda, una voz imprescindible para la movilidad sostenible y el transporte público",
      "Fallece Francisco Larrea, un empresario emblemático y muy querido en el sector del autobús", "Eliance, crónica de una muerte anunicada",
      "Port de Barcelona aplaza su cóctel de Navidad al 22 de diciembre por el fallecimiento de Pasqual Maragall",
      "El Gobierno crea el Defensor de Víctimas de Accidentes de Transporte Colectivo", "Un desprendimiento causa el descarrilamiento de un tren de Captrain",
      "Descarrila un tren del metro de Madrid sin viajeros ni heridos", "MAN TGL: cinco estrellas Euro NCAP en seguridad urbana",
      "La CETM y la CEOE muestran su pesar por el trágico accidente ferroviario de Toledo", "Muere un hombre de 45 años atropellado por un tren",
      "Doce muertos en las carreteras este fin de semana", "Los muertos en carretera bajan un 12 % hasta noviembre", "1.145 fallecidos en 2025 en accidentes de tráfico",
      "Dos años del accidente que dejó 80 muertos", "El juez cita a los responsables del accidente con 69 muertos", "La reforma es un atentado contra el sector del taxi",
      "Homenaje a los 69 fallecidos de Urda", "Simulacro de atentado en el metro de Sevilla", "Un muerto y 20 heridos en un choque de autobuses",
      "Un muerto y dos heridos graves en Cádiz", "Un muerto tras chocar dos camiones en la A-4", "Fallece a los 87 años el fundador de dos navieras"]

def test_tragedia():
    assert [t for t in SI if not es_tragedia(t)] == [] and [t for t in NO if es_tragedia(t)] == []
def test_llave():
    for c in ({}, {"Authorization": "Bearer ñ"}, {"Authorization": LLAVE}): assert pide("GET", "sensores/titulares", cab=c)[0] == 401
    os.environ["MOXO_LLAVE"] = "corta"
    assert pide("GET", "sensores/titulares", cab={"Authorization": "Bearer corta"})[0] == 503
    # Pegada en Vercel con un salto de línea en medio y comillas: vale igual.
    os.environ["MOXO_LLAVE"] = " «" + LLAVE[:20] + "\n " + LLAVE[20:] + "»\n"
    assert pide("GET", "sensores/titulares", q={"desde": "2026-12-23T00:00:00Z"})[0] == 200
    assert pide("GET", "sensores/titulares", cab={"Authorization": "Bearer " + LLAVE[:-1] + "_"})[0] == 401
    os.environ["MOXO_LLAVE"] = LLAVE
def test_titulares():
    v = "2026-12-23T%02d:00:00+00:00"
    f = lambda i, t, g=False, m="via-libre", h=9: {"id": i, "titulo": t, "grande": g, "medio": m, "visto_at": v % h, "url": "https://via-libre.example/x"}
    B["sensores_titulares"] = [f(3, SI[0], h=11), f(1, "Los maquinistas desconvocan la huelga del día 23", True, h=8), f(2, "Feria del autobús"),
                               f(4, SI[1], True, "int-fuera"), f(5, "Adif nombra director", True, h=10), f(6, "Vieja huelga", True, h=1)] + [f(100 + i, "Nada %d" % i) for i in range(1500)]
    q = {"desde": "2026-12-23T07:00:00Z", "limite": "200"}
    st, r = pide("GET", "sensores/titulares", q=q); t = r["titulares"]
    assert st == 200 and [x["id"] for x in t] == ["1", "5", "3"] and [x["tragedia"] for x in t] == [False, False, True]
    assert [x["tipo"] for x in t] == ["huelga", "nombramiento", "accidente"] and all(x["url"] is None for x in t)
    assert len(pide("GET", "sensores/titulares", q=dict(q, limite="1"))[1]["titulares"]) == 1
    assert pide("GET", "sensores/titulares", q={"desde": "2026-12-23T07:00:00.123+00:00"})[0] == 200
    for malo in ({}, {"desde": "ayer"}, dict(q, limite="0"), dict(q, limite="501"), dict(q, limite="x")): assert pide("GET", "sensores/titulares", q=malo)[0] == 400
def test_huella():
    assert pide("GET", "emisores/movo/huella") == (200, {"semana": None, "preguntas": 0, "citas": 0})
    a = lambda r, m, e=None, c=False: {"ronda": r, "marcas": {"movo": {"mencion": m}}, "error": e, "cita_moticias": c}
    B["seo_llm"] = [a("2026-11-29", True), a("2026-12-06", True), a("2026-12-06", False, c=True), a("2026-12-06", True, "fallo"), a(M.datetime.date.today().isoformat(), True)]  # la de esta semana, a medias, no cuenta
    assert pide("GET", "emisores/movo/huella")[1] == {"semana": "2026-11-30", "preguntas": 2, "citas": 1}
    assert pide("GET", "emisores/moticias/huella")[1]["citas"] == 1
    assert pide("GET", "emisores/buq/huella")[1] == {"semana": None, "preguntas": 0, "citas": 0}
def test_repercusion():
    n = lambda i, web, e="publicada": {"id": i, "titulo": "Nota " + i, "nota": {"web": web, "organizacion": "X"}, "estado": e, "actualizado": "2026-12-01T00:00:00+00:00"}
    B["prensa_notas"] = [n("a", "https://www.movenbus.com/x"), n("b", "https://otra.es"), n("c", "movenbus.com", "recibida"), n("d", "")]
    c = lambda e, d: {"nota_id": "a", "estado": e, "dominio": d, "medio_texto": "Medio Secreto", "at": "2026-12-05T00:00:00+00:00"}
    B["prensa_coberturas"] = [c("verificado", "u.es"), c("verificado", "u.es"), c("verificado", "v.es"), c("rechazado", "w.es")]
    assert pide("GET", "emisores/movenbus/repercusion") == (200, {"notas": [{"id": "a", "titulo": "Nota a", "impactos": 3, "medios": 2, "actualizada_at": "2026-12-05T00:00:00+00:00"}]})
def test_emisores():
    assert pide("GET", "emisores/cliente-de-fuera/huella")[0] == 403 and pide("GET", "emisores/movo/otra")[0] == 404 and pide("GET", "x")[0] == 404
    assert pide("POST", "emisores/movo/huella", {}, 1)[0] == 405 and pide("GET", "emisores/movo/notas")[0] == 405
def test_notas():
    assert pide("POST", "emisores/movenbus/notas", NOTA)[0] == 400
    for d in ([], {}, dict(NOTA, modo="real"), dict(NOTA, titulo=""), dict(NOTA, titulo="x" * 201), dict(NOTA, texto="x" * 8001), dict(NOTA, hecho_con="robot"), dict(NOTA, version=0), dict(NOTA, pieza="1")):
        assert pide("POST", "emisores/movenbus/notas", d, 1)[0] == 400, d
    assert not B.get(M.NOTAS)
    st, r = pide("POST", "emisores/movenbus/notas", NOTA, 1)
    assert st == 201 and pide("POST", "emisores/movenbus/notas", NOTA, 1) == (200, r) and len(B[M.NOTAS]) == 1
    assert pide("POST", "emisores/movenbus/notas", dict(NOTA, version=3), 1)[0] == 409 and pide("POST", "emisores/movo/notas", NOTA, 1)[0] == 409
    f = B[M.NOTAS][0]; assert f["origen"] == "agencia" and f["organizacion"] == "Movenbus" and f["asesor"]["veredicto"]
    assert pide("POST", "emisores/buq/notas", {"modo": "ensayo", "titulo": "A", "texto": "B", "idioma": "de"}, 2)[0] == 201  # lo mínimo del contrato
def test_patrocinados():
    assert pide("POST", "emisores/buq/patrocinados", dict(PAT, asunto="x"), 5)[0] == 400
    FALLA.add("crm_pasos")
    assert pide("POST", "emisores/buq/patrocinados", PAT, 5)[0] == 503
    FALLA.clear()
    st, r = pide("POST", "emisores/buq/patrocinados", PAT, 5)  # la repetición termina lo que se quedó a medias
    assert st == 200 and len(B["crm_cuentas"]) == 1 and len(B["crm_pasos"]) == 1 and len(B["crm_actividades"]) == 1
    assert pide("POST", "emisores/buq/patrocinados", PAT, 5) == (200, r) and len(B["crm_pasos"]) == 1
    assert pide("POST", "emisores/buq/patrocinados", dict(PAT, asunto="Otro asunto"), 5)[0] == 409
    assert pide("POST", "emisores/buq/patrocinados", PAT, 6)[0] == 201 and len(B["crm_cuentas"]) == 1 and len(B["crm_pasos"]) == 2
def test_contrato():
    """Cada ruta y cada campo del contrato, en la puerta; sin biblioteca de YAML, el contrato se lee como texto."""
    y = open(os.path.join(ROOT, "docs", "prensa", "contratos", "moticias-agencia.v1.yaml"), encoding="utf-8").read()
    assert set(re.findall(r"^  /agencia/(\S+):$", y, re.M)) == {"sensores/titulares"} | {"emisores/{emisor}/" + x for x in ("huella", "repercusion", "notas", "patrocinados")}
    def campos(nombre): return set(re.findall(r"^        (\w+): \{", re.split(r"\n    \w", y.split("\n    %s:\n" % nombre)[1])[0], re.M))
    assert campos("Titular") == set(pide("GET", "sensores/titulares", q={"desde": "2026-12-23T07:00:00Z"})[1]["titulares"][0])
    assert campos("Huella") == set(pide("GET", "emisores/movo/huella")[1])
    assert campos("NotaConRepercusion") == set(pide("GET", "emisores/movenbus/repercusion")[1]["notas"][0])
    v = json.load(open(os.path.join(ROOT, "vercel.json"), encoding="utf-8"))
    assert {"source": "/api/v1/agencia/:ruta*", "destination": "/api/agencia?ruta=:ruta*"} in v["rewrites"] and "api/agencia.py" in v["functions"]
    assert len(M.V["agencia"]["tipos"]) == len(M.V["sensores"]["grandes"])
def test_nada_de_publicar():
    src = open(os.path.join(ROOT, "api", "agencia.py"), encoding="utf-8").read()
    assert not re.search(r"import .*(prensa_publicar|prensa_difusion|ghost)|prensa_envios|crm_personas", src)
def test_base_caida():
    FALLA.add("sensores_titulares"); assert pide("GET", "sensores/titulares", q={"desde": "2026-12-23T07:00:00Z"})[0] == 503; FALLA.clear()

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("bien", n)
