"""MOTICIAS · ¿Es una tragedia este titular? (cambio puerta-de-la-agencia, 23-12-2026)

Decisión de Rainer, 23-12-2026: «Varios muertos, atentado o catástrofe». Con una tragedia, la agencia para 24 horas la
publicidad de todos sus clientes, así que la regla es prudente: un solo muerto no cuenta, y tampoco los obituarios, los
aniversarios, los juicios ni los balances de tráfico. Sin IA: expresiones fijas sobre el titular sin acentos.
Si el titular no dice cuántos muertos hay, no se marca; ya lo dirá el siguiente.
"""
import re
from sensores_titulares import plano

_CIFRAS = ("dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|trece|catorce|quince|dieci\\w+|veint\\w+|treinta|cuarenta|"
           "cincuenta|sesenta|setenta|ochenta|noventa|cien|ciento|doscient\\w+|trescient\\w+|decenas|centenar(?:es)?|cientos|miles|vari[oa]s|numeros[oa]s")
# De 2 en adelante; ni años (1900-2099) ni porcentajes ni «el 11 de marzo» ni «45 años».
_N = r"(?:\b(?:%s)\b|(?<![\d.,])(?!(?:19|20)\d\d\b)(?:[2-9]|[1-9]\d{1,2}|[1-9]\d{0,2}(?:\.\d{3})+|[1-9]\d{3,})(?![\d.,]*\d| ?%%| anos| de (?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)))" % _CIFRAS
_MUERTOS = r"(?:muert[oa]s|fallecid[oa]s|victimas mortales|cadaveres|ahogad[oa]s)"
_GENTE = r"(?:personas|viajeros|viajeras|pasajeros|pasajeras|ocupantes|trabajador[ea]s|operarios|tripulantes|marineros|conductor[ea]s|camioneros|maquinistas|pilotos|peatones|ninos|ninas|menores|jovenes|turistas|hombres|mujeres|migrantes|estudiantes|escolares)"
_COSA = r"(?:tren|metro|autobus|autocar|aeropuerto|estacion|avion|barco|buque|ferri|ferry|puerto|puente|embajada|mercado|tunel|iglesia|mezquita|sinagoga)"
_h = r"(?:\W+\w+){0,%d}?\W+"

SI = [re.compile(x) for x in (
    _N + _h % 3 + _MUERTOS,                                                        # «tres muertos», «dos personas fallecidas»
    r"\b(?:numero|cifra|balance|recuento|total) (?:provisional )?de (?:%s|victimas)" % _MUERTOS + _h % 4 + _N,
    r"\b(?:eleva|elevan|sube|suben|asciende|ascienden|aumenta|aumentan)\b" + _h % 3 + _N + _h % 4 + _MUERTOS,
    _MUERTOS + _h % 6 + r"(?:son ya|ascienden?|suben?|elevan?|aumentan?)" + _h % 2 + _N,
    r"\b(?:mueren|fallecen|murieron|fallecieron|pierden la vida|perdieron la vida)\b" + _h % 4 + "(?:%s|%s)" % (_N, _GENTE),
    "(?:%s|%s)" % (_N, _GENTE) + _h % 3 + r"(?:mueren|fallecen|murieron|fallecieron|pierden la vida|perdieron la vida)\b",
    r"\b(?:mata|matan|cuesta la vida|causa la muerte|provoca la muerte|acaba con la vida)\b" + _h % 3 + _N,
    r"\b(?:deja|dejan|causa|causan|provoca|provocan|con) (?:%s|victimas mortales)" % _MUERTOS,
    r"\b(?:decenas|centenares|cientos|miles) de (?:herid|desaparecid|victimas)",
    r"\b(?:ataque|atentado) (?:terrorista|suicida|yihadista)|\batentados? (?:con|en|deja|causa|contra (?:un|una|el|la) (?:\w+ )?%s)\b" % _COSA,
    r"\bse estrella un avion\b.*\b%s\b" % _GENTE,
    r"\bcatastrofe (?:aerea|ferroviaria|maritima|natural|humanitaria|nuclear)|\btsunami\b|\bterremoto de magnitud [6-9]",
)]
NO = re.compile(
    r"\banivers|\b(?:un|dos|tres|\w+|\d+) (?:mes|meses|ano|anos) (?:de la|del|despues|desde|sin)\b|homenaj|recuerd|\bmemoria|funeral|minuto de silencio|"
    r"\bjuicio|\bjuez|\bjueza|\bjuzga|\bfiscal|condena|sentencia|absuel|absolv|imputad|procesad|indemniz|\btribunal|audiencia|\bsupremo|"
    r"en lo que va de|\bal ano\b|cada ano|anual|\bdurante 20\d\d|\ben 20\d\d|\bhasta (?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\b|"
    r"siniestralidad|estadistic|\bmenos (?:muert|fallecid|victimas)|\bmas (?:muertos|fallecidos|victimas) que|en (?:las )?carreteras|\bfin de semana|operacion (?:salida|retorno|especial)|"
    r"simulacro|\bplan\b|prevencion|prevenir|\bevitar|\bcrea\b.*\bdefensor|documental|pelicula|\blibro|cronica|falsa alarma|"
    r"\bque (?:dejo|causo|costo|provoco|mato|acabo)\b|amenaza|intento de|frustra|desarticula|sin (?:muertos|victimas|heridos)|ningun muerto")


def es_tragedia(titular):
    t = plano(titular)
    return not NO.search(t) and any(x.search(t) for x in SI)
