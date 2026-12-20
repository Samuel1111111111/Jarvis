"""Extras que no gastan IA de la nube: recordatorios, el tiempo, el resumen de la mañana, la memoria automática
(con la IA de tu PC) y el contador de ahorro.
"""

import datetime
import json
import re
import threading
import time
import urllib.parse
import urllib.request

import acciones
import ingles
import ajustes
from ajustes import normalizar
import idioma
from rapido import _limpiar

# ---------- Números dichos con palabras (en castellano y en catalán) ----------

_NUMEROS = {"un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
            "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15,
            "dieciseis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19, "veinte": 20,
            "veinticinco": 25, "treinta": 30, "cuarenta": 40, "cuarenta y cinco": 45, "cincuenta": 50,
            "sesenta": 60, "noventa": 90,
            "dues": 2, "quatre": 4, "cinc": 5, "sis": 6, "set": 7, "vuit": 8, "nou": 9, "deu": 10, "onze": 11,
            "dotze": 12, "tretze": 13, "catorze": 14, "quinze": 15, "setze": 16, "disset": 17, "divuit": 18,
            "dinou": 19, "vint": 20, "vint-i-cinc": 25, "trenta": 30, "quaranta": 40, "quaranta-cinc": 45,
            "cinquanta": 50, "seixanta": 60, "noranta": 90}
_NUM = r"(\d+(?:[.,]\d+)?|" + "|".join(sorted(map(re.escape, _NUMEROS), key=len, reverse=True)) + r")"


def _numero(texto: str) -> float:
    texto = texto.replace(",", ".")
    return float(texto) if texto[0].isdigit() else float(_NUMEROS[texto])


def _t(ca: bool, castellano: str, catalan: str, en: str | None = None) -> str:
    if en is not None and ingles.ACTIVO:  # Jarvis en inglés (ver ingles.py)
        return en
    return catalan if ca else castellano


# ---------- Recordatorios y temporizadores ----------

_PIDE = re.compile(r"^(?:jarvis )?(?:avisame|recuerdame|recordarme|me avisas|me recuerdas|"
                   r"pon(?:me)?(?: un| una)? (?:recordatorio|aviso|alarma|temporizador)|"
                   r"(?:un |una )?(?:recordatorio|aviso|alarma|temporizador)|"
                   r"avisa'm|avisa-me|recorda'm|recorda-me|m'avises|em pots avisar|em recordes|"
                   r"posa'm(?: un| una)? (?:recordatori|avis|alarma|temporitzador)|"
                   r"(?:un |una )?(?:recordatori|avis|temporitzador))\b(?: de| que| para| per)?")
_DURACION = re.compile(
    r"\b(?:en|dentro de|de|durante|d'aqui a|durant)\s+(?:"
    r"(?P<media>media hora|mitja hora)|(?P<cuarto>un cuarto de hora|un quart d'hora)|"
    r"(?P<horaymedia>(?:una )?hora (?:y media|i mitja))|"
    r"(?P<n>" + _NUM[1:-1] + r")\s*(?P<unidad>segundos?|minutos?|mins?|horas?|segons?|minuts?|hores)"
    r"(?P<ymedia> y media| i mitja)?)\b")
_HORA = re.compile(
    r"\b(?:(?P<manana1>manana|dema) )?(?:a las|a la|a les) (?P<h>\d{1,2}|" +
    "|".join(sorted((k for k in _NUMEROS if k not in ("un", "uno")), key=len, reverse=True)) + r")"
    r"(?:(?::|\.| )(?P<m>\d{2}))?(?P<extra> y media| y cuarto| menos cuarto| i mitja| i quart| menys quart)?"
    r"(?: (?:de la|por la|del) (?P<parte>manana|tarde|noche|mati|tarda|nit|vespre))?(?: (?P<manana2>manana|dema))?\b")
_LISTAR = re.compile(r"^(?:que|cuales|cuantos) (?:recordatorios|avisos|alarmas|temporizadores)(?: tengo| hay| me quedan)?"
                     r"(?: puestos| pendientes)?$|^(?:dime|lee(?:me)?) (?:mis |los )?(?:recordatorios|avisos|alarmas)$|"
                     r"^(?:quins|quantes|quants) (?:recordatoris|avisos|alarmes|temporitzadors)(?: tinc| hi ha| em queden)?"
                     r"(?: posats| pendents)?$|^(?:digue'm|digues-me|llegeix(?:-me)?) (?:els )?(?:meus )?"
                     r"(?:recordatoris|avisos|alarmes)$")
_CANCELAR = re.compile(r"^(?:cancela|cancelar|borra|borrar|quita|quitar|elimina|para|parar|cancel·la|cancel.la|"
                       r"esborra|treu|atura)(?:me|'m|-me)? (?P<todos>todos |tots )?(?:el |la |los |las |mis |els |les |"
                       r"l'|meus )?(?P<que>recordatorios?|avisos?|alarmas?|temporizador(?:es)?|recordatoris?|alarmes|"
                       r"temporitzadors?)\b")
_CONECTORES = re.compile(r"^(?:(?:de|que|para|el|la|per a|per)\s+|d')|\s+(?:de|que|para|y|i|per)$")
_PLURALES = ("recordatorios", "avisos", "alarmas", "temporizadores", "recordatoris", "alarmes", "temporitzadors")


def _formato_duracion(segundos: float, ca: bool = False) -> str:
    segundos = round(segundos)
    if segundos < 60:
        return f"{segundos} {_t(ca, 'segundos', 'segons', 'seconds')}"
    minutos = round(segundos / 60)
    if minutos < 60:
        return _t(ca, "1 minuto", "1 minut", "1 minute") if minutos == 1 else f"{minutos} {_t(ca, 'minutos', 'minuts', 'minutes')}"
    horas, resto = divmod(minutos, 60)
    texto = _t(ca, "1 hora", "1 hora", "1 hour") if horas == 1 else f"{horas} {_t(ca, 'horas', 'hores', 'hours')}"
    y = _t(ca, "y", "i", "and")
    return texto + (f" {y} {_t(ca, 'media', 'mitja', 'a half')}" if resto == 30 else f" {y} {resto} {_t(ca, 'minutos', 'minuts', 'minutes')}"
                    if resto else "")


def _hora_dicha(cuando: datetime.datetime, ahora: datetime.datetime, ca: bool = False) -> str:
    hora = f"{cuando.hour}:{cuando.minute:02d}"
    a_las = _t(ca, "a las", "a la" if cuando.hour == 1 else "a les", "at")
    if cuando.date() == ahora.date():
        return f"{a_las} {hora}"
    if cuando.date() == (ahora + datetime.timedelta(days=1)).date():
        return f"{_t(ca, 'mañana', 'demà', 'tomorrow')} {a_las} {hora}"
    dia = idioma.DIAS[idioma.lengua(ca)][cuando.weekday()]
    if ingles.ACTIVO:
        return f"on {dia} the {cuando.day}{idioma.ordinal(cuando.day)} at {hora}"
    return f"el {dia} {cuando.day} {a_las} {hora}"


def entender_recordatorio(orden: str, ahora: datetime.datetime | None = None) -> dict | None:
    """«avísame en 10 minutos de sacar la pizza» / «avisa'm d'aquí a 10 minuts de treure la pizza»
    -> {"cuando": epoch, "texto": ..., "temporizador": ...}."""
    ahora = ahora or datetime.datetime.now()
    o = _limpiar(orden)
    pide = _PIDE.match(o)
    if not pide:
        return None
    temporizador = ""
    d = _DURACION.search(o)
    h = _HORA.search(o) if not d else None
    if d:
        if d["media"]:
            segundos = 1800
        elif d["cuarto"]:
            segundos = 900
        elif d["horaymedia"]:
            segundos = 5400
        else:
            n, unidad = _numero(d["n"]), d["unidad"]
            segundos = n * (1 if unidad.startswith("seg") else 3600 if unidad.startswith("hor") else 60)
            if d["ymedia"]:
                segundos += 1800 if unidad.startswith("hor") else 30
        if not 1 <= segundos <= 7 * 24 * 3600:
            return None
        cuando = ahora + datetime.timedelta(seconds=segundos)
        temporizador = _formato_duracion(segundos)
        quitar = d.span()
    elif h:
        hora = int(h["h"]) if h["h"].isdigit() else int(_NUMEROS[h["h"]])
        minuto = int(h["m"] or 0)
        extra = (h["extra"] or "").strip()
        if extra in ("y media", "i mitja"):
            minuto = 30
        elif extra in ("y cuarto", "i quart"):
            minuto = 15
        elif extra in ("menos cuarto", "menys quart"):
            hora, minuto = hora - 1, 45
        parte = h["parte"]
        if parte in ("tarde", "noche", "tarda", "nit", "vespre") and hora < 12:
            hora += 12
        if not (0 <= hora <= 23 and 0 <= minuto <= 59):
            return None
        cuando = ahora.replace(hour=hora, minute=minuto, second=0, microsecond=0)
        if h["manana1"] or h["manana2"]:
            cuando += datetime.timedelta(days=1)
        elif cuando <= ahora:
            # «a las 6» a las 15:00 son las 18:00; si ya ha pasado del todo, mañana
            if not parte and hora < 12 and cuando + datetime.timedelta(hours=12) > ahora:
                cuando += datetime.timedelta(hours=12)
            else:
                cuando += datetime.timedelta(days=1)
        quitar = h.span()
    else:
        return None
    texto = (o[pide.end():quitar[0]] + " " + o[quitar[1]:]).strip()
    for _ in range(3):
        texto = _CONECTORES.sub("", texto).strip()
    r = {"cuando": cuando.timestamp(), "texto": _original(orden, texto), "temporizador": temporizador if not texto else ""}
    if r["temporizador"]:
        r["duracion"] = segundos
    return r


def _original(orden: str, fragmento: str) -> str:
    """El fragmento tal como se dijo (con sus acentos y mayúsculas), para que la voz lo lea bien."""
    plano = "".join((normalizar(c) or c)[:1] if c.strip() else c for c in orden)
    patron = r"[\s,]+".join(map(re.escape, fragmento.split()))
    m = re.search(patron, plano) if patron else None
    return orden[m.start():m.end()] if m else fragmento


def _pendientes(config: dict) -> list[dict]:
    return sorted(config.setdefault("recordatorios", []), key=lambda r: r["cuando"])


def _temporizador(r: dict, ca: bool) -> str:
    return _formato_duracion(r["duracion"], ca) if r.get("duracion") else r["temporizador"]


def anadir_recordatorio(config: dict, r: dict, ca: bool = False) -> str:
    if ca:
        r["ca"] = True  # el aviso también será en catalán
    config.setdefault("recordatorios", []).append(r)
    ajustes.guardar(config)
    ahora = datetime.datetime.now()
    cuando = datetime.datetime.fromtimestamp(r["cuando"])
    if r["temporizador"]:
        return _t(ca, f"Temporizador de {_temporizador(r, ca)} en marcha.", f"Temporitzador de {_temporizador(r, ca)} en marxa.", f"{_temporizador(r, ca)} timer started.")
    falta = r["cuando"] - ahora.timestamp()
    if falta < 3600:
        cuando_dicho = _t(ca, "dentro de ", "d'aquí a ", "in ") + _formato_duracion(falta, ca)
    else:
        cuando_dicho = _hora_dicha(cuando, ahora, ca)
    vale = _t(ca, "Vale, te aviso", "D'acord, t'avisaré", "OK, I'll remind you")
    return f"{vale} {cuando_dicho}: {r['texto']}." if r["texto"] else f"{vale} {cuando_dicho}."


def recordatorio_desde_ia(valor: str) -> str:
    """La acción «recordatorio» de la IA: «AAAA-MM-DD HH:MM | qué hay que recordar»."""
    fecha, _, texto = valor.partition("|")
    try:
        cuando = datetime.datetime.strptime(fecha.strip(), "%Y-%m-%d %H:%M")
    except ValueError:
        return "Error: no he entendido para cuándo es el recordatorio."
    if cuando <= datetime.datetime.now():
        return "Error: esa hora ya ha pasado."
    texto = texto.strip()
    anadir_recordatorio(acciones.config, {"cuando": cuando.timestamp(), "texto": texto or "lo que me pediste",
                                          "temporizador": ""}, idioma.en_catalan(acciones.config, texto))
    return "Hecho."


def orden_recordatorio(config: dict, orden: str, ca: bool = False) -> str | None:
    """Poner, listar o cancelar recordatorios sin IA. None si la orden no va de eso (o no se entiende)."""
    o = _limpiar(orden)
    if _LISTAR.match(o):
        pendientes = _pendientes(config)
        if not pendientes:
            return _t(ca, "No tienes ningún recordatorio.", "No tens cap recordatori.", "You have no reminders.")
        ahora = datetime.datetime.now()
        partes = []
        for r in pendientes[:5]:
            que = r["texto"] or (_t(ca, "el temporizador de ", "el temporitzador de ", "the timer for ") + _temporizador(r, ca)
                                 if r["temporizador"] else _t(ca, "un aviso", "un avís", "a reminder"))
            partes.append(f"{_hora_dicha(datetime.datetime.fromtimestamp(r['cuando']), ahora, ca)}, {que}")
        return _t(ca, f"Tienes {len(pendientes)}: ", f"En tens {len(pendientes)}: ", f"You have {len(pendientes)}: ") + "; ".join(partes) + "."
    c = _CANCELAR.match(o)
    if c:
        pendientes = _pendientes(config)
        if not pendientes:
            return _t(ca, "No tenías ningún recordatorio.", "No tenies cap recordatori.", "You didn't have any reminders.")
        if c["todos"] or c["que"] in _PLURALES:
            config["recordatorios"] = []
            ajustes.guardar(config)
            return _t(ca, "Hecho, los he quitado todos.", "Fet, els he tret tots.", "Done, I've removed them all.")
        if c["que"].startswith("temporiz") or c["que"].startswith("temporitz"):
            quitar = next((r for r in pendientes if r["temporizador"]), pendientes[0])
        else:
            quitar = pendientes[0]
        config["recordatorios"] = [r for r in pendientes if r is not quitar]
        ajustes.guardar(config)
        return _t(ca, "Hecho, lo he quitado.", "Fet, l'he tret.", "Done, I've removed it.")
    r = entender_recordatorio(orden)
    if r is None:
        return None
    return anadir_recordatorio(config, r, ca)


def aviso_de(r: dict, tarde: bool = False) -> str:
    ca = bool(r.get("ca"))
    if r["temporizador"]:
        return _t(ca, f"¡Tiempo! Ya han pasado {_temporizador(r, ca)}.", f"Temps! Ja han passat {_temporizador(r, ca)}.", f"Time's up! {_temporizador(r, ca)} have passed.")
    if not r["texto"]:
        hora = datetime.datetime.fromtimestamp(r["cuando"])
        if ingles.ACTIVO:
            return f"It's {hora.hour}:{hora.minute:02d}; you asked me to let you know."
        if ca:
            return f"{'És la' if hora.hour == 1 else 'Són les'} {hora.hour}:{hora.minute:02d}; em vas demanar que t'avisés."
        return f"Son las {hora.hour}:{hora.minute:02d}; me pediste que te avisara."
    if tarde:
        inicio = _t(ca, "Mientras estaba apagado tenías que acordarte de esto: ",
                    "Mentre estava apagat t'havies de recordar d'això: ", "While I was off, you had to remember this: ")
    else:
        inicio = _t(ca, "Te recuerdo: ", "Et recordo: ", "Reminder: ")
    return inicio + r["texto"] + "."


def recordatorios_vencidos(config: dict) -> list[tuple[dict, bool]]:
    """Saca los que ya tocan: [(recordatorio, llega_tarde)]. Los muy antiguos (más de 12 h) se descartan."""
    ahora = time.time()
    todos = config.get("recordatorios", [])
    vencidos = [r for r in todos if r["cuando"] <= ahora]
    if not vencidos:
        return []
    config["recordatorios"] = [r for r in todos if r["cuando"] > ahora]
    ajustes.guardar(config)
    return [(r, ahora - r["cuando"] > 120) for r in vencidos if ahora - r["cuando"] < 12 * 3600]


# ---------- El tiempo (Open-Meteo: gratis y sin clave) ----------

_CODIGOS = {0: "despejado", 1: "casi despejado", 2: "algo nublado", 3: "nublado", 45: "con niebla", 48: "con niebla",
            51: "con llovizna", 53: "con llovizna", 55: "con llovizna", 56: "con llovizna helada", 57: "con llovizna helada",
            61: "con lluvia débil", 63: "con lluvia", 65: "con lluvia fuerte", 66: "con lluvia helada",
            67: "con lluvia helada", 71: "con nieve débil", 73: "con nieve", 75: "con mucha nieve", 77: "con nieve",
            80: "con chubascos", 81: "con chubascos", 82: "con chubascos fuertes", 85: "con nieve", 86: "con mucha nieve",
            95: "con tormenta", 96: "con tormenta y granizo", 99: "con tormenta y granizo"}
_CODIGOS_CA = {0: "serè", 1: "gairebé serè", 2: "una mica ennuvolat", 3: "ennuvolat", 45: "amb boira", 48: "amb boira",
               51: "amb plugim", 53: "amb plugim", 55: "amb plugim", 56: "amb plugim gelat", 57: "amb plugim gelat",
               61: "amb pluja feble", 63: "amb pluja", 65: "amb pluja forta", 66: "amb pluja gelada",
               67: "amb pluja gelada", 71: "amb neu feble", 73: "amb neu", 75: "amb molta neu", 77: "amb neu",
               80: "amb ruixats", 81: "amb ruixats", 82: "amb ruixats forts", 85: "amb neu", 86: "amb molta neu",
               95: "amb tempesta", 96: "amb tempesta i calamarsa", 99: "amb tempesta i calamarsa"}
_CODIGOS_EN = {0: "clear", 1: "mostly clear", 2: "partly cloudy", 3: "cloudy", 45: "foggy", 48: "foggy",
               51: "drizzly", 53: "drizzly", 55: "drizzly", 56: "with freezing drizzle", 57: "with freezing drizzle",
               61: "with light rain", 63: "rainy", 65: "with heavy rain", 66: "with freezing rain",
               67: "with freezing rain", 71: "with light snow", 73: "snowy", 75: "with heavy snow", 77: "snowy",
               80: "showery", 81: "showery", 82: "with heavy showers", 85: "snowy", 86: "with heavy snow",
               95: "stormy", 96: "stormy with hail", 99: "stormy with hail"}


def _codigos(ca: bool) -> dict:
    return _CODIGOS_EN if ingles.ACTIVO else _CODIGOS_CA if ca else _CODIGOS


_TIEMPO = re.compile(r"^(?:que|como) (?:tiempo|temperatura|clima) (?:hace|hara|va a hacer|tenemos|hay)"
                     r"(?: (?P<cuando1>hoy|manana|ahora))?(?: en (?P<ciudad>[\w ]+?))?(?: (?P<cuando2>hoy|manana))?$|"
                     r"^(?:va a llover|llovera|lloverá)(?: (?P<cuando3>hoy|manana))?(?: en (?P<ciudad2>[\w ]+?))?"
                     r"(?: (?P<cuando4>hoy|manana))?$")
_TIEMPO_CA = re.compile(r"^(?:quin temps|quina temperatura|com) (?:fa|fara|tenim|hi ha|hi haura|fara)"
                        r"(?: (?P<cuando1>avui|dema|ara))?(?: a (?P<ciudad>[\w ]+?))?(?: (?P<cuando2>avui|dema))?$|"
                        r"^(?:plourà|ploura|plou|ha de ploure|plourà)(?: (?P<cuando3>avui|dema))?"
                        r"(?: a (?P<ciudad2>[\w ]+?))?(?: (?P<cuando4>avui|dema))?$")


def _leer_json(url: str, tiempo: float = 6) -> dict:
    peticion = urllib.request.Request(url, headers={"User-Agent": "Jarvis (asistente de voz)"})
    with urllib.request.urlopen(peticion, timeout=tiempo) as r:
        return json.loads(r.read())


def _lugar(config: dict, ciudad: str) -> dict | None:
    """{"nombre", "lat", "lon"} de la ciudad (se guarda para no buscarla cada vez)."""
    guardado = config.get("ciudad_coordenadas") or {}
    if guardado.get("buscada") == normalizar(ciudad):
        return guardado
    datos = _leer_json("https://geocoding-api.open-meteo.com/v1/search?" +
                       urllib.parse.urlencode({"name": ciudad, "count": 1, "language": "es"}))
    if not datos.get("results"):
        return None
    r = datos["results"][0]
    lugar = {"buscada": normalizar(ciudad), "nombre": r["name"], "lat": r["latitude"], "lon": r["longitude"]}
    if normalizar(ciudad) == normalizar(config.get("ciudad", "")):
        config["ciudad_coordenadas"] = lugar
        ajustes.guardar(config)
    return lugar


def _texto_lluvia(estado: str, lluvia: int | None, ca: bool) -> str:
    if lluvia is None:
        return ""
    if re.search(r"lluvia|llovizna|chubascos|tormenta|pluja|plugim|ruixats|tempesta|rain|driz|shower|storm",
                 estado) and lluvia >= 30:
        return _t(ca, f" ({lluvia} % de probabilidad de lluvia)", f" ({lluvia} % de probabilitat de pluja)", f" ({lluvia}% chance of rain)")
    if lluvia >= 60:
        return _t(ca, f", y es probable que llueva ({lluvia} %)", f", i és probable que plogui ({lluvia} %)", f", and rain is likely ({lluvia}%)")
    if lluvia >= 30:
        return _t(ca, f", y puede que llueva ({lluvia} %)", f", i potser plourà ({lluvia} %)", f", and it might rain ({lluvia}%)")
    return _t(ca, ", sin lluvia", ", sense pluja", ", no rain")


def el_tiempo(config: dict, ciudad: str = "", manana: bool = False, corto: bool = False, ca: bool = False) -> str | None:
    """El tiempo dicho en una frase, o None si no hay ciudad o no hay internet."""
    ciudad = (ciudad or config.get("ciudad", "")).strip()
    if not ciudad:
        return None
    try:
        lugar = _lugar(config, ciudad)
        if lugar is None:
            return _t(ca, f"No encuentro {ciudad.title()}.", f"No trobo {ciudad.title()}.", f"I can't find {ciudad.title()}.")
        d = _leer_json("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode({
            "latitude": lugar["lat"], "longitude": lugar["lon"], "timezone": "auto", "forecast_days": 2,
            "current": "temperature_2m,weather_code",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code"}))
    except Exception as e:
        print(f"(El tiempo: {e!r})")
        return None
    dia = 1 if manana else 0
    diario = d["daily"]
    maxima, minima = round(diario["temperature_2m_max"][dia]), round(diario["temperature_2m_min"][dia])
    lluvia = diario.get("precipitation_probability_max", [None, None])[dia]
    estado = _codigos(ca).get(diario["weather_code"][dia] if manana else d["current"]["weather_code"], "")
    texto_lluvia = _texto_lluvia(estado, lluvia, ca)
    nombre = lugar["nombre"]
    if manana:
        if ingles.ACTIVO:
            return (f"Tomorrow in {nombre}{' it will be ' + estado + ',' if estado else ''} between {minima} and "
                    f"{maxima} degrees{texto_lluvia}.")
        if ca:
            return f"Demà a {nombre}{' estarà ' + estado + ',' if estado else ''} entre {minima} i {maxima} graus{texto_lluvia}."
        return f"Mañana en {nombre}{' estará ' + estado + ',' if estado else ''} entre {minima} y {maxima} grados{texto_lluvia}."
    grados = round(d["current"]["temperature_2m"])
    if corto:
        if ingles.ACTIVO:
            return f"In {nombre}, {grados} degrees{' and ' + estado if estado else ''}; high of {maxima}{texto_lluvia}."
        if ca:
            return f"A {nombre}, {grados} graus{' i ' + estado if estado else ''}; màxima de {maxima}{texto_lluvia}."
        return f"En {nombre}, {grados} grados{' y ' + estado if estado else ''}; máxima de {maxima}{texto_lluvia}."
    if ingles.ACTIVO:
        return (f"In {nombre} it's {grados} degrees{' and ' + estado if estado else ''}. "
                f"Today, between {minima} and {maxima}{texto_lluvia}.")
    if ca:
        return (f"A {nombre} fa {grados} graus{' i està ' + estado if estado else ''}. "
                f"Avui, entre {minima} i {maxima}{texto_lluvia}.")
    return (f"En {nombre} hace {grados} grados{' y está ' + estado if estado else ''}. "
            f"Hoy, entre {minima} y {maxima}{texto_lluvia}.")


_cache_panel: dict = {}


def tiempo_para_panel(config: dict) -> dict | None:
    """El tiempo de ahora en tu ciudad para el panel de la ventana (se guarda 15 minutos), o None."""
    ciudad = config.get("ciudad", "").strip()
    if not ciudad:
        return None
    guardado = _cache_panel.get("tiempo")
    if guardado and guardado["ciudad_pedida"] == ciudad and time.time() - guardado["hora"] < 900:
        return guardado["datos"]
    try:
        lugar = _lugar(config, ciudad)
        if lugar is None:
            return None
        d = _leer_json("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode({
            "latitude": lugar["lat"], "longitude": lugar["lon"], "timezone": "auto", "forecast_days": 1,
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max"}))
    except Exception as e:
        print(f"(El tiempo del panel: {e!r})")
        _cache_panel["tiempo"] = {"ciudad_pedida": ciudad, "hora": time.time() - 600, "datos": None}  # reintenta en 5 min
        return None
    codigo = d["current"]["weather_code"]
    datos = {
        "ciudad": lugar["nombre"], "grados": round(d["current"]["temperature_2m"]),
        "humedad": d["current"].get("relative_humidity_2m"), "viento": round(d["current"].get("wind_speed_10m") or 0),
        "estado": _codigos(False).get(codigo, "").removeprefix("con ").removeprefix("with ").capitalize(),
        "codigo": codigo,
        "maxima": round(d["daily"]["temperature_2m_max"][0]), "minima": round(d["daily"]["temperature_2m_min"][0]),
        "lluvia": (d["daily"].get("precipitation_probability_max") or [None])[0],
    }
    _cache_panel["tiempo"] = {"ciudad_pedida": ciudad, "hora": time.time(), "datos": datos}
    return datos


def pendientes_para_panel(config: dict, cuantos: int = 4) -> list[dict]:
    """Los próximos recordatorios y temporizadores, con la hora ya escrita («hoy 18:30», «en 5 min»)."""
    ahora = datetime.datetime.now()
    lista = []
    for r in _pendientes(config)[:cuantos]:
        cuando = datetime.datetime.fromtimestamp(r["cuando"])
        falta = r["cuando"] - ahora.timestamp()
        en = ingles.ACTIVO
        if falta < 3600:
            hora = f"{'in' if en else 'en'} {max(1, round(falta / 60))} min"
        elif cuando.date() == ahora.date():
            hora = f"{'today' if en else 'hoy'} {cuando:%H:%M}"
        elif cuando.date() == ahora.date() + datetime.timedelta(days=1):
            hora = f"{'tomorrow' if en else 'mañana'} {cuando:%H:%M}"
        else:
            hora = f"{cuando:%m/%d %H:%M}" if en else f"{cuando:%d/%m %H:%M}"
        texto = r.get("texto") or (_t(False, "Temporizador de {}", "", "{} timer").format(_temporizador(r, False))
                                   if r.get("temporizador") else _t(False, "Aviso", "", "Reminder"))
        lista.append({"texto": texto, "hora": hora})
    return lista


def orden_tiempo(config: dict, orden: str, ca: bool = False) -> str | None:
    o = _limpiar(orden)
    m = _TIEMPO.match(o) or _TIEMPO_CA.match(o)
    if not m:
        return None
    ciudad = (m["ciudad"] or m["ciudad2"] or "").strip()
    manana = bool({"manana", "dema"} & {m["cuando1"], m["cuando2"], m["cuando3"], m["cuando4"]})
    return el_tiempo(config, ciudad, manana, ca=ca)  # None (sin ciudad o sin internet): que conteste la IA


# ---------- El resumen de la mañana ----------

_RESUMEN = re.compile(r"^(?:jarvis )?(?:buenos dias(?: jarvis)?|bon dia(?: jarvis)?|good morning|"
                      r"(?:dame |dime |hazme )?(?:el )?resumen(?: del dia| de hoy| de la manana)?|que tengo hoy|"
                      r"(?:fes-me |dona'm |digues-me |digue'm )?(?:el )?resum(?: del dia| d'avui| del mati)?|"
                      r"que tinc avui)$")


def resumen(config: dict, saludo: bool = True, ca: bool = False) -> str:
    ahora = datetime.datetime.now()
    hora = idioma.hora_dicha(ahora.hour, ahora.minute, ca).rstrip(".")
    dia = idioma.DIAS[idioma.lengua(ca)][ahora.weekday()]
    trato = tratamiento(config, ca)
    buenos = (_t(ca, "Buenos días", "Bon dia", "Good morning") + (f", {trato}. " if trato else ". ")
              if saludo and 5 <= ahora.hour < 14 else "")
    if ingles.ACTIVO:  # «Good morning, sir. It's 8:15, Monday the 21st of December.»
        partes = [f"{buenos}{hora}, {dia} the {ahora.day}{idioma.ordinal(ahora.day)} of "
                  f"{idioma.MESES['en'][ahora.month - 1]}."]
    else:
        partes = [f"{buenos}{hora}, {dia} {ahora.day} {idioma.de_mes(ahora.month, ca)}."]
    tiempo = el_tiempo(config, corto=True, ca=ca)
    if tiempo:
        partes.append(tiempo)
    hoy = [r for r in _pendientes(config)
           if datetime.datetime.fromtimestamp(r["cuando"]).date() == ahora.date() and not r["temporizador"]]
    if hoy:
        a_las = _t(ca, "a las", "a les", "at")
        lista = "; ".join(f"{a_las} {datetime.datetime.fromtimestamp(r['cuando']):%H:%M}, "
                          f"{r['texto'] or _t(ca, 'un aviso', 'un avís', 'a reminder')}" for r in hoy[:4])
        partes.append(_t(ca, f"Hoy tienes: {lista}.", f"Avui tens: {lista}.", f"Today you have: {lista}."))
    elif saludo:
        partes.append(_t(ca, "No tienes recordatorios para hoy.", "No tens recordatoris per avui.", "You have no reminders for today."))
    if config.get("noticias_resumen", True):
        noticias = titulares(config, ca)
        if noticias:
            partes.append(_t(ca, "En las noticias: ", "A les notícies: ", "In the news: ") + ". ".join(noticias) + ".")
    return " ".join(partes)


# ---------- Rutinas a una hora (las tareas programadas de OpenJarvis, a la manera de Jarvis) ----------

LETRAS_DIAS = "LMXJVSD"


def horario_valido(datos) -> dict | None:
    """{"hora": "HH:MM", "dias": [0..6]} limpio, o None si no está bien."""
    if not isinstance(datos, dict):
        return None
    hora = str(datos.get("hora") or "").strip()
    m = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", hora)
    dias = sorted({int(d) for d in datos.get("dias", range(7)) if str(d).isdigit() and 0 <= int(d) <= 6})
    if not m or not dias:
        return None
    return {"hora": f"{int(m[1]):02d}:{m[2]}", "dias": dias}


def rutinas_que_tocan(config: dict, ahora: datetime.datetime | None = None) -> list[str]:
    """Las rutinas cuya hora ya ha llegado hoy (hasta una hora tarde, por si el PC estaba dormido) y que aún no se
    han hecho hoy. Las apunta como hechas para no repetirlas."""
    ahora = ahora or datetime.datetime.now()
    hoy = ahora.date().isoformat()
    hechas = config.setdefault("horarios_hechos", {})
    tocan = []
    for nombre, datos in (config.get("horarios") or {}).items():
        h = horario_valido(datos)
        if h is None or nombre not in config.get("rutinas", {}) or ahora.weekday() not in h["dias"]:
            continue
        hora, minuto = map(int, h["hora"].split(":"))
        cuando = ahora.replace(hour=hora, minute=minuto, second=0, microsecond=0)
        if hechas.get(nombre) != hoy and cuando <= ahora < cuando + datetime.timedelta(hours=1):
            hechas[nombre] = hoy
            tocan.append(nombre)
    if tocan:
        ajustes.guardar(config)
    return tocan


# ---------- Titulares para el resumen (RSS, sin clave; idea del «morning digest» de OpenJarvis) ----------

NOTICIAS_POR_DEFECTO = {"es": "https://news.google.com/rss?hl=es&gl=ES&ceid=ES:es",
                        "ca": "https://news.google.com/rss?hl=ca&gl=ES&ceid=ES:ca",
                        "en": "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en"}
_titulares_guardados: dict = {}  # url -> (cuándo, titulares): no se piden más de una vez cada 30 minutos


def _leer_titulares(xml: bytes, cuantos: int) -> list[str]:
    import xml.etree.ElementTree as ET

    raiz = ET.fromstring(xml)
    titulos = [t.text or "" for t in raiz.iter("title")][1:]  # el primero es el nombre del canal
    if not titulos:  # Atom
        titulos = [t.text or "" for t in raiz.iter("{http://www.w3.org/2005/Atom}title")][1:]
    vistos, salen = set(), []
    for t in titulos:
        t = re.sub(r"\s+[-–|]\s+[^-–|]{2,40}$", "", " ".join(t.split()))  # «… - El País»: sin el periódico
        if t and normalizar(t) not in vistos:
            vistos.add(normalizar(t))
            salen.append(t.rstrip("."))
        if len(salen) >= cuantos:
            break
    return salen


def titulares(config: dict, ca: bool = False, cuantos: int = 3) -> list[str]:
    url = (config.get("noticias_url") or "").strip() or NOTICIAS_POR_DEFECTO[idioma.lengua(ca)]
    guardado = _titulares_guardados.get(url)
    if guardado and time.time() - guardado[0] < 1800:
        return guardado[1][:cuantos]
    try:
        peticion = urllib.request.Request(url, headers={"User-Agent": "Jarvis (asistente de voz)"})
        with urllib.request.urlopen(peticion, timeout=5) as r:
            lista = _leer_titulares(r.read(2_000_000), 6)
    except Exception:
        return []
    _titulares_guardados[url] = (time.time(), lista)
    return lista[:cuantos]


def tratamiento(config: dict, ca: bool = False) -> str:
    """Cómo quiere que le llame («señor», «Samuel»…), o "" si no quiere nada."""
    t = " ".join((config.get("tratamiento") or "").split())
    if ingles.ACTIVO:
        return {"señor": "sir", "senor": "sir", "señora": "madam", "senora": "madam", "señorita": "miss",
                "jefe": "boss", "jefa": "boss"}.get(t.lower(), t)
    if ca:
        t = {"señor": "senyor", "señora": "senyora", "señorita": "senyoreta", "jefe": "cap",
             "jefa": "cap"}.get(t.lower(), t)
    return t


def orden_resumen(config: dict, orden: str, ca: bool = False) -> str | None:
    return resumen(config, ca=ca) if _RESUMEN.match(_limpiar(orden)) else None


def toca_resumen_al_encender(config: dict) -> bool:
    """Una vez al día, si enciendes Jarvis por la mañana (y está activado)."""
    ahora = datetime.datetime.now()
    hoy = ahora.date().isoformat()
    if not config.get("resumen_al_encender", True) or not 5 <= ahora.hour < 12 or config.get("ultimo_resumen") == hoy:
        return False
    config["ultimo_resumen"] = hoy
    ajustes.guardar(config)
    return True


_GASTO = re.compile(r"^(?:cuanto|que) (?:has|ha|hemos) gastado(?: (?:en )?(?:la ultima (?:tarea|orden)|eso|esto))?$|"
                    r"^(?:cuanto|que) (?:ha )?gast(?:o|ado) (?:la ultima (?:tarea|orden)|eso)$|"
                    r"^(?:quant|que) (?:has|ha|hem) gastat(?: (?:en )?(?:l'ultima (?:tasca|ordre)|aixo))?$|"
                    r"^(?:quant|que) (?:ha )?gastat (?:l'ultima (?:tasca|ordre)|aixo)$")


def orden_gasto(config: dict, orden: str, ca: bool = False) -> str | None:
    if not _GASTO.match(_limpiar(orden)):
        return None
    import cerebros

    return cerebros.gasto_dicho(cerebros.ULTIMO_GASTO, ca)


def orden_sin_ia(config: dict, orden: str, ca: bool | None = None) -> str | None:
    """Lo que Jarvis contesta solo (recordatorios, el tiempo, el resumen, notas, música, apagar…), en castellano o
    en catalán según cómo le hayas hablado. None si hay que preguntar a la IA."""
    import ordenes

    if ca is None:
        ca = idioma.en_catalan(config, orden)
    for funcion in (orden_recordatorio, orden_resumen, orden_tiempo, orden_gasto, *ordenes.TODAS):
        respuesta = funcion(config, orden, ca)
        if respuesta:
            return respuesta
    return None


# ---------- Memoria automática (con la IA de tu PC, gratis) ----------

_DATO_PERSONAL = re.compile(
    r"\b(?:me llamo|mi nombre|soy de|soy un|soy una|vivo en|estudio|trabajo (?:en|de|como)|tengo \d+ anos|"
    r"mi (?:novia|novio|pareja|mujer|marido|madre|padre|hermano|hermana|hijo|hija|perro|gato|profe|profesor|jefe|"
    r"cumpleanos|clase|curso|instituto|universidad|equipo|correo|movil)|mis (?:clases|padres|hermanos|hijos)|"
    r"me gusta|me encanta|odio|prefiero|soy alergico|soy alergica|no como|no puedo comer|"
    r"my name|i'?m from|i live in|i study|i work (?:at|in|as)|i'?m \d+ years|"
    r"my (?:girlfriend|boyfriend|partner|wife|husband|mum|mom|mother|dad|father|brother|sister|son|daughter|dog|cat|"
    r"teacher|boss|birthday|class|course|school|college|university|team|email|phone)|"
    r"i (?:like|love|hate|prefer)|i'?m allergic|i don'?t eat|i can'?t eat)\b")
_LENGUA_MEMORIA = {False: "español («Se llama Samuel», «Estudia Xarxes Locals los martes»)",
                   True: "inglés («His name is Alex», «He studies networking on Tuesdays»)"}
_INSTRUCCIONES_MEMORIA = """Lee lo que ha dicho el usuario a su asistente de voz y saca SOLO datos personales que
sigan siendo ciertos dentro de meses (nombre, dónde vive o estudia, gustos fuertes, alergias, nombres de familiares,
horarios fijos). Nada de peticiones del momento, opiniones pasajeras ni cosas que ya estén en «Ya sabido».
Escribe cada dato corto, en tercera persona y en {lengua}.
Contesta SOLO con JSON: {"datos": ["...", "..."]} (lista vacía si no hay nada que valga la pena)."""


def aprender(config: dict, dicho: str) -> list[str]:
    """Si el usuario ha contado algo de sí mismo, la IA de su PC lo apunta en la memoria. Devuelve lo apuntado."""
    if not config.get("memoria_automatica", True) or not config.get("ia_local"):
        return []
    if not _DATO_PERSONAL.search(normalizar(dicho)):
        return []
    import cerebros

    modelo = (config.get("modelo_local") or "qwen3:8b").strip()
    sabido = "\n".join(f"- {m}" for m in config.get("memoria", [])) or "(nada)"
    pedir = f"Ya sabido:\n{sabido}\n\nLo que ha dicho el usuario:\n{dicho}"
    if modelo.lower().startswith("qwen3"):
        pedir += "\n/no_think"
    cuerpo = {"model": modelo, "temperature": 0, "response_format": {"type": "json_object"},
              "messages": [{"role": "system", "content": _INSTRUCCIONES_MEMORIA.replace("{lengua}", _LENGUA_MEMORIA[ingles.ACTIVO])}, {"role": "user", "content": pedir}]}
    url = cerebros.MOTORES["ollama"]["url"].rstrip("/") + "/chat/completions"
    try:
        peticion = urllib.request.Request(url, data=json.dumps(cuerpo).encode(),
                                          headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(peticion, timeout=60) as r:
            texto = json.loads(r.read())["choices"][0]["message"]["content"] or ""
        texto = re.sub(r"<think>.*?</think>", "", texto, flags=re.S).strip()
        datos = json.loads(texto[texto.find("{"):texto.rfind("}") + 1]).get("datos", [])
    except Exception as e:
        print(f"(Memoria automática: {e!r})")
        return []
    apuntados = []
    for dato in datos[:3]:
        if isinstance(dato, str) and 3 < len(dato.strip()) < 200:
            antes = len(config.get("memoria", []))
            acciones.recordar(dato.strip())
            if len(config.get("memoria", [])) > antes:
                apuntados.append(dato.strip())
    return apuntados


def aprender_en_segundo_plano(config: dict, dicho: str, al_apuntar=None) -> None:
    def trabajo():
        apuntados = aprender(config, dicho)
        if apuntados and al_apuntar:
            al_apuntar(apuntados)

    threading.Thread(target=trabajo, daemon=True).start()


# ---------- Contador de ahorro ----------

TIPOS = ("sin_ia", "local", "ligero", "completo", "reserva")


def contar(config: dict, tipo: str) -> None:
    """Apunta quién ha contestado: sin IA, la IA del PC, un modelo más ligero, el completo o una reserva."""
    if tipo not in TIPOS:
        return
    hoy = datetime.date.today().isoformat()
    ahorro = config.setdefault("ahorro", {})
    if ahorro.get("fecha") != hoy:
        ahorro["fecha"], ahorro["hoy"] = hoy, {}
    for grupo in ("hoy", "siempre"):
        cuentas = ahorro.setdefault(grupo, {})
        cuentas[tipo] = cuentas.get(tipo, 0) + 1
    ajustes.guardar(config)


def ahorro_de_hoy(config: dict) -> dict:
    ahorro = config.get("ahorro", {})
    hoy = ahorro.get("hoy", {}) if ahorro.get("fecha") == datetime.date.today().isoformat() else {}
    return {"hoy": {t: hoy.get(t, 0) for t in TIPOS}, "siempre": {t: ahorro.get("siempre", {}).get(t, 0) for t in TIPOS}}
