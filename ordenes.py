"""Más órdenes que Jarvis hace solo, sin gastar IA, en castellano y en catalán:

- El ordenador: apagar, reiniciar, suspender y cerrar sesión (pregunta antes), bloquear y hacer una captura.
- Notas rápidas: «apunta: comprar pan» / «apunta: comprar pa», y «léeme las notas» / «llegeix-me les notes».
- Música de tu carpeta Música: «pon música de Queen» / «posa música de Queen» (si no la tienes, la busca en YouTube).
- Wikipedia: «¿quién es Marie Curie?» / «qui és Marie Curie?» (si no está claro, contesta la IA).
"""

import datetime
import difflib
import json
import os
import random
import re
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

import acciones
from ajustes import normalizar
from rapido import _limpiar


def _t(ca: bool, castellano: str, catalan: str) -> str:
    return catalan if ca else castellano


def _original(orden: str, fragmento: str) -> str:
    import extras

    return extras._original(orden, fragmento)


# ---------- El ordenador ----------

_PC = r"(?: (?:el |mi |el meu |l')?(?:ordenador|ordinador|pc|equipo|equip|portatil))"
_SISTEMA = [
    ("apagar", re.compile(r"^(?:apaga|apagar|apagame|apaga'm)" + _PC + r"$")),
    ("reiniciar", re.compile(r"^(?:reinicia|reiniciar|reiniciame|reinicia'm)" + _PC + r"$")),
    ("suspender", re.compile(r"^(?:suspende|suspender|suspen|suspendre|pon a dormir|posa a dormir)" + _PC + r"?$|"
                             r"^(?:pon|posa)" + _PC + r" a dormir$")),
    ("cerrar_sesion", re.compile(r"^(?:cierra|cerrar|tanca|tancar) (?:la )?sesio(?:n)?$")),
    ("bloquear", re.compile(r"^(?:bloquea|bloquear|bloqueja|bloquejar)(?:" + _PC + r"| la pantalla)?$")),
    ("captura", re.compile(r"^(?:haz|hazme|saca|toma|fes|fes-me|fes me)(?: una)? captura(?: de pantalla)?$|"
                           r"^captura(?: de pantalla| la pantalla)?$")),
    ("cancelar", re.compile(r"^(?:cancela|cancelar|para|anula|cancel·la|atura)(?: el| l')? ?(?:apagado|apagada|reinicio)$|"
                            r"^no (?:lo |l')?(?:apagues|apaguis|reinicies)$")),
]
_PREGUNTAS = {"apagar": ("¿Apago el ordenador?", "Vols que apagui l'ordinador?"),
              "reiniciar": ("¿Reinicio el ordenador?", "Vols que reiniciï l'ordinador?"),
              "suspender": ("¿Suspendo el ordenador?", "Vols que suspengui l'ordinador?"),
              "cerrar_sesion": ("¿Cierro la sesión? Lo que no hayas guardado se perderá.",
                                "Vols que tanqui la sessió? El que no hagis desat es perdrà.")}


def _ejecutar(*orden: str) -> bool:
    if os.name != "nt":
        print(f"(Solo en Windows: {' '.join(orden)})")
        return False
    try:
        subprocess.Popen(list(orden), creationflags=acciones.SIN_VENTANA)
        return True
    except OSError as e:
        print(f"(No se ha podido: {e!r})")
        return False


def _captura(ca: bool) -> str:
    try:
        from PIL import ImageGrab
    except ImportError:
        return _t(ca, "No puedo hacer capturas: falta Pillow.", "No puc fer captures: falta Pillow.")
    carpeta = Path.home() / "Pictures" / "Jarvis"
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"captura {datetime.datetime.now():%Y-%m-%d %H.%M.%S}.png"
    try:
        ImageGrab.grab(all_screens=True).save(ruta)
    except Exception as e:
        print(f"(Captura: {e!r})")
        return _t(ca, "No he podido hacer la captura.", "No he pogut fer la captura.")
    return _t(ca, "Captura guardada en Imágenes, carpeta Jarvis.", "Captura desada a Imatges, carpeta Jarvis.")


def orden_sistema(config: dict, orden: str, ca: bool = False) -> str | None:
    o = _limpiar(orden)
    que = next((nombre for nombre, patron in _SISTEMA if patron.match(o)), None)
    if que is None:
        return None
    if que == "captura":
        return _captura(ca)
    if que == "bloquear":
        _ejecutar("rundll32.exe", "user32.dll,LockWorkStation")
        return _t(ca, "Bloqueado.", "Bloquejat.")
    if que == "cancelar":
        _ejecutar("shutdown", "/a")
        return _t(ca, "Vale, no lo apago.", "D'acord, no l'apago.")
    if not acciones.confirmar(_PREGUNTAS[que][ca]):
        return _t(ca, "Vale, no hago nada.", "D'acord, no faig res.")
    if que == "apagar":
        hecho = _ejecutar("shutdown", "/s", "/t", "10")
        texto = _t(ca, "Apago el ordenador en 10 segundos. Si te arrepientes, di «cancela el apagado».",
                   "Apago l'ordinador d'aquí a 10 segons. Si t'ho repenses, digues «cancel·la l'apagada».")
    elif que == "reiniciar":
        hecho = _ejecutar("shutdown", "/r", "/t", "10")
        texto = _t(ca, "Reinicio el ordenador en 10 segundos.", "Reinicio l'ordinador d'aquí a 10 segons.")
    elif que == "cerrar_sesion":
        hecho = _ejecutar("shutdown", "/l")
        texto = _t(ca, "Cerrando la sesión.", "Tancant la sessió.")
    else:  # suspender (después de hablar, para que se oiga la respuesta)
        hecho = _ejecutar("powershell", "-NoProfile", "-Command",
                          "Start-Sleep 3; Add-Type -AssemblyName System.Windows.Forms; "
                          "[System.Windows.Forms.Application]::SetSuspendState('Suspend', $false, $false)")
        texto = _t(ca, "Hasta luego.", "Fins després.")
    return texto if hecho else _t(ca, "Eso solo lo puedo hacer en Windows.", "Això només ho puc fer a Windows.")


# ---------- Notas rápidas ----------

_APUNTA = re.compile(r"^(?:apunta(?:me|'m)?|anota(?:me|'m)?|toma nota|pren nota|apunta en (?:las|les) not[ae]s|"
                     r"guarda (?:en )?(?:una|las) notas?)(?: de| que| en las notas| a les notes)?\s*:?\s+(?P<texto>.+)$")
_LEER = re.compile(r"^(?:lee|leeme|dime|llegeix|llegeix-me|digue'm|digues-me) (?:las |les |mis |les meves )?not[ae]s$|"
                   r"^(?:que|quines) notes? tinc$|^que notas tengo$")
_ABRIR_NOTAS = re.compile(r"^(?:abre|obre)(?: las| les| mis| les meves)? not[ae]s$")
_BORRAR = re.compile(r"^(?:borra|borrar|elimina|esborra|esborrar)(?: todas)?(?: las| les| totes les| mis)? not[ae]s$")


def _escritorio() -> Path:
    for carpeta in (Path(os.environ.get("OneDrive", "-")) / "Desktop", Path(os.environ.get("OneDrive", "-")) / "Escritorio",
                    Path.home() / "Desktop", Path.home() / "Escritorio"):
        if carpeta.is_dir():
            return carpeta
    return Path.home()


def archivo_notas(config: dict) -> Path:
    ruta = (config.get("archivo_notas") or "").strip()
    return Path(ruta) if ruta else _escritorio() / "Notas de Jarvis.txt"


def _notas(config: dict) -> list[str]:
    ruta = archivo_notas(config)
    if not ruta.exists():
        return []
    return [linea.strip() for linea in ruta.read_text(encoding="utf-8-sig").splitlines() if linea.strip()]


def orden_notas(config: dict, orden: str, ca: bool = False) -> str | None:
    o = _limpiar(orden.replace(":", " : "))
    apunta = _APUNTA.match(o)
    if apunta:
        texto = _original(orden, apunta["texto"].strip(" :"))
        texto = texto[:1].upper() + texto[1:]
        ruta = archivo_notas(config)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with open(ruta, "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now():%d/%m/%Y %H:%M} · {texto}\n")
        return _t(ca, "Apuntado.", "Apuntat.")
    if _LEER.match(o):
        notas = _notas(config)
        if not notas:
            return _t(ca, "No tienes ninguna nota.", "No tens cap nota.")
        ultimas = [n.split(" · ", 1)[-1].rstrip(".") for n in notas[-5:]]
        inicio = _t(ca, f"Tienes {len(notas)}", f"En tens {len(notas)}") if len(notas) > 1 else _t(ca, "Tienes una", "En tens una")
        if len(notas) > 5:
            inicio += _t(ca, "; las últimas", "; les últimes")
        return f"{inicio}: " + "; ".join(ultimas) + "."
    if _ABRIR_NOTAS.match(o):
        ruta = archivo_notas(config)
        if not ruta.exists():
            return _t(ca, "No tienes ninguna nota.", "No tens cap nota.")
        if os.name == "nt":
            os.startfile(ruta)  # noqa: S606 (es el archivo de notas de Jarvis)
        return _t(ca, "Abriendo las notas.", "Obrint les notes.")
    if _BORRAR.match(o):
        if not _notas(config):
            return _t(ca, "No tienes ninguna nota.", "No tens cap nota.")
        if not acciones.confirmar(_t(ca, "¿Borro todas las notas?", "Vols que esborri totes les notes?")):
            return _t(ca, "Vale, las dejo.", "D'acord, les deixo.")
        archivo_notas(config).unlink(missing_ok=True)
        return _t(ca, "Notas borradas.", "Notes esborrades.")
    return None


# ---------- Música de tu carpeta ----------

_MUSICA = re.compile(r"^(?:pon(?:me)?|posa(?:'m)?|reproduce|reprodueix|escuchar|quiero escuchar|vull escoltar)"
                     r"(?: (?:la|el|les|las|una|un))? (?:musica|canciones|cancion|cancons|canco|tema|temes|disc|disco|album)"
                     r" (?:de |d'|del |dels |de la |de les )(?P<que>.+)$|"
                     r"^(?:pon(?:me)?|posa(?:'m)?) (?P<todo>(?:mi|la meva) musica|musica aleatoria|musica a l'atzar)$")
_EXTENSIONES = {".mp3", ".m4a", ".flac", ".wav", ".ogg", ".opus", ".wma", ".aac"}
_cache_musica: tuple[float, list[Path]] = (0.0, [])


def _carpetas_musica(config: dict) -> list[Path]:
    propia = (config.get("carpeta_musica") or "").strip()
    candidatas = [Path(propia)] if propia else []
    candidatas += [Path.home() / "Music", Path(os.environ.get("OneDrive", "-")) / "Music", Path.home() / "Música"]
    return [c for c in candidatas if c.is_dir()]


def _canciones(config: dict) -> list[Path]:
    global _cache_musica
    if time.time() - _cache_musica[0] < 300:
        return _cache_musica[1]
    encontradas = []
    for carpeta in _carpetas_musica(config):
        for ruta in carpeta.rglob("*"):
            if ruta.suffix.lower() in _EXTENSIONES:
                encontradas.append(ruta)
                if len(encontradas) >= 20000:
                    break
    _cache_musica = (time.time(), encontradas)
    return encontradas


def buscar_canciones(config: dict, que: str) -> list[Path]:
    """Las canciones cuya ruta (artista, disco o título) tiene todas las palabras buscadas (o se parece mucho)."""
    palabras = [p for p in re.findall(r"\w+", normalizar(que)) if p not in ("el", "la", "los", "las", "the", "els", "les")]
    if not palabras:
        return []
    todas = _canciones(config)
    exactas = [r for r in todas if all(p in normalizar(str(r.relative_to(r.anchor))) for p in palabras)]
    if exactas:
        return exactas
    buscado = " ".join(palabras)
    nombres = {}
    for r in todas:
        for parte in (r.stem, r.parent.name, r.parent.parent.name):
            nombres.setdefault(normalizar(parte), []).append(r)
    parecidos = difflib.get_close_matches(buscado, nombres.keys(), n=3, cutoff=0.75)
    return [r for nombre in parecidos for r in nombres[nombre]]


def _reproducir(canciones: list[Path]) -> bool:
    lista = Path(tempfile.gettempdir()) / "jarvis-musica.m3u"
    lista.write_text("#EXTM3U\n" + "\n".join(str(c) for c in canciones) + "\n", encoding="utf-8")
    if os.name != "nt":
        return False
    os.startfile(lista)  # noqa: S606 (se abre con tu reproductor de música)
    return True


def orden_musica(config: dict, orden: str, ca: bool = False) -> str | None:
    m = _MUSICA.match(_limpiar(orden))
    if not m:
        return None
    if m["todo"]:
        canciones = list(_canciones(config))
        random.shuffle(canciones)
        if not canciones:
            return _t(ca, "No encuentro música en tu carpeta Música.", "No trobo música a la teva carpeta Música.")
        _reproducir(canciones[:300])
        return _t(ca, "Pongo tu música.", "Poso la teva música.")
    que = _original(orden, m["que"])
    canciones = sorted(buscar_canciones(config, m["que"]))[:300]
    if canciones:
        _reproducir(canciones)
        n = len(canciones)
        if n == 1:
            titulo = re.sub(r"^\d+[\s.\-_]*", "", canciones[0].stem) or canciones[0].stem  # sin «01 »
            return _t(ca, f"Pongo {titulo}.", f"Poso {titulo}.")
        return _t(ca, f"Pongo {n} canciones de {que}.", f"Poso {n} cançons de {que}.")
    acciones.abrir_web("https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(que))
    return _t(ca, f"No tengo {que} en tu carpeta Música; lo busco en YouTube.",
              f"No tinc {que} a la teva carpeta Música; ho busco a YouTube.")


# ---------- Wikipedia ----------

_PREGUNTA = re.compile(r"^(?:quien es|quien era|quien fue|quienes son|quienes eran|quienes fueron|que es|que son|"
                       r"que era|que fue|que significa|qui es|qui era|qui va ser|qui son|que vol dir|"
                       r"(?:sabes|saps) (?:quien|qui) (?:es|era|fue|va ser)|"
                       r"(?:dime|digues-me|explicame|explica'm) (?:quien|qui|que) (?:es|era|fue|va ser))"
                       r" (?P<que>.+)$")
# Lo que no es una pregunta de enciclopedia: mejor que conteste la IA
_NO_WIKI = re.compile(r"\b(?:mejor|peor|mas|menos|millor|pitjor|mes|menys|eso|esto|aquello|aixo|allo|aquest|aquesta|"
                      r"mi|mis|tu|tus|meu|meva|teu|teva|el que|la que|lo que|lo de|hoy|avui|ahora|ara|manana|dema|"
                      r"diferencia|o|vs|versus|tiempo|temps|hora|dia|nosotros|nosaltres|yo|jo|usted|"
                      r"este|esta|estos|estas|aqui|alli)\b|\d")
_ARTICULOS = re.compile(r"^(?:el|la|los|las|un|una|unos|unas|l'|els|les|uns|unes|en|na)\s*")
_ACLARACIONES = re.compile(r"\s*\([^()]*\)|\s*\[[^\[\]]*\]")


def _consultar_wikipedia(que: str, lengua: str) -> dict | None:
    url = (f"https://{lengua}.wikipedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "formatversion": 2, "redirects": 1, "generator": "search",
        "gsrsearch": que, "gsrlimit": 1, "prop": "extracts|pageprops", "exintro": 1, "explaintext": 1,
        "exsentences": 3, "ppprop": "disambiguation"}))
    peticion = urllib.request.Request(url, headers={"User-Agent": "Jarvis (asistente de voz de escritorio)"})
    with urllib.request.urlopen(peticion, timeout=5) as r:
        paginas = json.loads(r.read()).get("query", {}).get("pages", [])
    return paginas[0] if paginas else None


def _se_parece(buscado: str, titulo: str) -> bool:
    """¿El artículo es de lo que se ha preguntado? (si no, mejor que conteste la IA)"""
    b, t = normalizar(buscado), normalizar(re.sub(r"\s*\(.*\)$", "", titulo))
    palabras = [p for p in re.findall(r"\w+", b) if len(p) > 2]
    if b == t or (palabras and all(p in t for p in palabras)):
        return True
    return difflib.SequenceMatcher(None, b, t).ratio() >= 0.75


def _resumir(texto: str, frases: int = 2) -> str:
    texto = " ".join(_ACLARACIONES.sub("", texto).split())
    partes = re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÀÈÒÇ])", texto)
    corto = " ".join(partes[:frases])
    return corto if len(corto) <= 450 else corto[:450].rsplit(" ", 1)[0] + "…"


def orden_wikipedia(config: dict, orden: str, ca: bool = False) -> str | None:
    if not config.get("wikipedia", True):
        return None
    m = _PREGUNTA.match(_limpiar(orden))
    if not m:
        return None
    que = _ARTICULOS.sub("", m["que"]).strip(" ?")
    if not que or len(que.split()) > 6 or _NO_WIKI.search(que):
        return None
    lengua = "ca" if ca else "es"
    try:
        pagina = _consultar_wikipedia(_original(orden, que), lengua)
    except Exception as e:
        print(f"(Wikipedia: {e!r})")
        return None
    if not pagina or pagina.get("pageprops", {}).get("disambiguation") is not None:
        return None
    extracto = (pagina.get("extract") or "").strip()
    if not extracto or not _se_parece(que, pagina.get("title", "")) or re.search(
            r"puede referirse a|pot referir-se a|puede hacer referencia a|pot fer referència a", extracto):
        return None
    return _resumir(extracto)


TODAS = (orden_sistema, orden_notas, orden_musica, orden_wikipedia)
