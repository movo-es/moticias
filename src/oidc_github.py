"""MOTICIAS · Comprueba que una petición la manda un flujo de GitHub Actions concreto. Solo biblioteca estándar.

GitHub firma, en cada ejecución, un documento de identidad (OIDC, RS256) que dice qué repositorio y qué rama lo piden y
para quién. Aquí se comprueba la firma con las claves públicas de GitHub: así Conocimiento entrega su lectura diaria sin
que exista ninguna contraseña compartida que guardar ni que cambiar.
"""
import base64
import hashlib
import json
import time
import urllib.request

EMISOR = "https://token.actions.githubusercontent.com"
CLAVES = EMISOR + "/.well-known/jwks"
# Cabecera fija de una firma PKCS#1 v1.5 con SHA-256 (RFC 8017, apartado 9.2)
_PREFIJO = bytes.fromhex("3031300d060960864801650304020105000420")
_MEMORIA = {"en": 0, "claves": {}}


class NoValido(Exception):
    pass


def _b64(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _bajar_claves():
    with urllib.request.urlopen(urllib.request.Request(CLAVES, headers={"User-Agent": "transport-iq/1.0"}), timeout=10) as r:
        return {k["kid"]: k for k in json.loads(r.read())["keys"] if k.get("kty") == "RSA"}


def _clave(kid, bajar):
    if kid not in _MEMORIA["claves"] or time.time() - _MEMORIA["en"] > 3600:
        _MEMORIA["claves"], _MEMORIA["en"] = bajar(), time.time()
    if kid not in _MEMORIA["claves"]:
        raise NoValido("la clave de la firma no es de GitHub")
    return _MEMORIA["claves"][kid]


def _firma_buena(clave, mensaje, firma):
    n, e = (int.from_bytes(_b64(clave[k]), "big") for k in ("n", "e"))
    largo = (n.bit_length() + 7) // 8
    if len(firma) != largo:
        return False
    abierta = pow(int.from_bytes(firma, "big"), e, n).to_bytes(largo, "big")
    resumen = _PREFIJO + hashlib.sha256(mensaje).digest()
    return abierta == b"\x00\x01" + b"\xff" * (largo - len(resumen) - 3) + b"\x00" + resumen


def comprobar(token, audiencia, repositorio, rama="refs/heads/main", bajar=_bajar_claves, ahora=None):
    """Devuelve lo que dice el documento si la firma, el destinatario, el repositorio, la rama y la hora son los esperados."""
    ahora = ahora or time.time()
    try:
        cab, cuerpo, firma = token.split(".")
        cabecera, datos = json.loads(_b64(cab)), json.loads(_b64(cuerpo))
        firma = _b64(firma)
    except (ValueError, AttributeError):
        raise NoValido("documento de identidad mal formado")
    if cabecera.get("alg") != "RS256":
        raise NoValido("firma de un tipo que no se admite")
    if not _firma_buena(_clave(cabecera.get("kid"), bajar), (cab + "." + cuerpo).encode(), firma):
        raise NoValido("la firma no es buena")
    if datos.get("iss") != EMISOR or datos.get("aud") != audiencia:
        raise NoValido("no va dirigido aquí")
    if datos.get("repository") != repositorio or datos.get("ref") != rama:
        raise NoValido("viene de otro repositorio o de otra rama")
    if not (datos.get("nbf", 0) - 60 <= ahora < datos.get("exp", 0)):
        raise NoValido("ha caducado")
    return datos
