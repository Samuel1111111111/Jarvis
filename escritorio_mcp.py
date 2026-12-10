"""
Herramientas para que la IA use todo el PC: ver la pantalla, ratón, teclado, ventanas, archivos y comandos
(PowerShell en Windows, zsh en Mac, bash en Linux).

Es un servidor MCP que Jarvis le pasa a Claude Code. No se ejecuta a mano.
Para parar a la IA en cualquier momento: mueve el ratón a la esquina de arriba a la izquierda.
"""

import contextlib
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import time

if os.name == "nt":
    import ctypes

    # Que las coordenadas de la captura coincidan con las del ratón aunque Windows tenga zoom (125 %, 150 %...)
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        ctypes.windll.user32.SetProcessDPIAware()

# En Linux, al conectarse a la pantalla, python-xlib puede escribir avisos por la salida normal, que es por donde
# esta herramienta habla con Jarvis: se mandan a la de errores para que no estropeen la conversación.
with contextlib.redirect_stdout(sys.stderr):
    import pyautogui
import plataforma
import secretos
from mcp.server.mcpserver import Image, MCPServer

pyautogui.FAILSAFE = True  # ratón a la esquina de arriba a la izquierda = parar
pyautogui.PAUSE = 0.08

ANCHO_CAPTURA = 1280  # las capturas se reducen a este ancho: más rápidas y gastan menos
PUERTO_JARVIS = 47653
SIN_VENTANA = plataforma.SIN_VENTANA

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


def _pantalla():
    """Captura de la pantalla al tamaño de las coordenadas del ratón (en un Mac con Retina la captura sale al
    doble de píxeles que los puntos con los que se mueve el ratón)."""
    imagen = plataforma.captura()
    ancho = pyautogui.size()[0]
    if imagen.width != ancho:
        imagen = imagen.resize((ancho, round(imagen.height * ancho / imagen.width)))
    return imagen


def _captura() -> Image:
    global escala
    imagen = _pantalla()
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
    completa = plataforma.captura()
    f = completa.width / pyautogui.size()[0]  # 2 en un Retina: ahí la zona sale con todo su detalle
    return _jpeg(completa.crop((round(rx * f), round(ry * f), round((rx + ancho * escala) * f),
                                round((ry + alto * escala) * f))))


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
    plataforma.pegar()
    time.sleep(0.15)
    if anterior is not None:
        pyperclip.copy(anterior)  # deja el portapapeles como estaba
    if enter:
        pyautogui.press("enter")
    return _hecho(ver)


@servidor.tool(structured_output=False)
def tecla(combinacion: str, veces: int = 1, ver: bool = True) -> Resultado:
    """Pulsa una tecla o combinación, por ejemplo: enter, esc, tab, down, ctrl+s, alt+f4, win, win+d
    (en un Mac: command+s, command+q, command+space…).
    veces: repetirla (p. ej. tab 3 veces). ver: devuelve una captura de cómo ha quedado."""
    teclas = [t.strip().lower() for t in combinacion.replace(" ", "").split("+") if t.strip()]
    nombres = {"control": "ctrl", "windows": "win", "escape": "esc", "intro": "enter", "supr": "delete",
               "borrar": "backspace", "espacio": "space", "mayus": "shift", "inicio": "home", "fin": "end"}
    if plataforma.ES_MAC:
        nombres.update({"cmd": "command", "win": "command", "windows": "command", "opcion": "option", "alt": "option"})
    else:
        nombres.update({"super": "win", "cmd": "ctrl", "command": "ctrl"})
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
    titulos = plataforma.ventanas()
    if not titulos and plataforma.ES_LINUX:
        return "(no puedo verlas: falta wmctrl o es Wayland; usa captura_pantalla)"
    return "\n".join(dict.fromkeys(titulos)) or "(ninguna)"


@servidor.tool(structured_output=False)
def activar_ventana(titulo: str, ver: bool = False) -> Resultado:
    """Pone delante la ventana cuyo título contiene ese texto (y la restaura si está minimizada)."""
    encontrada = plataforma.activar_ventana(titulo)
    if not encontrada:
        return f"Error: no hay ninguna ventana con «{titulo}» en el título."
    return _hecho(True, f"Delante: {encontrada}") if ver else f"Delante: {encontrada}"


@servidor.tool(structured_output=False)
def esperar(segundos: float, ver: bool = True) -> Resultado:
    """Espera a que algo termine de cargar (máximo 10 segundos) y devuelve una captura."""
    time.sleep(max(0.0, min(float(segundos), 10.0)))
    return _hecho(ver)


# ---------- Archivos: mucho más rápido que hacerlo con el ratón ----------
# Solo dentro de la carpeta del usuario, nunca sobrescribe y borrar manda a la papelera (con permiso).

CASA = os.path.realpath(os.path.expanduser("~"))
CARPETAS_WINDOWS = {  # nombre en el registro de Windows (sirve aunque estén en OneDrive)
    "escritorio": "Desktop", "documentos": "Personal", "descargas": "{374DE290-123F-4565-9164-39C4925E467B}",
    "imagenes": "My Pictures", "música": "My Music", "musica": "My Music", "videos": "My Video",
}


def carpeta_conocida(nombre: str) -> str | None:
    clave = nombre.lower().strip().replace("í", "i").replace("é", "e")
    if clave not in CARPETAS_WINDOWS:
        return None
    if os.name == "nt":
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
                return os.path.expandvars(winreg.QueryValueEx(k, CARPETAS_WINDOWS[clave])[0])
        except OSError:
            pass
    return plataforma.carpeta_usuario(clave.replace("ú", "u"))


def _ruta(ruta: str) -> str:
    """Convierte «escritorio/Prácticas» o una ruta completa en ruta real, y comprueba que está en tu carpeta."""
    ruta = os.path.expandvars(os.path.expanduser(ruta.strip().strip('"')))
    primera, _, resto = ruta.replace("\\", "/").partition("/")
    base = carpeta_conocida(primera)
    if base:
        ruta = os.path.join(base, *[p for p in resto.split("/") if p])
    elif not os.path.isabs(ruta):
        ruta = os.path.join(CASA, ruta)
    real = os.path.realpath(ruta)
    permitidas = {CASA} | {os.path.realpath(c) for c in map(carpeta_conocida, CARPETAS_WINDOWS) if c}
    if not any(_dentro(real, p) for p in permitidas):
        raise ValueError(f"solo puedo tocar archivos dentro de {CASA}")
    if secretos.es_secreto(real):
        raise ValueError("ese archivo guarda claves o contraseñas: no puedo abrirlo ni tocarlo")
    return real


def _dentro(ruta: str, carpeta: str) -> bool:
    try:
        return os.path.commonpath([ruta.lower(), carpeta.lower()]) == carpeta.lower()
    except ValueError:  # otro disco en Windows
        return False


def _error(e: Exception) -> str:
    return f"Error: {e}"


@servidor.tool(structured_output=False)
def carpetas_del_usuario() -> str:
    """Rutas reales del escritorio, documentos, descargas, etc. (pueden estar dentro de OneDrive, o con su nombre
    en castellano en Linux).
    En las demás herramientas de archivos puedes escribir directamente «escritorio/Prácticas» o «descargas»."""
    return "\n".join(f"{n}: {carpeta_conocida(n)}" for n in ("escritorio", "documentos", "descargas", "imagenes",
                                                               "musica", "videos")) + f"\ncarpeta personal: {CASA}"


@servidor.tool(structured_output=False)
def crear_carpeta(ruta: str) -> str:
    """Crea una carpeta (y las de por medio). Ejemplo: «escritorio/Prácticas/Tema 4»."""
    try:
        real = _ruta(ruta)
        os.makedirs(real, exist_ok=True)
        return f"Creada: {real}"
    except Exception as e:
        return _error(e)


@servidor.tool(structured_output=False)
def crear_archivo(ruta: str, texto: str) -> str:
    """Crea un archivo de texto nuevo (.txt, .md, .csv, .html…). No sobrescribe uno que ya exista."""
    try:
        real = _ruta(ruta)
        if os.path.exists(real):
            return f"Error: ya existe {real}. Elige otro nombre."
        os.makedirs(os.path.dirname(real), exist_ok=True)
        with open(real, "w", encoding="utf-8") as f:
            f.write(texto)
        return f"Creado: {real}"
    except Exception as e:
        return _error(e)


@servidor.tool(structured_output=False)
def mover(origen: str, destino: str) -> str:
    """Mueve o cambia de nombre un archivo o carpeta. Si destino es una carpeta que ya existe, lo mete dentro.
    No sobrescribe nada."""
    try:
        a, b = _ruta(origen), _ruta(destino)
        if os.path.isdir(b):
            b = os.path.join(b, os.path.basename(a))
        if os.path.exists(b):
            return f"Error: ya existe {b}."
        os.makedirs(os.path.dirname(b), exist_ok=True)
        shutil.move(a, b)
        return f"Movido a: {b}"
    except Exception as e:
        return _error(e)


@servidor.tool(structured_output=False)
def copiar(origen: str, destino: str) -> str:
    """Copia un archivo o carpeta. Si destino es una carpeta que ya existe, lo copia dentro. No sobrescribe nada."""
    try:
        a, b = _ruta(origen), _ruta(destino)
        if os.path.isdir(b):
            b = os.path.join(b, os.path.basename(a))
        if os.path.exists(b):
            return f"Error: ya existe {b}."
        os.makedirs(os.path.dirname(b), exist_ok=True)
        (shutil.copytree if os.path.isdir(a) else shutil.copy2)(a, b)
        return f"Copiado a: {b}"
    except Exception as e:
        return _error(e)


@servidor.tool(structured_output=False)
def abrir_archivo(ruta: str) -> str:
    """Abre un archivo o carpeta con su programa (el PDF en el lector, la carpeta en el explorador de archivos…)."""
    try:
        real = _ruta(ruta)
        if not os.path.exists(real):
            return f"Error: no existe {real}."
        plataforma.abrir(real)
        return f"Abierto: {real}"
    except Exception as e:
        return _error(e)


@servidor.tool(structured_output=False)
def a_la_papelera(rutas: list[str]) -> str:
    """Manda archivos o carpetas a la papelera de reciclaje (se pueden recuperar). Jarvis pide permiso antes."""
    try:
        reales = [_ruta(r) for r in rutas]
    except Exception as e:
        return _error(e)
    faltan = [r for r in reales if not os.path.exists(r)]
    if faltan:
        return f"Error: no existe {faltan[0]}."
    nombres = ", ".join(os.path.basename(r) for r in reales[:3]) + (f" y {len(reales) - 3} más" if len(reales) > 3 else "")
    if not _confirmar_con_jarvis(f"Quiero mandar a la papelera {nombres}. ¿Lo hago?"):
        return "El usuario NO ha dado permiso (o no ha contestado). No se ha borrado nada."
    from send2trash import send2trash

    try:
        for r in reales:
            send2trash(r)
    except Exception as e:
        return _error(e)
    return f"En la papelera: {nombres}"


# ---------- Leer y buscar archivos: solo para las IAs que no traen herramientas propias ----------

def listar_carpeta(ruta: str = "escritorio") -> str:
    """Lista lo que hay en una carpeta (carpetas primero), con tamaño y fecha. Ej.: «descargas»."""
    try:
        real = _ruta(ruta)
        entradas = sorted(os.scandir(real), key=lambda e: (not e.is_dir(), e.name.lower()))
    except Exception as e:
        return _error(e)
    lineas = []
    for e in entradas[:200]:
        if e.name.startswith((".", "~$")) or e.name.lower() in ("desktop.ini", "thumbs.db"):
            continue
        if e.is_dir():
            lineas.append(f"[carpeta] {e.name}")
        else:
            info = e.stat()
            lineas.append(f"{e.name}  ({info.st_size // 1024} KB, {time.strftime('%d/%m/%Y', time.localtime(info.st_mtime))})")
    return f"{real}:\n" + ("\n".join(lineas) or "(vacía)")


def buscar_archivos(nombre: str, carpeta: str = "") -> str:
    """Busca archivos cuyo nombre contenga ese texto (sin distinguir mayúsculas), dentro de una carpeta
    (por defecto, toda tu carpeta de usuario). Ej.: nombre="tema 4", carpeta="descargas"."""
    try:
        raiz = _ruta(carpeta) if carpeta else CASA
    except Exception as e:
        return _error(e)
    buscado, encontrados, inicio = nombre.lower().strip(), [], time.time()
    for actual, carpetas, archivos in os.walk(raiz):
        carpetas[:] = [c for c in carpetas if not c.startswith(".") and c not in ("AppData", "node_modules", "__pycache__")]
        encontrados += [os.path.join(actual, a) for a in archivos + carpetas if buscado in a.lower()]
        if len(encontrados) >= 50 or time.time() - inicio > 8:
            break
    return "\n".join(encontrados[:50]) or f"No hay nada con «{nombre}» en {raiz}."


def leer_archivo(ruta: str, desde: int = 0) -> str | Image:
    """Lee un archivo: texto, PDF, Word (.docx) o imagen. Si es largo, vuelve a llamar con desde=<número indicado>."""
    try:
        real = _ruta(ruta)
        extension = os.path.splitext(real)[1].lower()
        if extension in (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"):
            from PIL import Image as Imagen

            imagen = Imagen.open(real)
            imagen.thumbnail((1280, 1280))
            return _jpeg(imagen)
        if extension == ".pdf":
            from pypdf import PdfReader

            texto = "\n\n".join(f"[Página {i}]\n{p.extract_text() or ''}" for i, p in enumerate(PdfReader(real).pages, 1))
        elif extension == ".docx":
            import re
            import zipfile

            with zipfile.ZipFile(real) as z:
                xml = z.read("word/document.xml").decode("utf-8")
            texto = re.sub(r"<[^>]+>", "", re.sub(r"</w:p>", "\n", xml))
        else:
            with open(real, encoding="utf-8", errors="replace") as f:
                texto = f.read(2_000_000)
    except Exception as e:
        return _error(e)
    trozo = texto[desde:desde + 8000]
    sigue = f"\n\n(Sigue: llama otra vez con desde={desde + 8000}.)" if len(texto) > desde + 8000 else ""
    return (trozo or "(No tiene texto: si es un PDF escaneado, ábrelo y haz una captura.)") + sigue


if os.environ.get("JARVIS_LEER_ARCHIVOS"):
    for _funcion in (listar_carpeta, buscar_archivos, leer_archivo):
        servidor.tool(structured_output=False)(_funcion)


def _confirmar_con_jarvis(pregunta: str) -> bool:
    """Jarvis le pregunta al usuario (por voz o con botones) y devuelve su respuesta."""
    try:
        with socket.create_connection(("127.0.0.1", PUERTO_JARVIS), timeout=5) as s:
            s.settimeout(120)
            s.sendall(b"confirmar:" + json.dumps({"pregunta": pregunta}).encode("utf-8"))
            return s.recv(16) == b"si"
    except OSError:
        return False


def ejecutar_comando(comando: str, explicacion: str) -> str:
    """
    Ejecuta un comando de {terminal} y devuelve lo que escribe. Antes, Jarvis le pide permiso al usuario.
    explicacion: qué hace, empezando por un verbo («crear la carpeta Prácticas en el escritorio»).
    """
    if not _confirmar_con_jarvis(f"Quiero {explicacion}. ¿Lo hago?"):
        return "El usuario NO ha dado permiso (o no ha contestado). No se ha ejecutado nada."
    try:
        r = plataforma.ejecutar_comando(comando, tiempo=120)
    except subprocess.TimeoutExpired:
        return "Error: el comando tardó más de 2 minutos y se canceló."
    salida = (r.stdout + r.stderr).strip() or "(sin salida)"
    return f"Código de salida {r.returncode}:\n{salida[:4000]}"


# La descripción dice qué terminal es (PowerShell, zsh o bash) antes de dársela a la IA
ejecutar_comando.__doc__ = (ejecutar_comando.__doc__ or "").replace("{terminal}", plataforma.TERMINAL)
servidor.tool(structured_output=False)(ejecutar_comando)


if __name__ == "__main__":
    servidor.run()
