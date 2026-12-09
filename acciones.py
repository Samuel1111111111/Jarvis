"""Lo que Jarvis puede hacer en tu PC. Lo ejecuta este programa, nunca la IA directamente."""

import difflib
import os
import subprocess
import time
import urllib.parse
import webbrowser
from pathlib import Path

from ajustes import normalizar

# Los rellena la app al arrancar
config: dict = {}
confirmar = lambda pregunta: False  # noqa: E731  (pregunta "¿Lo hago?" y devuelve True/False)

# Que los programas que lanza Jarvis no abran ventanas negras
SIN_VENTANA = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def _abrir_url(url: str) -> None:
    ruta = config.get("ruta_navegador", "").strip()
    if ruta and Path(ruta).exists():
        subprocess.Popen([ruta, url])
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


def asegurar_chrome() -> None:
    """La extensión Claude in Chrome solo funciona con Chrome abierto: si no lo está, lo abre."""
    if chrome_abierto():
        return
    ruta = config.get("ruta_navegador", "").strip()
    if ruta and Path(ruta).exists():
        subprocess.Popen([ruta])
    else:
        os.startfile("chrome")
    time.sleep(5)  # tiempo para que arranque y se conecte la extensión


# Acciones que la IA puede pedir: tipo -> función(acción)
ACCIONES = {
    "abrir_atajo": lambda a: abrir_atajo(a["valor"]),
    "abrir_web": lambda a: abrir_web(a["valor"]),
    "buscar_en_google": lambda a: buscar_en_google(a["valor"]),
    "abrir_aplicacion": lambda a: abrir_aplicacion(a["valor"]),
    "control_multimedia": lambda a: control_multimedia(a["valor"]),
    "ejecutar_powershell": lambda a: ejecutar_powershell(a["valor"], a.get("explicacion", "")),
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
