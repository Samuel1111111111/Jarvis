"""Castellano o catalán: saber en cuál le hablas (sin IA) y decir la hora y la fecha en los dos."""

import re

import ingles
from ajustes import normalizar

# Palabras que solo son de una de las dos lenguas (sin acentos, como quedan tras normalizar)
_CATALAN = set("""avui dema ahir quina quin quins quines aixo aquest aquesta aquests aquestes tambe perque molt mica
gracies obre obrir puja abaixa posa engega atura seguent canco cancons ploura plou digues fes fer vull pots tinc
tens estic soc ets som amb doncs ara aleshores llavors nosaltres meu meva meus meves teu teva seu seva els dels als
uns unes on quan quant quants quantes qui res tot tots totes cap gaire adeu endavant vinga esborra cancel·la treu
llegeix notes bon bona bloqueja temps fara sisplau fet nit vespre mati tarda setmana dilluns dimarts dimecres
dijous divendres dissabte diumenge gener febrer marc maig juny juliol setembre novembre desembre hores minuts
segons mitja quart menys i les et em ens us mare pare germa germana fill filla llet aigua trucar
negre blanc vermell groc gos ordinador canco""".split())
_CASTELLANO = set("""hoy manana ayer cual cuales esto eso este estos estas tambien porque muy poco gracias abre
abreme sube baja pon ponme enciende siguiente cancion canciones llovera llueve recuerdame avisame dime explicame haz
hacer quiero puedes tengo tienes estoy soy eres somos con entonces nosotros mio mia mis tus sus los unos donde
cuando cuanto cuantos quien nada todo todos ninguno mas adios vale adelante borra cancela quita lee leeme notas
tiempo hace hara noche tarde semana lunes martes miercoles jueves viernes sabado domingo enero febrero marzo mayo
junio julio septiembre noviembre diciembre horas minutos segundos media cuarto menos el la es esta que para y las les leche agua
llamar negro blanco rojo amarillo perro madre padre hermano hermana hijo hija ordenador""".split())
# «la», «el», «es» están en las dos: pesan poco, pero desempatan hacia el castellano (lo más habitual)
_PESO_DEBIL = {"la", "el", "es", "esta", "que", "para", "les"}


def es_catalan(texto: str) -> bool:
    """¿Está en catalán? Por letras (ç, l·l, à, è, ò / ñ, á), por palabras propias de cada lengua y por el diccionario."""
    if not texto:
        return False
    bajo = texto.lower()
    puntos = 3 * len(re.findall(r"[çàèò]|l·l", bajo)) - 3 * len(re.findall(r"[ñáì]|¿|¡", bajo))
    puntos += 2 * len(re.findall(r"\b[ldmtsn]'\w", bajo))  # l'ordinador, d'aquí, m'agrada
    puntos += 2 * len(re.findall(r"\w'(?:m|n|l|ls|hi|ns)\b|\w-(?:me|te|ho|hi|ne|lo|la|los|les|nos|vos)\b", bajo))
    for palabra in re.findall(r"[a-z·]+", normalizar(bajo)):
        peso = 0.3 if palabra in _PESO_DEBIL else 1
        if palabra in _CATALAN:
            puntos += peso
        if palabra in _CASTELLANO:
            puntos -= peso
    # Y el diccionario completo de cada lengua: lo común que es cada palabra en una y en otra
    try:
        import diccionario

        lengua, margen = diccionario.lengua_de(texto)
        puntos += 2.0 * (margen if lengua == "ca" else -margen)
    except Exception as e:  # sin diccionarios, con las listas de arriba basta
        print(f"(Diccionario: {e!r})")
    return puntos > 0


def en_catalan(config: dict, texto: str) -> bool:
    """¿Contestar en catalán? Según el idioma de los ajustes y, si hablas los dos, según cómo te ha hablado."""
    idioma = config.get("idioma", "es-ES")
    if idioma == "ca-ES":
        return True
    return idioma == "es-ca" and es_catalan(texto)


def lengua_habitual(config: dict) -> str:
    """«ca» o «es»: la de los ajustes o, si hablas los dos, la última en la que le has hablado."""
    lengua = config.get("idioma", "es-ES")
    if lengua == "es-ca":
        return config.get("ultima_lengua", "es")
    return "ca" if lengua == "ca-ES" else "es"


# ---------- La hora y la fecha ----------

def lengua(ca: bool) -> str:
    """«es», «ca» o «en» (si Jarvis va en inglés, siempre «en»)."""
    return "en" if ingles.ACTIVO else "ca" if ca else "es"


def ordinal(n: int) -> str:
    """El final de un ordinal en inglés: 1st, 2nd, 3rd, 4th, 11th, 21st…"""
    return "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")


DIAS = {"en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
        "es": ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"],
        "ca": ["dilluns", "dimarts", "dimecres", "dijous", "divendres", "dissabte", "diumenge"]}
MESES = {"en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December"],
         "es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
                "noviembre", "diciembre"],
         "ca": ["gener", "febrer", "març", "abril", "maig", "juny", "juliol", "agost", "setembre", "octubre",
                "novembre", "desembre"]}


def de_mes(mes: int, ca: bool) -> str:
    """«de diciembre» / «de desembre», «d'abril», «d'agost», «d'octubre»."""
    nombre = MESES["ca" if ca else "es"][mes - 1]
    return f"d'{nombre}" if ca and nombre[0] in "aeiou" else f"de {nombre}"


def hora_dicha(hora: int, minuto: int, ca: bool) -> str:
    """«Son las 3 y 10.» / «Són les 3 i 10.»"""
    h = hora % 12 or 12
    if ingles.ACTIVO:  # «It's 3:10 pm.» / «It's 3 o'clock.»
        sufijo = "am" if hora < 12 else "pm"
        return f"It's {h}:{minuto:02d} {sufijo}." if minuto else f"It's {h} o'clock."
    if ca:
        resto = f" i {minuto}" if minuto else " en punt"
        return f"És la una{resto}." if h == 1 else f"Són les {h}{resto}."
    resto = f" y {minuto}" if minuto else " en punto"
    return f"Es la una{resto}." if h == 1 else f"Son las {h}{resto}."


def fecha_dicha(dia_semana: int, dia: int, mes: int, anio: int, ca: bool) -> str:
    if ingles.ACTIVO:
        return f"Today is {DIAS['en'][dia_semana]}, {MESES['en'][mes - 1]} {dia}{ordinal(dia)}, {anio}."
    if ca:
        return f"Avui és {DIAS['ca'][dia_semana]}, {dia} {de_mes(mes, True)} de {anio}."
    return f"Hoy es {DIAS['es'][dia_semana]}, {dia} {de_mes(mes, False)} de {anio}."


# ---------- Mientras la IA trabaja ----------

# Se dice una vez, en cuanto la IA empieza a usar una herramienta (si no, diez segundos callado parece un cuelgue).
# Cortas y de mayordomo: ni «¡ahora mismo!» ni «déjame que…». Se guardan en audio: la segunda vez suenan al instante.
FRASES_ESPERA = {"es": ["Un momento, señor.", "Comprobando.", "Enseguida, señor.", "Consultando.", "Lo miro, señor.",
                        "Un instante."],
                 "ca": ["Un moment, senyor.", "Comprovant.", "De seguida, senyor.", "Consultant.", "Ho miro, senyor.",
                        "Un instant."],
                 "en": ["One moment, sir.", "Checking.", "Right away, sir.", "Looking into it.", "On it, sir.",
                        "Just a moment."]}
_ultima_espera = {"es": "", "ca": "", "en": ""}


def frase_espera(ca: bool) -> str:
    """Una frase de espera, distinta de la última (repetir la misma es lo que hace que suene a robot)."""
    import random

    lengua = globals()["lengua"](ca)
    frase = random.choice([f for f in FRASES_ESPERA[lengua] if f != _ultima_espera[lengua]])
    _ultima_espera[lengua] = frase
    return frase


# Qué está haciendo, según la herramienta (se ve en la ventana mientras trabaja)
_HERRAMIENTAS = [
    (("websearch", "web_search", "buscar_web"), "Buscando en internet…", "Buscant a internet…", "Searching the web…"),
    (("webfetch", "leer_web"), "Leyendo la página…", "Llegint la pàgina…", "Reading the page…"),
    (("chrome", "navegador", "playwright", "browser"), "Usando el navegador…", "Fent servir el navegador…",
     "Using the browser…"),
    (("captura", "ver_pantalla", "elementos", "zoom", "screenshot"), "Mirando la pantalla…", "Mirant la pantalla…",
     "Looking at the screen…"),
    (("read", "glob", "grep", "leer_archivo", "buscar_archivos", "listar"), "Mirando tus archivos…",
     "Mirant els teus fitxers…", "Looking at your files…"),
    (("clic", "escribir", "tecla", "raton", "arrastrar", "desplazar", "command_execution"), "Usando el PC…",
     "Fent servir l'ordinador…", "Using the PC…"),
]


def que_hace(herramienta: str, ca: bool) -> str:
    nombre = herramienta.lower()
    for claves, castellano, catalan, en in _HERRAMIENTAS:
        if any(c in nombre for c in claves):
            return en if ingles.ACTIVO else catalan if ca else castellano
    return "Working…" if ingles.ACTIVO else "Treballant…" if ca else "Trabajando…"
