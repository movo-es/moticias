"""Buscador de www.moticias.com (cambio lupa-en-la-cabecera, 28-12-2026): app/public/sitio/buscador.js cumple los escenarios de
openspec/specs/buscador-web/spec.md con un índice pequeño y fijo, y no se separa de src/buscador.py. Necesita Node; sin red.
python3 -I tests/test_buscador_web.py"""
import json, pathlib, re, subprocess, sys
RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
import buscador  # noqa: E402

T = lambda i, n, alias, v=(): {"id": i, "nombre": n, "tipo": "ccaa", "alias": alias, "vecinos": list(v)}
P = lambda i, t, r, tr, d="2026-11-06": {"id": i, "t": t, "s": "", "r": r, "k": "", "d": d, "tr": tr, "x": buscador.plano(t + " " + r), "url": "https://www.moticias.com/%s/" % i}
IX = {"taxonomia": {"territorios": [T("asturias", "Asturias", ["asturias", "gijón"], ["cantabria"]), T("cantabria", "Cantabria", ["cantabria"], ["asturias"]),
                                    T("pais-vasco", "País Vasco", ["país vasco", "euskadi"]), T("melilla", "Melilla", ["melilla"])]},
      "sinonimos": [["caducadas", "vencidas", "prórroga", "prolongación tácita"], ["concesiones", "contratos"]],
      "piezas": [P("cantabria", "Cantabria reordena sus concesiones vencidas", "Autobús interurbano", ["cantabria"]),
                 P("tacita", "Un contrato en prolongación tácita", "", ["pais-vasco"]),
                 P("gijon", "El Musel recibe un crucero", "Puerto", ["asturias"]),
                 P("aeropuerto", "El aeropuerto crece", "Pasajeros", ["pais-vasco"]),
                 P("monbus", "Monbus suma autobuses", "", []),
                 P("tren1", "Huelga de tren en enero", "", []), P("tren2", "Otra huelga de tren", "", []), P("tren3", "Tercera huelga en el tren", "", []),
                 P("solo-tren", "El tren llega a tiempo", "", [], "2026-12-28")]}
Q = ["concesiones caducadas", "concesiones caducadas Asturias", "autobús país vasco", "aerpuerto", "movenbus", "xyzzyq", "las noticias", "huelga de tren", "crucero melilla",
     "constructor", "Asturias", "<b>"]
js = "const b=require(process.argv[1]).crear(JSON.parse(process.argv[2]));console.log(JSON.stringify(JSON.parse(process.argv[3]).map(q=>b.buscar(q,'2026-12-28'))))"
sal = subprocess.run(["node", "-e", js, str(RAIZ / "app/public/sitio/buscador.js"), json.dumps(IX), json.dumps(Q)], capture_output=True, text=True, check=True)
R = dict(zip(Q, json.loads(sal.stdout)))
ids = lambda q: [r["p"]["id"] for r in R[q]["resultados"]]

assert ids("concesiones caducadas")[0] == "cantabria" and "tacita" in ids("concesiones caducadas"), "sinónimos, también de varias palabras"
a = R["concesiones caducadas Asturias"]
assert a["territorio"] == "asturias" and a["aviso"] == "Nada de Asturias; sí de Cantabria (vecina)." and a["pedir"] and ids("concesiones caducadas Asturias") == ["cantabria"], a
assert R["autobús país vasco"]["terminos"] == ["autobus"] and R["autobús país vasco"]["territorio"] == "pais-vasco", "un lugar de dos palabras también es filtro"
assert R["aerpuerto"]["correcciones"] == {"aerpuerto": "aeropuerto"} and ids("aerpuerto") == ["aeropuerto"]
assert not R["movenbus"]["correcciones"], "el nombre de una empresa no se convierte en el de otra"
for q in ("xyzzyq", "movenbus", "constructor"):
    assert not ids(q) and R[q]["pedir"], q
assert not ids("las noticias") and not R["las noticias"]["terminos"]
assert sorted(ids("huelga de tren")) == ["tren1", "tren2", "tren3"], "con tres que lo tratan todo, sobran las que solo tocan una palabra"
assert R["crucero melilla"]["aviso"].startswith("No hay noticias de Melilla") and ids("crucero melilla") == ["gijon"]
assert ids("Asturias") == ["gijon"] and not ids("<b>")

# Mismas piezas básicas que el buscador del agente
codigo = (RAIZ / "app/public/sitio/buscador.js").read_text(encoding="utf-8")
vacias = set("".join(re.findall(r'"([^"]*)"', codigo[codigo.index('("a al algo'):codigo.index('.split(" ").forEach(function (w) { VACIAS')])).split())
assert vacias == buscador.VACIAS, vacias ^ buscador.VACIAS

# La lupa está en m.js y el buscador no se descarga hasta pulsarla
m = (RAIZ / "app/public/sitio/m.js").read_text(encoding="utf-8")
assert "14. Buscador" in m and '"/sitio/buscador.js"' in m and 'location.hash = "#/search"' in m
print("ok: buscador de la web,", len(Q), "consultas")
