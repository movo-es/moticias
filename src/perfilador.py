"""Para quién es cada oportunidad (cambio `perfilador-de-oportunidades`, 28-12-2026).

Cruza lo que una empresa dice de sí misma con lo que cada concurso o ayuda pide (`necesita`, que pone movo-es/conocimiento).
Reglas fijas: ninguna IA decide ni calcula. MOVO tiene la misma cuenta en `lib/ofertas/perfilador.js` y las dos pasan
los mismos casos (`tests/datos/perfilador-casos.json`): quien cambie una cambia la otra y los casos.
"""
UNA_OFERTA, IMPORTE_LEJOS = 0.6, 1_000_000      # cuándo merece la pena mirar lejos: poca competencia y un lote grande

COMUNIDAD = {p: c for c, ps in {
    "Andalucía": "Almería|Cádiz|Córdoba|Granada|Huelva|Jaén|Málaga|Sevilla", "Aragón": "Huesca|Teruel|Zaragoza", "Asturias": "Asturias",
    "Illes Balears": "Illes Balears", "Canarias": "Las Palmas|Santa Cruz de Tenerife", "Cantabria": "Cantabria",
    "Castilla y León": "Ávila|Burgos|León|Palencia|Salamanca|Segovia|Soria|Valladolid|Zamora", "Castilla-La Mancha": "Albacete|Ciudad Real|Cuenca|Guadalajara|Toledo",
    "Cataluña": "Barcelona|Girona|Lleida|Tarragona", "Comunitat Valenciana": "Alicante / Alacant|Castellón / Castelló|València", "Extremadura": "Badajoz|Cáceres",
    "Galicia": "A Coruña|Lugo|Ourense|Pontevedra", "Comunidad de Madrid": "Madrid", "Región de Murcia": "Murcia", "Navarra": "Navarra",
    "País Vasco": "Álava / Araba|Bizkaia|Gipuzkoa", "La Rioja": "La Rioja", "Ceuta": "Ceuta", "Melilla": "Melilla"}.items() for p in ps.split("|")}

AUTOBUS = {"discrecional", "laboral", "escolar", "transfer", "publico"}
TITULO = {"discrecional": "discrecional", "laboral": "transporte de personal", "escolar": "transporte escolar", "transfer": "traslados", "publico": "transporte público",
          "adaptado": "transporte adaptado", "demanda": "transporte a demanda", "consultoria": "consultoría", "taxi": "taxi"}


def _uno(n, uno, varios):
    return "%d %s" % (n, uno if n == 1 else varios)


def _actividad(p, n):
    """(vale, motivo, duda)"""
    hace, pide = set(p.get("actividades") or []), n["actividad"]
    if n["sector"] != "autobus":
        return n["sector"] in hace, "Es de %s, lo tuyo" % TITULO.get(n["sector"], n["sector"]), None
    if not hace & AUTOBUS:
        return False, None, None
    if pide == "ayuda":
        return True, "Es una ayuda para empresas de autobús", None
    if pide == "adaptado":
        return p.get("adaptados") is not False, "Es de transporte adaptado", None if p.get("adaptados") else "Pide vehículos adaptados: comprueba que tienes los que hacen falta"
    if pide == "otros":
        return True, "Es de transporte de viajeros", "El anuncio no deja claro qué clase de servicio es"
    return ("publico" if pide == "demanda" else pide) in hace, "Es de %s, lo tuyo" % TITULO.get(pide, pide), None


def _cerca(p, n, comunidad):
    """(3 en tu provincia · 2 al lado · 1 en tu comunidad o en toda España · 0 lejos, motivo, duda)"""
    mias, donde = set(p.get("provincias") or []), n.get("provincias") or []
    comunidades = set(p.get("comunidades") or []) | {COMUNIDAD.get(x) for x in mias} - {None}
    if n.get("toda_espana"):
        return 1, "Es para toda España", "Mira en el pliego en qué zonas se trabaja"
    if n.get("provincia_segura"):
        for x in donde:
            if x in mias:
                return 3, "Es en %s, tu provincia" % x, None
        for x in donde:
            if mias & set(n.get("vecinas") or []):
                return 2, "Es en %s, al lado de tu provincia" % x, None
        for x in donde:
            if COMUNIDAD.get(x) in comunidades:
                return (1, "Es en %s, en tu comunidad" % x, None)
        return 0, "Es en %s, lejos de donde trabajas" % " y ".join(donde), None
    if comunidad and comunidad in comunidades:
        return 1, "Es en %s, tu comunidad" % comunidad, "El anuncio no dice la provincia"
    if comunidad:
        return 0, "Es en %s, lejos de donde trabajas" % comunidad, None
    return 1, None, "El anuncio no dice dónde se trabaja"


def _capacidad(p, n):
    """(faltan, lotes que caben, motivo, duda). `faltan` es 0 si puede sola con algún lote."""
    pide, tiene = n.get("capacidad"), p.get("vehiculos")
    if n["sector"] != "autobus" or n["actividad"] == "ayuda":
        return 0, None, None, None
    if not pide:
        return 0, None, None, "El anuncio no permite saber cuántos vehículos hacen falta"
    if not tiene:
        return 0, None, None, "Dinos cuántos vehículos tienes y te diremos si te cabe"
    tope = tiene.get("max")                       # sin tope, la mayor de las franjas
    cada = pide.get("lotes") or [pide]
    caben = [x for x in cada if tope is None or x["min"] <= tope]
    entre = lambda x: _uno(x["max"], "vehículo", "vehículos") if x["min"] == x["max"] else "entre %d y %d vehículos" % (x["min"], x["max"])
    como = "Las rutas del anuncio piden %s" if pide["de"] == "anuncio" else "Por su importe, calculamos que pide %s"
    if not caben:
        menor = min(cada, key=lambda x: x["min"])
        return menor["min"] - tope, 0, (como + (" en su lote más pequeño" if len(cada) > 1 else "")) % entre(menor), None
    if len(cada) > 1:
        motivo = "Son %d lotes y tu flota alcanza para cualquiera, de uno en uno" % len(cada) if len(caben) == len(cada) else "Son %d lotes y tu flota alcanza para %s" % (len(cada), "uno" if len(caben) == 1 else "%d, de uno en uno" % len(caben))
    else:
        motivo = (como + (" por lote" if n.get("lotes", 1) > 1 else "")) % entre(pide)
    justo = all(x["max"] > (tiene.get("min") or 0) for x in caben)
    return 0, len(caben), motivo, "Puedes ir justo: cuenta solo los vehículos que tengas libres a esas horas" if justo else None


def _compensa(o):
    pa, n = o.get("parecidos") or {}, o["necesita"]
    return bool(pa.get("lotes") and pa["una_oferta"] / pa["lotes"] >= UNA_OFERTA and (n.get("importe_lote") or 0) >= IMPORTE_LEJOS)


def encaje(p, o):
    """Lo que esta oportunidad es para esta empresa: `para_ti`, `ute`, `lejos` (podría compensar) o `no`, con sus motivos en claro."""
    n = o.get("necesita")
    if not n:
        return None
    vale, m1, d1 = _actividad(p, n)
    if not vale:
        return {"veredicto": "no", "por": "actividad", "cerca": 0, "faltan": 0, "motivos": [], "dudas": []}
    cerca, m2, d2 = _cerca(p, n, o.get("comunidad"))
    faltan, _, m3, d3 = _capacidad(p, n)
    motivos, dudas, por = [m for m in (m1, m2, m3) if m], [d for d in (d1, d2, d3) if d], None
    if n.get("marco"):
        dudas.append("Es un acuerdo marco: entrar no garantiza trabajo")
    if faltan:
        motivos.append("Te %s al menos %s" % ("falta" if faltan == 1 else "faltan", _uno(faltan, "vehículo", "vehículos")))
    if not cerca and (n["actividad"] == "ayuda" or faltan or not _compensa(o)):
        v, por = "no", "lejos"
    elif not cerca:
        v = "lejos"
        motivos.append("Podría compensar: en los parecidos suele presentarse una sola empresa y el lote es grande")
    elif faltan and p.get("ute"):
        v = "ute"
        motivos.append("Con otra empresa, en UTE, podrías llegar")
    elif faltan:
        v, por = "no", "capacidad"
    else:
        v = "para_ti"
    return {"veredicto": v, "por": por, "cerca": cerca, "faltan": faltan, "motivos": motivos, "dudas": dudas}


ORDEN = {"para_ti": 0, "ute": 1, "lejos": 2}


def para(p, oportunidades):
    """Las oportunidades que son para esta empresa, primero las más suyas y, dentro, las que antes cierran."""
    van = [(o, e) for o in oportunidades for e in [encaje(p, o)] if e and e["veredicto"] != "no"]
    return [dict(o, encaje=e) for o, e in sorted(van, key=lambda x: (ORDEN[x[1]["veredicto"]], -x[1]["cerca"], x[0].get("cierre") or "9"))]


FLOTA = {"1-5": (1, 5), "6-20": (6, 20), "21-50": (21, 50), "51-150": (51, 150), "150+": (151, None)}


def de_suscriptor(s):
    """El perfil que sale del alta en Transport IQ. `None` si esa empresa no se presenta a nada de esto."""
    if s.get("tipo_empresa") == "consultoria":
        actividades = ["consultoria"]
    elif s.get("tipo_empresa") == "operador":
        actividades = [x for x in s.get("segmentos") or [] if x in AUTOBUS]
    else:
        return None
    f = FLOTA.get(s.get("flota"))
    return {"actividades": actividades, "provincias": [x for x in dict.fromkeys([s.get("provincia")] + list(s.get("trabaja_en") or [])) if x in COMUNIDAD], "comunidades": [],
            "vehiculos": {"min": f[0], "max": f[1]} if f else None, "adaptados": s.get("adaptados"), "ute": s.get("ute")}
