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
from ajustes import normalizar

# Los rellena la app al arrancar
config: dict = {}
confirmar = lambda pregunta: False  # noqa: E731  (pregunta "¿Lo hago?" y devuelve True/False)

# Que los programas que lanza Jarvis no abran ventanas negras
SIN_VENTANA = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def _abrir_url(url: str) -> None:
    ruta = config.get("ruta_navegador", "").strip()
    if ruta and Path(ruta).exists():
        subprocess.Popen([ruta, *(OPCIONES_CHROME if es_ruta_chrome(ruta) else []), url])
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


def _accesos_menu_inicio() -> dict[str, Path]:
    carpetas = [
        Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / r"Microsoft\Windows\Start Menu\Programs",
        Path(os.environ.get("APPDATA", "")) / r"Microsoft\Windows\Start Menu\Programs",
        Path.home() / "Desktop",
    ]
    encontrados = {}
    for carpeta in carpetas:
        if carpeta.exists():
            for lnk in carpeta.rglob("*.lnk"):
                encontrados.setdefault(normalizar(lnk.stem), lnk)
    return encontrados


def abrir_aplicacion(nombre: str) -> str:
    if os.name != "nt":
        return "Error: abrir aplicaciones solo funciona en Windows."
    clave = normalizar(nombre)
    if clave in ("chrome", "google chrome", "el chrome", "navegador"):
        if chrome_abierto():
            traer_chrome_delante()
        else:
            abrir_chrome()
        return "Abriendo Chrome."
    apps = {normalizar(k): v for k, v in config.get("aplicaciones", {}).items()}
    if clave in apps:
        os.startfile(apps[clave])  # nombres fijos de config.json
        return f"Abriendo {nombre}."
    accesos = _accesos_menu_inicio()
    if clave in accesos:
        candidato = clave
    else:
        contienen = sorted((k for k in accesos if clave in k), key=len)
        parecidos = difflib.get_close_matches(clave, accesos.keys(), n=1, cutoff=0.6)
        candidato = contienen[0] if contienen else (parecidos[0] if parecidos else None)
    if candidato is None:
        return f"Error: no encuentro ninguna aplicación llamada {nombre}."
    os.startfile(str(accesos[candidato]))
    return f"Abriendo {accesos[candidato].stem}."


TECLAS_MULTIMEDIA = {
    "subir_volumen": ("volumeup", 5),
    "bajar_volumen": ("volumedown", 5),
    "silenciar": ("volumemute", 1),
    "play_pausa": ("playpause", 1),
    "siguiente": ("nexttrack", 1),
    "anterior": ("prevtrack", 1),
}


def control_multimedia(accion: str) -> str:
    if accion not in TECLAS_MULTIMEDIA:
        return f"Error: no sé hacer {accion}."
    import pyautogui

    tecla, veces = TECLAS_MULTIMEDIA[accion]
    pyautogui.press(tecla, presses=veces)
    return "Hecho."


def ejecutar_powershell(comando: str, explicacion: str) -> str:
    if os.name != "nt":
        return "Error: solo disponible en Windows."
    print(f"Comando propuesto: {comando}")
    if not confirmar(f"Quiero {explicacion or 'ejecutar un comando'}. ¿Lo hago?"):
        return "Vale, no lo hago."
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", comando],
                           capture_output=True, text=True, timeout=60, creationflags=SIN_VENTANA)
        if r.returncode != 0:
            return f"Error: el comando ha fallado. {(r.stderr or r.stdout).strip()[:200]}"
        return "Hecho."
    except subprocess.TimeoutExpired:
        return "Error: el comando tardó demasiado y se canceló."


def chrome_abierto() -> bool:
    if os.name != "nt":
        return True
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq chrome.exe", "/NH"],
                       capture_output=True, text=True, creationflags=SIN_VENTANA)
    return "chrome.exe" in r.stdout.lower()


def _ruta_chrome() -> str | None:
    candidatas = [config.get("ruta_navegador", "").strip(),
                  r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                  r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                  os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Google\Chrome\Application\chrome.exe")]
    return next((r for r in candidatas if r and Path(r).exists()), None)


# Chrome abierto por Jarvis: sin el aviso amarillo «… ha empezado a depurar este navegador»
OPCIONES_CHROME = ["--silent-debugger-extension-api"]


def es_ruta_chrome(ruta: str) -> bool:
    return Path(ruta).name.lower() == "chrome.exe"


def abrir_chrome(*urls: str) -> None:
    ruta = _ruta_chrome()
    if ruta:
        subprocess.Popen([ruta, *OPCIONES_CHROME, *urls])
    else:
        os.startfile("chrome")


def asegurar_chrome() -> None:
    """La extensión Claude in Chrome solo funciona con Chrome abierto: si no lo está, lo abre."""
    if chrome_abierto():
        return
    abrir_chrome()
    time.sleep(5)  # tiempo para que arranque y se conecte la extensión


def traer_chrome_delante() -> None:
    """Pone la ventana de Chrome delante (y la restaura si estaba minimizada), para ver cómo trabaja."""
    if os.name != "nt":
        return
    import ctypes
    from ctypes import wintypes

    import psutil

    u = ctypes.WinDLL("user32", use_last_error=True)
    u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    u.IsWindowVisible.argtypes = [wintypes.HWND]
    u.IsIconic.argtypes = [wintypes.HWND]
    u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    u.SetForegroundWindow.argtypes = [wintypes.HWND]
    u.keybd_event.argtypes = [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_void_p]
    encontrada = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def revisar(hwnd, _):
        nombre = ctypes.create_unicode_buffer(64)
        u.GetClassNameW(hwnd, nombre, 64)
        if nombre.value == "Chrome_WidgetWin_1" and u.IsWindowVisible(hwnd):
            pid = wintypes.DWORD()
            u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            try:
                if psutil.Process(pid.value).name().lower() == "chrome.exe":
                    encontrada.append(hwnd)
                    return False  # la primera es la de más arriba
            except Exception:
                pass
        return True

    u.EnumWindows(revisar, 0)
    if not encontrada:
        return
    hwnd = encontrada[0]
    if u.IsIconic(hwnd):
        u.ShowWindow(hwnd, 9)  # SW_RESTORE
    # Windows solo deja cambiar la ventana activa tras una pulsación: se simula la tecla Alt
    u.keybd_event(0x12, 0, 0, None)
    u.SetForegroundWindow(hwnd)
    u.keybd_event(0x12, 0, 0x0002, None)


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
    "abaixa el volum": "bajar_volumen", "pausa la musica": "play_pausa", "posa musica": "play_pausa",
    "seguent canco": "siguiente", "canco anterior": "anterior",
}
_ABRIR = re.compile(r"^(?:abre|abrir|abreme|obre|obrir|obre'm|open|entra (?:al|a la|a|en el|en la|en)|ve a|"
                    r"ves a|vés a|entra a(?:l| la| l')?)\s*(?:el |la |los |las |mi |mis |l'|els |les |el meu |la meva )?"
                    r"(?<=\s|')(.+)$")


def accion_directa(paso: str) -> dict | None:
    """Si el paso es algo simple (un atajo, una web, un programa, el volumen), la acción para hacerlo ya."""
    p = normalizar(paso).strip(" .,;:!?¡¿")
    if p in PASOS_MULTIMEDIA:
        return {"tipo": "control_multimedia", "valor": PASOS_MULTIMEDIA[p]}
    abrir = _ABRIR.match(p)
    if not abrir:
        return None
    que = abrir.group(1).strip()
    url = re.search(r"https?://\S+", paso)
    if url and que.startswith(("http://", "https://")):
        return {"tipo": "abrir_web", "valor": url.group(0)}
    atajos = [normalizar(k) for k in config.get("atajos", {})]
    if que in atajos or difflib.get_close_matches(que, atajos, n=1, cutoff=0.85):
        return {"tipo": "abrir_atajo", "valor": que}
    apps = {normalizar(k) for k in config.get("aplicaciones", {})}
    if que in apps or que in ("chrome", "google chrome", "navegador") or (os.name == "nt" and que in _accesos_menu_inicio()):
        return {"tipo": "abrir_aplicacion", "valor": que}
    return None


def buscar_rutina(orden: str) -> str | None:
    """¿La orden es una de las rutinas guardadas? («modo clase», «activa el modo clase»…)"""
    o = normalizar(orden).strip(" .,;:!?¡¿")
    o = re.sub(r"\b(por favor|porfa|please|si us plau)\b", "", o).strip(" .,;:!?¡¿")
    for nombre in config.get("rutinas", {}):
        n = normalizar(nombre)
        if n and n in o and len(o.split()) <= len(n.split()) + 3:
            return nombre
    return None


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
    "ejecutar_powershell": lambda a: ejecutar_powershell(a["valor"], a.get("explicacion", "")),
    "recordar": lambda a: recordar(a["valor"]),
    "olvidar": lambda a: olvidar(a["valor"]),
    "recordatorio": lambda a: __import__("extras").recordatorio_desde_ia(a["valor"]),
}


def ejecutar(lista: list[dict]) -> list[str]:
    """Ejecuta las acciones en orden y devuelve los errores (para decírselos al usuario)."""
    errores = []
    for accion in lista or []:
        print(f"  [acción] {accion.get('tipo')}: {accion.get('valor')}")
        funcion = ACCIONES.get(accion.get("tipo"))
        try:
            resultado = funcion(accion) if funcion else f"Error: acción desconocida {accion.get('tipo')}"
        except Exception as e:
            resultado = f"Error: {e}"
        if resultado.startswith("Error") or resultado.startswith("Vale, no"):
            errores.append(resultado.removeprefix("Error: "))
    return errores
