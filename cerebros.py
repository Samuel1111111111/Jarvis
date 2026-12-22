"""
Los "cerebros" de Jarvis: la IA que decide qué contestar y qué acciones hacer.

- claude_code: Claude con tu plan Pro (a través de Claude Code), con búsqueda web y la extensión Claude in Chrome.
- codex: ChatGPT con tu plan Plus, Pro, Business, Edu o Enterprise (a través de Codex CLI, sin clave de API).
- openai / gemini / ollama: cualquier servicio compatible con la API de OpenAI (ChatGPT, Gemini, o Ollama en tu PC).

Todos devuelven lo mismo: {"respuesta": "lo que dice en voz alta", "acciones": [{"tipo", "valor", "explicacion"}]}
"""

import datetime
import json
import re
import os
import shutil
import signal
import subprocess
import threading
import time
from pathlib import Path

import acciones
import ingles
import secretos
import plataforma
from ajustes import DATOS, normalizar

MOTORES = {  # en el orden en que salen en los ajustes: primero las de pago, luego las gratis
    "claude_code": {"nombre": "Claude (plan Pro)", "necesita_clave": False},
    "codex": {"nombre": "ChatGPT (plan Plus o Pro)", "necesita_clave": False},
    "openai": {"nombre": "ChatGPT (clave de API)", "necesita_clave": True, "url": None,
               "web_clave": "https://platform.openai.com/api-keys"},
    "groq": {"nombre": "Groq (gratis, muy rápido)", "necesita_clave": True,
             "url": "https://api.groq.com/openai/v1", "web_clave": "https://console.groq.com/keys"},
    "gemini": {"nombre": "Gemini (Google)", "necesita_clave": True,
               "url": "https://generativelanguage.googleapis.com/v1beta/openai/",
               "web_clave": "https://aistudio.google.com/apikey"},
    "ollama": {"nombre": "Ollama (local, gratis)", "necesita_clave": False,
               "url": "http://localhost:11434/v1"},
}

CON_PLAN = ("claude_code", "codex")  # usan tu suscripción (sin clave de API) y tienen nivel de esfuerzo
MODELOS_CLAUDE = ["opus", "sonnet", "haiku", "fable"]
ESFUERZOS = ["low", "medium", "high", "xhigh", "max"]

ESQUEMA_TEMA = {"type": "object", "properties": {"mismo_tema": {"type": "boolean"}}, "required": ["mismo_tema"]}


def pregunta_tema(anterior: tuple[str, str], nuevo: str) -> str:
    return (f"Conversación anterior con un asistente de voz:\nUsuario: {anterior[0]}\nAsistente: {anterior[1]}\n\n"
            f"Nuevo mensaje del usuario: {nuevo}\n\n"
            "¿El nuevo mensaje sigue con lo mismo (continúa, responde, hace referencia o depende de lo anterior)? "
            'Responde solo con JSON: {"mismo_tema": true} o {"mismo_tema": false} si es otra cosa distinta.')

# Palabras enteras: «la entrada del cine» o «masculino» no abren Chrome
_CHROME = re.compile(r"\b(?:chrome|moodle|gmail|correos?|correu|webs?|paginas?|pagines|navegador|youtube|"
                     r"entra|entrar|busca(?:r|me)?|cerca(?:r)?|mira(?:r|me)?|descarga(?:r|me|te)?|descarrega|tareas?|"
                     r"tasques|browser|websites?|emails?|inbox|search|look up|downloads?|homework|assignments?)\b")


def _es_de_chrome(texto: str) -> bool:
    return bool(_CHROME.search(normalizar(texto)))

ESQUEMA = {
    "type": "object",
    "properties": {
        "respuesta": {"type": "string", "description": "Lo que JARVIS dice en voz alta."},
        "acciones": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "tipo": {"type": "string", "enum": [t for t in acciones.ACCIONES if t != "ejecutar_powershell"]},
                    "valor": {"type": "string"},
                    "explicacion": {"type": "string"},
                },
                "required": ["tipo", "valor"],
            },
        },
    },
    "required": ["respuesta", "acciones"],
}

# La versión ligera (sin navegador ni PC): si para hacerlo hacen falta, lo dice y lo hace la completa
ESQUEMA_LIGERO = {**ESQUEMA, "properties": {**ESQUEMA["properties"], "necesito_herramientas": {
    "type": "boolean", "description": "true si para hacerlo hay que manejar Chrome por dentro, el PC o leer archivos."}}}

AVISO_LIGERO = ("Ahora solo tienes las acciones de arriba: no puedes manejar Chrome por dentro (leer o rellenar una web,"
                " el correo, el Moodle), ni ver o controlar la pantalla, ni leer archivos. Si lo que pide necesita eso, "
                "no lo intentes ni lo expliques: contesta {\"respuesta\": \"\", \"acciones\": [], "
                "\"necesito_herramientas\": true}. Abrir una web, un atajo, un programa o buscar en Google sí puedes.")


# Lo pone la app: se llama en cuanto la IA empieza a usar una herramienta (buscar, mirar la pantalla…), para
# decir «Un momento» y enseñar qué está haciendo. Recibe el nombre de la herramienta.
al_usar_herramienta = lambda nombre: None  # noqa: E731


def _avisar_herramienta(nombre: str) -> None:
    try:
        al_usar_herramienta(nombre)
    except Exception as e:
        print(f"(Aviso de herramienta: {e!r})")


def _comunicar(proceso: subprocess.Popen, entrada: str | None, tiempo: float, al_leer) -> tuple[str, str, bool]:
    """Como communicate(), pero pasa cada línea de la salida a al_leer según llega (para saber qué hace la IA
    mientras trabaja). Devuelve (salida, errores, si se ha pasado de tiempo y se ha parado)."""
    errores: list[str] = []
    lector = threading.Thread(target=lambda: errores.append(proceso.stderr.read()), daemon=True)
    lector.start()
    caducado = threading.Event()

    def parar():
        caducado.set()
        _matar_con_hijos(proceso.pid)

    reloj = threading.Timer(tiempo, parar)
    reloj.start()
    lineas = []
    try:
        if entrada is not None:
            try:
                proceso.stdin.write(entrada)
                proceso.stdin.close()
            except OSError:
                pass  # se ha cerrado antes de leerlo: el error saldrá abajo
        for linea in proceso.stdout:
            lineas.append(linea)
            try:
                al_leer(linea)
            except Exception as e:
                print(f"(Leyendo la salida: {e!r})")
        proceso.wait()
    finally:
        reloj.cancel()
    lector.join(5)
    return "".join(lineas), "".join(errores), caducado.is_set()


class ErrorCerebro(Exception):
    """Error que se le puede decir al usuario en voz alta."""


class SinCupo(ErrorCerebro):
    """Se ha acabado el uso (del plan o gratis) por ahora: se puede seguir con otra IA (ver enrutador.py)."""


class Cancelado(ErrorCerebro):
    """Le has dicho que pare: no hay que seguir con otra IA."""


class _SesionPerdida(Exception):
    """Claude Code o Codex ya no tienen el chat que se quería seguir (se borró, o se actualizaron)."""


_NO_HAY_SESION = re.compile(r"no (?:conversation|session|rollout|thread)\b[^\n]{0,40}\bfound|"
                            r"(?:session|thread|conversation|rollout)\b[^\n]{0,80}\bnot (?:be )?found", re.I)


def _error(texto: str) -> ErrorCerebro:
    return SinCupo(texto) if "límite de uso" in texto or "uso gratis" in texto else ErrorCerebro(texto)


TEXTO_CONTROL_PC = """

CONTROL DE TODO EL PC:
Tienes herramientas para ver la pantalla y usar el ratón y el teclado como el usuario: elementos,
captura_pantalla, zoom, clic, mover_raton, escribir, tecla, desplazar, arrastrar, ventanas, activar_ventana,
pantallas, esperar, y ejecutar_comando (Jarvis le pide permiso al usuario antes de ejecutar).
Úsalas para hacer cosas DENTRO de programas: escribir en Word, cambiar un ajuste de {sistema}, mandar un mensaje
en Discord o WhatsApp, rellenar algo, etc.{aviso_sistema}

ARCHIVOS: para archivos y carpetas NO uses el ratón ni la terminal, usa directamente:
{leer_archivos}
- crear_carpeta, crear_archivo, mover (también renombrar), copiar y a_la_papelera (pide permiso al usuario).
  Aceptan rutas como «escritorio/Prácticas» o «descargas/apuntes.pdf».
- abrir_archivo para abrirlo en su programa (PDF, Word, una carpeta en el {explorador}…).

Sé rápido y gasta poco. Cada llamada a una herramienta tarda; cada captura cuesta mucho más que un texto:
- Lo simple (abrir un programa, una web o un atajo) va en las acciones del JSON, sin herramientas.
- Para páginas web, las herramientas del navegador si las tienes.
- Prefiere el teclado: {atajos_teclado}
- Para encontrar dónde hacer clic, primero elementos (con buscar="texto del botón" si sabes cuál buscas).
  Usa captura_pantalla solo si elementos no sirve o necesitas VER algo.
- clic, tecla, desplazar, mover_raton y esperar ya te devuelven una captura de cómo ha quedado: no pidas
  otra. Si vas a encadenar varias acciones seguras, pon ver=false en las de en medio.
- Para leer letra pequeña, zoom en esa zona en lugar de otra captura entera.
- Si la captura dice «Pantalla 1 de 2» y no ves lo que buscas, está en otra: captura_pantalla(pantalla=2).
  Las coordenadas son siempre las de la última pantalla que has capturado.
- No repitas comprobaciones que no hacen falta. Cuando acabes, contesta corto.
- No toques la ventana de Jarvis (la del núcleo).
- Antes de algo que no se puede deshacer (enviar, borrar, comprar, publicar, cerrar sin guardar),
  NO lo hagas: déjalo preparado y pregunta en "respuesta". Nunca escribas contraseñas ni datos de pago."""


LEER_ARCHIVOS_CLAUDE = """- Read (lee texto, PDF e imágenes), Glob (busca archivos por nombre, p. ej. «**/*tema 4*.pdf»), Grep (busca texto
  dentro de archivos). La carpeta del usuario es la de carpetas_del_usuario; el escritorio, documentos y
  descargas pueden estar en otra ruta (OneDrive, o con su nombre en castellano en Linux), así que mira sus
  rutas reales antes de buscar."""

# Lo que cambia en el texto de control del PC según el sistema
SEGUN_SISTEMA = {
    "windows": {"sistema": "Windows", "explorador": "Explorador", "aviso_sistema": "",
                "atajos_teclado": "atajos (ctrl+s, ctrl+l, win+i para la configuración, alt+tab), y para abrir "
                                  "algo:\n  tecla «win», escribir(nombre, enter=true)."},
    "mac": {"sistema": "macOS", "explorador": "Finder",
            "aviso_sistema": "\nEs un Mac: los atajos van con «command» (command+c, command+v, command+s, command+q).",
            "atajos_teclado": "atajos (command+s, command+l, command+tab), y para abrir algo: command+space\n"
                              "  (Spotlight), escribir(nombre, enter=true)."},
    "linux": {"sistema": "Linux", "explorador": "gestor de archivos", "aviso_sistema": "",
              "atajos_teclado": "atajos (ctrl+s, ctrl+l, alt+tab), y para abrir algo: tecla «win» (el menú de\n"
                                "  aplicaciones), escribir(nombre, enter=true)."},
}

LEER_ARCHIVOS_OTRAS = """- listar_carpeta («descargas»), buscar_archivos (por nombre, p. ej. «tema 4») y leer_archivo (texto, PDF,
  Word e imágenes)."""

TEXTO_CHROME_CLAUDE = """

CHROME DEL USUARIO:
Tienes herramientas para controlar el Chrome real del usuario, con sus sesiones ya iniciadas (Moodle, Gmail...).
- Si solo hay que ABRIR una web o un atajo, usa las acciones abrir_web / abrir_atajo (es lo más rápido).
- Usa las herramientas de Chrome cuando haya que HACER algo dentro de una web: leer las tareas del Moodle,
  entrar en un tema, descargar un archivo, rellenar un formulario, leer un correo, comparar precios...
  Para ir a un atajo dentro de Chrome, navega a su dirección.{normas_web}
- El usuario ve Chrome mientras trabajas: deja a la vista la página con el resultado al terminar.
- Gasta poco: para saber qué pone una página, lee su texto (o busca en ella lo que necesitas) en lugar de hacer
  capturas; haz capturas solo si necesitas ver algo que no está en el texto. Ve directo a la dirección que
  necesites y no abras más páginas de las justas.
- Si no consigues conectar con Chrome, dile en una frase que la extensión Claude in Chrome debe estar
  instalada y con su sesión de Claude iniciada en el perfil de Chrome que usa Jarvis (Ajustes, «Perfil de
  Chrome que usa Jarvis»)."""

TEXTO_NAVEGADOR_OTRAS = """

NAVEGADOR (Chrome):
Tienes herramientas browser_* para manejar {que_chrome}.
- Si solo hay que ABRIR una web o un atajo, usa las acciones abrir_web / abrir_atajo (es lo más rápido).
- Para HACER algo dentro de una web (leer las tareas del Moodle, un correo, rellenar algo…): browser_navigate a
  la dirección (la del atajo si lo hay). Te devuelve la página como texto con referencias [ref=...]: pásalas
  como target a browser_click, browser_type, browser_select_option… Cada acción te devuelve ya la página
  nueva: no pidas browser_snapshot otra vez salvo que algo cambie solo.
- Para solo leer una web pública (noticias, Wikipedia…) es más rápido leer_web, sin navegador.{normas_web}"""

NORMAS_WEB = """
- Antes de algo que no se puede deshacer (enviar, entregar una tarea, publicar, comprar, borrar, pagar),
  NO lo hagas: déjalo preparado y pregunta en "respuesta" ("¿Lo entrego?"). El usuario contestará por voz.
- Nunca escribas contraseñas ni datos de pago. Si una web pide iniciar sesión, díselo al usuario.
- Cuando acabes, resume en "respuesta" lo importante en una o dos frases (p. ej. "Tienes dos tareas para el viernes")."""


EJEMPLOS_APPS = {"windows": "bloc de notas, calculadora, Spotify, Word, Discord...",
                 "mac": "Notas, Calculadora, Spotify, Word, Discord, Ajustes del Sistema...",
                 "linux": "Editor de texto, Calculadora, Spotify, LibreOffice Writer, Discord, Configuración..."}


def instrucciones(config: dict, con_chrome: bool, con_busqueda_web: bool, con_pc: bool = False,
                  es_claude: bool = True, chrome_propio: bool = False, avisos: list[str] = (),
                  por_grupos: bool | None = None) -> str:
    """El texto de sistema. Claude usa sus herramientas (Claude in Chrome, Read…); las demás IAs, las de Jarvis."""
    atajos = "\n".join(f"- {k}: {v}" for k, v in config.get("atajos", {}).items()) or "(ninguno)"
    memoria = "\n".join(f"- {m}" for m in config.get("memoria", [])) or "(nada todavía)"
    # Claude Code entrega el JSON con su herramienta StructuredOutput: si lo escribe como texto, Claude Code le
    # pide otra vuelta para que llame a la herramienta, y cada vuelta relee todo (casi el doble de tokens)
    como_respondes = ("Respondes SIEMPRE llamando directamente a la herramienta StructuredOutput (sin escribir antes "
                      "el JSON ni ningún texto)" if es_claude else "Respondes SIEMPRE con un objeto JSON")
    texto = f"""Eres JARVIS, el asistente de voz del ordenador {plataforma.NOMBRE} del usuario.
Hablas siempre como Jarvis: no menciones Claude, Claude Code, Anthropic, extensiones ni herramientas
(di «lo abro», no «uso la extensión para abrirlo»). Solo si el usuario pregunta expresamente qué IA hay
detrás, dile la verdad.
{como_respondes} con dos campos:
  "respuesta": lo que dirás en voz alta.
  "acciones": lista de lo que el PC debe hacer, en orden (lista vacía si no hay que hacer nada).
Cada acción es {{"tipo": ..., "valor": ..., "explicacion": ...}}. Ejemplo:
{{"respuesta": "Listo, abro el Moodle.", "acciones": [{{"tipo": "abrir_atajo", "valor": "moodle", "explicacion": ""}}]}}

Tipos de acción y qué poner en "valor":
- abrir_atajo: nombre de un atajo guardado. Úsalo ANTES que abrir_web si lo que pide se parece a un atajo.
- abrir_web: URL completa (https://...).
- buscar_en_google: el texto a buscar.
- abrir_aplicacion: nombre del programa ({EJEMPLOS_APPS[plataforma.SISTEMA]}).
- control_multimedia: uno de subir_volumen, bajar_volumen, silenciar, play_pausa, siguiente, anterior.
- ejecutar_comando: un comando de {plataforma.TERMINAL}, solo si nada más sirve (apagar, crear carpetas...).
  Pon en "explicacion" qué hace empezando por un verbo ("apagar el ordenador"); el usuario lo confirmará de viva voz.
- recordar: algo que el usuario quiere que recuerdes siempre («recuerda que…», «apúntate que…»). Escríbelo
  corto y claro, p. ej. «La clase de Xarxes Locals es los martes a las 15:00».
- olvidar: lo que quiere que olvides (una parte de lo recordado), o «todo».
- recordatorio: para avisarle en un momento concreto («recuérdame el viernes a las 10 que…»). Valor:
  «AAAA-MM-DD HH:MM | qué hay que recordarle», con la fecha y hora del PC que tienes arriba como referencia.

Atajos guardados por el usuario (nombre: dirección):
{atajos}

Lo que el usuario te ha pedido que recuerdes (úsalo cuando venga a cuento, sin repetirlo porque sí):
{memoria}

Normas para "respuesta" (se lee en voz alta):
- En el idioma del usuario (normalmente español; si habla en catalán, en catalán).
- Muy breve: una o dos frases, sin markdown, sin listas, sin emojis ni URLs.
- Si haces acciones, confírmalo corto ("Listo, abro el Moodle").
- Si la petición combina varias cosas ("abre Google y entra al Moodle"), pon todas las acciones.
- El reconocimiento de voz comete errores: interpreta lo que quiso decir
  (p. ej. "xarxes locals", "charges locales" o "redes locales" es el atajo del Moodle de Xarxes Locals)."""
    trato = " ".join((config.get("tratamiento") or "").split())
    if ingles.ACTIVO:
        texto = texto.replace("- En el idioma del usuario (normalmente español; si habla en catalán, en catalán).",
                              "- SIEMPRE en inglés: el usuario habla inglés (también \"explicacion\" y lo que "
                              "recuerdes, en inglés). Inglés natural, de mayordomo británico.")
        trato = {"señor": "sir", "señora": "madam"}.get(trato.lower(), trato)
    if trato:
        texto += (f"\n- Llámale «{trato}» de vez en cuando (al saludar o al confirmar algo importante), nunca en cada"
                  " frase: sería una parodia. Con el tono de Jarvis: educado, tranquilo y con un humor seco.")
    if con_busqueda_web:
        herramienta = "la búsqueda web" if es_claude else "buscar_web (y leer_web para ver una página)"
        texto += f"\n- Para preguntas de actualidad (tiempo, noticias, resultados) usa {herramienta}."
    else:
        texto += ("\n- No puedes navegar por internet: para cosas de actualidad, abre una búsqueda de Google "
                  "con buscar_en_google y dilo.")
    if con_chrome and es_claude:
        texto += TEXTO_CHROME_CLAUDE.format(normas_web=NORMAS_WEB)
    elif con_chrome:
        que = ("un Chrome propio de Jarvis (el usuario ya ha iniciado sesión en las webs que usa; si alguna pide "
               "iniciar sesión, dile que lo haga una vez en esa ventana y quedará guardado)" if chrome_propio
               else "el Chrome real del usuario, con sus sesiones ya iniciadas (Moodle, Gmail...)")
        texto += TEXTO_NAVEGADOR_OTRAS.format(que_chrome=que, normas_web=NORMAS_WEB)
    if por_grupos is None:
        por_grupos = not es_claude  # las IAs con clave reciben las herramientas por grupos (usar_herramientas)
    if por_grupos and (con_chrome or con_pc or con_busqueda_web):
        texto += ("\n\nHERRAMIENTAS: si no tienes a mano las que necesitas (navegador, pc, archivos, internet), "
                  "actívalas con usar_herramientas y sigue. Para charlar o explicar algo no hacen falta.")
    if con_pc:
        control = TEXTO_CONTROL_PC.replace("{leer_archivos}", LEER_ARCHIVOS_CLAUDE if es_claude else LEER_ARCHIVOS_OTRAS)
        for clave, valor in SEGUN_SISTEMA[plataforma.SISTEMA].items():
            control = control.replace("{" + clave + "}", valor)
        texto += control
    for aviso in avisos:
        texto += "\n- " + aviso
    return texto


def _hora() -> str:
    return datetime.datetime.now().strftime("%A %d/%m/%Y %H:%M")


class Cerebro:
    """Base: guarda la conversación unos minutos y ejecuta las acciones."""

    def __init__(self, config: dict):
        self.config = config
        self.ultimo_uso = 0.0
        self.ultimo_intercambio: tuple[str, str] | None = None  # (lo que dijiste, lo que contestó)

    def tiene_conversacion(self) -> bool:
        """¿Hay un chat abierto y reciente?"""
        reciente = time.time() - self.ultimo_uso < self.config.get("minutos_memoria", 10) * 60
        return self.ultimo_intercambio is not None and reciente

    def nuevo_chat(self) -> bool:
        """Cierra el chat actual: lo siguiente empieza de cero. Devuelve si había algo que cerrar."""
        habia = self.ultimo_intercambio is not None
        self.ultimo_intercambio = None
        self.reiniciar()
        return habia

    def reiniciar(self) -> None:
        raise NotImplementedError

    def _lo_ultimo(self) -> str:
        if not self.ultimo_intercambio:
            return ""
        return f"Usuario: {self.ultimo_intercambio[0][-600:]}\nJarvis: {self.ultimo_intercambio[1][:600]}"

    def mismo_tema(self, texto: str) -> bool:
        """¿Esto sigue con lo de antes o es otro tema? Con reglas, sin gastar una llamada a la IA."""
        if not self.tiene_conversacion():
            return False
        import rapido

        return rapido.sigue_el_tema(self.ultimo_intercambio, texto)

    def clasificar_tema(self, pregunta: str) -> bool:
        raise NotImplementedError

    def cancelar(self) -> bool:
        """Para lo que esté haciendo (si se puede). Devuelve si había algo en marcha."""
        return False

    def cerrar(self) -> None:
        """Al salir de Jarvis o cambiar de motor: apaga lo que haya arrancado."""

    def preguntar(self, texto: str) -> dict:
        raise NotImplementedError

    def pensar(self, texto_usuario: str) -> str:
        if not self.tiene_conversacion():
            self.nuevo_chat()  # tras un rato sin hablar, chat nuevo
        salida = self.preguntar(texto_usuario)
        self.ultimo_uso = time.time()
        errores = acciones.ejecutar(salida.get("acciones", []))
        respuesta = str(salida.get("respuesta", "")).strip() or "Hecho."
        if errores:
            respuesta = "Ha habido un problema: " + " ".join(errores)
        self.ultimo_intercambio = (texto_usuario, respuesta)
        return respuesta


# ---------- Cuánto gasta cada orden (para comparar) ----------

ARCHIVO_USO = DATOS / "uso_ia.csv"
ULTIMO_GASTO: dict | None = None
_COLUMNAS_USO = ["fecha", "motor", "modelo", "esfuerzo", "pasos", "segundos", "tokens_leidos", "de_cache",
                 "tokens_escritos", "coste_api_usd", "orden"]


def apuntar_uso(motor: str, modelo: str, esfuerzo: str, orden: str, datos: dict) -> dict | None:
    """Apunta en uso_ia.csv lo que ha gastado una orden (lo que dice Claude Code al terminar)."""
    global ULTIMO_GASTO
    u = datos.get("usage") or {}
    if not u:
        return None
    cache = int(u.get("cache_read_input_tokens") or 0)
    fila = {"fecha": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "motor": motor, "modelo": modelo,
            "esfuerzo": esfuerzo, "pasos": datos.get("num_turns") or "",
            "segundos": round((datos.get("duration_ms") or 0) / 1000),
            "tokens_leidos": int(u.get("input_tokens") or 0) + int(u.get("cache_creation_input_tokens") or 0) + cache,
            "de_cache": cache, "tokens_escritos": int(u.get("output_tokens") or 0),
            "coste_api_usd": round(float(datos.get("total_cost_usd") or 0), 4),
            "orden": " ".join(orden.split())[:100]}
    ULTIMO_GASTO = fila
    try:
        import csv

        nuevo = not ARCHIVO_USO.exists()
        with ARCHIVO_USO.open("a", newline="", encoding="utf-8-sig") as f:
            escritor = csv.DictWriter(f, fieldnames=_COLUMNAS_USO, delimiter=";")
            if nuevo:
                escritor.writeheader()
            escritor.writerow(fila)
    except OSError as e:
        print(f"(No se ha podido apuntar el gasto: {e})")
    return fila


def gasto_dicho(fila: dict | None, ca: bool = False) -> str:
    if not fila:
        return ("Encara no he fet cap tasca amb Claude des que m'has encès." if ca else
                "Todavía no he hecho ninguna tarea con Claude desde que me encendiste.")
    leidos, escritos = fila["tokens_leidos"], fila["tokens_escritos"]
    cache = round(100 * fila["de_cache"] / leidos) if leidos else 0
    miles = lambda n: f"{n:,}".replace(",", ".")  # 107.420, como se escribe en español y en catalán
    if ingles.ACTIVO:
        pasos = f" in {fila['pasos']} steps" if fila["pasos"] else ""
        return (f"The last task{pasos} used {fila['tokens_leidos']:,} tokens read ({cache}% from cache) and "
                f"{escritos:,} written, with {fila['modelo']}.")
    if ca:
        pasos = f" en {fila['pasos']} passos" if fila["pasos"] else ""
        return (f"L'última tasca{pasos} va gastar {miles(leidos)} tokens llegits (el {cache} % de memòria cau) i "
                f"{miles(escritos)} d'escrits, amb {fila['modelo']}.")
    pasos = f" en {fila['pasos']} pasos" if fila["pasos"] else ""
    return (f"La última tarea{pasos} gastó {miles(leidos)} tokens leídos (el {cache} % de caché) y "
            f"{miles(escritos)} escritos, con {fila['modelo']}.")


_OPCIONES_DE_RECORTE = ("strict-mcp-config", "safe-mode", "disable-slash-commands", "--settings", "no-chrome")


class _OpcionRechazada(Exception):
    pass


class CerebroClaudeCode(Cerebro):
    """Claude con tu plan Pro, a través de Claude Code (sin API de pago)."""

    CHAT_MAXIMO = 60_000  # tokens que relee de media en cada paso: si el chat pasa de esto, el siguiente es nuevo

    def __init__(self, config: dict):
        super().__init__(config)
        self.ejecutable = plataforma.buscar_claude()
        if not self.ejecutable:
            raise ErrorCerebro("No tienes Claude Code instalado. " + COMO_INSTALAR["claude"])
        if not _sesion_iniciada(self.ejecutable):
            raise ErrorCerebro(SIN_SESION)
        self.chrome = config.get("usar_chrome", True)
        self.modelo = config["modelos"].get("claude_code") or "opus"
        self.esfuerzo = config.get("esfuerzo", "high")
        if self.esfuerzo not in ESFUERZOS:
            self.esfuerzo = "high"
        self.control_pc = config.get("control_pc", True)
        self.archivo_sistema = DATOS / ".jarvis_sistema.txt"
        self.archivo_ligero = DATOS / ".jarvis_sistema_ligero.txt"
        self.sesion: str | None = None
        self.proceso: subprocess.Popen | None = None
        self.cancelado = False
        self.para_seguir = ""  # al empezar otro chat porque este pesaba demasiado: lo último, para no perder el hilo
        self.sin_recortes = False  # si este Claude Code no acepta las opciones para gastar menos

    def reiniciar(self) -> None:
        self.sesion = None
        self.para_seguir = ""

    def cancelar(self) -> bool:
        proceso = self.proceso
        if proceso is None:
            return False
        self.cancelado = True
        _matar_con_hijos(proceso.pid)
        return True

    def _recortes(self, ligero: bool = False) -> list[str]:
        return [] if self.sin_recortes else recortes_claude(self.ejecutable, ligero)

    def _ejecutar(self, orden: list[str], entrada: str, tiempo: int = 900) -> dict:
        try:
            return self._ejecutar_una_vez(orden, entrada, tiempo)
        except _OpcionRechazada as e:
            # Algún Claude Code (p. ej. con MCP de empresa) no acepta alguna de las opciones para gastar menos:
            # se repite sin ellas y no se vuelven a poner
            print(f"(Claude Code no acepta las opciones para gastar menos: {e}; sigo sin ellas)")
            self.sin_recortes = True
            todas = set(recortes_claude(self.ejecutable, True))
            limpia, saltar = [], False
            for a in orden:
                if saltar:
                    saltar = False
                    continue
                if a in todas and a.startswith("--"):
                    saltar = a == "--settings"
                    continue
                limpia.append(a)
            return self._ejecutar_una_vez(limpia, entrada, tiempo)

    def _ejecutar_una_vez(self, orden: list[str], entrada: str, tiempo: int = 900) -> dict:
        self.cancelado = False
        self.proceso = subprocess.Popen(orden, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, text=True, encoding="utf-8",
                                        cwd=DATOS, creationflags=acciones.SIN_VENTANA,
                                        env={**plataforma.entorno(), **ENTORNO_CLAUDE})
        final: dict = {}

        def al_leer(linea: str) -> None:
            # Con «stream-json» llega un mensaje por línea; con «json», solo el resultado final
            try:
                evento = json.loads(linea)
            except json.JSONDecodeError:
                return
            if evento.get("type") == "result":
                final.update(evento)
            elif evento.get("type") == "assistant":
                for parte in (evento.get("message") or {}).get("content") or []:
                    if parte.get("type") == "tool_use" and parte.get("name") != "StructuredOutput":
                        _avisar_herramienta(parte.get("name", ""))

        try:
            salida, errores, caducado = _comunicar(self.proceso, entrada, tiempo, al_leer)
        finally:
            self.proceso = None
        if caducado:
            raise ErrorCerebro("Claude ha tardado demasiado y lo he parado.")
        if self.cancelado:
            self.cancelado = False
            raise Cancelado("Vale, paro.")
        datos = final
        if "--resume" in orden and (not datos or datos.get("is_error")) \
                and _NO_HAY_SESION.search(f"{errores}\n{datos.get('result')}\n{datos.get('errors')}"):
            raise _SesionPerdida()
        if not datos:
            print(f"(Salida de claude: {(salida + errores).strip()[-500:]})")
            if not self.sin_recortes and any(o in errores for o in _OPCIONES_DE_RECORTE):
                raise _OpcionRechazada(errores.strip()[-200:])
            raise ErrorCerebro("Claude Code ha dado un error. Mira el registro para más detalles.")
        if datos.get("is_error") or not datos.get("structured_output"):
            print(f"(Error de claude: {datos.get('api_error_status')} {datos.get('result') or datos.get('subtype')})")
            raise _error(_explicar_error_claude(datos))
        return datos

    def clasificar_tema(self, pregunta: str) -> bool:
        # Haiku, rápido y sin herramientas: solo decide si es el mismo tema
        datos = self._ejecutar([self.ejecutable, "-p", "--output-format", "json",
                                "--json-schema", json.dumps(ESQUEMA_TEMA), "--model", "haiku",
                                "--effort", "low", "--tools", "", "--no-session-persistence", *self._recortes(True)],
                               pregunta, tiempo=60)
        return datos["structured_output"]["mismo_tema"]

    def preguntar(self, texto: str) -> dict:
        # Se reescribe en cada orden: así incluye lo último que le has pedido que recuerde
        self.archivo_sistema.write_text(instrucciones(self.config, self.chrome, True, self.control_pc), encoding="utf-8")
        if self.chrome and _es_de_chrome(texto):
            acciones.asegurar_chrome()
            acciones.traer_chrome_delante()  # que se vea a Chrome trabajando
        orden = [
            self.ejecutable, "-p",
            "--output-format", "stream-json", "--verbose",  # mensaje a mensaje: se sabe cuándo usa herramientas
            "--json-schema", json.dumps(ESQUEMA, ensure_ascii=False),
            "--system-prompt-file", str(self.archivo_sistema),
            "--model", self.modelo,
            "--effort", self.esfuerzo,
            *self._recortes(),
        ]
        # Con control del PC, también las herramientas de Claude Code para leer y buscar archivos
        # (texto, PDF, imágenes) dentro de la carpeta del usuario: mucho más rápido que abrirlos en pantalla.
        integradas = "WebSearch,Read,Glob,Grep" if self.control_pc else "WebSearch"
        orden += ["--tools", integradas, "--allowedTools", integradas]
        # Nunca los archivos con claves o contraseñas (claves.json de Jarvis, .ssh, .env…): ver secretos.py
        orden += ["--disallowedTools", *secretos.reglas_claude()]
        if self.chrome:
            orden += ["--chrome", "--allowedTools", "mcp__claude-in-chrome"]
        if self.control_pc:
            orden += ["--mcp-config", json.dumps(config_escritorio()), "--allowedTools", "mcp__escritorio",
                      "--add-dir", os.path.expanduser("~")]
        if self.sesion:
            orden += ["--resume", self.sesion]
        else:
            # Chat nuevo: con nombre, para encontrarlo luego con «claude --resume»
            titulo = texto.strip()[:50] + ("…" if len(texto.strip()) > 50 else "")
            orden += ["--name", f"Jarvis: {titulo}"]
            if self.para_seguir:
                texto = f"[Lo último que se ha hablado:\n{self.para_seguir}]\n\n{texto}"
                self.para_seguir = ""
        try:
            datos = self._ejecutar(orden, f"[Fecha y hora del PC: {_hora()}]\n{texto}")
        except _SesionPerdida:
            print("(Ese chat ya no existe: empiezo otro)")
            self.sesion, self.para_seguir = None, self._lo_ultimo()
            return self.preguntar(texto)
        self.sesion = datos.get("session_id") or self.sesion
        fila = apuntar_uso("claude_code", self.modelo, self.esfuerzo, texto, datos)
        salida = datos["structured_output"]
        if fila and fila["tokens_leidos"] / max(1, int(fila["pasos"] or 1)) > self.CHAT_MAXIMO:
            # Cada paso relee todo el chat: si ya es muy largo (páginas, capturas…), lo siguiente va en uno nuevo
            # con solo lo último. Así una tarea larga no hace que todas las siguientes gasten muchísimo
            print(f"(Chat muy largo: {fila['tokens_leidos'] // max(1, int(fila['pasos'] or 1))} tokens por paso; "
                  "lo siguiente, en uno nuevo)")
            self.sesion = None
            self.para_seguir = f"Usuario: {texto[-600:]}\nJarvis: {str(salida.get('respuesta', ''))[:600]}"
        return salida

    def preguntar_ligero(self, texto: str, modelo: str, esfuerzo: str, con_busqueda: bool = False,
                         antes: str = "") -> dict:
        """Para charlar, preguntas y acciones sencillas (abrir algo, el volumen, recordar…): sin Chrome, sin
        herramientas del PC y sin chat guardado. Así cada pregunta relee unos pocos miles de tokens en vez de
        decenas de miles (solo las herramientas de Chrome ya son unos 12.000). Lo hablado va dentro del texto."""
        sistema = instrucciones(self.config, False, con_busqueda, False, avisos=[AVISO_LIGERO])
        self.archivo_ligero.write_text(sistema, encoding="utf-8")
        integradas = "WebSearch" if con_busqueda else ""
        orden = [self.ejecutable, "-p", "--output-format", "stream-json", "--verbose",
                 "--json-schema", json.dumps(ESQUEMA_LIGERO, ensure_ascii=False),
                 "--system-prompt-file", str(self.archivo_ligero),
                 "--model", modelo, "--effort", esfuerzo,
                 "--tools", integradas, *(["--allowedTools", integradas] if integradas else []),
                 "--no-session-persistence", *self._recortes(True)]
        pedir = f"[Fecha y hora del PC: {_hora()}]\n" + (f"[Lo último que se ha hablado:\n{antes}]\n\n" if antes else "")
        datos = self._ejecutar(orden, pedir + texto, tiempo=180)
        apuntar_uso("claude_code", modelo, esfuerzo, texto, datos)
        return datos["structured_output"]


def _estricto(esquema):
    """Los esquemas de respuesta de OpenAI piden todos los campos obligatorios y sin campos extra."""
    if isinstance(esquema, list):
        return [_estricto(e) for e in esquema]
    if not isinstance(esquema, dict):
        return esquema
    nuevo = {k: _estricto(v) for k, v in esquema.items()}
    if nuevo.get("type") == "object" and "properties" in nuevo:
        nuevo["required"] = list(nuevo["properties"])
        nuevo["additionalProperties"] = False
    return nuevo


def _toml(valor) -> str:
    """Un valor para «codex -c clave=valor» (TOML en una línea)."""
    if isinstance(valor, dict):
        return "{" + ", ".join(f"{json.dumps(k)} = {_toml(v)}" for k, v in valor.items()) + "}"
    if isinstance(valor, list):
        return "[" + ", ".join(_toml(v) for v in valor) + "]"
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, (int, float)):
        return str(valor)
    return json.dumps(str(valor), ensure_ascii=False)  # las comillas y barras de JSON valen en TOML


def _buscar_codex() -> list[str] | None:
    """Cómo arrancar Codex CLI. Si es el de npm, se llama a node directamente: el .cmd de Windows
    estropea las comillas de los argumentos."""
    ruta = shutil.which("codex")
    candidatos = []
    if ruta and Path(ruta).suffix.lower() in (".cmd", ".bat", ".ps1", ""):
        candidatos.append(Path(ruta).parent / "node_modules" / "@openai" / "codex" / "bin" / "codex.js")
    if os.environ.get("APPDATA"):
        candidatos.append(Path(os.environ["APPDATA"]) / "npm" / "node_modules" / "@openai" / "codex" / "bin" / "codex.js")
    node = shutil.which("node")
    for script in candidatos:
        if node and script.exists():
            return [node, str(script)]
    if ruta and Path(ruta).suffix.lower() not in (".cmd", ".bat", ".ps1"):
        return [ruta]  # el ejecutable nativo (instalador de OpenAI) o Linux/Mac
    for exe in (Path.home() / ".codex" / "bin" / "codex.exe", Path.home() / ".local" / "bin" / "codex.exe"):
        if exe.exists():
            return [str(exe)]
    return [ruta] if ruta else None


# Cómo arreglarlo, según el sistema (en Windows lo hace el instalador; en Mac y Linux, un botón de los ajustes)
COMO_INSTALAR = {
    "claude": ("Abre instalar.bat y elige Claude, o elige otra IA en los ajustes." if plataforma.ES_WINDOWS else
               "Ve a Ajustes → «Programas que usa Jarvis» → Instalar Claude Code, o elige otra IA."),
    "codex": ("Abre instalar.bat y elige ChatGPT con tu plan, o elige otra IA en los ajustes." if plataforma.ES_WINDOWS
              else "Ve a Ajustes → «Programas que usa Jarvis» → Instalar Codex (necesita Node.js), o elige otra IA."),
}

SIN_SESION_CODEX = ("No has iniciado sesión en ChatGPT. " + (
    "Vuelve a abrir instalar.bat y elige ChatGPT con tu plan para iniciarla, o elige otra IA en los ajustes."
    if plataforma.ES_WINDOWS else "Ve a Ajustes → «Programas que usa Jarvis» → Instalar Codex: al acabar te "
    "pide iniciar sesión."))

# El esfuerzo de Jarvis -> el de Codex (model_reasoning_effort)
ESFUERZO_CODEX = {"low": "low", "medium": "medium", "high": "high", "xhigh": "xhigh", "max": "xhigh"}


class CerebroCodex(Cerebro):
    """ChatGPT con tu plan (Plus, Pro, Business, Edu, Enterprise), a través de Codex CLI.

    Como Claude Code: cada orden es un «codex exec» que gasta de tu suscripción. Usa las mismas herramientas
    que las otras IAs (navegador con Playwright, pantalla/ratón/teclado/archivos y leer webs).
    """

    def __init__(self, config: dict, claves: dict | None = None):
        super().__init__(config)
        self.orden_base = _buscar_codex()
        if not self.orden_base:
            raise ErrorCerebro("No tienes Codex instalado (lo que usa Jarvis para hablar con ChatGPT). "
                               + COMO_INSTALAR["codex"])
        if not self._sesion_iniciada():
            raise ErrorCerebro(SIN_SESION_CODEX)
        self.claves = claves or {}
        self.modelo = config["modelos"].get("codex") or ""
        self.esfuerzo = ESFUERZO_CODEX.get(config.get("esfuerzo", "high"), "high")
        from herramientas import servidores

        self.servidores, self.avisos = servidores(config, self.claves)
        carpeta = DATOS / ".codex_jarvis"
        carpeta.mkdir(exist_ok=True)
        self.archivo_esquema = carpeta / "esquema.json"
        self.archivo_esquema.write_text(json.dumps(_estricto(ESQUEMA), ensure_ascii=False), encoding="utf-8")
        self.archivo_esquema_tema = carpeta / "esquema_tema.json"
        self.archivo_esquema_tema.write_text(json.dumps(_estricto(ESQUEMA_TEMA)), encoding="utf-8")
        self.carpeta = carpeta
        self.sesion: str | None = None
        self.proceso: subprocess.Popen | None = None
        self.cancelado = False

    def _sistema(self) -> str:
        return instrucciones(
            self.config, con_chrome="navegador" in self.servidores, con_busqueda_web=True,
            con_pc="pc" in self.servidores, es_claude=False, chrome_propio=not self.claves.get("playwright"),
            avisos=self.avisos, por_grupos=False)

    def _sesion_iniciada(self) -> bool:
        """«codex login status» termina bien solo si hay sesión. Si no se puede saber, se da por buena."""
        try:
            r = subprocess.run([*self.orden_base, "login", "status"], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30, creationflags=acciones.SIN_VENTANA,
                               env=plataforma.entorno())
        except Exception:
            return True
        texto = (r.stdout + r.stderr).lower()
        if "not logged in" in texto:
            return False
        return r.returncode == 0 or not texto

    def reiniciar(self) -> None:
        self.sesion = None

    def cancelar(self) -> bool:
        proceso = self.proceso
        if proceso is None:
            return False
        self.cancelado = True
        _matar_con_hijos(proceso.pid)
        return True

    def _opciones(self, esfuerzo: str, con_herramientas: bool) -> list[str]:
        # Las instrucciones de Jarvis van como mensaje de «developer»; nunca pregunta nada (no hay nadie en la terminal)
        opciones = ["--json", "--skip-git-repo-check", "-c", f"model_reasoning_effort={_toml(esfuerzo)}",
                    "-c", 'approval_policy="never"']
        if self.modelo:
            opciones += ["-m", self.modelo]
        if con_herramientas:
            opciones += ["-c", f"developer_instructions={_toml(self._sistema())}"]
            for nombre, s in self.servidores.items():
                datos = {"command": s["command"], "args": s.get("args", [])}
                if s.get("env"):
                    datos["env"] = s["env"]
                datos["startup_timeout_sec"] = 60  # la primera vez npx descarga Playwright
                datos["tool_timeout_sec"] = 300   # esperar a que el usuario confirme algo
                opciones += ["-c", f"mcp_servers.{nombre}={_toml(datos)}"]
        else:
            opciones += ["-c", "mcp_servers={}"]
        return opciones

    def _ejecutar(self, argumentos: list[str], tiempo: int = 900) -> tuple[dict, str | None]:
        """Lanza «codex exec …» y devuelve (lo que ha contestado en JSON, id de la conversación).
        El mensaje va como último argumento (sin nada por la entrada: Codex lo añadiría al mensaje)."""
        self.cancelado = False
        entorno = {**plataforma.entorno(), "NO_COLOR": "1"}
        self.proceso = subprocess.Popen([*self.orden_base, "exec", *argumentos], stdin=subprocess.DEVNULL,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                        encoding="utf-8", errors="replace", cwd=self.carpeta, env=entorno,
                                        creationflags=acciones.SIN_VENTANA)
        def al_leer(linea: str) -> None:
            try:
                evento = json.loads(linea)
            except json.JSONDecodeError:
                return
            item = evento.get("item") or {}
            if evento.get("type") == "item.started" and item.get("type") in ("command_execution", "mcp_tool_call",
                                                                              "web_search"):
                _avisar_herramienta(item.get("tool") or item.get("type"))

        try:
            salida, errores, caducado = _comunicar(self.proceso, None, tiempo, al_leer)
        finally:
            self.proceso = None
        if caducado:
            raise ErrorCerebro("ChatGPT ha tardado demasiado y lo he parado.")
        if self.cancelado:
            self.cancelado = False
            raise Cancelado("Vale, paro.")
        sesion, mensaje, fallo = None, None, None
        for linea in salida.splitlines():
            try:
                evento = json.loads(linea)
            except json.JSONDecodeError:
                continue
            tipo = evento.get("type")
            if tipo == "thread.started":
                sesion = evento.get("thread_id") or sesion
            elif tipo == "item.completed" and (evento.get("item") or {}).get("type") == "agent_message":
                mensaje = evento["item"].get("text") or mensaje
            elif tipo == "turn.failed":
                fallo = (evento.get("error") or {}).get("message") or "turn.failed"
            elif tipo == "error":
                fallo = evento.get("message") or fallo
        if mensaje is None:
            detalle = fallo or (errores or salida).strip()[-500:]
            if "resume" in argumentos and _NO_HAY_SESION.search(f"{fallo}\n{errores}"):
                raise _SesionPerdida()
            print(f"(Error de codex: {detalle})")
            raise _error(_explicar_error_codex(detalle))
        return _leer_json(mensaje), sesion

    def clasificar_tema(self, pregunta: str) -> bool:
        datos, _ = self._ejecutar([*self._opciones("low", False), "--ephemeral", "--sandbox", "read-only",
                                   "--output-schema", str(self.archivo_esquema_tema), pregunta], tiempo=90)
        return bool(datos.get("mismo_tema", True))

    def preguntar(self, texto: str) -> dict:
        if "navegador" in self.servidores and _es_de_chrome(texto):
            acciones.traer_chrome_delante()
        # Solo lectura: los cambios en archivos van por las herramientas de Jarvis, que piden permiso si hace falta
        opciones = [*self._opciones(self.esfuerzo, True), "--sandbox", "read-only",
                    "--output-schema", str(self.archivo_esquema)]
        entrada = f"[Fecha y hora del PC: {_hora()}]\n{texto}"
        if self.sesion:  # sigue la misma conversación
            try:
                datos, sesion = self._ejecutar([*opciones, "resume", self.sesion, entrada])
            except _SesionPerdida:
                print("(Ese chat ya no existe: empiezo otro)")
                self.sesion, antes = None, self._lo_ultimo()
                return self.preguntar(f"[Lo último que se ha hablado:\n{antes}]\n\n{texto}" if antes else texto)
        else:
            datos, sesion = self._ejecutar([*opciones, entrada])
        self.sesion = sesion or self.sesion
        return datos


def _explicar_error_codex(texto: str) -> str:
    texto = (texto or "").lower()
    if any(p in texto for p in ("not logged in", "log in", "login again", "401", "unauthorized", "token expired")):
        return SIN_SESION_CODEX
    if any(p in texto for p in ("usage limit", "rate limit", "429", "quota", "limit")):
        return ("Has llegado al límite de uso de tu plan de ChatGPT por ahora. Se renueva en unas horas; "
                "mientras, puedes bajar el esfuerzo o cambiar a otra IA en los ajustes.")
    if "reasoning" in texto and any(p in texto for p in ("unsupported", "invalid", "not supported")):
        return "Ese nivel de esfuerzo no lo admite tu modelo de ChatGPT. Bájalo en los ajustes."
    if "model" in texto and any(p in texto for p in ("not supported", "not found", "does not exist")):
        return "Tu plan de ChatGPT no incluye ese modelo. En los ajustes, deja el modelo en Automático."
    if any(p in texto for p in ("500", "502", "503", "overloaded", "server error")):
        return "ChatGPT está saturado ahora mismo. Prueba otra vez en un momento."
    return "ChatGPT no ha podido responder. Mira jarvis.log para más detalles."


SIN_SESION = ("No has iniciado sesión en Claude. " + (
    "Vuelve a abrir instalar.bat y elige Claude para iniciarla, " if plataforma.ES_WINDOWS else
    "Ve a Ajustes → «Programas que usa Jarvis» → Instalar Claude Code: al acabar te pide iniciar sesión. Si no, ") +
              "o elige otra IA en los ajustes.")


def _explicar_error_claude(datos: dict) -> str:
    """Convierte el error de Claude Code en algo que se entienda (y diga qué hacer)."""
    codigo = datos.get("api_error_status")
    texto = str(datos.get("result") or "").lower()
    if codigo == 401 or "not logged in" in texto or "/login" in texto or "invalid api key" in texto:
        return SIN_SESION
    if codigo == 403 or any(p in texto for p in ("subscription", "pro or max", "upgrade", "not available")):
        return ("Tu cuenta de Claude no incluye Claude Code: hace falta el plan Pro o Max. "
                "Elige otra IA en los ajustes (Gemini tiene uso gratis).")
    if codigo == 429 or "limit" in texto:
        return ("Has llegado al límite de uso de tu plan de Claude por ahora. Se renueva en unas horas; "
                "mientras, puedes cambiar a Sonnet o a otra IA en los ajustes.")
    if codigo and codigo >= 500 or "overloaded" in texto:
        return "Claude está saturado ahora mismo. Prueba otra vez en un momento."
    return "Claude no ha podido responder. Mira jarvis.log para más detalles."


def _matar_con_hijos(pid: int) -> None:
    """Cierra Claude Code y lo que haya abierto él (herramientas del PC, etc.)."""
    try:
        import psutil
    except ImportError:  # sin psutil, al menos el proceso principal
        try:
            os.kill(pid, 9 if os.name != "nt" else signal.SIGTERM)
        except OSError:
            pass
        return
    try:
        padre = psutil.Process(pid)
        for hijo in padre.children(recursive=True):
            hijo.kill()
        padre.kill()
    except psutil.NoSuchProcess:
        pass


def _sesion_iniciada(ejecutable: str) -> bool:
    """Pregunta a Claude Code si hay sesión. Si no se puede saber, se da por buena (ya avisará al usarlo)."""
    try:
        r = subprocess.run([ejecutable, "auth", "status", "--json"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=20, creationflags=acciones.SIN_VENTANA,
                           env=plataforma.entorno())
        return bool(json.loads(r.stdout).get("loggedIn", True))
    except Exception:
        return True


_OPCIONES: dict[str, set[str]] = {}


def opciones_claude(ejecutable: str) -> set[str]:
    """Las opciones que entiende este Claude Code (las versiones antiguas no tienen todas). Se mira una vez."""
    if ejecutable not in _OPCIONES:
        try:
            r = subprocess.run([ejecutable, "--help"], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=30, creationflags=acciones.SIN_VENTANA)
            _OPCIONES[ejecutable] = set(re.findall(r"(?<![\w-])--[a-z][a-z0-9-]+", r.stdout + r.stderr))
        except Exception as e:
            print(f"(No he podido ver las opciones de Claude Code: {e!r})")
            return set()
    return _OPCIONES[ejecutable]


# Que Claude Code no cargue lo que Jarvis no usa: los conectores de claude.ai (cada uno trae decenas de herramientas
# que se releen en cada paso), las skills, los plugins y los comandos. Los MCP que Jarvis pasa (escritorio) y Claude in
# Chrome siguen funcionando con --strict-mcp-config.
AJUSTES_JARVIS = {"disableClaudeAiConnectors": True, "disableBundledSkills": True}
ENTORNO_CLAUDE = {"ENABLE_CLAUDEAI_MCP_SERVERS": "false"}


def recortes_claude(ejecutable: str, ligero: bool = False) -> list[str]:
    """Las opciones para gastar menos que entiende este Claude Code."""
    hay = opciones_claude(ejecutable)
    orden = []
    if "--strict-mcp-config" in hay:
        orden.append("--strict-mcp-config")
    if "--disable-slash-commands" in hay:
        orden.append("--disable-slash-commands")
    if "--settings" in hay:
        orden += ["--settings", json.dumps(AJUSTES_JARVIS)]
    if ligero:
        if "--safe-mode" in hay:
            orden.append("--safe-mode")  # sin CLAUDE.md, plugins, hooks ni MCP: solo la pregunta
        if "--no-chrome" in hay:
            orden.append("--no-chrome")  # aunque lo tengas activado por defecto en Claude Code
    return orden


def config_escritorio() -> dict:
    """Las herramientas de ratón, teclado y pantalla (escritorio_mcp.py), con el Python de Jarvis sin ventana."""
    orden = plataforma.orden_python("escritorio_mcp")
    return {"mcpServers": {"escritorio": {"command": orden[0], "args": orden[1:]}}}


def _leer_json(texto: str) -> dict:
    """Saca el objeto JSON de la respuesta aunque el modelo añada texto alrededor."""
    # Los modelos que «piensan» (Qwen3, DeepSeek-R1…) ponen antes su razonamiento: fuera
    texto = re.sub(r"<think>.*?</think>", "", texto or "", flags=re.S).strip()
    inicio, fin = texto.find("{"), texto.rfind("}")
    for trozo in (texto, texto[inicio:fin + 1] if 0 <= inicio < fin else ""):
        try:
            datos = json.loads(trozo)
        except json.JSONDecodeError:
            continue
        if isinstance(datos, dict):
            return datos
        if isinstance(datos, str):
            texto = datos
    # Si no ha devuelto JSON, al menos se dice lo que ha contestado
    return {"respuesta": texto[:400] or "No te he entendido.", "acciones": []}


def _cliente(motor: str, clave: str | None):
    from openai import OpenAI

    datos = MOTORES[motor]
    if motor == "ollama":
        clave = "ollama"  # Ollama no usa clave, pero el cliente necesita una
    if not clave:
        raise ErrorCerebro(f"Falta la clave de {datos['nombre']}. Ponla en los ajustes.")
    # Los planes gratis tienen límite por minuto: se reintenta esperando lo que diga el servicio
    reintentos = 4 if motor in ("groq", "gemini") else 1
    return OpenAI(api_key=clave, base_url=datos.get("url"), timeout=120, max_retries=reintentos)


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
        if motor in ("groq", "gemini"):
            return SinCupo(f"Has gastado el uso gratis de {nombre.split(' (')[0]} por ahora; se renueva cada día. "
                           "Mientras, puedes elegir otra IA gratis en los ajustes.")
        return SinCupo(f"{nombre} dice que has llegado al límite de uso o que no te queda saldo.")
    if isinstance(e, openai.APIStatusError):
        return ErrorCerebro(f"{nombre} ha dado un error ({e.status_code}).")
    return ErrorCerebro(f"Error con {nombre}.")


class CerebroCompatible(Cerebro):
    """ChatGPT, Gemini u Ollama (todos hablan el mismo idioma que la API de OpenAI).

    Con herramientas (si el modelo las admite): navegador, pantalla, ratón, teclado, archivos y búsqueda web.
    """

    MAX_PASOS = 30

    def __init__(self, config: dict, motor: str, clave: str | None, claves: dict | None = None,
                 con_herramientas: bool = True):
        super().__init__(config)
        self.motor = motor
        self.cliente = _cliente(motor, clave)
        self.modelo = config["modelos"].get(motor) or ""
        if not self.modelo:
            self.modelo = modelo_recomendado(motor, listar_modelos(motor, clave))
            if not self.modelo:
                raise ErrorCerebro(f"No encuentro ningún modelo en {MOTORES[motor]['nombre']}. Elige uno en los ajustes.")
        self.claves = claves or {}
        self.historial: list[dict] = []
        self.usar_formato_json = True
        self.ve_imagenes = True
        self.cancelado = False
        self.trabajando = False
        self.herramientas = None
        self.grupos_activos: set[str] = set()  # herramientas que ya usa en este chat
        if not con_herramientas:
            return
        try:
            from herramientas import Herramientas

            self.herramientas = Herramientas(config, self.claves)  # arrancan en segundo plano
        except Exception as e:
            print(f"(Sin herramientas: {e!r})")

    def _sistema_con_herramientas(self) -> dict:
        h = self.herramientas
        nombres = {e["function"]["name"] for e in h.esquemas}
        return {"role": "system", "content": instrucciones(
            self.config, con_chrome="browser_navigate" in nombres, con_busqueda_web="buscar_web" in nombres,
            con_pc="clic" in nombres, es_claude=False, chrome_propio=not self.claves.get("playwright"),
            avisos=h.avisos)}

    def reiniciar(self) -> None:
        self.historial = []
        self.grupos_activos = set()

    def clasificar_tema(self, pregunta: str) -> bool:
        r = self.cliente.chat.completions.create(model=self.modelo, messages=[{"role": "user", "content": pregunta}])
        return bool(_leer_json(r.choices[0].message.content or "").get("mismo_tema", True))

    def cancelar(self) -> bool:
        if not self.trabajando:
            return False
        self.cancelado = True
        if self.herramientas:
            self.herramientas.cancelar()
        return True

    def cerrar(self) -> None:
        if self.herramientas:
            self.herramientas.cerrar()

    def preguntar(self, texto: str) -> dict:
        self.historial.append({"role": "user", "content": f"[Fecha y hora del PC: {_hora()}]\n{texto}"})
        self.cancelado, self.trabajando = False, True
        try:
            contenido = None
            if self.herramientas:
                self.herramientas.esperar_listas()
                if self.herramientas.esquemas:
                    from herramientas import grupos_por_palabras

                    self.grupos_activos |= grupos_por_palabras(texto) & self.herramientas.grupos()
                    contenido = self._con_herramientas()
            if contenido is None:
                contenido = self._sin_herramientas()
            if self.cancelado:
                raise Cancelado("Vale, paro.")
        except ErrorCerebro:
            self.historial.pop()
            raise
        except Exception as e:
            self.historial.pop()
            raise _traducir_error(self.motor, e)
        finally:
            self.trabajando = False
        self.historial.append({"role": "assistant", "content": contenido})
        return _leer_json(contenido)

    def _sin_herramientas(self) -> str:
        import openai

        sistema = {"role": "system", "content": instrucciones(self.config, False, False, es_claude=False)}
        mensajes = [sistema] + self.historial[-20:]
        try:
            extra = {"response_format": {"type": "json_object"}} if self.usar_formato_json else {}
            r = self.cliente.chat.completions.create(model=self.modelo, messages=mensajes, **extra)
        except openai.BadRequestError as e:
            if not self.usar_formato_json or "key" in _texto_error(e):
                raise
            # Algunos modelos no aceptan el modo JSON: se repite sin él
            self.usar_formato_json = False
            r = self.cliente.chat.completions.create(model=self.modelo, messages=mensajes)
        return r.choices[0].message.content or ""

    def _con_herramientas(self) -> str | None:
        """La IA pide herramientas, Jarvis las ejecuta y le devuelve el resultado, hasta que contesta.
        Devuelve None si el modelo no admite herramientas (entonces se usa el modo simple)."""
        import openai

        trabajo = [self._sistema_con_herramientas()] + self.historial[-20:]
        fallos_llamada = 0
        for _ in range(self.MAX_PASOS):
            if self.cancelado:
                raise Cancelado("Vale, paro.")
            try:
                r = self.cliente.chat.completions.create(
                    model=self.modelo, messages=self._compactar(trabajo),
                    tools=self.herramientas.esquemas_de(self.grupos_activos, sin_imagenes=not self.ve_imagenes))
            except openai.BadRequestError as e:
                error = _texto_error(e)
                if "tool_use_failed" in error or "failed to call a function" in error:
                    fallos_llamada += 1  # el modelo ha escrito mal la llamada: se le deja intentarlo otra vez
                    if fallos_llamada <= 2:
                        continue
                    raise
                if (any(p in error for p in ("not support", "unsupported", "no support"))
                        and ("tool" in error or "function" in error)):
                    print(f"(El modelo {self.modelo} no admite herramientas: se usa el modo simple)")
                    self.herramientas.cerrar()
                    self.herramientas = None
                    return None
                if self.ve_imagenes and any(isinstance(m.get("content"), list) for m in trabajo):
                    self.ve_imagenes = False  # seguramente no ve imágenes: se le explica con texto y se repite
                    print(f"(El modelo {self.modelo} no acepta imágenes: se sigue solo con texto)")
                    continue
                raise
            if self.cancelado:
                raise Cancelado("Vale, paro.")
            mensaje = r.choices[0].message
            if not mensaje.tool_calls:
                return mensaje.content or ""
            trabajo.append({"role": "assistant", "content": mensaje.content or "", "tool_calls": [
                {"id": t.id, "type": "function", "function": {"name": t.function.name, "arguments": t.function.arguments}}
                for t in mensaje.tool_calls]})
            imagenes = []
            for llamada in mensaje.tool_calls:
                try:
                    argumentos = json.loads(llamada.function.arguments or "{}") or {}
                except json.JSONDecodeError:
                    argumentos = {}
                print(f"  · {llamada.function.name} {json.dumps(argumentos, ensure_ascii=False)[:150]}")
                if llamada.function.name != "usar_herramientas":
                    _avisar_herramienta(llamada.function.name)
                if llamada.function.name == "usar_herramientas":
                    pedidos = set(argumentos.get("grupos") or []) & self.herramientas.grupos()
                    self.grupos_activos |= pedidos
                    resultado, fotos = f"Activadas: {', '.join(sorted(pedidos)) or 'ninguna'}. Ya puedes usarlas.", []
                else:
                    self.grupos_activos.add(self.herramientas.grupo.get(llamada.function.name, "pc"))
                    resultado, fotos = self.herramientas.llamar(llamada.function.name, argumentos)
                if fotos:
                    resultado = (resultado + "\n" if resultado else "") + "(Captura en el mensaje siguiente.)"
                trabajo.append({"role": "tool", "tool_call_id": llamada.id, "content": resultado or "Hecho."})
                imagenes += fotos
            if imagenes:
                tipo, datos = imagenes[-1]
                trabajo.append({"role": "user", "content": [
                    {"type": "text", "text": "[Captura que ha devuelto la herramienta]"},
                    {"type": "image_url", "image_url": {"url": f"data:{tipo};base64,{datos}"}}]})
        return '{"respuesta": "Lo dejo aquí: me está costando demasiados pasos. ¿Lo intento de otra forma?", "acciones": []}'

    def _compactar(self, trabajo: list[dict]) -> list[dict]:
        """Para gastar menos: solo la última captura y los dos últimos resultados largos van enteros."""
        ultimas_herramientas = [i for i, m in enumerate(trabajo) if m["role"] == "tool"][-2:]
        ultima_imagen = max((i for i, m in enumerate(trabajo) if isinstance(m.get("content"), list)), default=-1)
        salida = []
        for i, m in enumerate(trabajo):
            if isinstance(m.get("content"), list):  # mensaje con captura
                if i != ultima_imagen or not self.ve_imagenes:
                    texto = ("(Captura antigua quitada para ahorrar.)" if self.ve_imagenes else
                             "(Este modelo no puede ver imágenes: usa elementos o browser_snapshot, que dan texto.)")
                    m = {"role": "user", "content": texto}
            elif m["role"] == "tool" and i not in ultimas_herramientas and len(m["content"]) > 600:
                m = {**m, "content": m["content"][:600] + "\n…(recortado para ahorrar)"}
            salida.append(m)
        return salida


def listar_modelos(motor: str, clave: str | None) -> list[str]:
    """Pregunta al servicio qué modelos hay (así no hace falta saberse los nombres)."""
    if motor == "claude_code":
        return MODELOS_CLAUDE
    if motor == "codex":
        return []  # Automático: el que tu plan tenga por defecto
    try:
        ids = [m.id.removeprefix("models/") for m in _cliente(motor, clave).models.list()]
    except ErrorCerebro:
        raise
    except Exception as e:
        raise _traducir_error(motor, e)
    descartar = ("embed", "audio", "realtime", "tts", "transcribe", "whisper", "image", "dall-e",
                 "moderation", "search", "imagen", "veo", "live", "babbage", "davinci", "sora", "codex",
                 "guard", "orpheus", "playai", "compound", "safeguard")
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
    if motor == "codex":
        return ""
    preferidos = {"openai": ["mini"], "gemini": ["flash"], "ollama": [],
                  # en Groq, los que mejor usan herramientas (navegador, PC)
                  "groq": ["gpt-oss-120b", "kimi-k2", "llama-4-maverick", "llama-3.3-70b", "qwen3"]}[motor]
    estables = [m for m in modelos if not any(x in m for x in ("preview", "exp", "lite"))] or modelos
    for palabra in preferidos:
        for m in estables:  # ya vienen ordenados de más nuevo a más viejo
            if palabra in m:
                return m
    return estables[0]


def crear(config: dict, claves: dict) -> Cerebro:
    """La IA principal, con el enrutador delante si está activado (ver enrutador.py)."""
    import enrutador

    return enrutador.envolver(config, claves, crear_principal(config, claves))


def crear_principal(config: dict, claves: dict, motor: str | None = None) -> Cerebro:
    motor = motor or config.get("motor", "claude_code")
    if motor == "claude_code":
        return CerebroClaudeCode(config)
    if motor == "codex":
        return CerebroCodex(config, claves)
    if motor in MOTORES:
        return CerebroCompatible(config, motor, claves.get(motor), claves)
    raise ErrorCerebro(f"Motor desconocido: {motor}")
