"""Los diccionarios de castellano y catalán: para elegir lo que de verdad has dicho cuando el reconocimiento
de voz duda, saber en qué lengua hablas y corregir lo que se parece a tus atajos y rutinas.

Dos capas (ver diccionarios/LEEME.md):
- las listas de wordfreq (es.txt.gz y ca.txt.gz): unas 250.000 palabras en castellano y 135.000 en catalán, con
  lo frecuente que es cada una;
- los diccionarios del corrector de LibreOffice (es_ES.zip y ca.zip): saben si una palabra existe aunque sea rara
  o lleve pronombres pegados («pónmelo», «apágalo», «obriu-lo», «recorda'm»), que en las listas no salen.
Se cargan al encender Jarvis, por detrás, y se quedan en memoria.
"""

import gzip
import re
import threading
import unicodedata
from functools import lru_cache
from pathlib import Path

import plataforma

CARPETA = plataforma.BASE / "diccionarios"  # en la app empaquetada, dentro de ella

LENGUAS = ("es", "ca")
DESCONOCIDA = 0.0     # lo que vale una palabra que no está en el diccionario
SIN_ACENTO = 0.6      # lo que se resta si solo está bien escrita con otros acentos (Google a veces se los come)
CORRECTA = 2.5        # una palabra que no sale en las listas pero que el corrector da por buena: existe, aunque rara
CORRECTORES = {"es": "es_ES.zip", "ca": "ca.zip"}

_bloqueo = threading.Lock()
_frecuencias: dict[str, dict[str, float]] = {}
_sin_acentos: dict[str, dict[str, float]] = {}
_correctores: dict[str, object] = {}  # lengua -> diccionario de LibreOffice (spylls), o None si no se puede
# Con qué lenguas se usa el corrector: el catalán ocupa unos 170 MB de memoria, así que solo si hablas en catalán
correctores_activos: set[str] = {"es", "ca"}
_bloqueo_corrector = threading.Lock()

# Lo que el catalán pega delante con apóstrofo (l'ordinador, d'aquí, m'agrada) o detrás (recorda'm, posa'l)
_ELISION = re.compile(r"^([ldmtsn])'(.+)$")
_ENCLITICO = re.compile(r"^(.+?)'(m|n|l|ls|hi|ns|t|s)$")
# Lo que el castellano pega detrás del verbo: búscamelo, quítamela, dáselas, poniéndomelo, decírselo
_PRONOMBRES_ES = re.compile(r"^(.{2,}?(?:a|e|i|ar|er|ir|ndo|d))((?:me|te|se|nos|os)?(?:lo|la|los|las|le|les|me|te|se|nos|os))$")
_PALABRA = re.compile(r"[a-záéíóúàèìòùïüñç·'’\-]+", re.IGNORECASE)


def _quitar_acentos(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def _cargar(lengua: str) -> dict[str, float]:
    with _bloqueo:
        if lengua not in _frecuencias:
            frecuencias: dict[str, float] = {}
            sin: dict[str, float] = {}
            ruta = CARPETA / f"{lengua}.txt.gz"
            try:
                with gzip.open(ruta, "rt", encoding="utf-8") as f:
                    for linea in f:
                        palabra, _, valor = linea.rstrip("\n").partition("\t")
                        if palabra:
                            z = int(valor) / 10
                            frecuencias[palabra] = z
                            clave = _quitar_acentos(palabra)
                            if z > sin.get(clave, 0):
                                sin[clave] = z
            except OSError as e:
                print(f"(Sin diccionario de {lengua}: {e})")
            _frecuencias[lengua], _sin_acentos[lengua] = frecuencias, sin
    return _frecuencias[lengua]


def _corrector(lengua: str):
    """El diccionario de LibreOffice de esa lengua (tarda 1-2 s la primera vez), o None si no está."""
    with _bloqueo_corrector:
        if lengua not in _correctores:
            try:
                from spylls.hunspell import Dictionary

                _correctores[lengua] = Dictionary.from_zip(str(CARPETA / CORRECTORES[lengua]))
            except Exception as e:  # sin spylls (instalación vieja) o sin el archivo: solo las listas
                print(f"(Sin corrector de {lengua}: {e!r})")
                _correctores[lengua] = None
    return _correctores[lengua]


@lru_cache(maxsize=50000)
def existe(palabra: str, lengua: str) -> bool:
    """¿El corrector de LibreOffice da la palabra por buena en esa lengua?"""
    if lengua not in correctores_activos:
        return False
    corrector = _corrector(lengua)
    if corrector is None or not palabra or len(palabra) > 40:
        return False
    try:
        return bool(corrector.lookup(palabra))
    except Exception:
        return False


def precargar(idioma: str = "es-ca") -> None:
    """Carga los diccionarios sin hacer esperar (en un hilo aparte). idioma: el de Ajustes («es-ES», «ca-ES»,
    «es-ca»…): el corrector solo se carga para las lenguas en que hablas."""
    idioma = (idioma or "").lower()
    activas = set(LENGUAS) if idioma == "es-ca" else {idioma[:2]} & set(LENGUAS)
    correctores_activos.clear()
    correctores_activos.update(activas)
    threading.Thread(target=lambda: [_cargar(l) for l in LENGUAS] + [_corrector(l) for l in activas],
                     daemon=True).start()


def palabras(texto: str) -> list[str]:
    return [p.replace("’", "'").strip("'-") for p in _PALABRA.findall(texto.lower()) if p.strip("'-")]


def frecuencia(palabra: str, lengua: str) -> float:
    """Lo común que es la palabra en esa lengua (escala zipf: 7 «de», 5 «ordenador», 3 rara, 0 no existe).
    Si las listas no la tienen (o la tienen como rarísima) pero el corrector la da por buena, vale CORRECTA."""
    z = _en_listas(palabra, lengua)
    if z < CORRECTA and (_verbo_con_pronombres(palabra, lengua) or existe(palabra, lengua)):
        return CORRECTA
    return z


def _verbo_con_pronombres(palabra: str, lengua: str) -> bool:
    """«búscamelo», «quítamela»: un verbo común con pronombres detrás (el corrector no los tiene todos)."""
    if lengua != "es" or not (m := _PRONOMBRES_ES.match(palabra)):
        return False
    return _sin_acentos[lengua].get(_quitar_acentos(m.group(1)), 0) >= 3  # búsca(melo) -> busca


def _en_listas(palabra: str, lengua: str) -> float:
    d = _cargar(lengua)
    if palabra in d:
        return d[palabra]
    if (m := _ELISION.match(palabra)) and m.group(2) in d:  # l'ordinador = l' + ordinador
        return d[m.group(2)] if lengua == "ca" else d[m.group(2)] - 1.5
    if (m := _ENCLITICO.match(palabra)) and m.group(1) in d:  # recorda'm = recorda + 'm
        return d[m.group(1)] if lengua == "ca" else d[m.group(1)] - 1.5
    z = _sin_acentos[lengua].get(_quitar_acentos(palabra))
    return max(DESCONOCIDA, z - SIN_ACENTO) if z else DESCONOCIDA


TOPE = 4.0  # a partir de aquí, una palabra ya es «normal» (no cuenta más por ser muy común)
NOMBRE = 3.5  # lo que vale un nombre propio que no está en el diccionario («Txarango», «Iker», «Oporto»)


def puntuacion(texto: str, lengua: str, vocabulario: set[str] | frozenset = frozenset()) -> float:
    """Lo que «suena a idioma de verdad» la frase en esa lengua: la media de lo común que es cada palabra.
    Las palabras de tu vocabulario (atajos, rutinas, programas) cuentan como conocidas. Las que Google escribe con
    mayúscula en mitad de la frase son nombres (personas, grupos, sitios): no se castigan por no estar."""
    originales = [p for p in _PALABRA.findall(texto) if p.strip("'-’")]
    lista = palabras(texto)
    if not lista:
        return 0.0
    total = 0.0
    for i, p in enumerate(lista):
        z = frecuencia(p, lengua)
        if z < 3 and p in vocabulario:
            z = 4.0
        elif z < NOMBRE and i > 0 and i < len(originales) and originales[i][:1].isupper():
            z = NOMBRE
        total += min(z, TOPE)  # una palabra normal y una muy común valen igual: solo se castiga lo que no existe
    return total / len(lista)


def lengua_de(texto: str) -> tuple[str, float]:
    """(«es» o «ca», margen): en qué lengua suena más la frase y por cuánto (0 = no se sabe)."""
    lista = palabras(texto)
    if not lista:
        return "es", 0.0
    diferencia = 0.0
    for p in lista:
        diferencia += max(-3.0, min(3.0, frecuencia(p, "ca") - frecuencia(p, "es")))
    diferencia /= len(lista)
    return ("ca" if diferencia > 0 else "es"), abs(diferencia)


def mejor(candidatos: list[dict], vocabulario: set[str] | frozenset = frozenset(), lengua_previa: str = "") -> list[dict]:
    """Ordena lo que ha podido entender el reconocimiento, de más a menos probable.
    Cada candidato: {"texto", "lengua" ("es"/"ca"), "confianza" (0-1 o None), "puesto" (0 = el primero)}.
    Junta lo seguro que estaba Google, si la frase tiene sentido en su lengua y, un poco, la última lengua usada."""
    def nota(c: dict) -> float:
        n = puntuacion(c["texto"], c["lengua"], vocabulario)
        if c.get("confianza") is not None:
            n += 3.0 * c["confianza"]
        n -= 0.35 * c.get("puesto", 0)
        lengua_frase, margen = lengua_de(c["texto"])
        if lengua_frase != c["lengua"] and margen > .8:
            n -= 1.0  # el reconocedor catalán ha escrito castellano (o al revés): mala señal
        if lengua_previa and c["lengua"] == lengua_previa:
            n += 0.15
        return n
    return sorted(candidatos, key=nota, reverse=True)


# ---------------------------------------------------------------- corregir hacia tus palabras
def _sonido(texto: str) -> str:
    """Cómo suena, más o menos, para comparar: sin acentos y con las letras que suenan igual juntas."""
    t = _quitar_acentos(texto.lower())
    t = re.sub(r"^e(?=s[ptkcmnlbdgf])", "", t)  # «espotifai», «esmartfon»: la e que se pone delante de s
    t = re.sub(r"a[iy]|y(?![aeiou])", "i", t)    # «spotify» suena «spotifai»
    for viejo, nuevo in (("ll", "y"), ("ch", "x"), ("qu", "k"), ("c", "k"), ("z", "s"), ("v", "b"), ("w", "u"),
                         ("h", ""), ("ç", "s"), ("·", ""), ("oo", "u"), ("ee", "i"), ("ou", "u"), ("ph", "f")):
        t = t.replace(viejo, nuevo)
    return re.sub(r"(.)\1+", r"\1", t)


def _distancia(a: str, b: str) -> int:
    """Letras de diferencia (cambiar dos letras de sitio, «mudel»/«mudle», cuenta como una)."""
    if abs(len(a) - len(b)) > 3:
        return 99
    d = [[i + j if i * j == 0 else 0 for j in range(len(b) + 1)] for i in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[-1][-1]


# Programas y webs que se piden mucho y Google escribe mal («espotifai», «yutub»). Solo nombres que no se parecen a
# palabras normales: «word» o «teams» atraerían correcciones que no tocan.
PROGRAMAS = """spotify youtube chrome firefox whatsapp telegram discord netflix instagram twitter tiktok gmail outlook
excel powerpoint steam twitch amazon wikipedia github chatgpt notion moodle classroom google photoshop minecraft
fortnite roblox linkedin reddit pinterest facebook dropbox onedrive skype slack canva duolingo""".split()


def vocabulario_de(nombres) -> set[str]:
    """Las palabras de tus atajos, rutinas y programas (en minúsculas), para reconocerlas y corregirlas."""
    salida = set()
    for nombre in nombres:
        for p in palabras(nombre):
            if len(p) >= 3:
                salida.add(p)
    return salida


def corregir(texto: str, vocabulario: set[str]) -> str:
    """Cambia las palabras que no existen en ningún diccionario pero suenan casi igual que una de las tuyas
    («mudel» → «moodle», «espotifai» → «spotify»). Nunca toca palabras normales del castellano o el catalán."""
    if not vocabulario or not texto:
        return texto
    sonidos = {_sonido(v): v for v in vocabulario if len(v) >= 4}
    if not sonidos:
        return texto

    def parecida(trozo: str) -> str | None:
        s = _sonido(trozo)
        if len(s) < 3:
            return None
        mejor_v, mejor_d = None, 99
        for sv, v in sonidos.items():
            d = _distancia(s, sv)
            if d < mejor_d:
                mejor_v, mejor_d = v, d
        limite = 1 if len(s) <= 5 else 2
        return mejor_v if mejor_d <= limite else None

    def rara(p: str) -> bool:  # no es una palabra normal en ninguna de las dos lenguas
        return p not in vocabulario and max(frecuencia(p, "es"), frecuencia(p, "ca")) < 2.6

    def poco_comun(p: str) -> bool:  # trozos sueltos como «moo» o «dle»
        return p not in vocabulario and max(frecuencia(p, "es"), frecuencia(p, "ca")) < 3.5

    tokens = re.split(r"(\s+)", texto)
    i = 0
    while i < len(tokens):
        t = tokens[i]
        limpio = t.strip(".,;:!?¿¡«»\"").lower()
        if limpio and not t.isspace():
            # Dos trozos que juntos son una de tus palabras: «you tube», «mood le»
            if i + 2 < len(tokens):
                siguiente = tokens[i + 2].strip(".,;:!?¿¡«»\"").lower()
                junta = limpio + siguiente
                if siguiente and (poco_comun(limpio) or poco_comun(siguiente)) and (v := parecida(junta)) is not None \
                        and _distancia(_sonido(junta), _sonido(v)) <= 1:
                    resto = tokens[i + 2]
                    tokens[i:i + 3] = [v + resto[len(resto.rstrip(".,;:!?¿¡«»\"")):]]
                    i += 1
                    continue
            if rara(limpio) and (v := parecida(limpio)) is not None and v != limpio:
                tokens[i] = t[:len(t) - len(t.lstrip(".,;:!?¿¡«»\""))] + v + t[len(t.rstrip(".,;:!?¿¡«»\"")):]
        i += 1
    return "".join(tokens)
