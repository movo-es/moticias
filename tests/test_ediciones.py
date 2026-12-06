#!/usr/bin/env python3
"""Pruebas sin red de las ediciones especiales co-branded (cambio ediciones-co-branded). python3 -I tests/test_ediciones.py"""
import copy, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import ediciones_especiales as ED  # noqa: E402

V = ED.vertical()
FB = ED.edicion(V, "feriabus2027")
fallos = []


def ok(cond, txt):
    if not cond:
        fallos.append(txt)


ok(ED.validar(V) == [], "la configuración vale: %s" % ED.validar(V))
ok(FB is not None, "existe feriabus2027")

# Fechas de la feria, comprobadas en feriabus.com el 5-12-2026
ok(FB["evento"]["inicio"] == "2027-02-25" and FB["evento"]["fin"] == "2027-02-26", "fechas de Feriabus 2027")
ok(ED.fechas_evento(FB["evento"]) == "25 y 26 de febrero de 2027", "fechas en letra")

# Menú: hasta el último día de la feria incluido
ok(ED.en_menu(FB, "2027-02-26") and not ED.en_menu(FB, "2027-02-27"), "el menú se va el día después de la feria")
ok(not ED.en_menu(FB, "2026-12-04"), "el menú no sale antes de «desde»")
ok([ED.fase(FB, d) for d in ("2027-02-24", "2027-02-25", "2027-02-27")] == ["antes", "durante", "despues"], "fases del evento")

# Filtro: el modo cuenta si es el principal; las palabras, en el titular o las etiquetas, no en el resumen
bus = {"id": "a", "t": "Licitación de un autobús", "sm": "autobus", "mo": ["autobus"], "tc": "noticia"}
tren = {"id": "b", "t": "Huelga de Renfe", "sm": "ferrocarril", "mo": ["tren-viajeros", "autobus"], "tc": "noticia",
        "r": "Los operadores de autobús refuerzan servicios", "x": "operadores de autobus"}
palabra = {"id": "c", "t": "Confebus pide ayudas", "sm": "transversal", "mo": [], "tc": "noticia"}
nota = {"id": "d", "t": "Autocares X presenta su flota", "sm": "autobus", "mo": ["autobus"], "tc": "nota_de_prensa"}
ok(ED.cumple(FB, bus), "entra una pieza de autobús")
ok(not ED.cumple(FB, tren), "no entra una de tren que nombra el autobús de pasada")
ok(ED.cumple(FB, palabra), "entra por palabra en el titular")
ok(not ED.cumple(FB, nota), "las notas de prensa no entran")
apetam = copy.deepcopy(FB)
apetam["filtro"]["territorios"] = ["andalucia"]
ok(not ED.cumple(apetam, bus) and ED.cumple(apetam, dict(bus, tr=["andalucia"])), "el filtro de territorio se suma")

# Página: respuesta directa de 40–60 palabras, marca compartida, independencia, sin cesión mientras esté apagada
pag = ED.construir(FB, [dict(bus, d="2026-12-05", url="https://www.moticias.com/a/", mc="Noticia")], "2026-12-05")
n = len(ED.respuesta(FB, 1, "2026-12-05").split())
ok(40 <= n <= 62, "respuesta directa de 40–60 palabras (%d)" % n)
ok("MO<span>TICIAS</span>" in pag["html"] and "FERIABUS" in pag["html"], "las dos marcas en la cabecera")
ok("no elige ni revisa" in pag["html"], "se declara la independencia de la redacción")
ok('data-members-form="signup"' in pag["html"] and "origen:feriabus2027" in pag["html"], "formulario de Ghost con la procedencia")
ok(not FB["cesion"]["activa"] and 'class="ed-ces"' not in pag["html"], "sin casilla de cesión mientras esté apagada")
ok('"@type": "Event"' in pag["codeinjection_head"] and '"@type": "FAQPage"' in pag["codeinjection_head"], "datos estructurados en la cabecera de la página")
ok(pag["html"].startswith("<!--kg-card-begin: html-->") and pag["html"].endswith("<!--kg-card-end: html-->"), "una sola tarjeta HTML de Ghost (si no, Ghost quita el diseño)")
ok(".article-head" in pag["codeinjection_head"], "oculta la cabecera del tema")
ok("© 2027 Avionline S.L. y moticias.com" in ED.construir(FB, [dict(url="https://www.moticias.com/x/", t="Autobuses", d="2027-01-10", sm="autobus", te=["regulacion"], tr=["andalucia"])], "2027-01-12")["html"], "infografía con su nota de autoría")
ok(ED.huella(FB, [], "2027-01-10", ED.cifras(FB, [], "2027-01-10")) != ED.huella(FB, [], "2027-01-11", ED.cifras(FB, [], "2027-01-11")), "la cuenta atrás cambia la huella cada día")
ok(ED.huella(FB, [], "2027-02-24") != ED.huella(FB, [], "2027-02-25"), "la huella cambia con la fase")

# Altas: lo que manda el formulario
fila, err = ED.alta_valida(V, {"edicion": "feriabus2027", "email": " Ana@Ejemplo.es ", "intereses": ["visitar", "inventado"]})
ok(err is None and fila["email"] == "ana@ejemplo.es" and fila["intereses"] == ["visitar"] and not fila["cesion"], "alta sin cesión")
ok(ED.alta_valida(V, {"edicion": "feriabus2027", "email": "a@b.es", "cesion": True})[1] == "esta edición no cede datos", "no se cede con la cesión apagada")
ok(ED.alta_valida(V, {"edicion": "feriabus2027", "email": "no-es-un-correo"})[1], "correo no válido")
ok(ED.alta_valida(V, {"edicion": "otra", "email": "a@b.es"})[1], "edición desconocida")

V2 = copy.deepcopy(V)
ED.edicion(V2, "feriabus2027")["cesion"]["activa"] = True
fila, err = ED.alta_valida(V2, {"edicion": "feriabus2027", "email": "a@b.es", "cesion": True, "version": "borrador-2026-12-05"})
ok(err is None and fila["cesion"] and fila["destinatario"] and fila["texto_version"] == "borrador-2026-12-05", "alta con cesión y su prueba")
ok(ED.alta_valida(V2, {"edicion": "feriabus2027", "email": "a@b.es", "cesion": True, "version": "vieja"})[1], "texto de otra versión: se rechaza")
html2 = ED.construir(ED.edicion(V2, "feriabus2027"), [], "2026-12-05")["html"]
ok('class="ed-ces"' in html2 and "Opcional" in html2, "con la cesión activa sale la casilla, aparte y opcional")

csv = ED.csv_cesion([{"email": "a@b.es", "nombre": "Ana", "empresa": "Autocares A", "intereses": ["visitar"], "creado_at": "2026-12-05T10:00:00",
                      "texto_version": "v1", "finalidad": "f"}], FB["intereses"])
ok(csv.startswith("\ufeffNombre;Empresa;Correo") and "Visitar Feriabus 2027" in csv, "CSV para Excel con los intereses en letra")

if fallos:
    print("FALLAN %d:\n- " % len(fallos) + "\n- ".join(fallos))
    sys.exit(1)
print("ediciones especiales: todo en orden")


# Campos opcionales por edición (petición del hilo de Apetam, 05-12-2026)
import copy as _cp
_v = ED.vertical(); _e = _cp.deepcopy(ED.ediciones(_v)[0])
_e["respuesta"] = "{nombre} es una edición de prueba con un texto propio de bastantes palabras para comprobar que la página usa la respuesta de la edición y no el texto genérico del autobús y el autocar"
_e["enlaces"] = [{"texto": "Socios", "url": "/prueba/socios/", "nota": "Fichas de operadores"}]
_h = ED.construir(_e, [])["html"]
assert "edición de prueba con un texto propio" in _h and "productos y servicios que necesita" not in _h.split("ed-resp")[1][:400]
assert 'href="/prueba/socios/"' in _h and "Fichas de operadores" in _h
_v2 = _cp.deepcopy(_v); _v2["ediciones_especiales"]["lista"] = [dict(_e, respuesta="corta", enlaces=[{"texto": "x", "url": "javascript:1"}])]
_er = ED.validar(_v2)
assert any("respuesta" in x for x in _er) and any("enlace" in x for x in _er), _er
print("ediciones especiales: campos propios en orden")


# foto_portada y filtro.primero (hilo de Apetam, 05-12-2026)
_hoy = "2026-12-05"
_pz = [{"id": "a", "url": "https://www.moticias.com/a/", "t": "Pieza estatal con foto", "d": "2026-12-05", "tr": ["estado"], "gi": "https://x.test/a.jpg"},
       {"id": "b", "url": "https://www.moticias.com/b/", "t": "Pieza andaluza sin foto", "d": "2026-12-02", "tr": ["andalucia"]},
       {"id": "c", "url": "https://www.moticias.com/c/", "t": "Pieza andaluza vieja", "d": "2026-11-01", "tr": ["andalucia"], "gi": "https://x.test/c.jpg"}]
ab, _, _ = ED._reparto(_pz, None, _hoy); assert ab["id"] == "a"
ab, _, _ = ED._reparto(_pz, ["andalucia"], _hoy); assert ab["id"] == "b", ab
ab, _, _ = ED._reparto(_pz[:1] + _pz[2:], ["andalucia"], _hoy); assert ab["id"] == "a"  # la andaluza de hace un mes no abre
_v3 = _cp.deepcopy(_v); _v3["ediciones_especiales"]["lista"] = [dict(_e, foto_portada="http://no.test/x.jpg")]
assert any("foto_portada" in x for x in ED.validar(_v3))
print("ediciones especiales: foto de portada y territorio que abre en orden")
# Fotos de las tarjetas (6-12-2026: en producción todas salían con la caja «MOTICIAS» porque el índice llegaba sin `gi`)
import json
_fotos = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "portal", "img", "ghost-urls.json"), encoding="utf-8"))
_k = sorted(_fotos)[0]
assert ED._img({"img": "img/" + _k}) == _fotos[_k], "img/ sin gi: se resuelve con ghost-urls.json"
assert ED._img({"img": "img/no-existe.jpg"}) is None
assert ED.cifra_titular("La Junta pone en servicio en diciembre 695 rutas de autobús") == "695 rutas"
assert ED.cifra_titular("Adif licita por 4,35 millones los proyectos") == "4,35 millones"
assert ED.cifra_titular("La zona que basta con declarar") == ""
_il = ED.ilustracion({"t": "Transportes licita 695 rutas", "mo": ["autobus"], "md": "tierra"})
assert 'class="ed-ilu"' in _il and "695 rutas" in _il and "<svg" in _il and "Autobús" in _il
_p = [{"url": "/a/", "t": "A", "d": "2026-12-01", "img": "img/" + _k}, {"url": "/b/", "t": "B", "d": "2026-11-30", "img": "img/" + _k}]
_us = set()
_h1, _h2 = ED._tarjeta(_p[0], usadas=_us), ED._tarjeta(_p[1], usadas=_us)
assert "<img" in _h1 and "<img" not in _h2 and 'class="ed-ilu"' in _h2, "la misma foto no se repite en la página"
print("ediciones especiales: fotos e ilustraciones en orden")
