"""Lo que Jarvis puede hacer en tu PC. Lo ejecuta este programa, nunca la IA directamente."""

import difflib
import os
import re
import subprocess
import time
import urllib.parse
import webbrowser
from pathlib import Path

import ajustes
import plataforma
from ajustes import normalizar

# Los rellena la app al arrancar
config: dict = {}
confirmar = lambda pregunta: False  # noqa: E731  (pregunta "¿Lo hago?" y devuelve True/False)
ensenar = lambda texto: None  # noqa: E731  (enseña un aviso en la ventana; lo pone la app)

# Que los programas que lanza Jarvis no abran ventanas negras
SIN_VENTANA = plataforma.SIN_VENTANA


def _abrir_url(url: str) -> None:
    ruta = config.get("ruta_navegador", "").strip()
    if ruta and Path(ruta).exists():
        subprocess.Popen([ruta, *(opciones_chrome() if es_ruta_chrome(ruta) else []), url],
                         start_new_session=not plataforma.ES_WINDOWS)
    else:
        webbrowser.open(url)


def abrir_web(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    if urllib.parse.urlparse(url).scheme not in ("http", "https"):
        return "Error: solo se pueden abrir direcciones http o https."
    _abrir_url(url)
    return f"Abierto: {url}"


def buscar_en_google(consulta: str) -> str:
    _abrir_url("https://www.google.com/search?q=" + urllib.parse.quote_plus(consulta))
    return f"Buscando: {consulta}"


def buscar_atajo(nombre: str) -> tuple[str, str] | None:
    por_nombre = {normalizar(k): (k, v) for k, v in config.get("atajos", {}).items()}
    clave = normalizar(nombre)
    if clave not in por_nombre:
        parecidos = difflib.get_close_matches(clave, por_nombre.keys(), n=1, cutoff=0.5)
        if not parecidos:
            return None
        clave = parecidos[0]
    return por_nombre[clave]


def abrir_atajo(nombre: str) -> str:
    encontrado = buscar_atajo(nombre)
    if not encontrado:
        return f"Error: no tengo ningún atajo llamado {nombre}."
    nombre_real, url = encontrado
    if "TU-MOODLE" in url:
        return "Error: primero tienes que poner la dirección real de ese atajo en los ajustes."
    _abrir_url(url)
    return f"Abierto: {nombre_real}"


def abrir_aplicacion(nombre: str) -> str:
    clave = normalizar(nombre)
    if clave in ("chrome", "google chrome", "el chrome", "navegador"):
        if chrome_abierto() and _perfil_ya_abierto():
            traer_chrome_delante()
        else:
            abrir_chrome()
        return "Abriendo Chrome."
    apps = {normalizar(k): v for k, v in config.get("aplicaciones", {}).items()}
    if clave in apps:
        plataforma.abrir(apps[clave])  # nombres fijos de config.json
        return f"Abriendo {nombre}."
    acceso = plataforma.buscar_aplicacion(nombre)
    if acceso is None:
        return f"Error: no encuentro ninguna aplicación llamada {nombre}."
    if not plataforma.abrir_aplicacion(acceso):
        return f"Error: no he podido abrir {plataforma.nombre_app(acceso)}."
    return f"Abriendo {plataforma.nombre_app(acceso)}."


ACCIONES_MULTIMEDIA = ("subir_volumen", "bajar_volumen", "silenciar", "play_pausa", "siguiente", "anterior")


def control_multimedia(accion: str) -> str:
    if accion not in ACCIONES_MULTIMEDIA:
        return f"Error: no sé hacer {accion}."
    if not plataforma.multimedia(accion):
        if accion in ("play_pausa", "siguiente", "anterior"):
            return "Error: no encuentro ningún reproductor de música abierto."
        return "Error: no he podido cambiar el volumen."
    return "Hecho."


def ejecutar_comando(comando: str, explicacion: str) -> str:
    """Un comando de PowerShell (Windows), zsh (Mac) o bash (Linux), con permiso del usuario."""
    print(f"Comando propuesto: {comando}")
    ensenar(f"Comando que quiere ejecutar: {comando}")  # la explicación la escribe la IA: que veas el de verdad
    if not confirmar(f"Quiero {explicacion or 'ejecutar un comando'}. ¿Lo hago?"):
        return "Vale, no lo hago."
    try:
        r = plataforma.ejecutar_comando(comando, tiempo=60)
        if r.returncode != 0:
            return f"Error: el comando ha fallado. {(r.stderr or r.stdout).strip()[:200]}"
        return "Hecho."
    except subprocess.TimeoutExpired:
        return "Error: el comando tardó demasiado y se canceló."


def chrome_abierto() -> bool:
    return plataforma.chrome_abierto()


def _ruta_chrome() -> str | None:
    return plataforma.ruta_chrome(config)


# Chrome abierto por Jarvis: sin el aviso amarillo «… ha empezado a depurar este navegador»
OPCIONES_CHROME = ["--silent-debugger-extension-api"]


def es_ruta_chrome(ruta: str) -> bool:
    return plataforma.es_chrome(ruta)


def opciones_chrome() -> list[str]:
    """Con el perfil que tiene la extensión Claude in Chrome (o el elegido en los ajustes): si Chrome se abre
    con otro perfil, la extensión no está y la IA no puede usarlo."""
    perfil = plataforma.perfil_chrome(config)
    return [*OPCIONES_CHROME, *([f"--profile-directory={perfil}"] if perfil else [])]


_perfil_abierto_en = {}  # perfil -> cuándo lo abrió Jarvis (Chrome tarda unos segundos en apuntarlo)


def _perfil_ya_abierto() -> bool:
    perfil = plataforma.perfil_chrome(config)
    return not perfil or time.monotonic() - _perfil_abierto_en.get(perfil, -1e9) < 60 \
        or plataforma.perfil_abierto(perfil)


def abrir_chrome(*urls: str) -> None:
    ruta = _ruta_chrome()
    if ruta:
        opciones = opciones_chrome()
        perfil = next((o.split("=", 1)[1] for o in opciones if o.startswith("--profile-directory=")), "")
        if perfil:
            _perfil_abierto_en[perfil] = time.monotonic()
        subprocess.Popen([ruta, *opciones, *urls], start_new_session=not plataforma.ES_WINDOWS,
                         env=plataforma.entorno())
    elif plataforma.ES_MAC:
        subprocess.Popen(["open", "-a", "Google Chrome", *urls])
    elif plataforma.ES_WINDOWS:
        os.startfile("chrome")  # noqa: S606
    else:
        webbrowser.open(urls[0] if urls else "about:blank")


def asegurar_chrome() -> None:
    """La extensión Claude in Chrome solo funciona con Chrome abierto, y en el perfil donde está instalada:
    si no lo está, lo abre."""
    if chrome_abierto():
        if _perfil_ya_abierto():
            return
        abrir_chrome()  # Chrome está abierto, pero con otro perfil: abre una ventana del bueno
        time.sleep(3)
        return
    abrir_chrome()
    time.sleep(5)  # tiempo para que arranque y se conecte la extensión


def traer_chrome_delante() -> None:
    """Pone la ventana de Chrome delante (y la restaura si estaba minimizada), para ver cómo trabaja."""
    plataforma.traer_chrome_delante(plataforma.perfil_chrome(config) or "")


# Acciones que la IA puede pedir: tipo -> función(acción)
# Pasos de rutina que Jarvis hace solo, sin preguntar a la IA
PASOS_MULTIMEDIA = {
    "silencia": "silenciar", "silenciar": "silenciar", "silencia el pc": "silenciar", "quita el sonido": "silenciar",
    "sube el volumen": "subir_volumen", "subir volumen": "subir_volumen",
    "baja el volumen": "bajar_volumen", "bajar volumen": "bajar_volumen",
    "pausa": "play_pausa", "pausa la musica": "play_pausa", "pon musica": "play_pausa", "play": "play_pausa",
    "siguiente cancion": "siguiente", "cancion anterior": "anterior",
    # en catalán
    "silencia l'ordinador": "silenciar", "treu el so": "silenciar", "puja el volum": "subir_volumen",
    "abaixa el volum": "bajar_volumen", "posa musica": "play_pausa",
    "seguent canco": "siguiente", "canco anterior": "anterior",
}
_ABRIR = re.compile(r"^(?:abre|abrir|abreme|obre|obrir|obre'm|open|entra (?:al|a la|a|en el|en la|en)|ve a|"
                    r"ves a|vés a|entra a(?:l| la| l')?)\s*(?:el |la |los |las |mi |mis |l'|els |les |el meu |la meva )?"
                    r"(?<=\s|')(.+)$")


def accion_directa(paso: str, original: str | None = None) -> dict | None:
    """Si el paso es algo simple (un atajo, una web, un programa, el volumen), la acción para hacerlo ya.
    original: lo dicho sin tocar (en las direcciones web, las mayúsculas importan)."""
    p = normalizar(paso).strip(" .,;:!?¡¿")
    if p in PASOS_MULTIMEDIA:
        return {"tipo": "control_multimedia", "valor": PASOS_MULTIMEDIA[p]}
    abrir = _ABRIR.match(p)
    if not abrir:
        return None
    que = abrir.group(1).strip()
    url = re.search(r"https?://\S+", original or paso, re.I)
    if url and que.startswith(("http://", "https://")):
        return {"tipo": "abrir_web", "valor": url.group(0).rstrip(".,;:!?»\"'")}
    atajos = [normalizar(k) for k in config.get("atajos", {})]
    if que in atajos or difflib.get_close_matches(que, atajos, n=1, cutoff=0.85):
        return {"tipo": "abrir_atajo", "valor": que}
    apps = {normalizar(k) for k in config.get("aplicaciones", {})}
    if que in apps or que in ("chrome", "google chrome", "navegador") or normalizar(que) in plataforma.aplicaciones():
        return {"tipo": "abrir_aplicacion", "valor": que}
    return None


_PEDIR_RUTINA = set("""activa activar pon ponme poner haz hazme hacer inicia iniciar empieza empezar ejecuta lanza arranca
modo rutina la el mi de jarvis ya ahora oye activar engega posa fes comenca executa inicia mode la el meva meu ara
activate start run do begin launch the my routine mode now""".split())


def buscar_rutina(orden: str) -> str | None:
    """¿La orden es una de las rutinas guardadas? («modo clase», «activa el modo clase»…)"""
    def limpio(texto: str) -> str:
        return " ".join(re.findall(r"[\w'’·-]+", normalizar(texto)))

    o = " ".join(re.sub(r"\b(por favor|porfa|please|si us plau)\b", " ", limpio(orden)).split())
    mejor, largo = None, 0
    for nombre in config.get("rutinas", {}):
        n = limpio(nombre)
        donde = re.search(rf"(?<!\w){re.escape(n)}(?!\w)", o) if n else None
        if not donde or len(n) <= largo:  # entre «cine» y «cine noche», la más larga que hayas dicho
            continue
        resto = (o[:donde.start()] + o[donde.end():]).split()
        if len(resto) > 3 or (" " not in n and any(p not in _PEDIR_RUTINA for p in resto)):
            continue  # con un nombre de una palabra, «busca un cine» no es pedir la rutina «cine»
        mejor, largo = nombre, len(n)
    return mejor


def recordar(texto: str) -> str:
    """Guarda algo para siempre (sale en las instrucciones de la IA en cada chat)."""
    texto = " ".join(texto.split())
    if not texto:
        return "Error: no sé qué tengo que recordar."
    memoria = config.setdefault("memoria", [])
    if normalizar(texto) not in {normalizar(m) for m in memoria}:
        memoria.append(texto)
        del memoria[:-50]  # como mucho 50 cosas
        ajustes.guardar(config)
    return "Hecho."


def olvidar(texto: str) -> str:
    memoria = config.setdefault("memoria", [])
    buscado = normalizar(texto)
    if buscado in ("todo", "todo lo que sabes", "everything", "tot"):
        quitar = list(memoria)
    else:
        quitar = [m for m in memoria if buscado and (buscado in normalizar(m) or normalizar(m) in buscado)]
        if not quitar:  # por parecido, si lo dice con otras palabras
            parecidos = difflib.get_close_matches(buscado, [normalizar(m) for m in memoria], n=1, cutoff=0.5)
            quitar = [m for m in memoria if parecidos and normalizar(m) == parecidos[0]]
        if not quitar:  # «lo del profe» -> lo que tenga la palabra «profe»
            palabras = {w for w in re.findall(r"\w+", buscado) if len(w) > 3}
            comunes = {m: len(palabras & set(re.findall(r"\w+", normalizar(m)))) for m in memoria}
            mejor = max(comunes.values(), default=0)
            if mejor * 2 > len(palabras):  # más de la mitad de las palabras coinciden
                quitar = [m for m, n in comunes.items() if n == mejor][:1]
    if not quitar:
        return "Error: no tenía nada guardado sobre eso."
    config["memoria"] = [m for m in memoria if m not in quitar]
    ajustes.guardar(config)
    return "Hecho."


ACCIONES = {
    "abrir_atajo": lambda a: abrir_atajo(a["valor"]),
    "abrir_web": lambda a: abrir_web(a["valor"]),
    "buscar_en_google": lambda a: buscar_en_google(a["valor"]),
    "abrir_aplicacion": lambda a: abrir_aplicacion(a["valor"]),
    "control_multimedia": lambda a: control_multimedia(a["valor"]),
    "ejecutar_comando": lambda a: ejecutar_comando(a["valor"], a.get("explicacion", "")),
    "ejecutar_powershell": lambda a: ejecutar_comando(a["valor"], a.get("explicacion", "")),  # nombre de antes
    "recordar": lambda a: recordar(a["valor"]),
    "olvidar": lambda a: olvidar(a["valor"]),
    "recordatorio": lambda a: __import__("extras").recordatorio_desde_ia(a["valor"]),
}


def ejecutar(lista: list[dict]) -> list[str]:
    """Ejecuta las acciones en orden y devuelve los errores (para decírselos al usuario)."""
    errores = []
    if isinstance(lista, dict):  # la IA ha mandado una sola, sin la lista
        lista = [lista]
    for accion in lista if isinstance(lista, list) else []:
        if not isinstance(accion, dict):
            print(f"  [acción] no válida: {accion!r}")
            continue
        print(f"  [acción] {accion.get('tipo')}: {accion.get('valor')}")
        funcion = ACCIONES.get(accion.get("tipo"))
        try:
            resultado = funcion(accion) if funcion else f"Error: acción desconocida {accion.get('tipo')}"
        except Exception as e:
            resultado = f"Error: {e}"
        if resultado.startswith("Error") or resultado.startswith("Vale, no"):
            errores.append(resultado.removeprefix("Error: "))
    return errores
