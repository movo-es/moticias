"""El índice del buscador solo se sube cuando cambia, también si pasa de 1 MB (28-12-2026). Sin red: GitHub es de mentira.
Por encima de 1 MB, GitHub contesta a «contents» sin el texto; el servidor creía que no había índice y lo subía cada cuarto de hora."""
import base64, json, os, pathlib, sys
RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "api")]
import gestor as GS  # noqa: E402
import export_search_index as X  # noqa: E402

os.environ["GITHUB_TOKEN"] = "de-mentira"
NUEVO = {"generado": "hoy", "piezas": [{"id": "a"}]}
X.construir = lambda *a, **k: dict(NUEVO)
X.textos = lambda out: (json.dumps(out), "{}")
subidas = []
GS._commit_lote = lambda ficheros, *a, **k: (subidas.append(ficheros), (True, "ok"))[1]


def con(guardado, grande):
    b64 = base64.b64encode(json.dumps(guardado).encode()).decode()

    def gh(metodo, ruta, body=None, repo=None):
        if ruta.startswith("contents/"):
            return 200, {"sha": "abc", "encoding": "none", "content": ""} if grande else {"sha": "abc", "content": b64}
        assert ruta == "git/blobs/abc", ruta
        return 200, {"sha": "abc", "content": b64}
    GS.gh = gh
    subidas.clear()
    return GS.indice_al_dia()


for grande in (False, True):
    r = con({"generado": "ayer", "piezas": [{"id": "a"}]}, grande)
    assert r["cambiado"] is False and not subidas, ("igual salvo la hora: no se sube", grande, r)
    r = con({"generado": "ayer", "piezas": []}, grande)
    assert r["cambiado"] is True and len(subidas) == 1, ("con cambios sí se sube", grande, r)
print("ok: índice al día, por debajo y por encima de 1 MB")
