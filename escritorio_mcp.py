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

ANCHO_CAPTURA = 1280  # las capturas se reducen a este ancho: más rápidas y gastan menos
PUERTO_JARVIS = 47653
SIN_VENTANA = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0

_ancho_real = pyautogui.size()[0]
escala = _ancho_real / ANCHO_CAPTURA if _ancho_real > ANCHO_CAPTURA else 1.0  # pantalla real / captura

servidor = MCPServer(
    "escritorio",
    instructions="Control del PC del usuario. Para gastar poco: busca botones con elementos (texto) antes que "
                 "con capturas, y usa ver=false cuando encadenes acciones. Las coordenadas son las de las capturas.",
)

Resultado = str | list  # texto, o [texto, captura] si ver=True


def _real(x: int, y: int) -> tuple[int, int]:
    return round(x * escala), round(y * escala)


def _esperar_cambios() -> None:
    time.sleep(0.35)


def _jpeg(imagen) -> Image:
    datos = io.BytesIO()
    imagen.convert("RGB").save(datos, format="JPEG", quality=70)
    return Image(data=datos.getvalue(), format="jpeg")


def _captura() -> Image:
    global escala
    imagen = pyautogui.screenshot()
    escala = imagen.width / ANCHO_CAPTURA if imagen.width > ANCHO_CAPTURA else 1.0
    if escala != 1.0:
        imagen = imagen.resize((ANCHO_CAPTURA, round(imagen.height / escala)))
    return _jpeg(imagen)


def _hecho(ver: bool, texto: str = "Hecho.") -> Resultado:
    """Devuelve el resultado y, si ver=True, una captura de cómo ha quedado (ahorra otra llamada)."""
    if not ver:
        return texto
    _esperar_cambios()
    return [texto, _captura()]


@servidor.tool(structured_output=False)
def captura_pantalla() -> Image:
    """Captura de la pantalla principal. Las coordenadas de las demás herramientas se refieren a esta imagen.
    Las acciones ya devuelven una captura al terminar: no la pidas otra vez justo después."""
    return _captura()


@servidor.tool(structured_output=False)
def zoom(x: int, y: int, ancho: int = 400, alto: int = 250) -> Image:
    """Amplía una zona (centrada en x, y; tamaño en coordenadas de la captura) a resolución real, para leer
    letra pequeña. Las coordenadas para hacer clic siguen siendo las de la captura normal."""
    ancho, alto = max(50, min(ancho, ANCHO_CAPTURA)), max(50, min(alto, 900))
    rx, ry = _real(max(0, x - ancho // 2), max(0, y - alto // 2))
    return _jpeg(pyautogui.screenshot(region=(rx, ry, round(ancho * escala), round(alto * escala))))


TIPOS = {
    "ButtonControl": "botón", "SplitButtonControl": "botón", "MenuItemControl": "menú", "EditControl": "campo",
    "HyperlinkControl": "enlace", "TabItemControl": "pestaña", "CheckBoxControl": "casilla",
    "RadioButtonControl": "opción", "ComboBoxControl": "desplegable", "ListItemControl": "elemento",
    "TreeItemControl": "elemento", "DataItemControl": "elemento", "DocumentControl": "documento",
    "TextControl": "texto",
}


def _raiz(auto, ventana: str):
    if not ventana:
        return auto.GetForegroundControl()
    for v in auto.GetRootControl().GetChildren():
        if ventana.lower() in (v.Name or "").lower():
            return v
    return None


@servidor.tool(structured_output=False)
def elementos(buscar: str = "", ventana: str = "") -> str:
    """
    Lista como TEXTO los botones, menús, campos, enlaces y textos visibles de la ventana de delante (o de la que
    tenga «ventana» en el título), con el punto (x, y) donde hacer clic. Mucho más barato y exacto que una captura:
    úsalo primero. buscar: solo los que contienen ese texto (aún más barato).
    Si sale vacío (juegos, programas raros, contenido de páginas web), usa captura_pantalla.
    """
    if os.name != "nt":
        return "No disponible en este sistema: usa captura_pantalla."
    import uiautomation as auto

    with auto.UIAutomationInitializerInThread():
        raiz = _raiz(auto, ventana)
        if raiz is None:
            return f"No hay ninguna ventana con «{ventana}» en el título."
        buscar = buscar.lower().strip()
        lineas, vistos, inicio = [], set(), time.time()
        for control, _ in auto.WalkControl(raiz, maxDepth=30):
            if time.time() - inicio > 4 or len(lineas) >= 120:
                lineas.append("(lista cortada: usa buscar para afinar)")
                break
            try:
                tipo = TIPOS.get(control.ControlTypeName)
                if not tipo:
                    continue
                nombre = " ".join((control.Name or "").split())[:70]
                if not nombre and tipo not in ("campo", "documento"):
                    continue
                if buscar and buscar not in nombre.lower():
                    continue
                r = control.BoundingRectangle
                if r.right <= r.left or r.bottom <= r.top or control.IsOffscreen:
                    continue
                x = round((r.left + r.right) / 2 / escala)
                y = round((r.top + r.bottom) / 2 / escala)
                if (tipo, nombre, x, y) in vistos:
                    continue
                vistos.add((tipo, nombre, x, y))
                lineas.append(f"{tipo} «{nombre}» {x},{y}")
            except Exception:
                continue  # controles que desaparecen mientras se leen
        titulo = raiz.Name or "(sin título)"
    if not lineas:
        return f"Ventana «{titulo}»: no hay elementos{' con «' + buscar + '»' if buscar else ''}. Usa captura_pantalla."
    return f"Ventana «{titulo}»:\n" + "\n".join(lineas)


@servidor.tool(structured_output=False)
def clic(x: int, y: int, boton: str = "izquierdo", veces: int = 1, ver: bool = True) -> Resultado:
    """Hace clic en (x, y). boton: izquierdo, derecho o central. veces: 2 para doble clic.
    ver: devuelve una captura de cómo ha quedado (pon false si vas a hacer más cosas seguidas)."""
    nombre = {"izquierdo": "left", "derecho": "right", "central": "middle"}.get(boton, "left")
    pyautogui.click(*_real(x, y), clicks=max(1, min(veces, 3)), interval=0.08, button=nombre)
    return _hecho(ver)


@servidor.tool(structured_output=False)
def mover_raton(x: int, y: int, ver: bool = True) -> Resultado:
    """Mueve el ratón a (x, y) sin hacer clic (para menús que se abren al pasar por encima)."""
    pyautogui.moveTo(*_real(x, y), duration=0.15)
    return _hecho(ver)


@servidor.tool(structured_output=False)
def escribir(texto: str, enter: bool = False, ver: bool = False) -> Resultado:
    """Escribe texto donde esté el cursor (acentos y ñ incluidos). enter: pulsa Enter al acabar.
    ver: devuelve una captura de cómo ha quedado."""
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
    if enter:
        pyautogui.press("enter")
    return _hecho(ver)


@servidor.tool(structured_output=False)
def tecla(combinacion: str, veces: int = 1, ver: bool = True) -> Resultado:
    """Pulsa una tecla o combinación, por ejemplo: enter, esc, tab, down, ctrl+s, alt+f4, win, win+d.
    veces: repetirla (p. ej. tab 3 veces). ver: devuelve una captura de cómo ha quedado."""
    teclas = [t.strip().lower() for t in combinacion.replace(" ", "").split("+") if t.strip()]
    nombres = {"control": "ctrl", "windows": "win", "escape": "esc", "intro": "enter", "supr": "delete",
               "borrar": "backspace", "espacio": "space", "mayus": "shift", "inicio": "home", "fin": "end"}
    teclas = [nombres.get(t, t) for t in teclas]
    desconocidas = [t for t in teclas if t not in pyautogui.KEYBOARD_KEYS]
    if not teclas or desconocidas:
        return f"Error: tecla desconocida {desconocidas or combinacion}."
    for _ in range(max(1, min(veces, 30))):
        pyautogui.hotkey(*teclas)
    return _hecho(ver)


@servidor.tool(structured_output=False)
def desplazar(x: int, y: int, cantidad: int, ver: bool = True) -> Resultado:
    """Rueda del ratón sobre (x, y). cantidad positiva = hacia arriba, negativa = hacia abajo (unas 3-10)."""
    pyautogui.scroll(int(cantidad) * 120, *_real(x, y))
    return _hecho(ver)


@servidor.tool(structured_output=False)
def arrastrar(x1: int, y1: int, x2: int, y2: int, ver: bool = True) -> Resultado:
    """Arrastra con el botón izquierdo desde (x1, y1) hasta (x2, y2)."""
    pyautogui.moveTo(*_real(x1, y1), duration=0.1)
    pyautogui.dragTo(*_real(x2, y2), duration=0.4, button="left")
    return _hecho(ver)


@servidor.tool(structured_output=False)
def ventanas() -> str:
    """Lista los títulos de las ventanas abiertas."""
    titulos = [t for t in pyautogui.getAllTitles() if t.strip()]
    return "\n".join(dict.fromkeys(titulos)) or "(ninguna)"


@servidor.tool(structured_output=False)
def activar_ventana(titulo: str, ver: bool = False) -> Resultado:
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
    return _hecho(True, f"Delante: {ventana.title}") if ver else f"Delante: {ventana.title}"


@servidor.tool(structured_output=False)
def esperar(segundos: float, ver: bool = True) -> Resultado:
    """Espera a que algo termine de cargar (máximo 10 segundos) y devuelve una captura."""
    time.sleep(max(0.0, min(float(segundos), 10.0)))
    return _hecho(ver)


def _confirmar_con_jarvis(pregunta: str) -> bool:
    """Jarvis le pregunta al usuario (por voz o con botones) y devuelve su respuesta."""
    try:
        with socket.create_connection(("127.0.0.1", PUERTO_JARVIS), timeout=5) as s:
            s.settimeout(120)
            s.sendall(b"confirmar:" + json.dumps({"pregunta": pregunta}).encode("utf-8"))
            return s.recv(16) == b"si"
    except OSError:
        return False


@servidor.tool(structured_output=False)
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
