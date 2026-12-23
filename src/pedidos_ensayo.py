"""MOTICIAS · Valoración de las notas que otros sistemas mandan en ensayo (api/amarantia.py y api/agencia.py)."""
import prensa_asesor as A
import prensa_valor as PV
from taxonomia import Taxonomia

V = A.cfg_vertical()
TX = Taxonomia()


def valorar(p):
    """El asesor de siempre (reglas fijas, sin IA) y el recuento de destinatarios; frases propias, sin precios."""
    an = A.analizar({"titulo": p["titulo"], "subtitulo": p["nota"]["subtitulo"], "cuerpo": p["nota"]["cuerpo"],
                     "organizacion": p["organizacion"]}, V, TX, p["objetivo"])
    ej = an["ejes"]
    asesor = {"puntuacion": int(an["puntuacion"]), "veredicto": an["veredicto"], "tipo": "publicidad" if an["tipo"] == "promocion" else "nota",
              "avisos": [{"frase": a.get("frase") or p["titulo"], "problema": a["que"], "arreglo": a.get("arreglo") or None} for a in an["avisos"][:20]],
              "ejes": {"modo": ej.get("submodo") or ej.get("modo") or "", "tema": (ej.get("temas") or [""])[0], "territorio": (ej.get("territorios") or [""])[0]}}
    aud = PV.recuento({k: ej[k] for k in ("submodo", "modo", "territorios", "temas")}, "difusion", TX)
    planes = {x["id"]: x.get("requiere") or {} for x in V["prensa"]["planes"]}
    minimo, plus, s = planes["difusion"]["destinatarios_min"], planes["difusion-plus"], asesor["puntuacion"]
    n = aud["individual"] if aud else None
    if asesor["tipo"] == "publicidad" or p["objetivo"] == "venta":
        alc, por = "no_procede", "El texto presenta un producto, no un hecho noticiable: como nota de prensa no procede."
    elif s < 60:
        alc, por = "publicacion", "Con %d de 100 la nota no pasa el filtro para enviarla a periodistas (60): conviene arreglar antes los avisos." % s
    elif n is None:
        alc, por = "publicacion", "La nota está en %d de 100, pero ahora no se han podido contar los destinatarios." % s
    elif n < minimo:
        alc, por = "publicacion", "La nota está en %d de 100, pero solo hay %d destinatarios de su sector y hacen falta %d." % (s, n, minimo)
    elif s >= plus["puntuacion_min"] and n >= plus["destinatarios_min"]:
        alc, por = "difusion_amplia", "Nota sólida, con %d de 100, y %d destinatarios de su sector." % (s, n)
    else:
        alc, por = "difusion", "La nota está en %d de 100 y hay %d destinatarios de su sector." % (s, n)
    rec = {"alcance": alc, "por_que": por}
    if aud:
        rec["destinatarios_posibles"] = {"periodistas": aud["periodistas"], "redacciones": aud["redacciones"]}
    return asesor, rec
