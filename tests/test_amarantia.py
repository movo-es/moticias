"""Puerta de Amarantia (api/amarantia.py), sin red y con la base imitada. python3 -I tests/test_amarantia.py"""
import copy, importlib.util, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sp = importlib.util.spec_from_file_location("amarantia_api", os.path.join(ROOT, "api", "amarantia.py"))
M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)

FILAS, TOCADAS = [], set()
def leer(tabla, **f):
    TOCADAS.add(tabla)
    c = {k: v[3:] for k, v in f.items() if isinstance(v, str) and v.startswith("eq.")}
    return [dict(x) for x in FILAS if all(str(x.get(k)) == v for k, v in c.items())]
def insertar(tabla, x):
    TOCADAS.add(tabla)
    if any(y["clave_repeticion"] == x["clave_repeticion"] for y in FILAS):
        raise M.BD.ErrorBD("duplicate key")
    FILAS.append(dict(x, estado="registrada", motivo=None, recibido_at="2026-12-22T01:00:00+00:00")); return [dict(FILAS[-1])]
def actualizar(tabla, f, c):
    TOCADAS.add(tabla)
    x = [y for y in FILAS if y["id"] == f["id"][3:]][0]; x.update(c); return [dict(x)]
M.BD.leer, M.BD.insertar, M.BD.actualizar, M.BD.registrar = leer, insertar, actualizar, lambda *a, **k: None
import prensa_valor as PV
PV.recuento = lambda *a, **k: {"individual": 40, "periodistas": 30, "redacciones": 10, "medios": 12, "nombres_medios": ["Medio Secreto"]}
LLAVE = "x" * 40
os.environ["AMARANTIA_LLAVE"] = LLAVE
CAB = {"Authorization": "Bearer " + LLAVE, "Clave-Repeticion": "nota-00000001"}
NOTA = {"referencia_amarantia": "abc-1", "modo": "ensayo", "emisor": {"organizacion": "Puerto Ficticio", "web": "https://ejemplo.invalid", "ficticio": True},
        "nota": {"titulo": "El Puerto Ficticio abre una terminal de 12.000 metros cuadrados el 15 de enero de 2027",
                 "cuerpo": "El Puerto Ficticio abre el 15 de enero de 2027 una terminal de viajeros de 12.000 metros cuadrados. " * 5,
                 "contacto_prensa": "Persona Inventada, 600000000"}, "objetivo": "noticia", "alcance_solicitado": "difusion"}
def pide(met, ruta, d=None, cab=CAB):
    return M.atender(met, ruta, cab, json.dumps(d).encode() if d is not None else b"")

def test_llave():
    assert pide("POST", "pedidos", NOTA, {})[0] == 401
    assert pide("POST", "pedidos", NOTA, dict(CAB, Authorization="Bearer ñ"))[0] == 401
    os.environ["AMARANTIA_LLAVE"] = ""
    assert pide("POST", "pedidos", NOTA, dict(CAB, Authorization="Bearer "))[0] == 503
    os.environ["AMARANTIA_LLAVE"] = LLAVE
    assert not FILAS
def test_real_cerrado():
    assert pide("POST", "pedidos", dict(NOTA, modo="real"))[0] == 403 and not FILAS
def test_cuerpos_malos():
    for d in (None, [], "x", {}, dict(NOTA, modo="otro"), dict(NOTA, emisor=3), dict(NOTA, alcance_solicitado="todo"), dict(NOTA, nota={"titulo": "Corta", "cuerpo": "x"})):
        assert pide("POST", "pedidos", d)[0] == 400, d
    assert pide("POST", "pedidos", NOTA, {"Authorization": CAB["Authorization"]})[0] == 400 and not FILAS
def test_ensayo_y_repeticion():
    st, p = pide("POST", "pedidos", NOTA)
    assert st == 202 and p["modo"] == "ensayo" and p["url_publicada"] is None and p["difusion"]["destinatarios"] == 0
    assert p["recomendacion"]["destinatarios_posibles"] == {"periodistas": 30, "redacciones": 10}
    assert all(a["frase"] and a["problema"] for a in p["asesor"]["avisos"])
    t = json.dumps(p, ensure_ascii=False)
    assert "Medio Secreto" not in t and "€" not in t and "Persona Inventada" not in t + json.dumps(FILAS, ensure_ascii=False)
    assert pide("POST", "pedidos", NOTA) == (st, p) and len(FILAS) == 1
    otra = copy.deepcopy(NOTA); otra["nota"]["titulo"] = "Otro titular distinto"
    assert pide("POST", "pedidos", otra)[0] == 409 and len(FILAS) == 1
    assert pide("GET", "pedidos/" + p["id"]) == (200, p)
    inf = pide("GET", "pedidos/%s/informe" % p["id"])[1]
    assert inf["impactos"] == [] and inf["pedido_id"] == p["id"]
def test_retirar():
    pid = FILAS[0]["id"]
    assert pide("POST", "pedidos/%s/retirar" % pid, {})[0] == 400
    st, p = pide("POST", "pedidos/%s/retirar" % pid, {"motivo": "prueba"})
    assert st == 200 and p["estado"] == "retirada"
    assert pide("POST", "pedidos/%s/retirar" % pid, {"motivo": "otra vez"})[1]["motivo"] == "prueba"
    assert pide("GET", "pedidos/pe-" + "0" * 24)[0] == 404 and pide("GET", "otra")[0] == 404 and pide("GET", "pedidos")[0] == 405
def test_nada_de_publicar():
    assert TOCADAS == {"prensa_pedidos_ensayo"}
    src = open(os.path.join(ROOT, "api", "amarantia.py"), encoding="utf-8").read()
    assert not re.search(r"import .*(prensa_publicar|prensa_difusion|prensa as|ghost)|prensa_envios|crm_", src)
def test_base_caida():
    def cae(*a, **k): raise M.BD.ErrorBD("x")
    M.BD.leer = cae
    assert pide("GET", "pedidos/pe-" + "0" * 24)[0] == 503
    M.BD.leer = leer

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("bien", n)
