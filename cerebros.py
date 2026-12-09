"""
Los "cerebros" de Jarvis: la IA que decide qué contestar y qué acciones hacer.

- claude_code: Claude con tu plan Pro (a través de Claude Code), con búsqueda web y la extensión Claude in Chrome.
- openai / gemini / ollama: cualquier servicio compatible con la API de OpenAI (ChatGPT, Gemini, o Ollama en tu PC).

Todos devuelven lo mismo: {"respuesta": "lo que dice en voz alta", "acciones": [{"tipo", "valor", "explicacion"}]}
"""

import datetime
import json
import shutil
import subprocess
import time
from pathlib import Path

import acciones
from ajustes import BASE, normalizar

MOTORES = {
    "claude_code": {"nombre": "Claude (plan Pro)", "necesita_clave": False},
    "openai": {"nombre": "ChatGPT (OpenAI)", "necesita_clave": True, "url": None,
               "web_clave": "https://platform.openai.com/api-keys"},
    "gemini": {"nombre": "Gemini (Google)", "necesita_clave": True,
               "url": "https://generativelanguage.googleapis.com/v1beta/openai/",
               "web_clave": "https://aistudio.google.com/apikey"},
    "ollama": {"nombre": "Ollama (local, gratis)", "necesita_clave": False,
               "url": "http://localhost:11434/v1"},
}

MODELOS_CLAUDE = ["sonnet", "opus", "haiku"]

PALABRAS_CHROME = ["chrome", "moodle", "gmail", "correo", "web", "pagina", "navegador", "youtube",
                   "entra", "busca", "mira", "descarga", "tarea", "xarxes"]

ESQUEMA = {
    "type": "object",
    "properties": {
        "respuesta": {"type": "string", "description": "Lo que JARVIS dice en voz alta."},
        "acciones": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "tipo": {"type": "string", "enum": list(acciones.ACCIONES)},
                    "valor": {"type": "string"},
                    "explicacion": {"type": "string"},
                },
                "required": ["tipo", "valor"],
            },
        },
    },
    "required": ["respuesta", "acciones"],
}


class ErrorCerebro(Exception):
    """Error que se le puede decir al usuario en voz alta."""


def instrucciones(config: dict, con_chrome: bool, con_busqueda_web: bool) -> str:
    atajos = "\n".join(f"- {k}: {v}" for k, v in config.get("atajos", {}).items()) or "(ninguno)"
    texto = f"""Eres JARVIS, el asistente de voz del ordenador Windows del usuario.
Respondes SIEMPRE con un objeto JSON con dos campos:
  "respuesta": lo que dirás en voz alta.
  "acciones": lista de lo que el PC debe hacer, en orden (lista vacía si no hay que hacer nada).
Cada acción es {{"tipo": ..., "valor": ..., "explicacion": ...}}. Ejemplo:
{{"respuesta": "Listo, abro el Moodle.", "acciones": [{{"tipo": "abrir_atajo", "valor": "moodle", "explicacion": ""}}]}}

Tipos de acción y qué poner en "valor":
- abrir_atajo: nombre de un atajo guardado. Úsalo ANTES que abrir_web si lo que pide se parece a un atajo.
- abrir_web: URL completa (https://...).
- buscar_en_google: el texto a buscar.
- abrir_aplicacion: nombre del programa de Windows (bloc de notas, calculadora, Spotify, Word, Discord...).
- control_multimedia: uno de subir_volumen, bajar_volumen, silenciar, play_pausa, siguiente, anterior.
- ejecutar_powershell: un comando de PowerShell, solo si nada más sirve (apagar, crear carpetas...).
  Pon en "explicacion" qué hace empezando por un verbo ("apagar el ordenador"); el usuario lo confirmará de viva voz.

Atajos guardados por el usuario (nombre: dirección):
{atajos}

Normas para "respuesta" (se lee en voz alta):
- En el idioma del usuario (normalmente español; si habla en catalán, en catalán).
- Muy breve: una o dos frases, sin markdown, sin listas, sin emojis ni URLs.
- Si haces acciones, confírmalo corto ("Listo, abro el Moodle").
- Si la petición combina varias cosas ("abre Google y entra al Moodle"), pon todas las acciones.
- El reconocimiento de voz comete errores: interpreta lo que quiso decir
  (p. ej. "xarxes locals", "charges locales" o "redes locales" es el atajo del Moodle de Xarxes Locals)."""
    if con_busqueda_web:
        texto += "\n- Para preguntas de actualidad (tiempo, noticias, resultados) puedes usar la búsqueda web."
    else:
        texto += ("\n- No puedes navegar por internet: para cosas de actualidad, abre una búsqueda de Google "
                  "con buscar_en_google y dilo.")
    if con_chrome:
        texto += """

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
    return texto


def _hora() -> str:
    return datetime.datetime.now().strftime("%A %d/%m/%Y %H:%M")


class Cerebro:
    """Base: guarda la conversación unos minutos y ejecuta las acciones."""

    def __init__(self, config: dict):
        self.config = config
        self.ultimo_uso = 0.0

    def conversacion_caducada(self) -> bool:
        caducada = time.time() - self.ultimo_uso > self.config.get("minutos_memoria", 10) * 60
        self.ultimo_uso = time.time()
        return caducada

    def preguntar(self, texto: str) -> dict:
        raise NotImplementedError

    def pensar(self, texto_usuario: str) -> str:
        salida = self.preguntar(texto_usuario)
        errores = acciones.ejecutar(salida.get("acciones", []))
        respuesta = str(salida.get("respuesta", "")).strip() or "Hecho."
        if errores:
            respuesta = "Ha habido un problema: " + " ".join(errores)
        return respuesta


class CerebroClaudeCode(Cerebro):
    """Claude con tu plan Pro, a través de Claude Code (sin API de pago)."""

    def __init__(self, config: dict):
        super().__init__(config)
        self.ejecutable = shutil.which("claude")
        instalado = Path.home() / ".local" / "bin" / "claude.exe"
        if not self.ejecutable and instalado.exists():
            self.ejecutable = str(instalado)
        if not self.ejecutable:
            raise ErrorCerebro("No encuentro Claude Code. Ejecuta instalar.bat o elige otro motor en los ajustes.")
        self.chrome = config.get("usar_chrome", True)
        self.modelo = config["modelos"].get("claude_code") or "sonnet"
        self.archivo_sistema = BASE / ".jarvis_sistema.txt"
        self.archivo_sistema.write_text(instrucciones(config, self.chrome, True), encoding="utf-8")
        self.sesion: str | None = None

    def preguntar(self, texto: str) -> dict:
        if self.conversacion_caducada():
            self.sesion = None
        if self.chrome and any(p in normalizar(texto) for p in PALABRAS_CHROME):
            acciones.asegurar_chrome()
        orden = [
            self.ejecutable, "-p",
            "--output-format", "json",
            "--json-schema", json.dumps(ESQUEMA, ensure_ascii=False),
            "--system-prompt-file", str(self.archivo_sistema),
            "--model", self.modelo,
            "--tools", "WebSearch",
            "--allowedTools", "WebSearch",
        ]
        if self.chrome:
            orden += ["--chrome", "--allowedTools", "mcp__claude-in-chrome"]
        if self.sesion:
            orden += ["--resume", self.sesion]
        try:
            r = subprocess.run(orden, input=f"[Fecha y hora del PC: {_hora()}]\n{texto}",
                               capture_output=True, text=True, encoding="utf-8", timeout=600,
                               cwd=BASE, creationflags=acciones.SIN_VENTANA)
        except subprocess.TimeoutExpired:
            raise ErrorCerebro("Claude ha tardado demasiado en responder.")
        try:
            datos = json.loads(r.stdout)
        except json.JSONDecodeError:
            print(f"(Salida de claude: {(r.stdout + r.stderr).strip()[:500]})")
            raise ErrorCerebro("Claude Code ha dado un error. Mira el registro para más detalles.")
        if datos.get("is_error") or not datos.get("structured_output"):
            print(f"(Error de claude: {datos.get('result') or datos.get('subtype')})")
            raise ErrorCerebro("Claude no ha podido responder. Puede que hayas llegado al límite de uso de tu plan.")
        self.sesion = datos.get("session_id") or self.sesion
        return datos["structured_output"]


def _leer_json(texto: str) -> dict:
    """Saca el objeto JSON de la respuesta aunque el modelo añada texto alrededor."""
    texto = (texto or "").strip()
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        inicio, fin = texto.find("{"), texto.rfind("}")
        if inicio != -1 and fin > inicio:
            try:
                return json.loads(texto[inicio:fin + 1])
            except json.JSONDecodeError:
                pass
    # Si no ha devuelto JSON, al menos se dice lo que ha contestado
    return {"respuesta": texto[:400] or "No te he entendido.", "acciones": []}


def _cliente(motor: str, clave: str | None):
    from openai import OpenAI

    datos = MOTORES[motor]
    if motor == "ollama":
        clave = "ollama"  # Ollama no usa clave, pero el cliente necesita una
    if not clave:
        raise ErrorCerebro(f"Falta la clave de {datos['nombre']}. Ponla en los ajustes.")
    return OpenAI(api_key=clave, base_url=datos.get("url"), timeout=120, max_retries=1)


def _texto_error(e: Exception) -> str:
    return (str(e) + " " + str(getattr(e, "body", "") or "")).lower()


def _traducir_error(motor: str, e: Exception) -> ErrorCerebro:
    import openai

    nombre = MOTORES[motor]["nombre"]
    print(f"(Error de {nombre}: {e!r})")
    if isinstance(e, openai.APIConnectionError):
        if motor == "ollama":
            return ErrorCerebro("No puedo hablar con Ollama. Comprueba que está abierto.")
        return ErrorCerebro("No tengo conexión a internet.")
    if isinstance(e, openai.AuthenticationError) or (
            isinstance(e, openai.BadRequestError) and "api key" in _texto_error(e)):
        return ErrorCerebro(f"La clave de {nombre} no es válida. Revísala en los ajustes.")
    if isinstance(e, openai.NotFoundError):
        return ErrorCerebro(f"{nombre} no tiene ese modelo. Elige otro en los ajustes.")
    if isinstance(e, openai.RateLimitError):
        return ErrorCerebro(f"{nombre} dice que has llegado al límite de uso o que no te queda saldo.")
    if isinstance(e, openai.APIStatusError):
        return ErrorCerebro(f"{nombre} ha dado un error ({e.status_code}).")
    return ErrorCerebro(f"Error con {nombre}.")


class CerebroCompatible(Cerebro):
    """ChatGPT, Gemini u Ollama (todos hablan el mismo idioma que la API de OpenAI)."""

    def __init__(self, config: dict, motor: str, clave: str | None):
        super().__init__(config)
        self.motor = motor
        self.cliente = _cliente(motor, clave)
        self.modelo = config["modelos"].get(motor) or ""
        if not self.modelo:
            self.modelo = modelo_recomendado(motor, listar_modelos(motor, clave))
            if not self.modelo:
                raise ErrorCerebro(f"No encuentro ningún modelo en {MOTORES[motor]['nombre']}. Elige uno en los ajustes.")
        self.sistema = {"role": "system", "content": instrucciones(config, False, False)}
        self.historial: list[dict] = []
        self.usar_formato_json = True

    def preguntar(self, texto: str) -> dict:
        import openai

        if self.conversacion_caducada():
            self.historial = []
        self.historial.append({"role": "user", "content": f"[Fecha y hora del PC: {_hora()}]\n{texto}"})
        mensajes = [self.sistema] + self.historial[-20:]
        try:
            try:
                extra = {"response_format": {"type": "json_object"}} if self.usar_formato_json else {}
                r = self.cliente.chat.completions.create(model=self.modelo, messages=mensajes, **extra)
            except openai.BadRequestError as e:
                if not self.usar_formato_json or "key" in _texto_error(e):
                    raise
                # Algunos modelos no aceptan el modo JSON: se repite sin él
                self.usar_formato_json = False
                r = self.cliente.chat.completions.create(model=self.modelo, messages=mensajes)
        except Exception as e:
            self.historial.pop()
            raise _traducir_error(self.motor, e)
        contenido = r.choices[0].message.content or ""
        self.historial.append({"role": "assistant", "content": contenido})
        return _leer_json(contenido)


def listar_modelos(motor: str, clave: str | None) -> list[str]:
    """Pregunta al servicio qué modelos hay (así no hace falta saberse los nombres)."""
    if motor == "claude_code":
        return MODELOS_CLAUDE
    try:
        ids = [m.id.removeprefix("models/") for m in _cliente(motor, clave).models.list()]
    except ErrorCerebro:
        raise
    except Exception as e:
        raise _traducir_error(motor, e)
    descartar = ("embed", "audio", "realtime", "tts", "transcribe", "whisper", "image", "dall-e",
                 "moderation", "search", "imagen", "veo", "live", "babbage", "davinci", "sora", "codex")
    utiles = [i for i in ids if not any(d in i.lower() for d in descartar)]
    if motor == "openai":
        utiles = [i for i in utiles if i.startswith(("gpt", "o", "chatgpt"))]
    if motor == "gemini":
        utiles = [i for i in utiles if "gemini" in i or "gemma" in i]
    return sorted(set(utiles), reverse=True)


def modelo_recomendado(motor: str, modelos: list[str]) -> str:
    """Uno rápido y barato para un asistente de voz."""
    if not modelos:
        return ""
    if motor == "claude_code":
        return "sonnet"
    preferidos = {"openai": ["mini"], "gemini": ["flash"], "ollama": []}[motor]
    estables = [m for m in modelos if not any(x in m for x in ("preview", "exp", "lite"))] or modelos
    for palabra in preferidos:
        for m in estables:  # ya vienen ordenados de más nuevo a más viejo
            if palabra in m:
                return m
    return estables[0]


def crear(config: dict, claves: dict) -> Cerebro:
    motor = config.get("motor", "claude_code")
    if motor == "claude_code":
        return CerebroClaudeCode(config)
    if motor in MOTORES:
        return CerebroCompatible(config, motor, claves.get(motor))
    raise ErrorCerebro(f"Motor desconocido: {motor}")
