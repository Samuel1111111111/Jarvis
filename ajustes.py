"""Carga y guarda la configuración (config.json) y las claves de API (claves.json, que no se sube a GitHub)."""

import copy
import json
import os
import threading
import time
import unicodedata
from pathlib import Path

from plataforma import BASE, DATOS  # BASE: los archivos de Jarvis; DATOS: lo que guarda (en Windows, lo mismo)

ARCHIVO_CONFIG = DATOS / "config.json"
ARCHIVO_CLAVES = DATOS / "claves.json"

POR_DEFECTO = {
    "motor": "claude_code",
    "modelos": {"claude_code": "opus", "codex": "", "groq": "", "gemini": "", "ollama": "", "openai": ""},
    "esfuerzo": "high",
    # Ahorro (ver enrutador.py): con Claude o ChatGPT con tu plan, modelo y esfuerzo según lo difícil que sea
    "modelo_segun_dificultad": True,
    "respuestas_ligeras": True,  # con Claude: lo que no necesita Chrome ni el PC, sin cargar esas herramientas
    "ia_local": False,  # lo fácil lo contesta una IA en tu PC (Ollama), gratis
    "modelo_local": "qwen3:8b",
    "reservas_automaticas": True,  # si se acaba el uso de tu IA, sigue con otra gratis (Groq, Gemini, Ollama)
    # Extras (ver extras.py)
    "ciudad": "",  # para el tiempo y el resumen de la mañana
    "resumen_al_encender": True,  # el primer arranque de la mañana, el resumen del día
    "noticias_resumen": True,  # tres titulares en el resumen (RSS sin clave; vacío: Google Noticias en tu idioma)
    "noticias_url": "",
    "tratamiento": "",  # cómo quieres que te llame («señor», tu nombre…); vacío: nada
    "memoria_automatica": True,  # la IA de tu PC apunta lo que cuentas de ti (solo con «Lo fácil, con una IA en tu PC»)
    "recordatorios": [],
    # Más órdenes sin IA (ver ordenes.py)
    "wikipedia": True,  # «¿quién es…?» / «¿qué es…?» lo contesta Wikipedia (si está claro), sin gastar IA
    "archivo_notas": "",  # vacío: «Notas de Jarvis.txt» en el escritorio
    "carpeta_musica": "",  # vacío: tu carpeta Música
    "voz_catalan": "ca-ES-EnricNeural",  # la voz de Microsoft con la que contesta en catalán
    "nuevo_chat_al_cambiar_tema": True,
    "frase_espera": True,  # «Un momento» en cuanto la IA se pone a usar herramientas
    "tecla_hablar": "ctrl+alt+j",  # tecla para hablarle sin decir «Jarvis» (vacío: ninguna)
    "tecla_dictado": "ctrl+alt+d",  # empieza y acaba el dictado (vacío: ninguna)
    "segundos_fin_dictado": 90,  # tanto rato callado dictando: se acaba solo
    "detector_local": False,  # «Hey Jarvis» detectado en el PC, sin internet
    "actualizar_solo": True,  # instala sola las versiones nuevas cuando no lo estás usando (ver actualizar.py)
    "interrumpir_hablando": True,  # mientras trabaja o habla, «Jarvis, para» o «calla» le cortan
    "sensibilidad_jarvis": "alta",  # lo fácil que reacciona a «Jarvis» dicho o entendido mal (ver despertar.py)
    "oido_motor": "google",  # o «whisper»: tu voz pasa a texto en tu PC, gratis y sin límite (ver voz.Whisper)
    "modelo_whisper": "small",
    "usar_chrome": True,
    "control_pc": True,
    "palabras_clave": ["jarvis", "yarvis", "jarbis", "harvis", "chavis"],
    "idioma": "es-ES",  # o "es-ca": castellano y catalán a la vez (te contesta en el que le hables), "ca-ES", "en-US"
    "efectos_3d": True,  # la bola en 3D y la ventana que se mueve mientras habla
    "pantalla_completa": False,  # abrir la ventana a pantalla completa (F11 la pone y la quita)
    "tema": "azul",  # colores de la ventana: "azul" o "rojo" (rojo y dorado)
    "segundos_conversacion": 8,
    "minutos_memoria": 10,
    "velocidad_voz": 185,  # solo para la voz del sistema (sin internet)
    # "local" (la voz de Jarvis en tu PC, ilimitada; la pone el instalador), "elevenlabs" (la voz de Jarvis con tu
    # clave; sin clave habla con Microsoft), "microsoft" (gratis) o "windows" (sin internet)
    "voz_motor": "elevenlabs",
    "voz_microsoft": "es-ES-AlvaroNeural",
    "voz_grave": False,
    "voz_elevenlabs": "C51tWZh76Y1ePMWRNhHm",  # id de la voz: la de Jarvis (voz.VOZ_JARVIS)
    "voz_elevenlabs_nombre": "Jarvis",
    "ruta_navegador": "",  # vacío: Chrome donde lo instala Google (ver plataforma.rutas_chrome)
    "atajos": {},
    "movil_activo": False,  # la app de Android puede usar este PC por la wifi de casa (ver movil.py)
    "rutinas": {},  # nombre -> pasos (uno por línea)
    "horarios": {},  # nombre de rutina -> {"hora": "08:00", "dias": [0..6]}: se hace sola (0 = lunes)
    "memoria": [],  # lo que le has pedido que recuerde
    "aplicaciones": {},
}

# Variables de entorno que también valen como clave
VARIABLES_CLAVE = {"openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY", "groq": "GROQ_API_KEY",
                   "elevenlabs": "ELEVENLABS_API_KEY"}


def normalizar(texto: str) -> str:
    """Minúsculas y sin acentos, para comparar nombres."""
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn").strip()


def _sistema_en_ingles() -> bool:
    """¿El ordenador está en inglés? (solo se mira la primera vez, para empezar en el idioma de quien lo instala)."""
    import os
    import sys

    lengua = os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or ""
    try:
        if sys.platform == "darwin" and not lengua:
            import subprocess
            lengua = subprocess.run(["defaults", "read", "-g", "AppleLocale"], capture_output=True, text=True,
                                    timeout=3).stdout.strip()
        elif os.name == "nt":
            import ctypes
            import locale
            lengua = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), "")
    except Exception:
        return False
    return lengua.lower().startswith("en")


_guardando = threading.Lock()  # varios hilos guardan a la vez (la ventana, los recordatorios, la voz…)


def _leer(ruta: Path) -> dict:
    """El JSON de ese archivo. Si está roto (se fue la luz a medias…), se aparta y se empieza con {}: antes,
    Jarvis no volvía a abrirse."""
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
        if isinstance(datos, dict):
            return datos
        problema = "no es un objeto"
    except ValueError as e:
        problema = str(e)
    aparte = ruta.with_name(f"{ruta.stem}.roto.json")
    print(f"({ruta.name} está roto ({problema}): se guarda como {aparte.name} y se empieza de cero)")
    try:
        os.replace(ruta, aparte)
    except OSError:
        pass
    return {}


def _escribir(ruta: Path, datos: dict, privado: bool = False) -> None:
    """Primero a un archivo aparte y luego se cambia de golpe: nunca queda a medias."""
    ruta = Path(os.path.realpath(ruta))
    with _guardando:
        for _ in range(5):
            try:
                texto = json.dumps(datos, ensure_ascii=False, indent=2)
                break
            except RuntimeError:  # otro hilo lo está cambiando justo ahora
                time.sleep(0.02)
        else:
            texto = json.dumps(copy.deepcopy(datos), ensure_ascii=False, indent=2)
        nuevo = ruta.with_name(f"{ruta.stem}.nuevo.json")
        fd = os.open(nuevo, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600 if privado else 0o644)
        with open(fd, "w", encoding="utf-8") as f:
            f.write(texto)
        for intento in range(10):
            try:
                os.replace(nuevo, ruta)
                return
            except PermissionError:  # Windows: el antivirus u otro programa lo está leyendo
                time.sleep(0.05 * (intento + 1))
        ruta.write_text(texto, encoding="utf-8")
        nuevo.unlink(missing_ok=True)


def cargar() -> dict:
    if ARCHIVO_CONFIG.exists():
        datos = _leer(ARCHIVO_CONFIG)
    elif (BASE / "config.json").exists():  # la app recién instalada: los ajustes de partida que trae
        datos = json.loads((BASE / "config.json").read_text(encoding="utf-8"))
        if _sistema_en_ingles():
            datos["idioma"] = "en-US"  # el ordenador está en inglés: Jarvis empieza en inglés
    else:
        datos = {}
    config = {**copy.deepcopy(POR_DEFECTO), **datos}
    config["modelos"] = {**POR_DEFECTO["modelos"], **(datos.get("modelos") or {})}
    if "modelo" in datos and "modelos" not in datos:  # config.json de la versión anterior
        config["modelos"]["claude_code"] = datos["modelo"]
        config.pop("modelo", None)
    return config


def guardar(config: dict) -> None:
    _escribir(ARCHIVO_CONFIG, config)


def cargar_claves() -> dict:
    claves = _leer(ARCHIVO_CLAVES) if ARCHIVO_CLAVES.exists() else {}
    for motor, variable in VARIABLES_CLAVE.items():
        if not claves.get(motor) and os.environ.get(variable):
            claves[motor] = os.environ[variable]
    return claves


def guardar_claves(claves: dict) -> None:
    _escribir(ARCHIVO_CLAVES, claves, privado=True)  # solo la puede leer tu usuario
