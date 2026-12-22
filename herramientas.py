"""
Herramientas para las IAs que no son Claude (ChatGPT, Gemini, Ollama).

Arranca servidores MCP y deja que la IA los use:
- pc: pantalla, ratón, teclado y archivos (escritorio_mcp.py, el mismo que usa Claude).
- web: buscar en internet y leer páginas (web_mcp.py).
- navegador: Chrome con Playwright MCP (de Microsoft; necesita Node.js). Con el token de la extensión
  «Playwright Extension» usa tu Chrome de siempre con tus sesiones; sin él, un Chrome propio de Jarvis
  donde inicias sesión una vez.
"""

import asyncio
import concurrent.futures
import os
import re
import shutil
import tempfile
import threading

import plataforma
from ajustes import DATOS

# De Playwright solo se dan las herramientas útiles: menos texto en cada petición y menos líos para la IA
NAVEGADOR_UTILES = {
    "browser_navigate", "browser_navigate_back", "browser_snapshot", "browser_click", "browser_type",
    "browser_fill_form", "browser_select_option", "browser_press_key", "browser_hover", "browser_tabs",
    "browser_wait_for", "browser_handle_dialog", "browser_file_upload", "browser_find", "browser_take_screenshot",
}
# Tras estas, Jarvis adjunta la página como texto: la IA la ve sin gastar otra vuelta pidiéndola
CAMBIAN_PAGINA = {
    "browser_navigate", "browser_navigate_back", "browser_click", "browser_press_key", "browser_select_option",
    "browser_fill_form", "browser_handle_dialog", "browser_tabs", "browser_wait_for", "browser_file_upload",
}


# Grupos de herramientas: a la IA solo se le mandan los que necesita (cada herramienta gasta tokens en cada petición)
GRUPOS = {
    "navegador": "hacer cosas dentro de webs con Chrome (Moodle, Gmail, formularios…)",
    "pc": "ver la pantalla y usar ratón, teclado y ventanas en cualquier programa",
    "archivos": "buscar, leer, crear, mover, copiar y borrar archivos y carpetas",
    "internet": "buscar en internet y leer páginas públicas",
}
ARCHIVOS = {"carpetas_del_usuario", "crear_carpeta", "crear_archivo", "mover", "copiar", "abrir_archivo",
            "a_la_papelera", "listar_carpeta", "buscar_archivos", "leer_archivo"}
PALABRAS_GRUPO = {  # palabras (sin acentos) que hacen que un grupo se active solo
    "navegador": ["chrome", "moodle", "gmail", "correo", "web", "pagina", "navegador", "youtube", "entra ", "entrar",
                  "formulario", "tarea", "inicia sesion", "classroom", "campus", "instagram", "amazon", "correu",
                  "email", "inbox", "browser", "log in", "sign in", "homework", "assignment", "website"],
    "pc": ["pantalla", "clic", "ventana", "raton", "teclado", "escribe", "configuracion", "ajuste", "word",
           "excel", "powerpoint", "discord", "whatsapp", "programa", "aplicacion", "error", "cierra", "minimiza",
           "finestra", "escriu", "tanca", "screen", "click", "window", "mouse", "keyboard", "type ", "settings", "close "],
    "archivos": ["archivo", "carpeta", "pdf", "documento", "descarga", "escritorio", "fichero", "mueve", "renombra",
                 "copia", "borra", "papelera", "apuntes", "lee ", "leeme", "foto", "fitxer", "escriptori",
                 "file", "folder", "document", "download", "desktop", "rename", "delete", "trash", "read ", "photo"],
    "internet": ["busca", "noticia", "tiempo hace", "que tiempo", "resultado", "precio", "hoy", "ultima", "actual",
                 "quien gano", "partido", "cerca", "noticies", "avui", "preu", "search", "look up", "news", "weather",
                 "price", "today", "latest", "who won", "score"],
}


def grupos_por_palabras(texto: str) -> set[str]:
    from ajustes import normalizar

    t = normalizar(texto) + " "
    return {g for g, palabras in PALABRAS_GRUPO.items() if any(p in t for p in palabras)}


def grupo_de(servidor: str, herramienta: str) -> str:
    if servidor == "navegador":
        return "navegador"
    if servidor == "web":
        return "internet"
    return "archivos" if herramienta in ARCHIVOS else "pc"


def servidores(config: dict, claves: dict) -> tuple[dict, list[str]]:
    """Qué servidores arrancar según los ajustes. Devuelve (servidores, avisos para la IA)."""
    lista, avisos = {}, []
    if config.get("control_pc", True):
        orden = plataforma.orden_python("escritorio_mcp")
        lista["pc"] = {"command": orden[0], "args": orden[1:], "env": {"JARVIS_LEER_ARCHIVOS": "1"}}
    orden = plataforma.orden_python("web_mcp")
    lista["web"] = {"command": orden[0], "args": orden[1:],
                    "env": {"JARVIS_IDIOMA": config.get("idioma", "es-ES"),
                            **({"BRAVE_API_KEY": claves["brave"]} if claves.get("brave") else {})}}
    if config.get("usar_chrome", True):
        npx = shutil.which("npx")
        if not npx:
            avisos.append("No tienes navegador: falta Node.js en el PC. Si el usuario pide hacer algo dentro de "
                          "una web, dile que instale Node.js (nodejs.org) o vuelva a ejecutar el instalador.")
        else:
            argumentos, entorno = ["-y", "@playwright/mcp@latest"], {}
            if claves.get("playwright"):
                argumentos.append("--extension")  # el Chrome de siempre, con sus sesiones
                entorno["PLAYWRIGHT_MCP_EXTENSION_TOKEN"] = claves["playwright"]
            else:
                argumentos += ["--browser", "chrome", "--user-data-dir", str(DATOS / "navegador")]
            argumentos += ["--output-dir", os.path.join(tempfile.gettempdir(), "jarvis-navegador")]
            argumentos += os.environ.get("JARVIS_PLAYWRIGHT_EXTRA", "").split()  # para pruebas
            lista["navegador"] = {"command": npx, "args": argumentos, "env": entorno}
    return lista, avisos


def _limpiar_esquema(esquema, son_nombres: bool = False):
    """Quita del esquema lo que algunos servicios (sobre todo Gemini) no aceptan.
    son_nombres: son los parámetros de la herramienta (uno puede llamarse «title»: ese no se quita)."""
    if son_nombres and isinstance(esquema, dict):
        return {k: _limpiar_esquema(v) for k, v in esquema.items()}
    if isinstance(esquema, list):
        return [_limpiar_esquema(e) for e in esquema]
    if not isinstance(esquema, dict):
        return esquema
    opciones = esquema.get("anyOf")
    if isinstance(opciones, list):  # «X o nada» -> X
        no_nulas = [o for o in opciones if o.get("type") != "null"]
        if len(no_nulas) == 1:
            resto = {k: v for k, v in esquema.items() if k != "anyOf"}
            return _limpiar_esquema({**no_nulas[0], **resto})
    return {k: _limpiar_esquema(v, k == "properties") for k, v in esquema.items()
            if k not in ("$schema", "title", "additionalProperties", "default", "examples")}


class Herramientas:
    """Mantiene los servidores encendidos mientras Jarvis está abierto (así el navegador no se cierra)."""

    def __init__(self, config: dict, claves: dict):
        self.servidores, self.avisos = servidores(config, claves)
        self.esquemas: list[dict] = []  # en el formato de la API de OpenAI
        self._donde: dict[str, tuple[str, str]] = {}  # nombre para la IA -> (servidor, nombre real)
        self.grupo: dict[str, str] = {}  # nombre para la IA -> grupo
        self._sesiones: dict = {}
        self._bucle = asyncio.new_event_loop()
        threading.Thread(target=self._bucle.run_forever, daemon=True).start()
        self._parar: asyncio.Event | None = None
        self._tareas: list = []
        self._actual: concurrent.futures.Future | None = None
        self._iniciado = threading.Event()
        threading.Thread(target=self._iniciar, daemon=True).start()

    # --- arranque ---
    def _iniciar(self) -> None:
        try:
            asyncio.run_coroutine_threadsafe(self._arrancar_todos(), self._bucle).result(180)
        except Exception as e:
            print(f"(Herramientas: {e!r})")
        finally:
            self._iniciado.set()

    def esperar_listas(self, segundos: float = 180) -> None:
        self._iniciado.wait(segundos)

    async def _arrancar_todos(self) -> None:
        self._parar = asyncio.Event()
        for nombre, datos in self.servidores.items():
            listo = self._bucle.create_future()
            self._tareas.append(asyncio.create_task(self._servir(nombre, datos, listo)))
            try:
                herramientas = await asyncio.wait_for(listo, 120)  # npx descarga Playwright la primera vez
            except Exception as e:
                self._tareas[-1].cancel()
                print(f"(No arranca el servidor de herramientas «{nombre}»: {e!r})")
                if nombre == "navegador":
                    self.avisos.append("El navegador no ha arrancado. Si el usuario pide algo dentro de una web, "
                                       "díselo y propón abrir la web con abrir_web.")
                continue
            for h in herramientas:
                if nombre == "navegador" and h.name not in NAVEGADOR_UTILES:
                    continue
                para_ia = h.name if h.name not in self._donde else f"{nombre}_{h.name}"
                self._donde[para_ia] = (nombre, h.name)
                self.grupo[para_ia] = grupo_de(nombre, h.name)
                self.esquemas.append({"type": "function", "function": {
                    "name": para_ia[:64], "description": (h.description or "")[:1000],
                    "parameters": _limpiar_esquema(h.input_schema or {"type": "object", "properties": {}})}})

    async def _servir(self, nombre: str, datos: dict, listo: asyncio.Future) -> None:
        """Cada servidor vive en su propia tarea de principio a fin (la librería MCP lo necesita así)."""
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        parametros = StdioServerParameters(command=datos["command"], args=datos["args"],
                                           env={**os.environ, **datos.get("env", {})}, cwd=str(DATOS))
        try:
            async with stdio_client(parametros) as (lectura, escritura), ClientSession(lectura, escritura) as sesion:
                await sesion.initialize()
                herramientas = (await sesion.list_tools()).tools
                self._sesiones[nombre] = sesion
                listo.set_result(herramientas)
                await self._parar.wait()
        except BaseException as e:
            if not listo.done():
                listo.set_exception(e if isinstance(e, Exception) else RuntimeError(repr(e)))
        finally:
            self._sesiones.pop(nombre, None)

    def grupos(self) -> set[str]:
        return set(self.grupo.values())

    def esquemas_de(self, grupos: set[str], sin_imagenes: bool = False) -> list[dict]:
        """Las herramientas de esos grupos, y usar_herramientas para pedir las demás."""
        lista = [e for e in self.esquemas if self.grupo[e["function"]["name"]] in grupos
                 and not (sin_imagenes and e["function"]["name"] in ("captura_pantalla", "zoom", "browser_take_screenshot"))]
        resto = sorted(self.grupos() - grupos)
        if resto:
            lista.append({"type": "function", "function": {
                "name": "usar_herramientas",
                "description": "Activa más herramientas cuando las necesites: " + "; ".join(f"{g}: {GRUPOS[g]}" for g in resto),
                "parameters": {"type": "object", "properties": {"grupos": {"type": "array", "items": {
                    "type": "string", "enum": resto}}}, "required": ["grupos"]}}})
        return lista

    # --- uso ---
    def llamar(self, nombre: str, argumentos: dict) -> tuple[str, list[tuple[str, str]]]:
        """Ejecuta una herramienta. Devuelve (texto, [(tipo_mime, imagen_en_base64)])."""
        if nombre not in self._donde:
            return f"Error: no existe la herramienta {nombre}.", []
        servidor, real = self._donde[nombre]
        sesion = self._sesiones.get(servidor)
        if sesion is None:
            return f"Error: las herramientas de «{servidor}» se han cerrado.", []
        self._actual = asyncio.run_coroutine_threadsafe(sesion.call_tool(real, argumentos), self._bucle)
        try:
            resultado = self._actual.result(300)
        except concurrent.futures.CancelledError:
            return "Cancelado por el usuario.", []
        except Exception as e:
            return f"Error: {e}", []
        finally:
            self._actual = None
        textos, imagenes = [], []
        for parte in resultado.content:
            if parte.type == "text":
                textos.append(parte.text)
            elif parte.type == "image":
                imagenes.append((parte.mime_type, parte.data))
        texto = "\n".join(textos)
        if resultado.is_error and not texto.startswith("Error"):
            texto = "Error: " + texto
        if servidor == "navegador":
            texto = self._pagina_en_linea(real, texto, resultado.is_error)
        return texto, imagenes

    def _pagina_en_linea(self, real: str, texto: str, error: bool) -> str:
        """Quita el código de Playwright (no le sirve a la IA) y pone la página en vez del enlace a un archivo."""
        texto = re.sub(r"### Ran Playwright code\n```\w*\n.*?```\n?", "", texto, flags=re.S)
        texto = re.sub(r"### Events\n(?:- .*\n?)*", "", texto).strip()
        if error or real not in CAMBIAN_PAGINA or "[Snapshot](" not in texto:
            return texto
        sesion = self._sesiones.get("navegador")
        try:
            pagina = asyncio.run_coroutine_threadsafe(sesion.call_tool("browser_snapshot", {}), self._bucle).result(60)
            vista = "\n".join(p.text for p in pagina.content if p.type == "text")
            vista = vista[vista.find("### Snapshot"):] if "### Snapshot" in vista else vista
        except Exception:
            return texto
        return re.sub(r"### Snapshot\n- \[Snapshot\]\([^)]*\)", lambda _: vista, texto)

    def cancelar(self) -> None:
        if self._actual is not None:
            self._actual.cancel()

    def cerrar(self) -> None:
        if self._parar is not None:
            self._bucle.call_soon_threadsafe(self._parar.set)

        async def esperar():
            await asyncio.wait(self._tareas, timeout=8)

        try:
            if self._tareas:
                asyncio.run_coroutine_threadsafe(esperar(), self._bucle).result(10)
        except Exception:
            pass
        self._bucle.call_soon_threadsafe(self._bucle.stop)
