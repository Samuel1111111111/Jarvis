"""Dictado: lo que dices se escribe donde tengas el cursor (Word, el correo, el Moodle, WhatsApp…), sin gastar IA.

- «Jarvis, dicta» (o la tecla Ctrl + Alt + D) y a partir de ahí todo lo que digas se escribe, sin decir «Jarvis».
- «Fin del dictado» / «fi del dictat» para acabar. «Jarvis, …» acaba el dictado y atiende la orden, como siempre.
- «Jarvis, dicta hola qué tal» escribe solo esa frase.
- Se limpia con reglas: fuera muletillas («eh», «mmm»), y «punto y aparte», «abre interrogación»… se convierten
  en signos. «Borra eso» quita lo último escrito.
"""

import re
import time

import ingles
import plataforma

from rapido import _limpiar

# ---------- Qué ha pedido ----------

_EMPEZAR = re.compile(r"^(?:dicta|dictado|modo dictado|empieza a dictar|vamos a dictar|toma dictado|"
                      r"escribe lo que (?:te )?diga|dicta'm|dictat|mode dictat|comenca a dictar|"
                      r"escriu el que (?:et )?digui)$")
_UNA_VEZ = re.compile(r"^(?:dicta|dicta'm|dictame)\s*:?\s+(?P<texto>.+)$")
_FIN = re.compile(r"^(?:jarvis )?(?:fin del dictado|fin de dictado|termina(?:r)? (?:el )?dictado|para de dictar|"
                  r"deja de dictar|sal del dictado|acaba el dictado|fi del dictat|fi de dictat|atura el dictat|"
                  r"deixa de dictar|acaba el dictat|prou de dictar|"
                  r"end (?:of )?dictation|stop dictat(?:ing|ion)|finish dictation|exit dictation|dictation off)$")
_BORRAR = re.compile(r"^(?:borra|borrar|esborra) (?:eso|lo ultimo|la ultima frase|esto|aixo|l'ultim|l'ultima frase|"
                     r"el darrer|la darrera frase)$|^(?:delete|erase|undo|scratch) (?:that|the last (?:bit|sentence|part))$")


def entender(orden: str) -> dict | None:
    """{"texto": ""} para empezar el dictado, {"texto": "…"} para escribir solo eso, o None si no va de dictar."""
    o = _limpiar(orden)
    if _EMPEZAR.match(o):
        return {"texto": ""}
    una = _UNA_VEZ.match(o)
    if una:
        import extras

        return {"texto": extras._original(orden, una["texto"])}
    return None


def es_fin(texto: str) -> bool:
    return bool(_FIN.match(_limpiar(texto)))


def es_borrar(texto: str) -> bool:
    return bool(_BORRAR.match(_limpiar(texto)))


# ---------- Limpiar lo dicho (reglas, sin IA) ----------

_A = "[aá]"
_E = "[eé]"
_I = "[ií]"
_O = "[oó]"
# (cómo se dice, qué se escribe). Primero los largos: «punto y coma» antes que «punto».
_SIGNOS = [
    (r"punto y aparte|punt i a part", ".\n"),
    (rf"nuevo p{_A}rrafo|nou par{_A}graf", "\n\n"),
    (rf"nueva l{_I}nea|salto de l{_I}nea|l{_I}nia nova|salt de l{_I}nia", "\n"),
    (r"punto y coma|punt i coma", ";"),
    (r"punto y seguido|punto final|punt i seguit|punt final", "."),
    (r"dos puntos|dos punts", ":"),
    (r"(?:punto|punt)(?=[\s.,]*$)", "."),  # «punto» solo al final de lo dicho (no «a punto de»)
    (r"(?<!\ben )(?<!\bun )(?<!\bel )(?<!\bal )(?<!\buna )(?<!\ba )coma", ","),  # no «en coma», «una coma»
    (rf"abre (?:signo de )?interrogaci{_O}n|obre (?:l')?interrogant", "¿"),
    (rf"cierra (?:signo de )?interrogaci{_O}n|tanca (?:l')?interrogant", "?"),
    (rf"abre (?:signo de )?exclamaci{_O}n|obre (?:l')?exclamaci{_O}", "¡"),
    (rf"cierra (?:signo de )?exclamaci{_O}n|tanca (?:l')?exclamaci{_O}", "!"),
    (rf"abre par{_E}ntesis|obre (?:el )?par{_E}ntesi", "("),
    (rf"cierra par{_E}ntesis|tanca (?:el )?par{_E}ntesi", ")"),
    (r"abre comillas|obre (?:les )?cometes", "«"),
    (r"cierra comillas|tanca (?:les )?cometes", "»"),
]
# En inglés (solo si Jarvis va en inglés: en castellano, «Colón» o «period» son palabras normales)
_SIGNOS_EN = [
    (r"(?:full stop|period) new paragraph", ".\n"),
    (r"new paragraph", "\n\n"),
    (r"new line|next line", "\n"),
    (r"semicolon|semi colon", ";"),
    (r"full stop", "."),
    (r"colon", ":"),
    (r"period(?=[\s.,]*$)", "."),
    (r"(?<!\ba )comma", ","),
    (r"question mark", "?"),
    (r"exclamation (?:mark|point)", "!"),
    (r"open (?:parenthesis|parentheses|bracket)", "("),
    (r"close (?:parenthesis|parentheses|bracket)", ")"),
    (r"open (?:quote|quotes|quotation marks?)", "“"),
    (r"close (?:quote|quotes|quotation marks?)|end (?:quote|quotes)|unquote", "”"),
]
# Se come la puntuación que Whisper pone alrededor de lo dicho («Punto y aparte.»); tras un signo de cierre se
# deja el punto, que puede ser el final de la frase («(opcional).»)
_PATRON_SIGNOS, _PATRON_SIGNOS_EN = (
    [(re.compile(rf"[ \t,.]*\b(?:{dicho})\b" + (r"[ \t,]*" if signo in "?!)»”" else r"[ \t,.]*"), re.I), signo)
     for dicho, signo in signos] for signos in (_SIGNOS, _SIGNOS_EN))
# Muletillas sueltas. «em» solo en castellano: en catalán es una palabra («em dic Pau»).
_MULETILLAS = re.compile(r",?\s*(?<![\w'])(?:e+h+m*|m{2,}|m+h+m+|u+h+m*|u+m+|a+h+)(?![\w'])[,…]*", re.I)
_EM = re.compile(r",?\s*(?<![\w'])e+m+(?![\w'])[,…]*", re.I)


def limpiar(texto: str, ca: bool = False, inicio: bool = True) -> str:
    """«eh hola punto y aparte qué tal» -> «Hola.\\nQué tal». inicio: si empieza frase (mayúscula al principio)."""
    t = _MULETILLAS.sub(" ", texto)
    if not ca:
        t = _EM.sub(" ", t)
    for patron, signo in _PATRON_SIGNOS_EN if ingles.ACTIVO else _PATRON_SIGNOS:
        t = patron.sub(lambda m, s=signo: f" {s} " if s in "¿¡(«“" else f"{s} ", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r" ?\n ?", "\n", t)
    t = re.sub(r"\s+([,.:;?!)»”])", r"\1", t)  # sin espacio antes de , . : ; ? ! ) » ”
    t = re.sub(r"([¿¡(«“])\s+", r"\1", t)  # ni después de ¿ ¡ ( « “
    t = re.sub(r"([.,:;])[.,]+", r"\1", t)  # «..» o «.,» de Whisper y de lo dicho
    t = re.sub(r"([?!»”])\.", r"\1", t)
    t = re.sub(r"^[ ,.;:]+", "", t)
    t = t.strip(" ")
    # Mayúscula al empezar y después de . ? ! o de un salto de línea
    t = re.sub(r"([.?!]\s+|\n)([¿¡«(“]*)(\w)", lambda m: m[1] + m[2] + m[3].upper(), t)
    if inicio:
        t = re.sub(r"^([¿¡«(“]*)(\w)", lambda m: m[1] + m[2].upper(), t)
    return t


# ---------- Escribir donde está el cursor ----------

class Escritor:
    """Escribe en la ventana que tenga el cursor (pegando, para que salgan bien las tildes y la ñ) y recuerda
    lo último que ha escrito, para «borra eso» y para separar con espacios."""

    def __init__(self):
        self.ultimo = ""
        self.anterior = ""  # lo que había justo antes de lo último (para saber si va espacio)

    def reiniciar(self) -> None:
        self.ultimo = self.anterior = ""

    def _pegar(self, texto: str) -> None:
        import pyperclip

        try:
            antes = pyperclip.paste()
        except Exception:
            antes = None
        pyperclip.copy(texto)
        plataforma.pegar()  # Ctrl + V (Cmd + V en Mac)
        time.sleep(0.25)  # que lo pegue antes de devolver el portapapeles
        if antes is not None:
            try:
                pyperclip.copy(antes)  # deja el portapapeles como estaba
            except Exception:
                pass

    def empieza_frase(self) -> bool:
        """¿Lo siguiente empieza frase? (al principio o después de . ? ! o un salto de línea)"""
        previo = (self.anterior + self.ultimo).rstrip(" ")
        return not previo or previo[-1] in ".?!\n"

    def preparar(self, texto: str) -> str:
        """Con un espacio delante si hace falta."""
        previo = self.anterior + self.ultimo
        if texto and previo and not previo[-1].isspace() and previo[-1] not in "¿¡(«“" and texto[0] not in ",.:;?!)»”\n":
            texto = " " + texto
        return texto

    def escribir(self, texto: str) -> str:
        texto = self.preparar(texto)
        if texto:
            self._pegar(texto)
            self.anterior, self.ultimo = (self.anterior + self.ultimo)[-200:], texto
        return texto

    def borrar_ultimo(self) -> bool:
        if not self.ultimo:
            return False
        import pyautogui

        pyautogui.press("backspace", presses=len(self.ultimo), interval=0)
        self.ultimo = ""
        return True

