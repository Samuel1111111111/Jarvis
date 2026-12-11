"""
Saber si has dicho «Jarvis», aunque el reconocimiento de voz lo escriba mal o tu acento lo cambie: «yarvis»,
«harvis», «jervis», «travis», «jarvi», «jar vis», «sharvis», «jalvis», «yarbi»… Se compara cómo suena, no cómo
se escribe, y teniendo en cuenta cómo cambian los acentos:
- la j se dice de muchas formas: j de «jamón», y/ll («yarvis»), sh/ll argentina («sharvis»), x catalana
  («xarvis»), j inglesa («dyarvis», «charvis»), h inglesa («harvis»), g («garvis»);
- la r se la comen el inglés británico y algunos acentos («jahvis», «javis»), o se vuelve l («jalvis», Caribe);
- la s final se aspira o se pierde («jarvi», «jarvih», Andalucía, Canarias, Caribe) o suena sh («jarvish»);
- las vocales cambian con el acento («jervis», «jorvis», «yirvis») o se añaden («jarvisi», «járavis»);
- la v y la b suenan igual en castellano; en catalán e inglés, a veces f o p.

Tres niveles (Ajustes → «Cómo de fácil reacciona a Jarvis»):
- "alta": como "normal" y, si es lo primero que dices, también palabras algo más lejanas («harveys», «yerbis»).
- "normal": la lista de palabras clave y lo que suena casi igual.
- "estricta": solo la lista de palabras clave y lo que suena igual (para el dictado, donde un falso «Jarvis»
  corta el texto).
"""

import re

from ajustes import normalizar

NIVELES = ("alta", "normal", "estricta")
SALUDOS = {"hey", "ey", "ei", "eh", "oye", "oiga", "hola", "ok", "okay", "vale", "escolta", "ep", "hi", "hello",
           "che", "oi", "ola", "mira", "eu"}
LIMITE = {"normal": 0.9, "alta": 0.9}  # lo lejos que puede sonar (ver _distancia)
LIMITE_AL_PRINCIPIO = 1.5  # "alta", si es lo primero que dices


def sonido(palabra: str) -> str:
    """Una «clave de sonido»: jarvis, yarvis, harvis, charvis, sharvis y xarvis -> JARBIS."""
    p = re.sub(r"[^a-zñç]", "", normalizar(palabra))
    if not p:
        return ""
    reglas = [
        (r"^h(?=[aeiou])", "j"),       # harvis: la h inglesa suena como j
        (r"^tr(?=a)", "j"),            # travis: lo que más sale cuando Google cree oír un nombre inglés
        (r"ll", "y"), (r"tch|ch|sh|x|dj|dy|dg|zh|tx", "j"),
        (r"g(?=[ei])", "j"), (r"^y(?=[aeiou])", "j"),
        (r"ph", "f"), (r"qu", "k"), (r"c(?=[ei])", "s"), (r"[cq]", "k"), (r"z|ç", "s"),
        (r"[vw]", "b"), (r"h", ""), (r"y(?![aeiou])", "i"), (r"ñ", "n"),
    ]
    for patron, cambio in reglas:
        p = re.sub(patron, cambio, p)
    p = re.sub(r"(.)\1+", r"\1", p)  # letras repetidas: una
    return p.upper()


JARVIS = sonido("jarvis")  # JARBIS
VOCALES = set("AEIOU")
# Sonidos que los acentos confunden entre sí, y lo poco que cuesta cambiar uno por otro (lo normal es 1)
PARECIDOS = [
    ("RL", 0.4),        # r/l: Caribe, y quien no distingue la r
    ("JY", 0.3),        # yeísmo y j/y inglesa
    ("JG", 0.5), ("JK", 0.7), ("JS", 0.8),  # garvis, karvis; la s que suena sh: jarvish
    ("BPF", 0.5),       # v/b/f/p
    ("DT", 0.5), ("NM", 0.5), ("SI", 1.0),
]


def _cambio(a: str, b: str) -> float:
    if a == b:
        return 0.0
    if a in VOCALES and b in VOCALES:
        # La a (la que lleva el acento) cambia mucho según quién habla: «jervis», «jorvis». La i, menos
        return 0.6 if b == "I" else 0.4
    for grupo, coste in PARECIDOS:
        if a in grupo and b in grupo:
            return coste
    return 1.0


def _quitar(letra: str, final: bool) -> float:
    """Lo que cuesta que sobre o falte esta letra."""
    if letra in VOCALES:
        return 0.3 if final else 0.6  # «jarvisi», «yarvise»; «járavis»
    if letra == "R":
        return 0.4  # «jahvis», «javis»: la r que se come el inglés británico
    if letra == "S" and final:
        return 0.4  # «jarvi»: la s final aspirada
    return 1.0


def _distancia(a: str, b: str) -> float:
    """Lo lejos que suenan dos claves: como Levenshtein, pero con lo que cambian los acentos más barato."""
    anterior = [0.0]
    for j, cb in enumerate(b, 1):
        anterior.append(anterior[-1] + _quitar(cb, j == len(b)))
    for i, ca in enumerate(a, 1):
        actual = [anterior[0] + _quitar(ca, i == len(a))]
        for j, cb in enumerate(b, 1):
            actual.append(min(anterior[j] + _quitar(ca, i == len(a)),
                              actual[j - 1] + _quitar(cb, j == len(b)),
                              anterior[j - 1] + _cambio(ca, cb)))
        anterior = actual
    return anterior[-1]


def parece_jarvis(trozo: str, nivel: str = "normal", al_principio: bool = False, tras_saludo: bool = False) -> bool:
    """¿Este trozo (una palabra, o dos juntas: «jar vis») suena a «Jarvis»? tras_saludo: va justo después de
    «hola», «oye»… al principio de la frase (ahí casi seguro que es el nombre)."""
    s = sonido(trozo)
    if nivel == "estricta":
        return s == JARVIS
    if not 5 <= len(s) <= 8:  # con menos, ya es otra palabra: «javi», «xavi», «ya vi»
        return False
    d = _distancia(s, JARVIS)
    if tras_saludo and s[-1] in VOCALES:
        # Tras «hola», Google escribe a veces un nombre inglés sin la s: «Hola Harvey», «oye Jervi»
        d = min(d, _distancia(s + "S", JARVIS))
    if d <= LIMITE.get(nivel, 0.9):
        return True
    # Más lejos solo si va al principio de la frase y empieza y acaba como «Jarvis» (j… …s): «harveys», «yerbis»
    return (nivel == "alta" and al_principio and d <= LIMITE_AL_PRINCIPIO and s[0] in "JY"
            and s[-1] in "SJ")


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
        tras_saludo = al_principio and i > 0
        if i + 1 < len(limpias) and parece_jarvis(palabra + limpias[i + 1], nivel, al_principio) \
                and not parece_jarvis(palabra, nivel, al_principio):
            if len(palabra) <= 4:  # «jar vis», no dos palabras normales que juntas se parezcan
                return " ".join(palabras[i + 2:]).strip(" ,.")
        if parece_jarvis(palabra, nivel, al_principio, tras_saludo):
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
