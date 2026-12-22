"""Lo que cambia entre Windows, macOS y Linux: abrir cosas, sonido, apagar, ventanas, comandos, carpetas…

El resto de Jarvis llama a estas funciones y no tiene que saber en qué sistema está.
- Windows: lo de siempre (PowerShell, os.startfile, la API de Windows).
- macOS: open, osascript, afplay, pmset.
- Linux (Ubuntu, Fedora…): xdg-open, systemctl/loginctl, pactl/wpctl, playerctl, los .desktop de las apps.

También sabe si Jarvis va como app empaquetada (Jarvis.app, el .deb o el .rpm): entonces los archivos de Jarvis
son de solo lectura y lo que guarda (ajustes, claves, registros) va a la carpeta de datos del usuario.
"""

import difflib
import glob
import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
import unicodedata
from pathlib import Path

ES_WINDOWS = os.name == "nt"
ES_MAC = sys.platform == "darwin"
ES_LINUX = not ES_WINDOWS and not ES_MAC
SISTEMA = "windows" if ES_WINDOWS else "mac" if ES_MAC else "linux"
NOMBRE = {"windows": "Windows", "mac": "macOS", "linux": "Linux"}[SISTEMA]

# Que los programas que lanza Jarvis no abran ventanas negras (solo existe en Windows)
SIN_VENTANA = subprocess.CREATE_NO_WINDOW if ES_WINDOWS else 0

# ---------------------------------------------------------------- carpetas

CONGELADO = bool(getattr(sys, "frozen", False))  # la app empaquetada (PyInstaller)
# Los archivos de Jarvis (código, ventana, iconos)
BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def _carpeta_datos() -> Path:
    if not CONGELADO:
        return BASE  # instalado con el instalador de Windows o desde el código: todo junto, como siempre
    if ES_MAC:
        return Path.home() / "Library" / "Application Support" / "Jarvis"
    if ES_WINDOWS:
        return Path(os.environ.get("APPDATA", Path.home())) / "Jarvis"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "jarvis"


# Lo que Jarvis guarda: config.json, claves.json, jarvis.log, uso_ia.csv, el perfil del navegador…
DATOS = _carpeta_datos()
DATOS.mkdir(parents=True, exist_ok=True)


def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn").strip()


def _preparar_path() -> None:
    """Las apps de Mac y Linux no heredan el PATH de la terminal: sin esto no encontrarían claude, codex, node,
    ollama… instalados con sus instaladores oficiales, Homebrew o npm."""
    if ES_WINDOWS:
        return
    casa = Path.home()
    extra = [casa / ".local" / "bin", casa / ".claude" / "local", casa / ".npm-global" / "bin", casa / ".bun" / "bin",
             casa / ".volta" / "bin", Path("/opt/homebrew/bin"), Path("/usr/local/bin"), Path("/snap/bin")]
    # node de nvm (la versión más nueva que haya)
    extra += sorted((Path(p) for p in glob.glob(str(casa / ".nvm" / "versions" / "node" / "*" / "bin"))), reverse=True)
    actual = os.environ.get("PATH", "").split(os.pathsep)
    nuevas = [str(c) for c in extra if c.is_dir() and str(c) not in actual]
    os.environ["PATH"] = os.pathsep.join(actual + nuevas)


_preparar_path()


def entorno() -> dict[str, str]:
    """El entorno para los programas que abre Jarvis. La app empaquetada de Linux pone sus propias librerías en
    LD_LIBRARY_PATH; si las heredan Chrome, xdg-open o el reproductor, pueden no abrirse: se quitan."""
    limpio = dict(os.environ)
    if CONGELADO and ES_LINUX:
        for variable in ("LD_LIBRARY_PATH", "QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH"):
            original = limpio.pop(f"{variable}_ORIG", None)
            limpio.pop(variable, None)
            if original:
                limpio[variable] = original
    return limpio


def buscar_programa(*nombres: str) -> str | None:
    for nombre in nombres:
        ruta = shutil.which(nombre)
        if ruta:
            return ruta
    return None


def _lanzar(*orden: str, esperar: bool = False, tiempo: float = 15) -> bool:
    """Lanza un programa del sistema; True si ha ido bien (o si ha arrancado, sin esperar)."""
    try:
        if esperar:
            r = subprocess.run(list(orden), capture_output=True, timeout=tiempo, creationflags=SIN_VENTANA,
                               env=entorno())
            return r.returncode == 0
        subprocess.Popen(list(orden), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=SIN_VENTANA, start_new_session=not ES_WINDOWS, env=entorno())
        return True
    except (OSError, subprocess.SubprocessError) as e:
        print(f"(No se ha podido ejecutar {orden[0]}: {e!r})")
        return False


def _osascript(script: str, esperar: bool = True) -> bool:
    return _lanzar("osascript", "-e", script, esperar=esperar)


# ---------------------------------------------------------------- abrir

def abrir(ruta: str | Path) -> bool:
    """Abre un archivo, carpeta o web con su programa (el PDF en el lector, la carpeta en el explorador…)."""
    ruta = str(ruta)
    if ES_WINDOWS:
        try:
            os.startfile(ruta)  # noqa: S606
            return True
        except OSError as e:
            print(f"(No se ha podido abrir {ruta}: {e!r})")
            return False
    if ES_MAC:
        return _lanzar("open", ruta)
    if shutil.which("xdg-open"):
        return _lanzar("xdg-open", ruta)
    return _lanzar("gio", "open", ruta)


# ---------------------------------------------------------------- aplicaciones

def _apps_windows() -> dict[str, Path]:
    carpetas = [Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / r"Microsoft\Windows\Start Menu\Programs",
                Path(os.environ.get("APPDATA", "")) / r"Microsoft\Windows\Start Menu\Programs",
                Path.home() / "Desktop"]
    encontrados = {}
    for carpeta in carpetas:
        if carpeta.exists():
            for lnk in carpeta.rglob("*.lnk"):
                encontrados.setdefault(_normalizar(lnk.stem), lnk)
    return encontrados


def _apps_mac() -> dict[str, Path]:
    encontrados = {}
    for carpeta in ("/Applications", "/Applications/Utilities", "/System/Applications",
                    "/System/Applications/Utilities", str(Path.home() / "Applications")):
        for app in glob.glob(os.path.join(carpeta, "*.app")):
            encontrados.setdefault(_normalizar(Path(app).stem), Path(app))
    return encontrados


def _carpetas_desktop() -> list[Path]:
    datos = os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")
    carpetas = [Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")] + [Path(d) for d in datos]
    carpetas += [Path("/var/lib/flatpak/exports/share"), Path.home() / ".local/share/flatpak/exports/share",
                 Path("/var/lib/snapd/desktop")]
    return [c / "applications" for c in carpetas if (c / "applications").is_dir()]


def _leer_desktop(ruta: Path) -> dict:
    datos, en_principal = {}, False
    try:
        for linea in ruta.read_text(encoding="utf-8", errors="replace").splitlines():
            linea = linea.strip()
            if linea.startswith("["):
                en_principal = linea == "[Desktop Entry]"
            elif en_principal and "=" in linea:
                clave, valor = linea.split("=", 1)
                datos.setdefault(clave.strip(), valor.strip())
    except OSError:
        pass
    return datos


def _apps_linux() -> dict[str, Path]:
    encontrados = {}
    for carpeta in _carpetas_desktop():
        for desktop in carpeta.glob("*.desktop"):
            d = _leer_desktop(desktop)
            if d.get("NoDisplay") == "true" or d.get("Hidden") == "true" or d.get("Type", "Application") != "Application":
                continue
            # Por su nombre en castellano, en catalán, en inglés y por el nombre del archivo
            for clave in ("Name[es]", "Name[ca]", "Name", "GenericName[es]"):
                if d.get(clave):
                    encontrados.setdefault(_normalizar(d[clave]), desktop)
            encontrados.setdefault(_normalizar(desktop.stem.split(".")[-1]), desktop)
    return encontrados


def aplicaciones() -> dict[str, Path]:
    """Los programas instalados: nombre normalizado -> acceso (.lnk, .app o .desktop)."""
    try:
        return _apps_windows() if ES_WINDOWS else _apps_mac() if ES_MAC else _apps_linux()
    except Exception as e:
        print(f"(No se han podido listar las aplicaciones: {e!r})")
        return {}


def nombre_app(acceso: Path) -> str:
    if acceso.suffix == ".desktop":
        return _leer_desktop(acceso).get("Name[es]") or _leer_desktop(acceso).get("Name") or acceso.stem
    return acceso.stem


def buscar_aplicacion(nombre: str) -> Path | None:
    apps = aplicaciones()
    clave = _normalizar(nombre)
    if clave in apps:
        return apps[clave]
    contienen = sorted((k for k in apps if clave in k), key=len)
    parecidos = difflib.get_close_matches(clave, apps.keys(), n=1, cutoff=0.6)
    candidato = contienen[0] if contienen else (parecidos[0] if parecidos else None)
    return apps[candidato] if candidato else None


def abrir_aplicacion(acceso: Path | str) -> bool:
    acceso = Path(acceso)
    if ES_WINDOWS:
        return abrir(acceso)
    if ES_MAC:
        return _lanzar("open", "-a", str(acceso)) if acceso.suffix == ".app" else _lanzar("open", "-a", acceso.name)
    if acceso.suffix == ".desktop":
        if shutil.which("gtk-launch") and _lanzar("gtk-launch", acceso.stem):
            return True
        if shutil.which("gio") and _lanzar("gio", "launch", str(acceso)):
            return True
        linea = _leer_desktop(acceso).get("Exec", "")
        orden = [p for p in shlex.split(linea) if not re.fullmatch(r"%[a-zA-Z]", p)]
        return bool(orden) and _lanzar(*orden)
    return _lanzar(str(acceso))


# ---------------------------------------------------------------- sonido

def pitido() -> None:
    """El pitido de «te he oído»."""
    def sonar():
        if ES_WINDOWS:
            import winsound
            winsound.Beep(880, 120)
        elif ES_MAC:
            _lanzar("afplay", "/System/Library/Sounds/Tink.aiff", esperar=True)
        else:
            for sonido in ("/usr/share/sounds/freedesktop/stereo/message.oga",
                           "/usr/share/sounds/freedesktop/stereo/bell.oga"):
                if Path(sonido).exists() and shutil.which("paplay"):
                    _lanzar("paplay", sonido, esperar=True)
                    return
    threading.Thread(target=sonar, daemon=True).start()


_BACKENDS_AUDIO = None  # los de siempre (las pruebas ponen el «nulo», sin altavoces)


def _esperar_proceso(proceso: subprocess.Popen, parar) -> None:
    """Espera a que acabe el reproductor; si parar() se cumple antes (le han interrumpido), lo corta."""
    while proceso.poll() is None:
        if parar is not None and parar():
            proceso.terminate()
            try:
                proceso.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proceso.kill()
            return
        threading.Event().wait(0.05)


def reproducir(ruta: Path, parar=None) -> None:
    """Reproduce un mp3 o wav y espera a que acabe (Mac y Linux; Windows lo hace voz.py).
    parar: función que, si devuelve True, corta el audio a media frase (para interrumpir a Jarvis)."""
    if ES_MAC and shutil.which("afplay"):
        _esperar_proceso(subprocess.Popen(["afplay", str(ruta)], stdin=subprocess.DEVNULL), parar)
        return
    try:
        import miniaudio  # decodifica el mp3 y suena por PipeWire/PulseAudio/ALSA o CoreAudio, sin programas aparte
    except ImportError:
        miniaudio = None
    if miniaudio is not None:
        info = miniaudio.get_file_info(str(ruta))
        acabado = threading.Event()
        flujo = miniaudio.stream_with_callbacks(miniaudio.stream_file(str(ruta)), end_callback=acabado.set)
        next(flujo)  # así empieza el generador
        with miniaudio.PlaybackDevice(**({"backends": _BACKENDS_AUDIO} if _BACKENDS_AUDIO else {})) as dispositivo:
            dispositivo.start(flujo)
            limite = info.duration + 5
            while not acabado.wait(0.05) and limite > 0:
                limite -= 0.05
                if parar is not None and parar():
                    return  # al salir del with, el dispositivo se para
            threading.Event().wait(0.3)  # que suene el último trozo
        return
    for orden in (["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"], ["mpg123", "-q"],
                  ["gst-play-1.0", "--quiet"], ["paplay"]):
        if shutil.which(orden[0]):
            _esperar_proceso(subprocess.Popen([*orden, str(ruta)], stdin=subprocess.DEVNULL, env=entorno()), parar)
            return
    raise RuntimeError("no hay ningún reproductor de audio")


# ---------------------------------------------------------------- volumen y música

_TECLAS_WINDOWS = {"subir_volumen": ("volumeup", 5), "bajar_volumen": ("volumedown", 5),
                   "silenciar": ("volumemute", 1), "play_pausa": ("playpause", 1), "siguiente": ("nexttrack", 1),
                   "anterior": ("prevtrack", 1)}
_MAC_VOLUMEN = {
    "subir_volumen": "set volume output volume ((output volume of (get volume settings)) + 10)",
    "bajar_volumen": "set volume output volume ((output volume of (get volume settings)) - 10)",
    "silenciar": "set volume output muted (not (output muted of (get volume settings)))",
}
_MAC_MUSICA = {"play_pausa": "playpause", "siguiente": "next track", "anterior": "previous track"}
_PLAYERCTL = {"play_pausa": "play-pause", "siguiente": "next", "anterior": "previous"}


def _mac_musica(accion: str) -> bool:
    """Spotify o Música, el que esté abierto."""
    for app in ("Spotify", "Music"):
        script = (f'if application "{app}" is running then\n tell application "{app}" to {_MAC_MUSICA[accion]}\n'
                  f' return "si"\nend if\nreturn "no"')
        try:
            r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)
            if r.stdout.strip() == "si":
                return True
        except (OSError, subprocess.SubprocessError):
            pass
    return False


def _linux_volumen(accion: str) -> bool:
    if shutil.which("wpctl"):  # PipeWire (Ubuntu 22.10+, Fedora 34+)
        orden = {"subir_volumen": ["set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@", "10%+"],
                 "bajar_volumen": ["set-volume", "@DEFAULT_AUDIO_SINK@", "10%-"],
                 "silenciar": ["set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"]}[accion]
        if _lanzar("wpctl", *orden, esperar=True):
            return True
    if shutil.which("pactl"):  # PulseAudio
        orden = {"subir_volumen": ["set-sink-volume", "@DEFAULT_SINK@", "+10%"],
                 "bajar_volumen": ["set-sink-volume", "@DEFAULT_SINK@", "-10%"],
                 "silenciar": ["set-sink-mute", "@DEFAULT_SINK@", "toggle"]}[accion]
        if _lanzar("pactl", *orden, esperar=True):
            return True
    if shutil.which("amixer"):
        orden = {"subir_volumen": ["set", "Master", "10%+"], "bajar_volumen": ["set", "Master", "10%-"],
                 "silenciar": ["set", "Master", "toggle"]}[accion]
        return _lanzar("amixer", "-q", *orden, esperar=True)
    return False


def _linux_musica(accion: str) -> bool:
    if shutil.which("playerctl"):
        return _lanzar("playerctl", _PLAYERCTL[accion], esperar=True)
    # Sin playerctl: el primer reproductor que hable MPRIS (Spotify, Rhythmbox, Firefox, Chrome…)
    metodo = {"play_pausa": "PlayPause", "siguiente": "Next", "anterior": "Previous"}[accion]
    if not shutil.which("gdbus"):
        return False
    try:
        r = subprocess.run(["gdbus", "call", "--session", "--dest", "org.freedesktop.DBus", "--object-path",
                            "/org/freedesktop/DBus", "--method", "org.freedesktop.DBus.ListNames"],
                           capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return False
    for nombre in re.findall(r"'(org\.mpris\.MediaPlayer2\.[^']+)'", r.stdout):
        if _lanzar("gdbus", "call", "--session", "--dest", nombre, "--object-path", "/org/mpris/MediaPlayer2",
                   "--method", f"org.mpris.MediaPlayer2.Player.{metodo}", esperar=True):
            return True
    return False


def multimedia(accion: str) -> bool:
    """subir_volumen, bajar_volumen, silenciar, play_pausa, siguiente, anterior."""
    if ES_WINDOWS:
        import pyautogui

        tecla, veces = _TECLAS_WINDOWS[accion]
        pyautogui.press(tecla, presses=veces)
        return True
    if ES_MAC:
        return _osascript(_MAC_VOLUMEN[accion]) if accion in _MAC_VOLUMEN else _mac_musica(accion)
    return _linux_volumen(accion) if accion in ("subir_volumen", "bajar_volumen", "silenciar") else _linux_musica(accion)


# ---------------------------------------------------------------- el ordenador

_apagado: threading.Timer | None = None  # Mac y Linux: el apagado en 10 segundos, que se puede cancelar


def _en(segundos: int, funcion) -> bool:
    global _apagado
    if _apagado is not None:
        _apagado.cancel()
    _apagado = threading.Timer(segundos, funcion)
    _apagado.daemon = False  # que se apague aunque Jarvis se cierre antes
    _apagado.start()
    return True


def apagar(segundos: int = 10) -> bool:
    if ES_WINDOWS:
        return _lanzar("shutdown", "/s", "/t", str(segundos))
    if ES_MAC:
        return _en(segundos, lambda: _osascript('tell application "System Events" to shut down'))
    return _en(segundos, lambda: _lanzar("systemctl", "poweroff"))


def reiniciar(segundos: int = 10) -> bool:
    if ES_WINDOWS:
        return _lanzar("shutdown", "/r", "/t", str(segundos))
    if ES_MAC:
        return _en(segundos, lambda: _osascript('tell application "System Events" to restart'))
    return _en(segundos, lambda: _lanzar("systemctl", "reboot"))


def cancelar_apagado() -> bool:
    global _apagado
    if ES_WINDOWS:
        return _lanzar("shutdown", "/a")
    if _apagado is not None:
        _apagado.cancel()
        _apagado = None
    return True


def suspender() -> bool:
    """Después de unos segundos, para que se oiga la respuesta."""
    if ES_WINDOWS:
        return _lanzar("powershell", "-NoProfile", "-Command",
                       "Start-Sleep 3; Add-Type -AssemblyName System.Windows.Forms; "
                       "[System.Windows.Forms.Application]::SetSuspendState('Suspend', $false, $false)")
    if ES_MAC:
        return _en(3, lambda: _lanzar("pmset", "sleepnow"))
    return _en(3, lambda: _lanzar("systemctl", "suspend"))


def cerrar_sesion() -> bool:
    if ES_WINDOWS:
        return _lanzar("shutdown", "/l")
    if ES_MAC:
        return _osascript('tell application "System Events" to log out', esperar=False)
    if shutil.which("gnome-session-quit"):
        return _lanzar("gnome-session-quit", "--logout", "--no-prompt")
    if shutil.which("qdbus"):  # KDE
        return _lanzar("qdbus", "org.kde.ksmserver", "/KSMServer", "logout", "0", "0", "0")
    sesion = os.environ.get("XDG_SESSION_ID")
    return bool(sesion) and _lanzar("loginctl", "terminate-session", sesion)


def bloquear() -> bool:
    if ES_WINDOWS:
        return _lanzar("rundll32.exe", "user32.dll,LockWorkStation")
    if ES_MAC:
        # Ctrl + Cmd + Q: la pantalla de bloqueo de macOS
        return _osascript('tell application "System Events" to keystroke "q" using {control down, command down}')
    return (_lanzar("loginctl", "lock-session", esperar=True)
            or _lanzar("xdg-screensaver", "lock", esperar=True)
            or _lanzar("dbus-send", "--type=method_call", "--dest=org.gnome.ScreenSaver", "/org/gnome/ScreenSaver",
                       "org.gnome.ScreenSaver.Lock", esperar=True))


# ---------------------------------------------------------------- comandos

TERMINAL = "PowerShell" if ES_WINDOWS else "zsh (Terminal de macOS)" if ES_MAC else "bash"


def ejecutar_comando(comando: str, tiempo: float = 60) -> subprocess.CompletedProcess:
    """Un comando de PowerShell (Windows), zsh (Mac) o bash (Linux)."""
    if ES_WINDOWS:
        # Que PowerShell escriba en UTF-8: si no, los acentos salen mal o dan error al leerlos
        utf8 = "try{[Console]::OutputEncoding=[Text.Encoding]::UTF8}catch{}; "
        orden = ["powershell", "-NoProfile", "-NonInteractive", "-Command", utf8 + comando]
    else:
        orden = [buscar_programa("zsh" if ES_MAC else "bash", "bash", "sh") or "/bin/sh", "-lc", comando]
    # Sin entrada: heredaría la de la herramienta de la IA (por donde habla con ella) y la dejaría colgada
    return subprocess.run(orden, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=tiempo,
                          creationflags=SIN_VENTANA, cwd=str(Path.home()), stdin=subprocess.DEVNULL, env=entorno())


def abrir_terminal(comando: str) -> bool:
    """Abre una terminal que ejecuta el comando (para instalar Claude Code e iniciar sesión, por ejemplo)."""
    if ES_WINDOWS:
        return _lanzar("cmd", "/c", "start", "powershell", "-NoExit", "-Command", comando)
    if ES_MAC:
        seguro = comando.replace("\\", "\\\\").replace('"', '\\"')
        return _osascript(f'tell application "Terminal"\n activate\n do script "{seguro}"\nend tell')
    final = f"{comando}; echo; read -p 'Pulsa Intro para cerrar...'"
    for terminal, argumentos in (("gnome-terminal", ["--", "bash", "-lc", final]),
                                 ("ptyxis", ["--", "bash", "-lc", final]),
                                 ("kgx", ["--", "bash", "-lc", final]),
                                 ("konsole", ["-e", "bash", "-lc", final]),
                                 ("xfce4-terminal", ["-x", "bash", "-lc", final]),
                                 ("x-terminal-emulator", ["-e", "bash", "-lc", final]),
                                 ("xterm", ["-e", "bash", "-lc", final])):
        if shutil.which(terminal):
            return _lanzar(terminal, *argumentos)
    return False


# Cómo instalar lo que usa Jarvis por detrás (los instaladores oficiales)
INSTALAR = {
    "claude": {"windows": "irm https://claude.ai/install.ps1 | iex; claude",
               "otros": "curl -fsSL https://claude.ai/install.sh | bash && ~/.local/bin/claude"},
    "codex": {"windows": "npm install -g @openai/codex; codex login",
              "otros": "npm install -g @openai/codex && codex login"},
    "ollama": {"windows": "winget install -e --id Ollama.Ollama",
               "mac": "brew install --cask ollama || open https://ollama.com/download",
               "otros": "curl -fsSL https://ollama.com/install.sh | sh"},
}


def instalar(programa: str) -> bool:
    ordenes = INSTALAR[programa]
    return abrir_terminal(ordenes.get(SISTEMA) or ordenes["otros"])


# ---------------------------------------------------------------- Chrome

def rutas_chrome(config: dict | None = None) -> list[str]:
    propia = (config or {}).get("ruta_navegador", "").strip()
    if ES_WINDOWS:
        fijas = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                 r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                 os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Google\Chrome\Application\chrome.exe")]
    elif ES_MAC:
        fijas = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                 str(Path.home() / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome")]
    else:
        fijas = [buscar_programa(n) or "" for n in ("google-chrome", "google-chrome-stable", "chromium",
                                                    "chromium-browser")]
    return [r for r in [propia, *fijas] if r]


def ruta_chrome(config: dict | None = None) -> str | None:
    return next((r for r in rutas_chrome(config) if Path(r).exists()), None)


# La extensión Claude in Chrome (la que usa Claude con tu plan) y dónde guarda Chrome sus perfiles
ID_CLAUDE_CHROME = "fcoeoabgfenejglbffodgkkbkcdhcgfn"


def carpeta_perfiles_chrome() -> Path | None:
    if ES_WINDOWS:
        opciones = [Path(os.environ.get("LOCALAPPDATA", "")) / "Google" / "Chrome" / "User Data"]
    elif ES_MAC:
        opciones = [Path.home() / "Library" / "Application Support" / "Google" / "Chrome"]
    else:
        opciones = [Path.home() / ".config" / n for n in ("google-chrome", "chromium")]
    return next((c for c in opciones if (c / "Local State").is_file()), None)


def _leer_json(ruta: Path) -> dict:
    import json

    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _tiene_claude(carpeta: Path) -> bool:
    """La extensión está instalada (y no desactivada) en ese perfil."""
    if not (carpeta / "Extensions" / ID_CLAUDE_CHROME).is_dir():
        return False
    for archivo in ("Secure Preferences", "Preferences"):
        datos = _leer_json(carpeta / archivo).get("extensions", {}).get("settings", {}).get(ID_CLAUDE_CHROME)
        if isinstance(datos, dict):
            return not datos.get("disable_reasons") and datos.get("state", 1) != 0
    return True


def perfiles_chrome() -> list[dict]:
    """Los perfiles de Chrome: carpeta («Default», «Profile 1»…), nombre, si tienen Claude in Chrome y si
    están abiertos ahora (Chrome lo apunta en «Local State» con unos segundos de retraso)."""
    base = carpeta_perfiles_chrome()
    if not base:
        return []
    estado = _leer_json(base / "Local State").get("profile", {})
    info = estado.get("info_cache", {}) or {}
    abiertos = set(estado.get("last_active_profiles", []) or [])
    carpetas = list(info) or [c.name for c in base.iterdir() if c.name == "Default" or c.name.startswith("Profile ")]
    perfiles = []
    for carpeta in carpetas:
        if not (base / carpeta).is_dir():
            continue
        datos = info.get(carpeta, {})
        perfiles.append({"carpeta": carpeta, "nombre": datos.get("name") or carpeta,
                         "cuenta": datos.get("user_name", ""), "claude": _tiene_claude(base / carpeta),
                         "abierto": carpeta in abiertos, "ultimo": carpeta == estado.get("last_used")})
    return perfiles


def perfil_chrome(config: dict | None = None) -> str | None:
    """El perfil con el que Jarvis abre Chrome: el elegido en los ajustes o, si no, el que tiene la extensión
    Claude in Chrome (si hay varios, el último usado). None: el de siempre de Chrome."""
    perfiles = perfiles_chrome()
    elegido = (config or {}).get("perfil_chrome", "")
    if elegido and any(p["carpeta"] == elegido for p in perfiles):
        return elegido
    con_claude = [p for p in perfiles if p["claude"]]
    if not con_claude or len(con_claude) == len(perfiles):
        return None  # en ninguno o en todos: da igual cuál
    return next((p["carpeta"] for p in con_claude if p["ultimo"]), con_claude[0]["carpeta"])


def perfil_abierto(carpeta: str) -> bool:
    return any(p["carpeta"] == carpeta and p["abierto"] for p in perfiles_chrome())


def nombre_perfil_chrome(carpeta: str) -> str:
    return next((p["nombre"] for p in perfiles_chrome() if p["carpeta"] == carpeta), carpeta)


def es_chrome(ruta: str) -> bool:
    nombre = Path(ruta).name.lower()
    return nombre in ("chrome.exe", "google chrome", "google-chrome", "google-chrome-stable", "chrome") \
        or nombre.startswith("chromium")


def _procesos_chrome() -> list:
    try:
        import psutil
    except ImportError:
        return []
    nombres = {"chrome.exe", "google chrome", "chrome", "chromium", "chromium-browser"}
    encontrados = []
    for p in psutil.process_iter(["name"]):
        try:
            if (p.info["name"] or "").lower() in nombres:
                encontrados.append(p)
        except Exception:
            pass
    return encontrados


def chrome_abierto() -> bool:
    if ES_WINDOWS:
        r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq chrome.exe", "/NH"],
                           capture_output=True, text=True, creationflags=SIN_VENTANA)
        return "chrome.exe" in r.stdout.lower()
    return bool(_procesos_chrome())


def traer_chrome_delante(perfil: str = "") -> None:
    """Pone la ventana de Chrome delante (y la restaura si estaba minimizada), para ver cómo trabaja.
    Con varios perfiles abiertos, Chrome pone su nombre en el título: se prefiere la ventana de `perfil`."""
    if ES_MAC:
        _lanzar("open", "-a", "Google Chrome")
    elif ES_LINUX:
        activar_ventana("Google Chrome") or activar_ventana("Chromium")
    else:
        _chrome_delante_windows(nombre_perfil_chrome(perfil) if perfil else "")


def _chrome_delante_windows(nombre_perfil: str = "") -> None:
    import ctypes
    from ctypes import wintypes

    import psutil

    u = ctypes.WinDLL("user32", use_last_error=True)
    u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    u.IsWindowVisible.argtypes = [wintypes.HWND]
    u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    u.IsIconic.argtypes = [wintypes.HWND]
    u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    u.SetForegroundWindow.argtypes = [wintypes.HWND]
    u.keybd_event.argtypes = [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_void_p]
    encontrada, del_perfil = [], []
    marca = f" - {nombre_perfil} - " if nombre_perfil else ""

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def revisar(hwnd, _):
        nombre = ctypes.create_unicode_buffer(64)
        u.GetClassNameW(hwnd, nombre, 64)
        if nombre.value == "Chrome_WidgetWin_1" and u.IsWindowVisible(hwnd):
            pid = wintypes.DWORD()
            u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            try:
                if psutil.Process(pid.value).name().lower() == "chrome.exe":
                    encontrada.append(hwnd)  # la primera es la de más arriba
                    titulo = ctypes.create_unicode_buffer(512)
                    u.GetWindowTextW(hwnd, titulo, 512)
                    if not marca or marca in titulo.value:
                        del_perfil.append(hwnd)
                        return False
            except Exception:
                pass
        return True

    u.EnumWindows(revisar, 0)
    if not encontrada:
        return
    hwnd = (del_perfil or encontrada)[0]
    if u.IsIconic(hwnd):
        u.ShowWindow(hwnd, 9)  # SW_RESTORE
    # Windows solo deja cambiar la ventana activa tras una pulsación: se simula la tecla Alt
    u.keybd_event(0x12, 0, 0, None)
    u.SetForegroundWindow(hwnd)
    u.keybd_event(0x12, 0, 0x0002, None)


# ---------------------------------------------------------------- ventanas

def wayland() -> bool:
    """En Linux con Wayland (lo normal en Ubuntu y Fedora) el teclado, el ratón y las capturas de otras
    ventanas están restringidos; con «Ubuntu en Xorg» funciona todo."""
    return ES_LINUX and (os.environ.get("XDG_SESSION_TYPE") == "wayland" or bool(os.environ.get("WAYLAND_DISPLAY")))


def captura():
    """Captura de toda la pantalla (imagen de Pillow)."""
    if not ES_LINUX:
        import pyautogui

        return pyautogui.screenshot()
    from PIL import Image, ImageGrab

    if wayland():  # por X solo se vería la parte de XWayland: mejor el programa de capturas del escritorio
        import tempfile

        for orden in (["grim"], ["gnome-screenshot", "-f"], ["spectacle", "-n", "-b", "-f", "-o"]):
            if not buscar_programa(orden[0]):
                continue
            fd, ruta = tempfile.mkstemp(".png")
            os.close(fd)
            try:
                if subprocess.run([*orden, ruta], capture_output=True, timeout=15).returncode == 0:
                    with Image.open(ruta) as imagen:
                        return imagen.convert("RGB")
            except Exception:
                pass
            finally:
                Path(ruta).unlink(missing_ok=True)
    return ImageGrab.grab()


def ventanas() -> list[str]:
    """Los títulos de las ventanas abiertas."""
    if ES_WINDOWS:
        import pyautogui
        return [t for t in pyautogui.getAllTitles() if t.strip()]
    if ES_MAC:
        script = ('set salida to ""\ntell application "System Events"\n repeat with p in (every process whose '
                  'background only is false)\n  repeat with w in (every window of p)\n   set salida to salida & '
                  '(name of p) & " — " & (name of w) & linefeed\n  end repeat\n end repeat\nend tell\nreturn salida')
        try:
            r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=15)
            return [t for t in r.stdout.splitlines() if t.strip()]
        except (OSError, subprocess.SubprocessError):
            return []
    if shutil.which("wmctrl"):
        r = subprocess.run(["wmctrl", "-l"], capture_output=True, text=True)
        return [linea.split(None, 3)[3] for linea in r.stdout.splitlines() if len(linea.split(None, 3)) == 4]
    return []


def activar_ventana(titulo: str) -> str | None:
    """Pone delante la ventana que tenga ese texto en el título. Devuelve su título, o None."""
    if ES_WINDOWS:
        import pyautogui

        encontradas = [v for v in pyautogui.getAllWindows() if titulo.lower() in v.title.lower() and v.title.strip()]
        if not encontradas:
            return None
        ventana = encontradas[0]
        try:
            if ventana.isMinimized:
                ventana.restore()
            pyautogui.press("alt")  # Windows solo deja cambiar de ventana tras una pulsación
            ventana.activate()
        except Exception:
            pass
        return ventana.title
    for completo in ventanas():
        if titulo.lower() in completo.lower():
            if ES_MAC:
                proceso = completo.split(" — ", 1)[0]
                _osascript(f'tell application "{proceso}" to activate')
            else:
                _lanzar("wmctrl", "-a", titulo, esperar=True)
            return completo
    return None


def hay_bandeja_x11() -> bool:
    """¿Hay una bandeja de iconos (la de junto al reloj) donde poner el de Jarvis? (Linux con X11/XWayland)"""
    try:
        from Xlib import X, display

        d = display.Display()
        try:
            seleccion = d.intern_atom(f"_NET_SYSTEM_TRAY_S{d.get_default_screen()}")
            return d.get_selection_owner(seleccion) != X.NONE
        finally:
            d.close()
    except Exception:
        return False


# ---------------------------------------------------------------- teclas y portapapeles

TECLA_ATAJOS = "command" if ES_MAC else "ctrl"  # Cmd + V en Mac, Ctrl + V en los demás


def pegar() -> None:
    import pyautogui
    pyautogui.hotkey(TECLA_ATAJOS, "v")


# ---------------------------------------------------------------- carpetas del usuario

_XDG = {"escritorio": "DESKTOP", "documentos": "DOCUMENTS", "descargas": "DOWNLOAD", "imagenes": "PICTURES",
        "musica": "MUSIC", "videos": "VIDEOS"}
_INGLES = {"escritorio": "Desktop", "documentos": "Documents", "descargas": "Downloads", "imagenes": "Pictures",
           "musica": "Music", "videos": "Movies" if ES_MAC else "Videos"}


def carpeta_usuario(clave: str) -> str:
    """escritorio, documentos, descargas, imagenes, musica o videos (en Linux, la de verdad aunque esté en
    castellano: «Escritorio», «Descargas»…)."""
    if ES_LINUX and shutil.which("xdg-user-dir"):
        try:
            r = subprocess.run(["xdg-user-dir", _XDG[clave]], capture_output=True, text=True, timeout=5)
            ruta = r.stdout.strip()
            if ruta and ruta != str(Path.home()) and Path(ruta).is_dir():
                return ruta
        except (OSError, subprocess.SubprocessError):
            pass
    return str(Path.home() / _INGLES[clave])


# ---------------------------------------------------------------- Python para las herramientas

def orden_python(modulo: str) -> list[str]:
    """Cómo arrancar escritorio_mcp.py o web_mcp.py como programa aparte (las herramientas que usa la IA).
    En la app empaquetada no hay python.exe: se arranca la propia app con --servidor."""
    if CONGELADO:
        return [sys.executable, "--servidor", modulo]
    python = Path(sys.executable)
    sin_ventana = python.with_name("pythonw.exe")  # Windows: sin ventana negra
    return [str(sin_ventana if sin_ventana.exists() else python), str(BASE / f"{modulo}.py")]


def ollama_instalado() -> bool:
    if buscar_programa("ollama"):
        return True
    if ES_WINDOWS:
        return (Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe").exists()
    return ES_MAC and Path("/Applications/Ollama.app").exists()


def buscar_claude() -> str | None:
    ruta = shutil.which("claude")
    if ruta:
        return ruta
    for candidato in (Path.home() / ".local" / "bin" / ("claude.exe" if ES_WINDOWS else "claude"),
                      Path.home() / ".claude" / "local" / "claude"):
        if candidato.exists():
            return str(candidato)
    return None


# ---------------------------------------------------------------- abrir al encender (Mac y Linux)
# En Windows lo pone el instalador (un acceso en la carpeta Inicio).

_AGENTE_MAC = Path.home() / "Library" / "LaunchAgents" / "io.github.jarvis-asistente.plist"
_AUTOSTART_LINUX = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "autostart" / "jarvis.desktop"


def _app_mac() -> str | None:
    """La carpeta Jarvis.app en la que va esta app (si va empaquetada)."""
    for padre in Path(sys.executable).resolve().parents:
        if padre.suffix == ".app":
            return str(padre)
    return None


def arranque_automatico() -> bool | None:
    """¿Se abre Jarvis al encender? None si aquí no se puede cambiar (Windows, o sin empaquetar)."""
    if ES_WINDOWS or not CONGELADO:
        return None
    return (_AGENTE_MAC if ES_MAC else _AUTOSTART_LINUX).exists()


def poner_arranque_automatico(activar: bool) -> bool:
    if ES_WINDOWS or not CONGELADO:
        return False
    archivo = _AGENTE_MAC if ES_MAC else _AUTOSTART_LINUX
    if not activar:
        archivo.unlink(missing_ok=True)
        return True
    archivo.parent.mkdir(parents=True, exist_ok=True)
    if ES_MAC:
        app = _app_mac() or "/Applications/Jarvis.app"
        archivo.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>io.github.jarvis-asistente</string>
  <key>ProgramArguments</key>
  <array><string>/usr/bin/open</string><string>-a</string><string>{app}</string><string>--args</string><string>--oculto</string></array>
  <key>RunAtLoad</key><true/>
</dict>
</plist>
""", encoding="utf-8")
    else:
        archivo.write_text(f"""[Desktop Entry]
Type=Application
Name=Jarvis
Comment=Asistente de voz
Exec={shlex.quote(sys.executable)} --oculto
Icon=jarvis
X-GNOME-Autostart-enabled=true
""", encoding="utf-8")
    return True
