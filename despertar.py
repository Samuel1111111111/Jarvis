"""
Saber si has dicho «Jarvis», aunque el reconocimiento de voz lo escriba mal: «yarvis», «harvis», «jervis»,
«travis», «jarvi», «jar vis», «charvis»… Se compara cómo suena, no cómo se escribe.

Tres niveles (Ajustes → «Cómo de fácil reacciona a Jarvis»):
- "alta": como "normal" y, si es lo primero que dices, también palabras algo más lejanas («harveys», «yerbis»).
- "normal": la lista de palabras clave y lo que suena casi igual (una letra de diferencia).
- "estricta": solo la lista de palabras clave (para el dictado, donde un falso «Jarvis» corta el texto).
"""

import re

from ajustes import normalizar

NIVELES = ("alta", "normal", "estricta")
SALUDOS = {"hey", "ey", "ei", "eh", "oye", "oiga", "hola", "ok", "okay", "vale", "escolta", "ep", "hi", "hello"}


def sonido(palabra: str) -> str:
    """Una «clave de sonido» en castellano/catalán: jarvis, yarvis, harvis, charvis y xarvis -> JARBIS."""
    p = re.sub(r"[^a-zñç]", "", normalizar(palabra))
    if not p:
        return ""
    reglas = [
        (r"^h(?=[aeiou])", "j"),       # harvis: la h inglesa suena como j
        (r"^tr(?=a)", "j"),            # travis: lo que más sale cuando Google cree oír un nombre inglés
        (r"ll", "y"), (r"ch|sh|x|dj|dy|zh", "j"),
        (r"g(?=[ei])", "j"), (r"^y(?=[aeiou])", "j"), (r"j", "j"),
        (r"ph", "f"), (r"qu", "k"), (r"c(?=[ei])", "s"), (r"[cq]", "k"), (r"z|ç", "s"),
        (r"[vw]", "b"), (r"h", ""), (r"y(?![aeiou])", "i"), (r"ñ", "n"),
    ]
    for patron, cambio in reglas:
        p = re.sub(patron, cambio, p)
    p = re.sub(r"(.)\1+", r"\1", p)  # letras repetidas: una
    return p.upper()


JARVIS = sonido("jarvis")  # JARBIS


def _distancia(a: str, b: str) -> int:
    """Cuántas letras hay que cambiar, quitar o poner para pasar de una a otra (Levenshtein)."""
    anterior = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        actual = [i]
        for j, cb in enumerate(b, 1):
            actual.append(min(anterior[j] + 1, actual[j - 1] + 1, anterior[j - 1] + (ca != cb)))
        anterior = actual
    return anterior[-1]


def parece_jarvis(trozo: str, nivel: str = "normal", al_principio: bool = False) -> bool:
    """¿Este trozo (una palabra, o dos juntas: «jar vis») suena a «Jarvis»?"""
    if nivel == "estricta":
        return sonido(trozo) == JARVIS
    s = sonido(trozo)
    if not 4 <= len(s) <= 8:
        return False
    d = _distancia(s, JARVIS)
    if d <= 1:
        return True
    # Más lejos solo si va al principio de la frase y empieza y acaba como «Jarvis» (j… …s): «harveys», «yerbis»
    return nivel == "alta" and al_principio and d == 2 and s[0] == "J" and s[-1] == "S"


def quitar_palabra_clave(texto: str, claves: list[str], nivel: str = "normal") -> str | None:
    """Si el texto contiene «Jarvis» (o algo que suena igual), devuelve lo que va después (puede ser '').
    Si no, None."""
    palabras = texto.split()
    limpias = [normalizar(p).strip(" ,.;:!?¡¿«»\"'") for p in palabras]
    # 1) La lista de palabras clave, tal cual (la que se puede cambiar en config.json)
    for i, palabra in enumerate(limpias):
        if any(clave in palabra for clave in claves):
            return " ".join(palabras[i + 1:]).strip(" ,.")
    if nivel == "estricta":
        for i, palabra in enumerate(limpias):
            if parece_jarvis(palabra, nivel):
                return " ".join(palabras[i + 1:]).strip(" ,.")
        return None
    # 2) Lo que suena parecido: cada palabra y cada dos palabras juntas («jar vis», «yar bis»)
    for i, palabra in enumerate(limpias):
        delante = [p for p in limpias[:i] if p not in SALUDOS]
        al_principio = not delante
        if i + 1 < len(limpias) and parece_jarvis(palabra + limpias[i + 1], nivel, al_principio) \
                and not parece_jarvis(palabra, nivel, al_principio):
            if len(palabra) <= 4:  # «jar vis», no dos palabras normales que juntas se parezcan
                return " ".join(palabras[i + 2:]).strip(" ,.")
        if parece_jarvis(palabra, nivel, al_principio):
            return " ".join(palabras[i + 1:]).strip(" ,.")
    return None


def elegir_alternativa(alternativas: list[str], claves: list[str], nivel: str = "normal") -> str | None:
    """Google duda entre varias frases: si la primera no tiene «Jarvis» pero otra sí, mejor esa."""
    alternativas = [a for a in alternativas if a and a.strip()]
    if not alternativas:
        return None
    # Las más probables (más allá ya es inventar): antes la que dice «Jarvis» bien escrito que la que se le parece
    for exigencia in ("estricta", nivel):
        for alternativa in alternativas[:3]:
            if quitar_palabra_clave(alternativa, claves, exigencia) is not None:
                return alternativa
    return alternativas[0]
