"""Sensores y medios de tendencias (cambio fuentes-de-inspiracion, 16-12-2026). Sin red: se sustituye la descarga."""
import datetime, pathlib, re, sys
RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
import sensores_titulares as S  # noqa: E402

v = S.vertical()
medios = v["sensores"]["medios"]
ids = [m["id"] for m in medios]
assert len(ids) == len(set(ids)), "un medio repetido en los sensores"
for m in medios:
    assert m.get("rss") or m.get("portada") or m.get("archivo"), "medio sin vía: %s" % m["id"]
    assert (m.get("uso") == "tendencias") == m["id"].startswith("int-"), "los de tendencias, y solo ellos, empiezan por int-: %s" % m["id"]
    if m.get("uso") == "tendencias":
        assert m.get("region") and m.get("tema"), "medio de tendencias sin región o tema: %s" % m["id"]
    if m.get("filtro"):
        re.compile(m["filtro"])
for i in ("diario-de-transporte", "transporte3", "revista-viajeros", "transporte-profesional"):
    assert i in ids, "falta el medio pedido por Rainer: %s" % i
regiones = {m["region"] for m in medios if m.get("uso") == "tendencias"}
assert {"Europa", "EE. UU.", "Asia"} <= regiones, "faltan regiones de tendencias: %s" % regiones

# La edición diaria deja fuera los medios de tendencias.
tarea = (RAIZ / "docs/tarea-edicion-diaria.md").read_text(encoding="utf-8")
assert "from sensores_titulares where visto_at > '<cierre de la edición anterior, en ISO>' and medio not like 'int-%'" in tarea
assert (RAIZ / ".claude/commands/tendencias-semana.md").exists()

RSS = b"""<?xml version="1.0"?><rss><channel>
<item><title>Huelga convocada en el aeropuerto de Barajas por el control aereo</title><link>https://x.test/1</link></item>
<item><title>High-speed rail line opens in Malaysia</title><link>https://x.test/2</link></item>
<item><title>Test</title><link>https://x.test/4</link></item>
<item><title>Titular con una direccion que no cabe</title><link>https://x.test/LARGA</link></item>
<item><title>Businesses worry about geopolitics in 2027</title><link>https://x.test/3</link></item>
</channel></rss>""".replace(b"LARGA", b"a" * 600)
S.bajar = lambda url, tope=0: (RSS, "utf-8")
ahora = datetime.datetime.now(datetime.timezone.utc)
filtro = next(m["filtro"] for m in medios if m.get("filtro"))
filas, err = S.recoger_medio({"id": "int-prueba", "rss": "https://x.test/feed", "filtro": filtro}, ahora)
titulos = [f["titulo"] for f in filas]
assert err is None and "High-speed rail line opens in Malaysia" in titulos, titulos
assert not any("Businesses" in t for t in titulos), "«businesses» no es «bus»"

# Lo que la base no admite no llega al lote: una sola fila mala lo tumbaba entero (28-12-2026).
todas, err = S.recoger_medio({"id": "sin-filtro", "rss": "https://x.test/feed"}, ahora)
assert err is None and len(todas) == 3, [f["titulo"] for f in todas]
assert all(8 <= len(f["titulo"]) <= 400 and len(f["url"]) <= 600 for f in todas)

v2 = {"sensores": {"grandes": v["sensores"]["grandes"], "medios": [
    {"id": "nacional", "rss": "https://x.test/a"}, {"id": "int-fuera", "rss": "https://x.test/b", "uso": "tendencias"}]}}
tit, _ = S.recoger(v2, ahora)
g = {(t["medio"], t["titulo"][:6]): t["grande"] for t in tit}
assert g[("nacional", "Huelga")] is True, "el aviso de gran noticia sigue en los medios españoles"
assert g[("int-fuera", "Huelga")] is False, "un medio de tendencias no dispara avisos de gran noticia"
print("ok: sensores,", len(ids), "medios,", sum(1 for m in medios if m.get("uso") == "tendencias"), "de tendencias")
