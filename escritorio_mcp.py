"""
Herramientas para que la IA use todo el PC: ver la pantalla, ratón, teclado, ventanas y PowerShell.

Es un servidor MCP que Jarvis le pasa a Claude Code. No se ejecuta a mano.
Para parar a la IA en cualquier momento: mueve el ratón a la esquina de arriba a la izquierda.
"""

import io
import json
import os
import socket
import subprocess
import time

if os.name == "nt":
    import ctypes

    # Que las coordenadas de la captura coincidan con las del ratón aunque Windows tenga zoom (125 %, 150 %...)
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        ctypes.windll.user32.SetProcessDPIAware()

import pyautogui
from mcp.server.mcpserver import Image, MCPServer

pyautogui.FAILSAFE = True  # ratón a la esquina de arriba a la izquierda = parar
pyautogui.PAUSE = 0.08

ANCHO_CAPTURA = 1366  # las capturas se reducen a este ancho: más rápidas y gastan menos
PUERTO_JARVIS = 47653
SIN_VENTANA = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0

escala = 1.0  # tamaño real de la pantalla / tamaño de la captura

servidor = MCPServer(
    "escritorio",
    instructions="Control del PC del usuario. Haz siempre captura_pantalla antes de hacer clic, "
                 "y otra después para comprobar el resultado. Las coordenadas son las de la última captura.",
)


def _real(x: int, y: int) -> tuple[int, int]:
    return round(x * escala), round(y * escala)


def _esperar_cambios() -> None:
    time.sleep(0.35)


@servidor.tool()
def captura_pantalla() -> Image:
    """Hace una captura de la pantalla principal. Las coordenadas de las demás herramientas se refieren a esta imagen."""
    global escala
    imagen = pyautogui.screenshot()
    escala = imagen.width / ANCHO_CAPTURA if imagen.width > ANCHO_CAPTURA else 1.0
    if escala != 1.0:
        imagen = imagen.resize((ANCHO_CAPTURA, round(imagen.height / escala)))
    datos = io.BytesIO()
    imagen.convert("RGB").save(datos, format="JPEG", quality=75)
    return Image(data=datos.getvalue(), format="jpeg")


@servidor.tool()
def clic(x: int, y: int, boton: str = "izquierdo", veces: int = 1) -> str:
    """Hace clic en (x, y) de la última captura. boton: izquierdo, derecho o central. veces: 2 para doble clic."""
    nombre = {"izquierdo": "left", "derecho": "right", "central": "middle"}.get(boton, "left")
    pyautogui.click(*_real(x, y), clicks=max(1, min(veces, 3)), interval=0.08, button=nombre)
    _esperar_cambios()
    return "Hecho."


@servidor.tool()
def mover_raton(x: int, y: int) -> str:
    """Mueve el ratón a (x, y) sin hacer clic (para menús que se abren al pasar por encima)."""
    pyautogui.moveTo(*_real(x, y), duration=0.15)
    return "Hecho."


@servidor.tool()
def escribir(texto: str) -> str:
    """Escribe texto donde esté el cursor (acentos y ñ incluidos). No pulsa Enter."""
    import pyperclip

    try:
        anterior = pyperclip.paste()
    except Exception:
        anterior = None
    pyperclip.copy(texto)
    pyautogui.hotkey("ctrl", "v")
    time.sleep(0.15)
    if anterior is not None:
        pyperclip.copy(anterior)  # deja el portapapeles como estaba
    return "Hecho."


@servidor.tool()
def tecla(combinacion: str) -> str:
    """Pulsa una tecla o combinación, por ejemplo: enter, esc, tab, ctrl+s, alt+f4, win, win+d, ctrl+shift+t."""
    teclas = [t.strip().lower() for t in combinacion.replace(" ", "").split("+") if t.strip()]
    nombres = {"control": "ctrl", "windows": "win", "escape": "esc", "intro": "enter", "supr": "delete",
               "borrar": "backspace", "espacio": "space", "mayus": "shift", "inicio": "home", "fin": "end"}
    teclas = [nombres.get(t, t) for t in teclas]
    desconocidas = [t for t in teclas if t not in pyautogui.KEYBOARD_KEYS]
    if not teclas or desconocidas:
        return f"Error: tecla desconocida {desconocidas or combinacion}."
    pyautogui.hotkey(*teclas)
    _esperar_cambios()
    return "Hecho."


@servidor.tool()
def desplazar(x: int, y: int, cantidad: int) -> str:
    """Rueda del ratón sobre (x, y). cantidad positiva = hacia arriba, negativa = hacia abajo (unas 3-10)."""
    pyautogui.scroll(int(cantidad) * 120, *_real(x, y))
    _esperar_cambios()
    return "Hecho."


@servidor.tool()
def arrastrar(x1: int, y1: int, x2: int, y2: int) -> str:
    """Arrastra con el botón izquierdo desde (x1, y1) hasta (x2, y2)."""
    pyautogui.moveTo(*_real(x1, y1), duration=0.1)
    pyautogui.dragTo(*_real(x2, y2), duration=0.4, button="left")
    _esperar_cambios()
    return "Hecho."


@servidor.tool()
def ventanas() -> str:
    """Lista los títulos de las ventanas abiertas."""
    titulos = [t for t in pyautogui.getAllTitles() if t.strip()]
    return "\n".join(dict.fromkeys(titulos)) or "(ninguna)"


@servidor.tool()
def activar_ventana(titulo: str) -> str:
    """Pone delante la ventana cuyo título contiene ese texto (y la restaura si está minimizada)."""
    encontradas = [v for v in pyautogui.getAllWindows() if titulo.lower() in v.title.lower() and v.title.strip()]
    if not encontradas:
        return f"Error: no hay ninguna ventana con «{titulo}» en el título."
    ventana = encontradas[0]
    try:
        if ventana.isMinimized:
            ventana.restore()
        pyautogui.press("alt")  # Windows solo deja cambiar de ventana tras una pulsación
        ventana.activate()
    except Exception:
        pass
    _esperar_cambios()
    return f"Delante: {ventana.title}"


@servidor.tool()
def esperar(segundos: float) -> str:
    """Espera a que algo termine de cargar (máximo 10 segundos)."""
    time.sleep(max(0.0, min(float(segundos), 10.0)))
    return "Hecho."


def _confirmar_con_jarvis(pregunta: str) -> bool:
    """Jarvis le pregunta al usuario (por voz o con botones) y devuelve su respuesta."""
    try:
        with socket.create_connection(("127.0.0.1", PUERTO_JARVIS), timeout=5) as s:
            s.settimeout(120)
            s.sendall(b"confirmar:" + json.dumps({"pregunta": pregunta}).encode("utf-8"))
            return s.recv(16) == b"si"
    except OSError:
        return False


@servidor.tool()
def ejecutar_powershell(comando: str, explicacion: str) -> str:
    """
    Ejecuta un comando de PowerShell y devuelve lo que escribe. Antes, Jarvis le pide permiso al usuario.
    explicacion: qué hace, empezando por un verbo («crear la carpeta Prácticas en el escritorio»).
    """
    if not _confirmar_con_jarvis(f"Quiero {explicacion}. ¿Lo hago?"):
        return "El usuario NO ha dado permiso (o no ha contestado). No se ha ejecutado nada."
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", comando], capture_output=True,
                           text=True, timeout=120, creationflags=SIN_VENTANA)
    except subprocess.TimeoutExpired:
        return "Error: el comando tardó más de 2 minutos y se canceló."
    salida = (r.stdout + r.stderr).strip() or "(sin salida)"
    return f"Código de salida {r.returncode}:\n{salida[:4000]}"


if __name__ == "__main__":
    servidor.run()
