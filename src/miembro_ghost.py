"""MOTICIAS · Quién es el suscriptor que habla desde www.moticias.com. Solo biblioteca estándar.

Ghost da a quien ha entrado con su cuenta un documento firmado (JWT, RS512) que caduca en minutos. El navegador lo manda y aquí se
comprueba la firma con las claves públicas de moticias.com; después se pregunta a Ghost si la cuenta existe y si es gratuita o de pago.
"""
import base64
import hashlib
import json
import time
import urllib.parse
import urllib.request

import ghost_publish as G

SITIO = "https://www.moticias.com"
HOSTS = ("www.moticias.com", "moticias.com", "moticias.ghost.io")
_PREFIJO = {"RS512": ("sha512", bytes.fromhex("3051300d060960864801650304020305000440")),
            "RS256": ("sha256", bytes.fromhex("3031300d060960864801650304020105000420"))}
_MEMORIA = {"en": 0, "claves": {}}


class NoValido(Exception):
    pass


def _b64(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _bajar_claves():
    pet = urllib.request.Request(SITIO + "/members/.well-known/jwks.json", headers={"User-Agent": G.UA})
    with urllib.request.urlopen(pet, timeout=10) as r:
        return {k["kid"]: k for k in json.loads(r.read())["keys"] if k.get("kty") == "RSA"}


def _firma_buena(clave, alg, mensaje, firma):
    n, e = (int.from_bytes(_b64(clave[k]), "big") for k in ("n", "e"))
    largo = (n.bit_length() + 7) // 8
    if len(firma) != largo or int.from_bytes(firma, "big") >= n:
        return False
    nombre, prefijo = _PREFIJO[alg]
    resumen = prefijo + hashlib.new(nombre, mensaje).digest()
    return pow(int.from_bytes(firma, "big"), e, n).to_bytes(largo, "big") == b"\x00\x01" + b"\xff" * (largo - len(resumen) - 3) + b"\x00" + resumen


def correo_de(token, bajar=_bajar_claves, ahora=None):
    """El correo que dice el documento, si la firma es de moticias.com y no ha caducado."""
    ahora = ahora or time.time()
    try:
        cab, cuerpo, firma = str(token or "").split(".")
        cabecera, datos, firma = json.loads(_b64(cab)), json.loads(_b64(cuerpo)), _b64(firma)
        alg, kid = cabecera.get("alg"), cabecera.get("kid")
    except (ValueError, AttributeError):
        raise NoValido("documento mal formado")
    if alg not in _PREFIJO:
        raise NoValido("firma de un tipo que no se admite")
    if kid not in _MEMORIA["claves"] and time.time() - _MEMORIA["en"] > 60 or time.time() - _MEMORIA["en"] > 3600:
        _MEMORIA["claves"], _MEMORIA["en"] = bajar(), time.time()
    if kid not in _MEMORIA["claves"] or not _firma_buena(_MEMORIA["claves"][kid], alg, (cab + "." + cuerpo).encode(), firma):
        raise NoValido("la firma no es buena")
    emisor = urllib.parse.urlparse(str(datos.get("iss") or ""))
    if emisor.hostname not in HOSTS or "/members/api" not in emisor.path:
        raise NoValido("no lo emite moticias.com: %s" % str(datos.get("iss"))[:80])
    if not isinstance(datos.get("exp"), (int, float)) or ahora >= datos["exp"]:
        raise NoValido("ha caducado")
    if "@" not in str(datos.get("sub") or ""):
        raise NoValido("sin correo")
    return datos["sub"]


def ficha(correo, base, token, api=G.api):
    """{uuid, plan} de la cuenta, o None si no existe. «De pago» es lo que Ghost llama paid o comped (regalada)."""
    filtro = "email:'%s'" % correo.replace("\\", "\\\\").replace("'", "\\'")
    st, r = api("GET", base + "/ghost/api/admin/members/?" + urllib.parse.urlencode({"filter": filtro, "limit": "1"}), token)
    if st != 200:
        raise RuntimeError("Ghost respondió %s" % st)
    m = next((x for x in r.get("members") or [] if (x.get("email") or "").lower() == correo.lower()), None)
    return {"uuid": m["uuid"], "plan": "pago" if m.get("status") in ("paid", "comped") else "gratuito"} if m else None


def todos(base, token, api=G.api):
    """[(uuid, correo)] de todos los suscriptores. `token` es una función: el de Ghost caduca en minutos."""
    out, pagina = [], 1
    while pagina:
        st, r = api("GET", base + "/ghost/api/admin/members/?" + urllib.parse.urlencode({"limit": "100", "page": str(pagina), "order": "id asc"}), token())
        if st != 200:
            raise RuntimeError("Ghost respondió %s" % st)
        out += [(m["uuid"], m["email"]) for m in r.get("members") or [] if m.get("uuid") and m.get("email")]
        pagina = ((r.get("meta") or {}).get("pagination") or {}).get("next")
    return out
