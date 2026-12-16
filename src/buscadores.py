"""Aviso a Bing de lo recién publicado (cambio OpenSpec `aviso-a-buscadores`, 16-12-2026; petición de Rainer:
«prepáralo ahora mismo»).

Ghost pone al día el mapa del sitio (`/sitemap-posts.xml`) cada vez que publica o republica una pieza. Este módulo lee
ese mapa, se queda con las direcciones cuya fecha de cambio es reciente y que no se han avisado ya, y se las manda a Bing
por su API de envío de direcciones (Bing Webmaster → Settings → API access). Con eso Bing las recoge en minutos, y con
Bing, DuckDuckGo, Yahoo, Ecosia y la búsqueda de ChatGPT, que tiran de él. Google no tiene un aviso equivalente para
noticias generales: lee el mapa del sitio por su cuenta.

Solo biblioteca estándar. La clave vive en Vercel (`BING_WEBMASTER_KEY`), nunca en el repositorio. Sin clave no hace
nada y lo dice. Ajustes en `verticals/<v>.json → seo.bing`.
"""
import datetime, json, re, urllib.error, urllib.request

API = "https://ssl.bing.com/webmaster/api.svc/json/SubmitUrlBatch?apikey=%s"


def ajustes(v):
    b = ((v or {}).get("seo") or {}).get("bing") or {}
    return {"activo": b.get("activo", True), "sitio": (b.get("sitio") or "https://www.moticias.com/"),
            "mapa": b.get("mapa") or "https://www.moticias.com/sitemap-posts.xml",
            "horas": int(b.get("horas") or 48), "por_pasada": int(b.get("por_pasada") or 20),
            "por_dia": int(b.get("por_dia") or 90)}


def leer_mapa(xml):
    """[(url, lastmod como datetime UTC o None)] de un mapa del sitio de Ghost."""
    filas = []
    for bloque in re.findall(r"<url>(.*?)</url>", xml or "", re.S):
        loc = re.search(r"<loc>\s*([^<]+?)\s*</loc>", bloque)
        mod = re.search(r"<lastmod>\s*([^<]+?)\s*</lastmod>", bloque)
        if not loc:
            continue
        cuando = None
        if mod:
            try:
                cuando = datetime.datetime.fromisoformat(mod.group(1).replace("Z", "+00:00"))
                if cuando.tzinfo is None:
                    cuando = cuando.replace(tzinfo=datetime.timezone.utc)
            except ValueError:
                cuando = None
        filas.append((loc.group(1).strip(), cuando))
    return filas


def elegir(filas, avisadas, ahora, horas=48, maximo=20, sitio="https://www.moticias.com/"):
    """Las direcciones del sitio cambiadas en las últimas `horas` que no están en `avisadas` (huella url|lastmod),
    las más nuevas primero y como mucho `maximo`."""
    limite = ahora - datetime.timedelta(hours=horas)
    nuevas = []
    for url, cuando in filas:
        if not url.startswith(sitio) or not cuando or cuando < limite:
            continue
        if huella(url, cuando) in avisadas:
            continue
        nuevas.append((cuando, url))
    nuevas.sort(reverse=True)
    return [(u, c) for c, u in nuevas[:max(0, maximo)]]


def huella(url, cuando):
    return "%s|%s" % (url, cuando.strftime("%Y-%m-%dT%H:%M:%S") if cuando else "")


def bajar(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "moticias-gestor/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def enviar_bing(clave, sitio, urls, timeout=20):
    """(ok, detalle). Nunca devuelve ni registra la clave."""
    cuerpo = json.dumps({"siteUrl": sitio, "urlList": urls}).encode("utf-8")
    req = urllib.request.Request(API % clave, data=cuerpo, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return True, "HTTP %s" % r.status
    except urllib.error.HTTPError as e:
        try:
            texto = e.read().decode("utf-8", "replace")[:300]
        except Exception:  # noqa: BLE001
            texto = ""
        return False, ("HTTP %s %s" % (e.code, texto)).replace(clave, "***")
    except urllib.error.URLError as e:
        return False, ("red: %s" % e.reason).replace(clave, "***")
