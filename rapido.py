"""Lo que Jarvis resuelve sin preguntar a la IA: al instante y sin gastar nada de tu plan ni de tu cupo.

- Órdenes simples: la hora, la fecha, el volumen, la música y abrir atajos o programas.
- Decidir si una orden sigue con lo de antes o es otro tema (antes se le preguntaba a la IA en cada orden).
"""

import re
import time

import acciones
import idioma
import ingles
from ajustes import normalizar

DIAS, MESES = idioma.DIAS["es"], idioma.MESES["es"]

_RELLENO = r"(?:\s+(?:por favor|porfa|please|si us plau|sisplau|ahora|ara|ya))*"
_HORA = re.compile(r"^(?:(?:me )?(?:dices|puedes decir(?:me)?) |(?:em )?(?:dius|pots dir(?:-me)?) |"
                   r"(?:digues(?:-me)?|digue'm) )?(?:que hora es|que hora tenemos|la hora|l'hora|"
                   r"what time is it|quina hora es|quina hora tenim)" + _RELLENO + "$")
_FECHA = re.compile(r"^(?:que dia es(?: hoy)?|a que (?:dia )?estamos(?: hoy)?|que fecha es(?: hoy)?|"
                    r"en que dia estamos|what day is (?:it|today)|"
                    r"quin dia es(?: avui)?|a quin dia (?:som|estem)(?: avui)?|quina data es(?: avui)?|"
                    r"a quants (?:som|estem)(?: avui)?)" + _RELLENO + "$")
_UN_POCO = r"(?: un poco| mas| una mica| mes)?"
_MULTIMEDIA = [
    (re.compile(r"^(?:sube|subir|subeme|aumenta|puja|apuja|apujar|puja'm)" + _UN_POCO +
                r" (?:el )?(?:volumen|sonido|volum|so)" + _UN_POCO + r"$|^(?:mas|mes) (?:volumen|alto|volum|fort)$"),
     "subir_volumen"),
    (re.compile(r"^(?:baja|bajar|bajame|reduce|abaixa|baixa|abaixar)" + _UN_POCO +
                r" (?:el )?(?:volumen|sonido|volum|so)" + _UN_POCO + r"$|^(?:menos|menys) (?:volumen|alto|volum)$|"
                r"^(?:mas|mes) (?:bajo|baix)$"), "bajar_volumen"),
    (re.compile(r"^(?:silencia(?:r)?(?: el (?:pc|ordenador|sonido)| l'ordinador| el so)?|quita el sonido|mute|"
                r"quita el silencio|activa el sonido|treu el so|torna a posar el so)$"), "silenciar"),
    (re.compile(r"^(?:pausa|pausar|para|parar|pon|reanuda|continua|sigue con|atura|posa|repren)? ?(?:la )?"
                r"(?:musica|cancion|video|canco)$|^(?:pausa|play|stop|reanuda|atura)$"), "play_pausa"),
    (re.compile(r"^(?:pon |pasa a |posa |passa a )?(?:la )?(?:siguiente|proxima|seguent|propera) "
                r"(?:cancion|pista|video|canco)$|^(?:pasa|salta|passa)(?: de)? (?:cancion|pista|canco)$|"
                r"^(?:siguiente|seguent)$"), "siguiente"),
    (re.compile(r"^(?:pon |vuelve a |posa |torna a )?(?:la )?(?:cancion|pista|canco) anterior$|^anterior$"),
     "anterior"),
]
_RESPUESTAS = {"subir_volumen": ("Subido.", "Apujat."), "bajar_volumen": ("Bajado.", "Abaixat."),
               "silenciar": ("Hecho.", "Fet."), "play_pausa": ("Hecho.", "Fet."),
               "siguiente": ("Siguiente.", "Següent."), "anterior": ("Anterior.", "Anterior.")}
_RESPUESTAS_EN = {"subir_volumen": "Volume up.", "bajar_volumen": "Volume down.", "silenciar": "Done.",
                  "play_pausa": "Done.", "siguiente": "Next.", "anterior": "Previous."}


def _limpiar(orden: str) -> str:
    o = normalizar(orden).strip(" .,;:!?¡¿")
    o = re.sub(r"\b(por favor|porfa|please|si us plau|sisplau|si et plau)\b", "", o)
    return " ".join(o.replace(",", " ").split())


def orden_directa(orden: str, ca: bool = False) -> str | None:
    """Si la orden es simple, la hace y devuelve lo que hay que decir (en catalán si ca). Si no, None (y se
    pregunta a la IA)."""
    o = _limpiar(orden)
    if not o:
        return None
    ahora = time.localtime()
    if _HORA.match(o):
        return idioma.hora_dicha(ahora.tm_hour, ahora.tm_min, ca)
    if _FECHA.match(o):
        return idioma.fecha_dicha(ahora.tm_wday, ahora.tm_mday, ahora.tm_mon, ahora.tm_year, ca)
    for patron, accion in _MULTIMEDIA:
        if patron.match(o):
            resultado = acciones.control_multimedia(accion)
            if resultado.startswith("Error"):
                return resultado.removeprefix("Error: ")
            return _RESPUESTAS_EN[accion] if ingles.ACTIVO else _RESPUESTAS[accion][ca]
    directa = acciones.accion_directa(o, orden)
    if directa and directa["tipo"] in ("abrir_atajo", "abrir_aplicacion", "abrir_web"):
        resultado = acciones.ACCIONES[directa["tipo"]](directa)
        if resultado.startswith("Error"):
            return None
        abriendo = "Obrint " if ca else "Abriendo "
        return re.sub(r"^(?:Abierto: |Abriendo )", lambda _: abriendo, resultado).rstrip(".") + "."
    return None


# ---------- ¿Sigue con lo de antes o es otro tema? ----------

_VACIAS = set("""el la los las un una unos unas de del al a en y o u que se me te le les lo nos os mi mis tu tus su
sus es son esta este esto eso esa ese con por para como pero mas muy ya hay ha he has han ser estar
the and or to of in on for is are it this that what how jarvis hola gracias vale bueno pues
els les uns unes dels als amb per perque com molt hi aixo aquest aquesta aquell aquella ho meu meva teu teva
seu seva tambe pero doncs ara gracies""".split())
_SIGUE = re.compile(
    r"^(?:y|e|tambien|ademas|otra vez|otra|otro|mas|eso|esto|esa|ese|esas|esos|lo|le|les|ahora|"
    r"entonces|pero|vale|ok|si|no|sigue|continua|repite|repitelo|y si|en vez|mejor|cambia|quita|hazlo|"
    r"el siguiente|la siguiente|el primero|la primera|el segundo|la segunda|el ultimo|la ultima|"
    r"and|also|then|what about|it|that|"
    r"i|tambe|a mes|una altra|un altre|aixo|ho|doncs|llavors|i si|millor|canvia|treu|fes-ho|torna-ho|"
    r"el seguent|la seguent|el primer|la primera|el segon|la segona|l'ultim|l'ultima)\b")
_NUEVO = re.compile(r"\b(?:otra cosa|cambiando de tema|cambio de tema|nueva pregunta|nuevo tema|"
                    r"olvida (?:eso|lo anterior)|empieza de nuevo|another thing|new topic|"
                    r"una altra cosa|canviant de tema|canvi de tema|nova pregunta|nou tema|oblida(?: aixo|-ho)|"
                    r"comenca de nou)\b")
_ENCLITICO = re.compile(r"^\w{2,}(?:me|te|se|nos)?(?:lo|la|los|las)$|"  # ábrelo, léemela, mándaselo…
                        r"^\w{2,}(?:-(?:me|te|se|nos|vos))?-(?:ho|lo|la|los|les|n|hi)$|^\w{2,}'(?:l|ls|n|m)$")  # obre-ho, llegeix-me-la, fes-ho
_NO_ENCLITICO = {"hola", "escuela", "vela", "sala", "bola", "cola", "tela", "isla", "perla", "regla", "abuela"}


def _palabras(texto: str) -> set[str]:
    return {w for w in re.findall(r"\w+", normalizar(texto)) if len(w) >= 4 and w not in _VACIAS}


def sigue_el_tema(anterior: tuple[str, str] | None, texto: str) -> bool:
    """Con reglas, sin IA: ¿la orden nueva sigue con el último intercambio (pregunta, respuesta)?"""
    if not anterior:
        return False
    o = _limpiar(texto)
    if not o:
        return True
    if _NUEVO.search(o):
        return False
    primera = o.split()[0]
    if _SIGUE.match(o) or (_ENCLITICO.match(primera) and primera not in _NO_ENCLITICO):
        return True
    return bool(_palabras(o) & _palabras(" ".join(anterior)))
