"""
JARVIS - asistente de voz para Windows que funciona con Claude.

Di "Hola Jarvis, abre Google" o "Jarvis, entra al Moodle de Xarxes Locals"
y Claude decide qué hacer (abrir webs, apps, buscar, volumen...).
Usa Claude Code con tu cuenta de Claude Pro: no hace falta pagar la API.

Uso:
    pythonw jarvis.py          -> en segundo plano, con icono junto al reloj (lo normal)
    python jarvis.py           -> igual, pero viendo lo que pasa en la consola
    python jarvis.py --texto   -> modo texto (para probar sin micrófono)
"""

import datetime
import difflib
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.parse
import webbrowser
from pathlib import Path


BASE = Path(__file__).resolve().parent
CONFIG = json.loads((BASE / "config.json").read_text(encoding="utf-8"))

MODELO = CONFIG.get("modelo", "sonnet")
IDIOMA = CONFIG.get("idioma", "es-ES")
PALABRAS_CLAVE = [p.lower() for p in CONFIG.get("palabras_clave", ["jarvis"])]
SEGUNDOS_CONVERSACION = CONFIG.get("segundos_conversacion", 8)
MINUTOS_MEMORIA = CONFIG.get("minutos_memoria", 10)
USAR_CHROME = CONFIG.get("usar_chrome", True)
PALABRAS_CHROME = ["chrome", "moodle", "gmail", "correo", "web", "pagina", "navegador", "youtube",
                   "entra", "busca", "mira", "descarga", "tarea", "xarxes"]

# Sin consola (pythonw.exe) no hay dónde escribir: todo va a jarvis.log.
if sys.stdout is None or sys.stderr is None:
    _log = open(BASE / "jarvis.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = _log

# Que los programas que lanza Jarvis (claude, powershell) no abran ventanas negras.
SIN_VENTANA = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def normalizar(texto: str) -> str:
    """Minúsculas y sin acentos, para comparar nombres."""
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn").strip()


# --------------------------------------------------------------------------
# Voz: hablar (TTS) y escuchar (STT)
# --------------------------------------------------------------------------

def hablar(texto: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] JARVIS: {texto}")
    if MODO_TEXTO:
        return
    try:
        import pyttsx3

        # En Windows pyttsx3 a veces se cuelga si se reutiliza el motor:
        # se crea uno nuevo en cada frase.
        motor = pyttsx3.init()
        for voz in motor.getProperty("voices"):
            nombre = (voz.name + " " + voz.id).lower()
            if any(k in nombre for k in ("spanish", "español", "es-es", "es_es", "helena", "laura", "sabina", "pablo")):
                motor.setProperty("voice", voz.id)
                break
        motor.setProperty("rate", CONFIG.get("velocidad_voz", 185))
        motor.say(texto)
        motor.runAndWait()
        motor.stop()
    except Exception as e:  # sin voz, al menos se ve en pantalla
        print(f"(No se pudo usar la voz: {e})")


class Oido:
    """Escucha el micrófono y transcribe con el reconocedor de Google."""

    def __init__(self):
        import speech_recognition as sr

        self.sr = sr
        self.rec = sr.Recognizer()
        self.rec.dynamic_energy_threshold = True
        self.rec.pause_threshold = 0.8
        self.mic = sr.Microphone()
        with self.mic as fuente:
            print("Calibrando el ruido ambiente, silencio un segundo...")
            self.rec.adjust_for_ambient_noise(fuente, duration=1)

    def escuchar(self, espera: float | None = None, limite: float = 10) -> str | None:
        with self.mic as fuente:
            try:
                audio = self.rec.listen(fuente, timeout=espera, phrase_time_limit=limite)
            except self.sr.WaitTimeoutError:
                return None
        try:
            texto = self.rec.recognize_google(audio, language=IDIOMA)
            print(f"[{time.strftime('%H:%M:%S')}] Tú: {texto}")
            return texto
        except self.sr.UnknownValueError:
            return None
        except self.sr.RequestError as e:
            print(f"(Error del reconocimiento de voz: {e})")
            return None


OIDO: "Oido | None" = None
MODO_TEXTO = "--texto" in sys.argv


def confirmar(pregunta: str) -> bool:
    """Pide un 'sí' antes de hacer algo delicado."""
    if MODO_TEXTO or OIDO is None:
        return input(f"{pregunta} (s/n): ").strip().lower().startswith("s")
    hablar(pregunta)
    respuesta = OIDO.escuchar(espera=6, limite=4) or ""
    return normalizar(respuesta).startswith(("si", "vale", "claro", "adelante", "confirmo", "ok"))


# --------------------------------------------------------------------------
# Herramientas que Claude puede usar en tu PC
# --------------------------------------------------------------------------

def _abrir_url(url: str) -> None:
    ruta = CONFIG.get("ruta_navegador", "").strip()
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
    return f"Abierto en el navegador: {url}"


def buscar_en_google(consulta: str) -> str:
    _abrir_url("https://www.google.com/search?q=" + urllib.parse.quote_plus(consulta))
    return f"Búsqueda abierta en Google: {consulta}"


def abrir_atajo(nombre: str) -> str:
    atajos = CONFIG.get("atajos", {})
    por_nombre = {normalizar(k): v for k, v in atajos.items()}
    clave = normalizar(nombre)
    if clave not in por_nombre:
        parecidos = difflib.get_close_matches(clave, por_nombre.keys(), n=1, cutoff=0.5)
        if not parecidos:
            return f"Error: no hay ningún atajo llamado '{nombre}'. Atajos: {', '.join(atajos)}"
        clave = parecidos[0]
    url = por_nombre[clave]
    if "TU-MOODLE" in url:
        return "Error: primero tienes que poner la dirección real de ese atajo en config.json."
    _abrir_url(url)
    return f"Abierto el atajo '{clave}': {url}"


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
    apps = {normalizar(k): v for k, v in CONFIG.get("aplicaciones", {}).items()}
    if clave in apps:
        os.startfile(apps[clave])  # nombres fijos de config.json
        return f"Abriendo {nombre}."
    accesos = _accesos_menu_inicio()
    candidato = None
    if clave in accesos:
        candidato = clave
    else:
        contienen = [k for k in accesos if clave in k]
        parecidos = difflib.get_close_matches(clave, accesos.keys(), n=1, cutoff=0.6)
        candidato = (sorted(contienen, key=len)[0] if contienen else (parecidos[0] if parecidos else None))
    if candidato is None:
        return f"Error: no encuentro ninguna aplicación llamada '{nombre}' en el menú Inicio."
    os.startfile(str(accesos[candidato]))
    return f"Abriendo {accesos[candidato].stem}."


def control_multimedia(accion: str) -> str:
    import pyautogui

    teclas = {
        "subir_volumen": ("volumeup", 5),
        "bajar_volumen": ("volumedown", 5),
        "silenciar": ("volumemute", 1),
        "play_pausa": ("playpause", 1),
        "siguiente": ("nexttrack", 1),
        "anterior": ("prevtrack", 1),
    }
    if accion not in teclas:
        return f"Error: acción multimedia desconocida '{accion}'."
    tecla, veces = teclas[accion]
    pyautogui.press(tecla, presses=veces)
    return f"Hecho: {accion}"


def ejecutar_powershell(comando: str, explicacion: str) -> str:
    if os.name != "nt":
        return "Error: solo disponible en Windows."
    print(f"\nComando propuesto: {comando}")
    if not confirmar(f"Quiero {explicacion or 'ejecutar un comando'}. ¿Lo hago?"):
        return "Vale, no lo hago."
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command", comando],
            capture_output=True, text=True, timeout=60, creationflags=SIN_VENTANA,
        )
        if r.returncode != 0:
            return f"Error: el comando ha fallado. {(r.stderr or r.stdout).strip()[:200]}"
        return "Hecho."
    except subprocess.TimeoutExpired:
        return "Error: el comando tardó demasiado y se canceló."


# Acciones que Claude puede pedir. Las ejecuta este programa en tu PC, no Claude.
ACCIONES = {
    "abrir_atajo": lambda a: abrir_atajo(a["valor"]),
    "abrir_web": lambda a: abrir_web(a["valor"]),
    "buscar_en_google": lambda a: buscar_en_google(a["valor"]),
    "abrir_aplicacion": lambda a: abrir_aplicacion(a["valor"]),
    "control_multimedia": lambda a: control_multimedia(a["valor"]),
    "ejecutar_powershell": lambda a: ejecutar_powershell(a["valor"], a.get("explicacion", "")),
}

ESQUEMA = {
    "type": "object",
    "properties": {
        "respuesta": {"type": "string", "description": "Lo que JARVIS dice en voz alta."},
        "acciones": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "tipo": {"type": "string", "enum": list(ACCIONES)},
                    "valor": {"type": "string"},
                    "explicacion": {"type": "string"},
                },
                "required": ["tipo", "valor"],
            },
        },
    },
    "required": ["respuesta", "acciones"],
}

SISTEMA = f"""Eres JARVIS, el asistente de voz del ordenador Windows del usuario.
Respondes SIEMPRE con el JSON pedido: "respuesta" (lo que dirás en voz alta) y "acciones" (lo que el PC debe hacer, en orden; lista vacía si no hay que hacer nada).

Acciones posibles (campo "tipo" y qué poner en "valor"):
- abrir_atajo: nombre de un atajo guardado. Úsalo ANTES que abrir_web si lo que pide se parece a un atajo.
- abrir_web: URL completa (https://...).
- buscar_en_google: el texto a buscar.
- abrir_aplicacion: nombre del programa de Windows (bloc de notas, calculadora, Spotify, Word, Discord...).
- control_multimedia: uno de subir_volumen, bajar_volumen, silenciar, play_pausa, siguiente, anterior.
- ejecutar_powershell: un comando de PowerShell, solo si nada más sirve (apagar, crear carpetas...).
  Pon en "explicacion" qué hace empezando por un verbo ("apagar el ordenador"); el usuario lo confirmará de viva voz.

Atajos guardados por el usuario (nombre: dirección):
{chr(10).join(f"- {k}: {v}" for k, v in CONFIG.get("atajos", {}).items())}

Normas para "respuesta" (se lee en voz alta):
- En el idioma del usuario (normalmente español; si habla en catalán, en catalán).
- Muy breve: una o dos frases, sin markdown, sin listas, sin emojis ni URLs.
- Si haces acciones, confírmalo corto ("Listo, abro el Moodle").
- Si la petición combina varias cosas ("abre Google y entra al Moodle"), pon todas las acciones.
- El reconocimiento de voz comete errores: interpreta lo que quiso decir
  (p. ej. "xarxes locals", "charges locales" o "redes locales" es el atajo del Moodle de Xarxes Locals).
- Para preguntas de actualidad (tiempo, noticias, resultados) puedes usar la búsqueda web."""

SISTEMA_CHROME = """

CHROME DEL USUARIO (extensión Claude in Chrome):
Tienes herramientas para controlar el Chrome real del usuario, con sus sesiones ya iniciadas (Moodle, Gmail...).
- Si solo hay que ABRIR una web o un atajo, usa las acciones abrir_web / abrir_atajo (es lo más rápido).
- Usa las herramientas de Chrome cuando haya que HACER algo dentro de una web: leer las tareas del Moodle,
  entrar en un tema, descargar un archivo, rellenar un formulario, leer un correo, comparar precios...
  Para ir a un atajo dentro de Chrome, navega a su dirección.
- Antes de algo que no se puede deshacer (enviar, entregar una tarea, publicar, comprar, borrar, pagar),
  NO lo hagas: déjalo preparado y pregunta en "respuesta" ("¿Lo entrego?"). El usuario contestará por voz.
- Nunca escribas contraseñas ni datos de pago. Si una web pide iniciar sesión, díselo al usuario.
- Cuando acabes, resume en "respuesta" lo importante en una o dos frases (p. ej. "Tienes dos tareas para el viernes")."""


# --------------------------------------------------------------------------
# Cerebro: Claude Code con tu cuenta de Claude Pro (sin API de pago)
# --------------------------------------------------------------------------

class ErrorClaude(Exception):
    pass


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
    print("  (abriendo Chrome para la extensión...)")
    ruta = CONFIG.get("ruta_navegador", "").strip()
    if ruta and Path(ruta).exists():
        subprocess.Popen([ruta])
    else:
        os.startfile("chrome")
    time.sleep(5)  # tiempo para que arranque y se conecte la extensión


class Cerebro:
    def __init__(self):
        self.ejecutable = shutil.which("claude")
        instalado = Path.home() / ".local" / "bin" / "claude.exe"
        if not self.ejecutable and instalado.exists():
            self.ejecutable = str(instalado)
        if not self.ejecutable:
            raise ErrorClaude("No encuentro Claude Code. Ejecuta instalar.bat otra vez.")
        self.archivo_sistema = BASE / ".jarvis_sistema.txt"
        self.archivo_sistema.write_text(SISTEMA + (SISTEMA_CHROME if USAR_CHROME else ""), encoding="utf-8")
        self.sesion: str | None = None
        self.ultimo_uso = 0.0

    def _preguntar(self, texto: str) -> dict:
        # Tras un rato sin hablar, empieza una conversación nueva.
        if time.time() - self.ultimo_uso > MINUTOS_MEMORIA * 60:
            self.sesion = None
        self.ultimo_uso = time.time()

        ahora = datetime.datetime.now().strftime("%A %d/%m/%Y %H:%M")
        orden = [
            self.ejecutable, "-p",
            "--output-format", "json",
            "--json-schema", json.dumps(ESQUEMA, ensure_ascii=False),
            "--system-prompt-file", str(self.archivo_sistema),
            "--model", MODELO,
            "--tools", "WebSearch",
            "--allowedTools", "WebSearch",
        ]
        if USAR_CHROME:
            # Conecta con la extensión Claude in Chrome y deja usar sus herramientas sin preguntar.
            orden += ["--chrome", "--allowedTools", "mcp__claude-in-chrome"]
        if self.sesion:
            orden += ["--resume", self.sesion]
        print("  (pensando...)")
        try:
            r = subprocess.run(
                orden, input=f"[Fecha y hora del PC: {ahora}]\n{texto}",
                capture_output=True, text=True, encoding="utf-8", timeout=600, cwd=BASE,
                creationflags=SIN_VENTANA,
            )
        except subprocess.TimeoutExpired:
            raise ErrorClaude("Claude ha tardado demasiado en responder.")
        try:
            datos = json.loads(r.stdout)
        except json.JSONDecodeError:
            print(f"(Salida de claude: {(r.stdout + r.stderr).strip()[:500]})")
            raise ErrorClaude("Claude Code ha dado un error. Mira el registro para más detalles.")
        if datos.get("is_error") or not datos.get("structured_output"):
            print(f"(Error de claude: {datos.get('result') or datos.get('subtype')})")
            raise ErrorClaude("Claude no ha podido responder. Puede que hayas llegado al límite de uso de tu plan.")
        self.sesion = datos.get("session_id") or self.sesion
        return datos["structured_output"]

    def pensar(self, texto_usuario: str) -> str:
        if USAR_CHROME and any(p in normalizar(texto_usuario) for p in PALABRAS_CHROME):
            asegurar_chrome()
        salida = self._preguntar(texto_usuario)
        errores = []
        for accion in salida.get("acciones", []):
            print(f"  [acción] {accion.get('tipo')}: {accion.get('valor')}")
            funcion = ACCIONES.get(accion.get("tipo"))
            try:
                resultado = funcion(accion) if funcion else f"Error: acción desconocida {accion.get('tipo')}"
            except Exception as e:
                resultado = f"Error: {e}"
            if resultado.startswith("Error") or resultado.startswith("Vale, no"):
                errores.append(resultado.removeprefix("Error: "))
        respuesta = salida.get("respuesta", "").strip() or "Hecho."
        if errores:
            respuesta = "Ha habido un problema: " + " ".join(errores)
        return respuesta


# --------------------------------------------------------------------------
# Bucle principal
# --------------------------------------------------------------------------

def quitar_palabra_clave(texto: str) -> str | None:
    """Si el texto contiene 'Jarvis', devuelve lo que va después (puede ser ''). Si no, None."""
    palabras = texto.split()
    for i, palabra in enumerate(palabras):
        if any(clave in normalizar(palabra) for clave in PALABRAS_CLAVE):
            return " ".join(palabras[i + 1:]).strip(" ,.")
    return None


def es_despedida(texto: str) -> bool:
    t = normalizar(texto)
    return any(p in t for p in ("adios", "gracias jarvis", "eso es todo", "nada mas", "fins ara", "adeu"))


def atender(cerebro: Cerebro, orden: str) -> None:
    try:
        hablar(cerebro.pensar(orden))
    except ErrorClaude as e:
        hablar(str(e))


def modo_texto(cerebro: Cerebro) -> None:
    print("Modo texto. Escribe una orden (o 'salir').")
    while True:
        orden = input("Tú: ").strip()
        if orden.lower() in ("salir", "exit", "quit"):
            break
        if orden:
            atender(cerebro, quitar_palabra_clave(orden) or orden)


class Estado:
    """Lo que se ve en el icono de la bandeja."""
    pausado = False
    icono = None  # pystray.Icon

    COLORES = {"esperando": (40, 120, 255), "escuchando": (0, 200, 90),
               "pensando": (255, 160, 0), "pausado": (130, 130, 130), "error": (220, 40, 40)}

    @classmethod
    def poner(cls, nombre: str) -> None:
        if cls.icono is not None:
            cls.icono.icon = dibujar_icono(cls.COLORES[nombre])
            cls.icono.title = f"Jarvis: {nombre}"


def dibujar_icono(color):
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((4, 4, 60, 60), fill=color)
    d.ellipse((20, 20, 44, 44), fill=(255, 255, 255))
    return img


def pitido() -> None:
    if os.name == "nt":
        import winsound
        winsound.Beep(880, 120)


def modo_voz(cerebro: Cerebro) -> None:
    global OIDO
    if os.name == "nt":
        try:  # la voz de Windows (SAPI) lo necesita al ir en un hilo aparte
            import comtypes
            comtypes.CoInitialize()
        except Exception:
            pass
    try:
        OIDO = Oido()
    except Exception as e:
        print(f"No se pudo usar el micrófono: {e}")
        Estado.poner("error")
        hablar("No encuentro ningún micrófono.")
        return
    Estado.poner("esperando")
    hablar("Jarvis listo.")
    while True:
        if Estado.pausado:
            time.sleep(0.5)
            continue
        texto = OIDO.escuchar()
        if not texto or Estado.pausado:
            continue
        orden = quitar_palabra_clave(texto)
        if orden is None:
            continue  # no han dicho "Jarvis": ignorar
        pitido()
        Estado.poner("escuchando")
        if not orden or normalizar(orden) in ("hola", "hey", "oye"):
            hablar("¿Sí?")
            orden = OIDO.escuchar(espera=6)

        # Conversación: tras responder, sigue escuchando unos segundos sin necesidad de decir "Jarvis".
        while orden:
            if es_despedida(orden):
                hablar("Hasta luego.")
                break
            Estado.poner("pensando")
            atender(cerebro, orden)
            Estado.poner("escuchando")
            orden = OIDO.escuchar(espera=SEGUNDOS_CONVERSACION)
        Estado.poner("esperando")


def con_icono(cerebro: Cerebro) -> None:
    """Icono junto al reloj de Windows; la escucha va en segundo plano."""
    import pystray

    def pausar(icono, _):
        Estado.pausado = not Estado.pausado
        Estado.poner("pausado" if Estado.pausado else "esperando")

    def ver_registro(icono, _):
        (BASE / "jarvis.log").touch()
        os.startfile(str(BASE / "jarvis.log"))

    def editar_config(icono, _):
        os.startfile(str(BASE / "config.json"))

    def salir(icono, _):
        icono.stop()

    menu = pystray.Menu(
        pystray.MenuItem(lambda _: "Reanudar" if Estado.pausado else "Pausar (no escuchar)", pausar),
        pystray.MenuItem("Editar atajos (config.json)", editar_config),
        pystray.MenuItem("Ver registro", ver_registro),
        pystray.MenuItem("Salir", salir),
    )
    Estado.icono = pystray.Icon("jarvis", dibujar_icono(Estado.COLORES["esperando"]), "Jarvis", menu)
    threading.Thread(target=modo_voz, args=(cerebro,), daemon=True).start()
    Estado.icono.run()  # bloquea hasta "Salir"


def ya_esta_abierto() -> bool:
    """Evita tener dos Jarvis a la vez (p. ej. el del inicio de Windows y otro a mano)."""
    global _candado
    _candado = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        _candado.bind(("127.0.0.1", 47653))
        return False
    except OSError:
        return True


def main() -> None:
    if not MODO_TEXTO and ya_esta_abierto():
        print("Jarvis ya está abierto (mira el icono junto al reloj).")
        return
    try:
        cerebro = Cerebro()
    except ErrorClaude as e:
        print(e)
        hablar(str(e))
        sys.exit(1)
    try:
        if MODO_TEXTO:
            modo_texto(cerebro)
        else:
            con_icono(cerebro)
    except KeyboardInterrupt:
        pass
    print("Jarvis apagado.")


if __name__ == "__main__":
    main()
