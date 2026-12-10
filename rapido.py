"""Lo que Jarvis resuelve sin preguntar a la IA: al instante y sin gastar nada de tu plan ni de tu cupo.

- Órdenes simples: la hora, la fecha, el volumen, la música y abrir atajos o programas.
- Decidir si una orden sigue con lo de antes o es otro tema (antes se le preguntaba a la IA en cada orden).
"""

import re
import time

import acciones
from ajustes import normalizar

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]

_RELLENO = r"(?:\s+(?:por favor|porfa|please|si us plau|ahora|ya))*"
_HORA = re.compile(r"^(?:(?:me )?(?:dices|puedes decir(?:me)?) )?(?:que hora es|que hora tenemos|la hora|"
                   r"what time is it|quina hora es)" + _RELLENO + "$")
_FECHA = re.compile(r"^(?:que dia es(?: hoy)?|a que (?:dia )?estamos(?: hoy)?|que fecha es(?: hoy)?|"
                    r"en que dia estamos|what day is (?:it|today)|quin dia es avui)" + _RELLENO + "$")
_MULTIMEDIA = [
    (re.compile(r"^(?:sube|subir|subeme|aumenta)(?: un poco| mas)? (?:el )?(?:volumen|sonido)(?: un poco| mas)?$|"
                r"^mas (?:volumen|alto)$"), "subir_volumen"),
    (re.compile(r"^(?:baja|bajar|bajame|reduce)(?: un poco| mas)? (?:el )?(?:volumen|sonido)(?: un poco| mas)?$|"
                r"^menos (?:volumen|alto)$|^mas bajo$"), "bajar_volumen"),
    (re.compile(r"^(?:silencia(?:r)?(?: el (?:pc|ordenador|sonido))?|quita el sonido|mute|"
                r"quita el silencio|activa el sonido)$"), "silenciar"),
    (re.compile(r"^(?:pausa|pausar|para|parar|pon|reanuda|continua|sigue con)? ?(?:la )?(?:musica|cancion|video)$|"
                r"^(?:pausa|play|stop|reanuda)$"), "play_pausa"),
    (re.compile(r"^(?:pon |pasa a )?(?:la )?(?:siguiente|proxima) (?:cancion|pista|video)$|"
                r"^(?:pasa|salta)(?: de)? (?:cancion|pista)$|^siguiente$"), "siguiente"),
    (re.compile(r"^(?:pon |vuelve a )?(?:la )?(?:cancion|pista) anterior$|^anterior$"), "anterior"),
]
_RESPUESTAS = {"subir_volumen": "Subido.", "bajar_volumen": "Bajado.", "silenciar": "Hecho.",
               "play_pausa": "Hecho.", "siguiente": "Siguiente.", "anterior": "Anterior."}


def _limpiar(orden: str) -> str:
    o = normalizar(orden).strip(" .,;:!?¡¿")
    o = re.sub(r"\b(por favor|porfa|please|si us plau)\b", "", o)
    return " ".join(o.replace(",", " ").split())


def orden_directa(orden: str) -> str | None:
    """Si la orden es simple, la hace y devuelve lo que hay que decir. Si no, None (y se pregunta a la IA)."""
    o = _limpiar(orden)
    if not o:
        return None
    ahora = time.localtime()
    if _HORA.match(o):
        minutos = f" y {ahora.tm_min}" if ahora.tm_min else " en punto"
        hora = ahora.tm_hour % 12 or 12
        return f"Son las {hora}{minutos}." if hora != 1 else f"Es la una{minutos}."
    if _FECHA.match(o):
        return f"Hoy es {DIAS[ahora.tm_wday]}, {ahora.tm_mday} de {MESES[ahora.tm_mon - 1]} de {ahora.tm_year}."
    for patron, accion in _MULTIMEDIA:
        if patron.match(o):
            resultado = acciones.control_multimedia(accion)
            return _RESPUESTAS[accion] if not resultado.startswith("Error") else resultado.removeprefix("Error: ")
    directa = acciones.accion_directa(o)
    if directa and directa["tipo"] in ("abrir_atajo", "abrir_aplicacion", "abrir_web"):
        resultado = acciones.ACCIONES[directa["tipo"]](directa)
        if resultado.startswith("Error"):
            return None
        return resultado.replace("Abierto: ", "Abriendo ").rstrip(".") + "."
    return None


# ---------- ¿Sigue con lo de antes o es otro tema? ----------

_VACIAS = set("""el la los las un una unos unas de del al a en y o u que se me te le les lo nos os mi mis tu tus su
sus es son esta este esto eso esa ese con por para como pero mas muy ya hay ha he has han ser estar
the and or to of in on for is are it this that what how jarvis hola gracias vale bueno pues""".split())
_SIGUE = re.compile(
    r"^(?:y|e|tambien|ademas|otra vez|otra|otro|mas|eso|esto|esa|ese|esas|esos|lo|le|les|ahora|"
    r"entonces|pero|vale|ok|si|no|sigue|continua|repite|repitelo|y si|en vez|mejor|cambia|quita|hazlo|"
    r"el siguiente|la siguiente|el primero|la primera|el segundo|la segunda|el ultimo|la ultima|"
    r"and|also|then|what about|it|that)\b")
_NUEVO = re.compile(r"\b(?:otra cosa|cambiando de tema|cambio de tema|nueva pregunta|nuevo tema|"
                    r"olvida (?:eso|lo anterior)|empieza de nuevo|another thing|new topic)\b")
_ENCLITICO = re.compile(r"^\w{2,}(?:me|te|se|nos)?(?:lo|la|los|las)$")  # ábrelo, léemela, mándaselo…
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
