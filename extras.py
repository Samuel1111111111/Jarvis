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
import ajustes
from ajustes import normalizar
from rapido import DIAS, MESES, _limpiar

# ---------- Números dichos con palabras ----------

_NUMEROS = {"un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
            "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15,
            "dieciseis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19, "veinte": 20,
            "veinticinco": 25, "treinta": 30, "cuarenta": 40, "cuarenta y cinco": 45, "cincuenta": 50,
            "sesenta": 60, "noventa": 90}
_NUM = r"(\d+(?:[.,]\d+)?|" + "|".join(sorted(map(re.escape, _NUMEROS), key=len, reverse=True)) + r")"


def _numero(texto: str) -> float:
    texto = texto.replace(",", ".")
    return float(texto) if texto[0].isdigit() else float(_NUMEROS[texto])


# ---------- Recordatorios y temporizadores ----------

_PIDE = re.compile(r"^(?:jarvis )?(?:avisame|recuerdame|recordarme|me avisas|me recuerdas|"
                   r"pon(?:me)?(?: un| una)? (?:recordatorio|aviso|alarma|temporizador)|"
                   r"(?:un |una )?(?:recordatorio|aviso|alarma|temporizador))\b(?: de| que| para)?")
_DURACION = re.compile(
    r"\b(?:en|dentro de|de|durante)\s+(?:"
    r"(?P<media>media hora)|(?P<cuarto>un cuarto de hora)|(?P<horaymedia>(?:una )?hora y media)|"
    r"(?P<n>" + _NUM[1:-1] + r")\s*(?P<unidad>segundos?|minutos?|mins?|horas?)(?P<ymedia> y media)?)\b")
_HORA = re.compile(
    r"\b(?:(?P<manana1>manana) )?(?:a las|a la) (?P<h>\d{1,2}|" + "|".join(k for k in _NUMEROS if k not in
                                                                         ("un", "uno")) + r")"
    r"(?:(?::|\.| )(?P<m>\d{2}))?(?P<extra> y media| y cuarto| menos cuarto)?"
    r"(?: (?:de la|por la) (?P<parte>manana|tarde|noche))?(?: (?P<manana2>manana))?\b")
_LISTAR = re.compile(r"^(?:que|cuales|cuantos) (?:recordatorios|avisos|alarmas|temporizadores)(?: tengo| hay| me quedan)?"
                     r"(?: puestos| pendientes)?$|^(?:dime|lee(?:me)?) (?:mis |los )?(?:recordatorios|avisos|alarmas)$")
_CANCELAR = re.compile(r"^(?:cancela|cancelar|borra|borrar|quita|quitar|elimina|para|parar)(?:me)? "
                       r"(?P<todos>todos )?(?:el |la |los |las |mis )?(?P<que>recordatorios?|avisos?|alarmas?|"
                       r"temporizador(?:es)?)\b")
_CONECTORES = re.compile(r"^(?:de|que|para|el|la)\s+|\s+(?:de|que|para|y)$")


def _formato_duracion(segundos: float) -> str:
    segundos = round(segundos)
    if segundos < 60:
        return f"{segundos} segundos"
    minutos = round(segundos / 60)
    if minutos < 60:
        return "1 minuto" if minutos == 1 else f"{minutos} minutos"
    horas, resto = divmod(minutos, 60)
    texto = "1 hora" if horas == 1 else f"{horas} horas"
    return texto + (" y media" if resto == 30 else f" y {resto} minutos" if resto else "")


def _hora_dicha(cuando: datetime.datetime, ahora: datetime.datetime) -> str:
    hora = f"{cuando.hour}:{cuando.minute:02d}"
    if cuando.date() == ahora.date():
        return f"a las {hora}"
    if cuando.date() == (ahora + datetime.timedelta(days=1)).date():
        return f"mañana a las {hora}"
    return f"el {DIAS[cuando.weekday()]} {cuando.day} a las {hora}"


def entender_recordatorio(orden: str, ahora: datetime.datetime | None = None) -> dict | None:
    """«avísame en 10 minutos de sacar la pizza» -> {"cuando": epoch, "texto": ..., "temporizador": ...}."""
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
            segundos = n * (1 if unidad.startswith("seg") else 3600 if unidad.startswith("hora") else 60)
            if d["ymedia"]:
                segundos += 1800 if unidad.startswith("hora") else 30
        if not 1 <= segundos <= 7 * 24 * 3600:
            return None
        cuando = ahora + datetime.timedelta(seconds=segundos)
        temporizador = _formato_duracion(segundos)
        quitar = d.span()
    elif h:
        hora = int(h["h"]) if h["h"].isdigit() else int(_NUMEROS[h["h"]])
        minuto = int(h["m"] or 0)
        extra = (h["extra"] or "").strip()
        if extra == "y media":
            minuto = 30
        elif extra == "y cuarto":
            minuto = 15
        elif extra == "menos cuarto":
            hora, minuto = hora - 1, 45
        parte = h["parte"]
        if parte in ("tarde", "noche") and hora < 12:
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
    return {"cuando": cuando.timestamp(), "texto": _original(orden, texto),
            "temporizador": temporizador if not texto else ""}


def _original(orden: str, fragmento: str) -> str:
    """El fragmento tal como se dijo (con sus acentos y mayúsculas), para que la voz lo lea bien."""
    plano = "".join((normalizar(c) or c)[:1] if c.strip() else c for c in orden)
    patron = r"[\s,]+".join(map(re.escape, fragmento.split()))
    m = re.search(patron, plano) if patron else None
    return orden[m.start():m.end()] if m else fragmento


def _pendientes(config: dict) -> list[dict]:
    return sorted(config.setdefault("recordatorios", []), key=lambda r: r["cuando"])


def anadir_recordatorio(config: dict, r: dict) -> str:
    config.setdefault("recordatorios", []).append(r)
    ajustes.guardar(config)
    ahora = datetime.datetime.now()
    cuando = datetime.datetime.fromtimestamp(r["cuando"])
    if r["temporizador"]:
        return f"Temporizador de {r['temporizador']} en marcha."
    falta = r["cuando"] - ahora.timestamp()
    cuando_dicho = f"dentro de {_formato_duracion(falta)}" if falta < 3600 else _hora_dicha(cuando, ahora)
    return f"Vale, te aviso {cuando_dicho}: {r['texto']}." if r["texto"] else f"Vale, te aviso {cuando_dicho}."


def recordatorio_desde_ia(valor: str) -> str:
    """La acción «recordatorio» de la IA: «AAAA-MM-DD HH:MM | qué hay que recordar»."""
    fecha, _, texto = valor.partition("|")
    try:
        cuando = datetime.datetime.strptime(fecha.strip(), "%Y-%m-%d %H:%M")
    except ValueError:
        return "Error: no he entendido para cuándo es el recordatorio."
    if cuando <= datetime.datetime.now():
        return "Error: esa hora ya ha pasado."
    anadir_recordatorio(acciones.config, {"cuando": cuando.timestamp(), "texto": texto.strip() or "lo que me pediste",
                                          "temporizador": ""})
    return "Hecho."


def orden_recordatorio(config: dict, orden: str) -> str | None:
    """Poner, listar o cancelar recordatorios sin IA. None si la orden no va de eso (o no se entiende)."""
    o = _limpiar(orden)
    if _LISTAR.match(o):
        pendientes = _pendientes(config)
        if not pendientes:
            return "No tienes ningún recordatorio."
        ahora = datetime.datetime.now()
        partes = [f"{_hora_dicha(datetime.datetime.fromtimestamp(r['cuando']), ahora)}, "
                  f"{r['texto'] or ('el temporizador de ' + r['temporizador'] if r['temporizador'] else 'un aviso')}"
                  for r in pendientes[:5]]
        return f"Tienes {len(pendientes)}: " + "; ".join(partes) + "."
    c = _CANCELAR.match(o)
    if c:
        pendientes = _pendientes(config)
        if not pendientes:
            return "No tenías ningún recordatorio."
        if c["todos"] or c["que"] in ("recordatorios", "avisos", "alarmas", "temporizadores"):
            config["recordatorios"] = []
            ajustes.guardar(config)
            return "Hecho, los he quitado todos."
        if c["que"].startswith("temporizador"):
            quitar = next((r for r in pendientes if r["temporizador"]), pendientes[0])
        else:
            quitar = pendientes[0]
        config["recordatorios"] = [r for r in pendientes if r is not quitar]
        ajustes.guardar(config)
        return "Hecho, lo he quitado."
    r = entender_recordatorio(orden)
    if r is None:
        return None
    return anadir_recordatorio(config, r)


def aviso_de(r: dict, tarde: bool = False) -> str:
    if r["temporizador"]:
        return f"¡Tiempo! Ya han pasado {r['temporizador']}."
    if not r["texto"]:
        hora = datetime.datetime.fromtimestamp(r["cuando"])
        return f"Son las {hora.hour}:{hora.minute:02d}; me pediste que te avisara."
    return ("Mientras estaba apagado tenías que acordarte de esto: " if tarde else "Te recuerdo: ") + r["texto"] + "."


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
_TIEMPO = re.compile(r"^(?:que|como) (?:tiempo|temperatura|clima) (?:hace|hara|va a hacer|tenemos|hay)"
                     r"(?: (?P<cuando1>hoy|manana|ahora))?(?: en (?P<ciudad>[\w ]+?))?(?: (?P<cuando2>hoy|manana))?$|"
                     r"^(?:va a llover|llovera|lloverá)(?: (?P<cuando3>hoy|manana))?(?: en (?P<ciudad2>[\w ]+?))?"
                     r"(?: (?P<cuando4>hoy|manana))?$")


def _leer_json(url: str, tiempo: float = 6) -> dict:
    peticion = urllib.request.Request(url, headers={"User-Agent": "Jarvis"})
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


def el_tiempo(config: dict, ciudad: str = "", manana: bool = False, corto: bool = False) -> str | None:
    """El tiempo dicho en una frase, o None si no hay ciudad o no hay internet."""
    ciudad = (ciudad or config.get("ciudad", "")).strip()
    if not ciudad:
        return None
    try:
        lugar = _lugar(config, ciudad)
        if lugar is None:
            return f"No encuentro {ciudad.title()}."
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
    estado = _CODIGOS.get(diario["weather_code"][dia] if manana else d["current"]["weather_code"], "")
    if lluvia is None:
        texto_lluvia = ""
    elif re.search(r"lluvia|llovizna|chubascos|tormenta", estado) and lluvia >= 30:
        texto_lluvia = f" ({lluvia} % de probabilidad de lluvia)"
    elif lluvia >= 60:
        texto_lluvia = f", y es probable que llueva ({lluvia} %)"
    elif lluvia >= 30:
        texto_lluvia = f", y puede que llueva ({lluvia} %)"
    else:
        texto_lluvia = ", sin lluvia"
    if manana:
        como = f" estará {estado}," if estado else ""
        return f"Mañana en {lugar['nombre']}{como} entre {minima} y {maxima} grados{texto_lluvia}."
    grados = round(d["current"]["temperature_2m"])
    if corto:
        return f"En {lugar['nombre']}, {grados} grados{' y ' + estado if estado else ''}; máxima de {maxima}{texto_lluvia}."
    return (f"En {lugar['nombre']} hace {grados} grados{' y está ' + estado if estado else ''}. "
            f"Hoy, entre {minima} y {maxima}{texto_lluvia}.")


def orden_tiempo(config: dict, orden: str) -> str | None:
    m = _TIEMPO.match(_limpiar(orden))
    if not m:
        return None
    ciudad = (m["ciudad"] or m["ciudad2"] or "").strip()
    manana = "manana" in (m["cuando1"], m["cuando2"], m["cuando3"], m["cuando4"])
    return el_tiempo(config, ciudad, manana)  # None (sin ciudad o sin internet): que conteste la IA


# ---------- El resumen de la mañana ----------

_RESUMEN = re.compile(r"^(?:jarvis )?(?:buenos dias(?: jarvis)?|bon dia|good morning|"
                      r"(?:dame |dime |hazme )?(?:el )?resumen(?: del dia| de hoy| de la manana)?|que tengo hoy)$")


def resumen(config: dict, saludo: bool = True) -> str:
    ahora = datetime.datetime.now()
    hora = ahora.hour % 12 or 12
    minutos = f" y {ahora.minute}" if ahora.minute else " en punto"
    partes = [("Buenos días. " if saludo and 5 <= ahora.hour < 14 else "") +
              (f"Son las {hora}{minutos}" if hora != 1 else f"Es la una{minutos}") +
              f", {DIAS[ahora.weekday()]} {ahora.day} de {MESES[ahora.month - 1]}."]
    tiempo = el_tiempo(config, corto=True)
    if tiempo:
        partes.append(tiempo)
    hoy = [r for r in _pendientes(config)
           if datetime.datetime.fromtimestamp(r["cuando"]).date() == ahora.date() and not r["temporizador"]]
    if hoy:
        lista = "; ".join(f"a las {datetime.datetime.fromtimestamp(r['cuando']):%H:%M}, {r['texto'] or 'un aviso'}"
                          for r in hoy[:4])
        partes.append(f"Hoy tienes: {lista}.")
    elif saludo:
        partes.append("No tienes recordatorios para hoy.")
    return " ".join(partes)


def orden_resumen(config: dict, orden: str) -> str | None:
    return resumen(config) if _RESUMEN.match(_limpiar(orden)) else None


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
                    r"^(?:cuanto|que) (?:ha )?gast(?:o|ado) (?:la ultima (?:tarea|orden)|eso)$")


def orden_gasto(config: dict, orden: str) -> str | None:
    if not _GASTO.match(_limpiar(orden)):
        return None
    import cerebros

    return cerebros.gasto_dicho(cerebros.ULTIMO_GASTO)


def orden_sin_ia(config: dict, orden: str) -> str | None:
    """Recordatorios, el tiempo y el resumen: lo que Jarvis contesta solo. None si hay que preguntar a la IA."""
    for funcion in (orden_recordatorio, orden_resumen, orden_tiempo, orden_gasto):
        respuesta = funcion(config, orden)
        if respuesta:
            return respuesta
    return None


# ---------- Memoria automática (con la IA de tu PC, gratis) ----------

_DATO_PERSONAL = re.compile(
    r"\b(?:me llamo|mi nombre|soy de|soy un|soy una|vivo en|estudio|trabajo (?:en|de|como)|tengo \d+ anos|"
    r"mi (?:novia|novio|pareja|mujer|marido|madre|padre|hermano|hermana|hijo|hija|perro|gato|profe|profesor|jefe|"
    r"cumpleanos|clase|curso|instituto|universidad|equipo|correo|movil)|mis (?:clases|padres|hermanos|hijos)|"
    r"me gusta|me encanta|odio|prefiero|soy alergico|soy alergica|no como|no puedo comer)\b")
_INSTRUCCIONES_MEMORIA = """Lee lo que ha dicho el usuario a su asistente de voz y saca SOLO datos personales que
sigan siendo ciertos dentro de meses (nombre, dónde vive o estudia, gustos fuertes, alergias, nombres de familiares,
horarios fijos). Nada de peticiones del momento, opiniones pasajeras ni cosas que ya estén en «Ya sabido».
Escribe cada dato corto, en tercera persona y en español («Se llama Samuel», «Estudia Xarxes Locals los martes»).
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
              "messages": [{"role": "system", "content": _INSTRUCCIONES_MEMORIA}, {"role": "user", "content": pedir}]}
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
