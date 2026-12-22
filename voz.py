"""Hablar en voz alta y escuchar el micrófono (reconocimiento de voz de Google).

Voces: la de Jarvis en tu PC (Chatterbox, ilimitada; ver voz_local.py), ElevenLabs (con clave), Microsoft
(las voces neuronales de Edge, gratis) o la del sistema (sin internet: Windows, macOS o espeak en Linux). Si una falla, se usa la siguiente.
Opcional: detectar «Jarvis» dentro del PC (openWakeWord y un modelo propio), sin enviar nada a internet hasta oírlo.
"""

import hashlib
import http.client
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import diccionario
import plataforma
from plataforma import BASE, DATOS

# Voces de Microsoft que se ofrecen en los ajustes (nombre interno: lo que ve el usuario)
VOCES_MICROSOFT = {
    "es-ES-AlvaroNeural": "Álvaro: España, grave y serena (recomendada)",
    "es-ES-ElviraNeural": "Elvira: España",
    "es-MX-JorgeNeural": "Jorge: México",
    "es-MX-DaliaNeural": "Dalia: México",
    "ca-ES-EnricNeural": "Enric: català",
    "ca-ES-JoanaNeural": "Joana: català",
    "en-US-AndrewMultilingualNeural": "Andrew: habla español con acento inglés",
    "en-GB-RyanNeural": "Ryan: inglés británico (para hablarle en inglés)",
}
VOZ_POR_DEFECTO = "es-ES-AlvaroNeural"
VOZ_CATALAN = "ca-ES-EnricNeural"  # la que habla cuando contesta en catalán
VOZ_INGLES = "en-GB-RyanNeural"  # la que habla si Jarvis va en inglés: un mayordomo británico
# La voz de Jarvis en ElevenLabs: original, diseñada para el proyecto (mayordomo británico que habla español).
VOZ_JARVIS = "C51tWZh76Y1ePMWRNhHm"
# Su «receta»: con la misma descripción, frase y semilla, ElevenLabs genera la misma voz en cualquier cuenta.
# Así, si tu cuenta no la tiene, Jarvis la crea en ella (una vez) con tu clave.
RECETA_JARVIS = {
    "voice_description": "A calm, refined middle-aged British man speaking Spanish with a light English accent. "
                         "Deep, smooth and warm voice, crisp diction, polite and unflappable butler tone, "
                         "with a hint of dry wit. Studio quality.",
    "text": "Buenos días, señor. Todos los sistemas funcionan con normalidad y su agenda de hoy ya está preparada. "
            "¿Desea que abra el correo o prefiere que le ponga algo de música?",
    "model_id": "eleven_ttv_v3",
    "seed": 20261210,
    "guidance_scale": 5,
    "loudness": 0.5,
    "should_enhance": False,
}
MUESTRA_JARVIS = 0  # de las 3 muestras que salen con esa receta, la elegida
MODELO_ELEVENLABS = "eleven_flash_v2_5"  # el más rápido y el que menos cupo gasta

# La voz de Jarvis en tu PC (Chatterbox): copia la voz de esta muestra, que se crea una vez con ElevenLabs
PYTHON_LOCAL = BASE / ".voz_local" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
MUESTRA_LOCAL = DATOS / "muestra_voz_jarvis.mp3"
# Qué hacer si falta algo: en Windows, el instalador; en Mac y Linux viene todo dentro de la app
REINSTALAR = "vuelve a ejecutar instalar.bat" if plataforma.ES_WINDOWS else "vuelve a instalar Jarvis"
FRASE_MUESTRA = ("Buenas tardes, señor. He revisado su correo y su agenda: tiene dos reuniones esta tarde y un "
                 "mensaje urgente de su profesor. Si lo desea, puedo leérselo ahora mismo o recordárselo más tarde.")
IDIOMAS_LOCAL = ("es", "en")  # los que habla la voz de Jarvis del PC (el catalán no: se usa Microsoft)
FRASE_PRUEBA = "Buenos días. Todos los sistemas funcionan con normalidad. ¿En qué puedo ayudarle?"

CARPETA_AUDIO = Path(tempfile.gettempdir()) / "jarvis-voz"
avisar = lambda texto: None  # noqa: E731  (lo pone la app: enseña un aviso en la ventana)
_avisado: set[str] = set()
_descanso: dict[str, float] = {}  # voz -> hasta cuándo no se vuelve a intentar (tras un fallo)
_parecidas: dict[str, str] = {}  # voz que no está en tu cuenta -> la más parecida que sí está


class ErrorVoz(Exception):
    """No se ha podido hablar con esa voz (sin internet, sin cupo, clave mala…).
    duradero: no se arregla solo en un rato (clave, plan, voz): no se reintenta en cada frase.
    resto: si ya había dicho parte, lo que faltaba por decir (la siguiente voz dice solo eso)."""

    def __init__(self, mensaje: str = "", duradero: bool = False, resto: str = ""):
        super().__init__(mensaje)
        self.duradero, self.resto = duradero, resto


class Saltar(ErrorVoz):
    """Se pasa a la siguiente voz sin avisar: no es un fallo."""


class SinClave(Saltar):
    """No hay clave de ElevenLabs: se habla con Microsoft sin avisar (es lo normal si no tienes cuenta)."""


class Cargando(Saltar):
    """La voz del PC aún se está cargando (tarda unos segundos al encender Jarvis)."""


class VozNoEncontrada(ErrorVoz):
    """La voz no está en tu cuenta de ElevenLabs."""


def preparar_hilo() -> None:
    """La voz de Windows (SAPI) necesita esto en cada hilo que la use."""
    if os.name == "nt":
        try:
            import comtypes
            comtypes.CoInitialize()
        except Exception:
            pass


def hablar_en_catalan(texto: str, config: dict) -> bool:
    """¿Esta frase va en catalán? Si Jarvis habla los dos idiomas, se mira la frase; si solo catalán, siempre."""
    import idioma

    lengua = config.get("idioma", "es-ES")
    return lengua == "ca-ES" or (lengua == "es-ca" and idioma.es_catalan(texto))


_turno = threading.RLock()  # una frase cada vez: «Un momento» y la respuesta no se pisan
_callar = threading.Event()  # le han interrumpido: se corta lo que está diciendo
diciendo = ""  # lo que está diciendo ahora (para no confundir su propia voz, por los altavoces, con la tuya)
_motor_windows = None  # la voz de Windows que está sonando (para poder cortarla)


def callar() -> None:
    """Corta en seco lo que está diciendo (le han interrumpido)."""
    _callar.set()
    motor = _motor_windows
    if motor is not None:
        try:
            motor.stop()
        except Exception:
            pass


def callado() -> bool:
    return _callar.is_set()


def decir(texto: str, config: dict | None = None, claves: dict | None = None, catalan: bool | None = None) -> None:
    global diciendo
    with _turno:
        _callar.clear()
        diciendo = texto
        try:
            _decir(texto, config, claves, catalan)
        finally:
            diciendo = ""


def _decir(texto: str, config: dict | None, claves: dict | None, catalan: bool | None) -> None:
    """Dice el texto con la voz elegida; si falla, con la siguiente (ElevenLabs -> Microsoft -> Windows).
    catalan: si la frase va en catalán (None: se mira la frase). En catalán habla la voz catalana de Microsoft,
    porque la voz de Jarvis del PC no sabe catalán."""
    config, claves = config or {}, claves or {}
    motor = config.get("voz_motor", "microsoft")
    cadena = {"local": ["local", "microsoft", "windows"], "elevenlabs": ["elevenlabs", "microsoft", "windows"],
              "windows": ["windows"]}.get(motor, ["microsoft", "windows"])
    if catalan is None:
        catalan = hablar_en_catalan(texto, config)
    if catalan and motor != "windows":
        voz_ca = config.get("voz_microsoft", "") if config.get("voz_microsoft", "").startswith("ca-") else \
            config.get("voz_catalan") or VOZ_CATALAN
        config = {**config, "voz_microsoft": voz_ca, "idioma": "ca-ES"}
        cadena = ["microsoft", "windows"]
    elif str(config.get("idioma", "")).startswith("en") and not config.get("voz_microsoft", "").startswith("en-"):
        config = {**config, "voz_microsoft": config.get("voz_ingles") or VOZ_INGLES}  # en inglés, voz inglesa
    elif not catalan and config.get("idioma") == "es-ca" and config.get("voz_microsoft", "").startswith("ca-"):
        config = {**config, "voz_microsoft": VOZ_POR_DEFECTO}  # en castellano, con voz castellana
    for m in cadena:
        if _callar.is_set():
            return
        if m != "windows" and time.time() < _descanso.get(m, 0):
            continue  # falló hace poco: ni se intenta, para no hacer esperar en cada frase
        try:
            decir_con(m, texto, config, claves, espera=0.5)
            return
        except Cargando as e:
            if "cargando" not in _avisado:  # que se sepa por qué, al encender, suena otra voz
                _avisado.add("cargando")
                avisar(f"{e} Mientras, hablo con otra voz.")
            continue
        except Saltar:
            continue
        except ErrorVoz as e:
            print(f"(Voz {m}: {e})")
            texto = e.resto or texto  # si ya había dicho una parte, la siguiente voz sigue desde ahí
            _descanso[m] = time.time() + (1800 if e.duradero or "cupo" in str(e) else 120)
            if m not in _avisado and m != "windows":
                _avisado.add(m)  # se avisa una vez por sesión, no en cada frase
                avisar(f"{e} Mientras, hablo con otra voz.")


def decir_con(motor: str, texto: str, config: dict, claves: dict, espera: float = 300) -> None:
    """Dice el texto con esa voz exactamente, o lanza ErrorVoz (para «Probar voz»).
    espera: cuánto esperar a que la voz del PC termine de cargarse."""
    if not texto.strip():
        return
    if motor == "local":
        _decir_local(texto, config, claves, espera)
        return
    if motor == "windows":
        _decir_windows(texto, config.get("velocidad_voz", 185), config.get("idioma", "es-ES"))
        return
    if motor == "elevenlabs":
        clave, voz = claves.get("elevenlabs"), config.get("voz_elevenlabs") or VOZ_JARVIS
        if not clave:
            raise SinClave("Falta la clave de ElevenLabs.")
        datos = {"motor": motor, "voz": voz, "modelo": MODELO_ELEVENLABS, "idioma": config.get("idioma", "")}

        def generar(trozo: str, ruta: Path, antes: str = "", despues: str = "") -> None:
            _elevenlabs_o_parecida(trozo, voz, clave, config.get("idioma", "es-ES"), ruta, antes=antes, despues=despues)
    else:
        voz = config.get("voz_microsoft") or VOZ_POR_DEFECTO
        tono = "-8Hz" if config.get("voz_grave") else "+0Hz"
        datos = {"motor": motor, "voz": voz, "tono": tono}

        def generar(trozo: str, ruta: Path, antes: str = "", despues: str = "") -> None:
            _microsoft(trozo, voz, tono, ruta)
    CARPETA_AUDIO.mkdir(exist_ok=True)
    trozos = _trozos(texto) if len(texto) > 60 else [texto]
    if len(trozos) == 1:
        # Las frases cortas («¿Sí?», «Hasta luego.») se guardan: la segunda vez suenan al instante
        clave_audio = hashlib.sha1(json.dumps([datos, texto], sort_keys=True).encode()).hexdigest()
        ruta = CARPETA_AUDIO / f"{clave_audio}.mp3"
        guardar = len(texto) <= 60
        if not (guardar and ruta.exists() and ruta.stat().st_size > 0):
            generar(texto, ruta)
        if _callar.is_set():  # le han interrumpido mientras se preparaba el audio
            return
        try:
            _reproducir(ruta)
        finally:
            if not guardar:
                ruta.unlink(missing_ok=True)
        return
    _decir_por_frases(trozos, generar)


def _decir_por_frases(trozos: list[str], generar) -> None:
    """Las respuestas largas, frase a frase: empieza a hablar en cuanto tiene la primera y prepara la siguiente
    mientras dice esta (antes esperaba a tener el audio de toda la respuesta: varios segundos callado)."""
    cola: queue.Queue = queue.Queue(maxsize=2)
    base = f"{os.getpid()}-{threading.get_ident()}-{time.time_ns()}"

    def producir() -> None:
        for n, trozo in enumerate(trozos):
            if _callar.is_set():
                break
            ruta = CARPETA_AUDIO / f"frase-{base}-{n}.mp3"
            try:
                generar(trozo, ruta, " ".join(trozos[max(0, n - 1):n]), " ".join(trozos[n + 1:n + 2]))
            except Exception as e:
                ruta.unlink(missing_ok=True)
                cola.put((n, None, e))
                return
            cola.put((n, ruta, None))
        cola.put(None)

    threading.Thread(target=producir, daemon=True).start()
    while True:
        elemento = cola.get()
        if elemento is None:
            return
        n, ruta, error = elemento
        if error is not None:
            if not isinstance(error, ErrorVoz):
                error = ErrorVoz(f"No he podido preparar la voz ({error!r}).")
            error.resto = " ".join(trozos[n:])  # lo que ya ha dicho no se repite
            raise error
        try:
            if not _callar.is_set():
                _reproducir(ruta)
        except ErrorVoz as e:
            e.resto = " ".join(trozos[n:])  # la siguiente voz sigue desde aquí
            threading.Thread(target=_vaciar, args=(cola,), daemon=True).start()
            raise
        finally:
            ruta.unlink(missing_ok=True)


def _vaciar(cola: queue.Queue) -> None:
    """Ya no se va a decir lo que queda: se deja acabar a quien lo prepara y se borran los audios."""
    while True:
        elemento = cola.get()
        if elemento is None:
            return
        for x in elemento if isinstance(elemento, tuple) else (elemento,):
            if isinstance(x, Path):
                x.unlink(missing_ok=True)
        if isinstance(elemento, tuple) and elemento[2] is not None:
            return


def _microsoft(texto: str, voz: str, tono: str, ruta: Path) -> None:
    import asyncio

    try:
        import edge_tts
    except ImportError:
        raise ErrorVoz(f"Falta instalar la voz de Microsoft ({REINSTALAR}).")

    async def generar():
        await edge_tts.Communicate(texto, voz, pitch=tono, connect_timeout=8, receive_timeout=30).save(str(ruta))

    try:
        asyncio.run(generar())
    except Exception as e:
        ruta.unlink(missing_ok=True)
        raise ErrorVoz(f"No he podido usar la voz de Microsoft ({type(e).__name__}); ¿hay internet?")
    if not ruta.exists() or ruta.stat().st_size == 0:
        ruta.unlink(missing_ok=True)
        raise ErrorVoz("La voz de Microsoft no ha devuelto audio.")


def _error_elevenlabs(codigo: int, detalle: str) -> ErrorVoz:
    """Lo que ha dicho ElevenLabs, explicado (antes casi todo salía como «la clave no vale»)."""
    try:
        info = json.loads(detalle).get("detail") or {}
    except ValueError:
        info = {}
    if isinstance(info, str):
        info = {"message": info}
    estado, mensaje = str(info.get("status", "")).lower(), str(info.get("message", "")).strip()
    texto = f"{estado} {mensaje} {detalle}".lower()
    if "unusual_activity" in texto or "unusual activity" in texto:
        return ErrorVoz("ElevenLabs ha bloqueado el plan gratis de tu cuenta por «actividad inusual» (pasa con VPN, "
                        "o con varias cuentas gratis en el mismo PC o red). Sin VPN, o con un plan de pago, vuelve a "
                        "funcionar.", duradero=True)
    if "quota" in texto or "credits" in texto:
        return ErrorVoz("Se ha acabado el cupo de ElevenLabs de este mes.", duradero=True)
    if "missing_permissions" in texto or "permission" in texto:
        return ErrorVoz("Tu clave de ElevenLabs no tiene permiso para hablar («Text to Speech»). En ElevenLabs, crea "
                        "otra clave con ese permiso y pégala en Ajustes → Voz de Jarvis.", duradero=True)
    if codigo == 401:
        return ErrorVoz("La clave de ElevenLabs no vale: cámbiala en Ajustes → Voz de Jarvis.", duradero=True)
    if codigo == 402 or "paid_plan" in texto or "payment" in texto or "subscription" in texto:
        return ErrorVoz("Esa voz de ElevenLabs necesita un plan de pago (las voces de la biblioteca no se pueden usar "
                        "gratis desde otras apps). En Ajustes → Voz de Jarvis pulsa «Buscar voces» y elige una tuya.",
                        duradero=True)
    if codigo == 429:
        return ErrorVoz("ElevenLabs está saturado o has hecho demasiadas peticiones seguidas.")
    if codigo == 404 or "voice_not_found" in texto:
        return VozNoEncontrada("Esa voz no está en tu cuenta de ElevenLabs; elige otra en los ajustes.", duradero=True)
    return ErrorVoz(f"ElevenLabs ha dado un error ({codigo}{': ' + mensaje[:120] if mensaje else ''}).")


def _peticion_elevenlabs(url: str, clave: str, datos: dict | None = None) -> bytes:
    cuerpo = json.dumps(datos).encode() if datos is not None else None
    peticion = urllib.request.Request(url, data=cuerpo, headers={"xi-api-key": clave, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(peticion, timeout=30) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        detalle = e.read().decode("utf-8", "replace")
        print(f"(ElevenLabs {e.code}: {detalle[:300]})")
        raise _error_elevenlabs(e.code, detalle)
    except (urllib.error.URLError, TimeoutError) as e:
        raise ErrorVoz(f"No he podido conectar con ElevenLabs ({e}).")


def _elevenlabs(texto: str, voz: str, clave: str, idioma: str, ruta: Path, modelo: str = MODELO_ELEVENLABS,
                antes: str = "", despues: str = "") -> None:
    datos = {"text": texto, "model_id": modelo}
    if antes:  # la frase de antes y la de después: así cada trozo suena seguido y no como frases sueltas
        datos["previous_text"] = antes
    if despues:
        datos["next_text"] = despues
    codigo = idioma[:2].lower()
    if codigo in ("es", "en"):
        datos["language_code"] = codigo  # que una voz inglesa pronuncie bien el español
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{urllib.parse.quote(voz)}?output_format=mp3_44100_128"
    audio = _peticion_elevenlabs(url, clave, datos)
    if not audio:
        raise ErrorVoz("ElevenLabs no ha devuelto audio.")
    ruta.write_bytes(audio)


def crear_voz_jarvis(clave: str) -> str:
    """Crea la voz de Jarvis en tu cuenta de ElevenLabs con su receta y devuelve su id."""
    print("(Creando la voz de Jarvis en tu cuenta de ElevenLabs…)")
    diseno = json.loads(_peticion_elevenlabs("https://api.elevenlabs.io/v1/text-to-voice/design", clave, RECETA_JARVIS))
    muestras = diseno.get("previews") or []
    if len(muestras) <= MUESTRA_JARVIS:
        raise ErrorVoz("ElevenLabs no ha devuelto las muestras de la voz de Jarvis.")
    elegida = muestras[MUESTRA_JARVIS]["generated_voice_id"]
    descartadas = [m["generated_voice_id"] for m in muestras if m["generated_voice_id"] != elegida]
    voz = json.loads(_peticion_elevenlabs("https://api.elevenlabs.io/v1/text-to-voice", clave, {
        "voice_name": "Jarvis",
        "voice_description": "Voz de Jarvis: mayordomo británico que habla español con ligero acento inglés.",
        "generated_voice_id": elegida,
        "labels": {"accent": "british", "gender": "male", "age": "middle_aged"},
        "played_not_selected_voice_ids": descartadas,
    }))
    return voz["voice_id"]


def _sustituta(voz: str, clave: str) -> tuple[str, str]:
    """La voz a usar cuando tu cuenta no tiene esa (id, nombre): tu «Jarvis» si ya la tienes; si no, se crea; si no
    se puede (sin huecos de voz, sin cupo…), la más parecida de tu cuenta."""
    voces, recomendada = voces_elevenlabs(clave)
    nombres = {v["id"]: v["nombre"] for v in voces}
    if voz == VOZ_JARVIS:
        propia = next((v["id"] for v in voces if v["nombre"].strip().lower() == "jarvis"), "")
        if propia:
            return propia, "Jarvis"
        try:
            return crear_voz_jarvis(clave), "Jarvis"
        except (ErrorVoz, KeyError, ValueError) as e:
            print(f"(No he podido crear la voz de Jarvis en tu cuenta: {e})")
    return recomendada, nombres.get(recomendada, "")


# Lo pone la app: cuando la voz elegida no está en tu cuenta y se usa otra, se guarda en los ajustes para no volver
# a buscarla (ni crearla) cada vez que se abre Jarvis
al_cambiar_voz_elevenlabs = lambda anterior, nueva, nombre: None  # noqa: E731


def _elevenlabs_o_parecida(texto: str, voz: str, clave: str, idioma: str, ruta: Path,
                           modelo: str = MODELO_ELEVENLABS, antes: str = "", despues: str = "") -> None:
    """Con la voz pedida; si tu cuenta no la tiene, con tu copia de la de Jarvis o con la más parecida."""
    try:
        _elevenlabs(texto, _parecidas.get(voz, voz), clave, idioma, ruta, modelo, antes, despues)
    except VozNoEncontrada:
        if voz in _parecidas:
            raise
        sustituta, nombre = _sustituta(voz, clave)
        if not sustituta or sustituta == voz:
            raise
        _parecidas[voz] = sustituta
        print(f"(La voz {voz} no está en tu cuenta de ElevenLabs; uso {sustituta})")
        try:
            al_cambiar_voz_elevenlabs(voz, sustituta, nombre)
        except Exception as e:
            print(f"(No he podido guardar la voz nueva: {e!r})")
        _elevenlabs(texto, sustituta, clave, idioma, ruta, modelo, antes, despues)


def clave_elevenlabs_mala(clave: str) -> str | None:
    """Antes de guardar una clave nueva: el motivo si ElevenLabs dice que no existe; None si vale o no se sabe
    (sin internet, o una clave válida pero sin permiso para leer la cuenta: esa se guarda igual)."""
    clave = clave.strip()
    if any(c.isspace() for c in clave):
        return "La clave no puede tener espacios: cópiala otra vez entera, sin nada más."
    peticion = urllib.request.Request("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": clave})
    try:
        with urllib.request.urlopen(peticion, timeout=10):
            return None
    except urllib.error.HTTPError as e:
        detalle = e.read().decode("utf-8", "replace")
        if e.code == 401 and "invalid_api_key" in detalle:
            return ("ElevenLabs dice que esa clave no existe. Cópiala otra vez entera desde tu perfil de ElevenLabs "
                    "(«API Keys») y pégala aquí.")
        return None
    except Exception:
        return None


def voces_elevenlabs(clave: str) -> tuple[list[dict], str]:
    """Las voces de tu cuenta de ElevenLabs y la que más se parece a un mayordomo británico."""
    datos = json.loads(_peticion_elevenlabs("https://api.elevenlabs.io/v1/voices", clave))
    voces = []
    for v in datos.get("voices", []):
        etiquetas = v.get("labels") or {}
        detalles = ", ".join(x for x in (etiquetas.get("accent"), etiquetas.get("gender"), etiquetas.get("age"),
                                         etiquetas.get("description")) if x)
        voces.append({"id": v["voice_id"], "nombre": v.get("name", "?"), "detalles": detalles,
                      "_etiquetas": {k: str(x).lower() for k, x in etiquetas.items()}})

    def puntos(v):
        e = v["_etiquetas"]
        texto = " ".join(e.values())
        propia = v["id"] == VOZ_JARVIS or v["nombre"].strip().lower() == "jarvis"  # la de Jarvis gana siempre
        return (propia * 20 + ("british" in e.get("accent", "")) * 4 + (e.get("gender") == "male") * 3
                + sum(p in texto for p in ("calm", "deep", "warm", "sophisticated", "authoritative", "middle")))

    recomendada = max(voces, key=puntos)["id"] if voces else ""
    for v in voces:
        del v["_etiquetas"]
    return voces, recomendada


# ---------- La voz de Jarvis en tu PC (Chatterbox) ----------

NO_HAY_VOZ_LOCAL = ("La voz de Jarvis en tu PC no está instalada: ejecuta instalar.bat y di que sí a instalarla."
                    if plataforma.ES_WINDOWS else "La voz de Jarvis en tu PC, por ahora, solo está en Windows.")


def voz_local_instalada() -> bool:
    return PYTHON_LOCAL.exists()


def crear_muestra_local(config: dict, claves: dict) -> Path:
    """La muestra de la que se copia la voz: si no está, se crea una vez con tu voz «Jarvis» de ElevenLabs."""
    if MUESTRA_LOCAL.exists() and MUESTRA_LOCAL.stat().st_size > 0:
        return MUESTRA_LOCAL
    clave = claves.get("elevenlabs")
    if not clave:
        raise ErrorVoz("Para copiar la voz de Jarvis en tu PC hace falta, solo la primera vez, tu clave de "
                       "ElevenLabs (o el archivo muestra_voz_jarvis.mp3 en la carpeta de Jarvis).")
    temporal = MUESTRA_LOCAL.with_suffix(".tmp")
    try:  # con el modelo de más calidad: es solo una frase y de ella sale la voz para siempre
        _elevenlabs_o_parecida(FRASE_MUESTRA, config.get("voz_elevenlabs") or VOZ_JARVIS, clave, "es-ES", temporal,
                               modelo="eleven_multilingual_v2")
        temporal.replace(MUESTRA_LOCAL)
    finally:
        temporal.unlink(missing_ok=True)
    return MUESTRA_LOCAL


class _ServidorLocal:
    """voz_local.py funcionando por detrás con su propio Python; se carga una vez y se queda listo."""

    def __init__(self):
        self.proceso: subprocess.Popen | None = None
        self.listo = threading.Event()
        self.error = ""
        self.dispositivo = ""
        self.tarjeta = ""
        self.problema = ""
        self.memoria_libre: int | None = None  # MB libres en la tarjeta tras la última frase
        self.memoria_total: int | None = None
        self.arreglando = False  # reinstalando: no se arranca (en Windows, los archivos en uso no se cambian)
        self._arranque = threading.Lock()
        self._peticion = threading.Lock()
        self.esperando = 0  # frases de verdad esperando (las de calentar ceden el paso)
        self.lentitud: list[float] = []  # segundos que tarda por cada segundo de voz, en las últimas frases
        self.avisado_lento = False

    def arrancar(self) -> None:
        with self._arranque:
            if self.proceso and self.proceso.poll() is None:
                return
            self.listo.clear()
            self.error = ""
            CARPETA_AUDIO.mkdir(exist_ok=True)
            registro = open(CARPETA_AUDIO / "voz_local.log", "w", encoding="utf-8")
            self.proceso = subprocess.Popen(
                [str(PYTHON_LOCAL), str(BASE / "voz_local.py")], cwd=str(BASE),
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=registro, text=True, encoding="utf-8",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            threading.Thread(target=self._esperar_listo, args=(self.proceso,), daemon=True).start()

    def _esperar_listo(self, proceso: subprocess.Popen) -> None:
        try:
            r = json.loads(proceso.stdout.readline() or "{}")
        except ValueError:
            r = {}
        if r.get("ok"):
            self.dispositivo, self.tarjeta = r.get("dispositivo", ""), r.get("tarjeta", "")
            self.problema = r.get("problema", "")
            print(f"(Voz de Jarvis en el PC lista: {self.dispositivo} {self.tarjeta} {self.problema})")
            self.listo.set()
            if self.dispositivo == "cpu" and hay_nvidia() and not self.avisado_lento:
                self.avisado_lento = True  # con esto ya se sabe por qué va lenta
                avisar(f"La voz de Jarvis en tu PC va lenta porque usa el procesador y no tu tarjeta NVIDIA "
                       f"({MOTIVO_SIN_TARJETA.get(self.problema, 'no la ve')}). Para arreglarlo: Ajustes → "
                       "Voz de Jarvis → «Arreglar la voz del PC».")
        else:
            self.error = r.get("error") or f"La voz de Jarvis en tu PC no ha arrancado (mira {CARPETA_AUDIO / 'voz_local.log'})."

    def generar(self, texto: str, idioma: str, salida: Path, espera: float) -> None:
        if not voz_local_instalada():
            raise ErrorVoz(NO_HAY_VOZ_LOCAL)
        if self.arreglando:
            raise Saltar("La voz de Jarvis en tu PC se está arreglando.")
        self.arrancar()
        fin = time.time() + espera
        while not self.listo.wait(0.2):
            if self.error:
                raise ErrorVoz(self.error)
            if time.time() > fin or self.proceso.poll() is not None:
                if self.proceso.poll() is not None and not self.error:
                    raise ErrorVoz(f"La voz de Jarvis en tu PC se ha cerrado (mira {CARPETA_AUDIO / 'voz_local.log'}).")
                raise Cargando("La voz de Jarvis en tu PC aún se está cargando.")
        self.esperando += 1
        try:
            self._peticion.acquire()
        finally:
            self.esperando -= 1
        with _Soltar(self._peticion):
            try:
                self.proceso.stdin.write(json.dumps({"texto": texto, "idioma": idioma, "muestra": str(MUESTRA_LOCAL),
                                                     "salida": str(salida)}, ensure_ascii=False) + "\n")
                self.proceso.stdin.flush()
                linea = self.proceso.stdout.readline()
            except OSError:
                linea = ""
        if not linea:
            self.listo.clear()
            raise ErrorVoz(f"La voz de Jarvis en tu PC se ha cerrado (mira {CARPETA_AUDIO / 'voz_local.log'}).")
        r = json.loads(linea)
        if not r.get("ok"):
            raise ErrorVoz(f"La voz de Jarvis en tu PC ha fallado: {r.get('error')}")
        self.memoria_libre, self.memoria_total = r.get("memoria_libre"), r.get("memoria_total")
        self._medir(r.get("segundos", 0), r.get("duracion", 0))

    def _medir(self, segundos: float, duracion: float) -> None:
        """Si tu PC tarda bastante más en generar la voz de lo que dura, se te dice una vez y por qué."""
        if duracion < 1:
            return
        self.lentitud = (self.lentitud + [segundos / duracion])[-5:]
        if self.avisado_lento or len(self.lentitud) < 2:
            return
        lento = sorted(self.lentitud)[len(self.lentitud) // 2]
        if lento < 1.3:
            return
        self.avisado_lento = True
        tarjeta = self.tarjeta or "tu tarjeta NVIDIA"
        if self.dispositivo == "cpu":
            motivo = "porque tu PC no tiene tarjeta gráfica NVIDIA"
        elif self.memoria_libre is not None and self.memoria_libre < 600:
            motivo = (f"porque la memoria de {tarjeta} está llena ({self.memoria_total // 1024 if self.memoria_total else '?'} GB "
                      "entre la IA del PC, Whisper y la voz), y entonces Windows tira de la memoria normal, que es "
                      "mucho más lenta. Para dejarle sitio: usa una IA de internet en vez de la del PC, o en Whisper "
                      "el modelo «Normal»")
        else:
            motivo = (f"aunque usa {tarjeta}: puede que la tengan ocupada a la vez la IA del PC o Whisper, o que la "
                      "tarjeta sea justa para esta voz")
        avisar(f"La voz de Jarvis en tu PC va lenta {motivo}. Tarda unos {lento:.0f} segundos por cada segundo "
               "que habla. Si quieres que conteste al momento, en Ajustes → Voz de Jarvis elige la de ElevenLabs "
               "o la de Microsoft.")

    def estado(self) -> dict:
        """Para Ajustes: si está cargada y con qué (tarjeta o procesador), y si hay que arreglarla."""
        nvidia = hay_nvidia()
        return {"instalada": voz_local_instalada(), "lista": self.listo.is_set(), "error": self.error,
                "dispositivo": self.dispositivo, "tarjeta": self.tarjeta, "nvidia": nvidia,
                "memoria_libre": self.memoria_libre, "memoria_total": self.memoria_total,
                "lentitud": round(sorted(self.lentitud)[len(self.lentitud) // 2], 1) if self.lentitud else None,
                "arreglar": voz_local_instalada() and plataforma.ES_WINDOWS and nvidia and self.dispositivo == "cpu",
                "motivo": MOTIVO_SIN_TARJETA.get(self.problema, "")}

    def arreglar(self, al_acabar) -> None:
        """Vuelve a instalar la voz del PC (instalar.ps1 -Paso voz) en una ventana, con PyTorch para tu
        tarjeta. Al acabar la vuelve a cargar y llama a al_acabar(bien, mensaje)."""
        self.arreglando = True
        self.parar()
        if self.proceso:
            try:
                self.proceso.wait(10)  # en Windows no se pueden cambiar archivos que estén en uso
            except subprocess.TimeoutExpired:
                self.proceso.kill()
        orden = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(BASE / "instalar.ps1"),
                 "-Paso", "voz"]
        instalador = subprocess.Popen(orden, cwd=str(BASE), creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))

        def esperar():
            bien = instalador.wait() == 0
            self.avisado_lento, self.lentitud, self.arreglando = False, [], False
            self.arrancar()
            al_acabar(bien, "Voz del PC reinstalada. Se está cargando de nuevo." if bien else
                      "No he podido arreglar la voz del PC: mira lo que dice la ventana del instalador.")

        threading.Thread(target=esperar, daemon=True).start()

    def parar(self) -> None:
        if self.proceso and self.proceso.poll() is None:
            self.proceso.terminate()


class _Soltar:
    """Suelta al salir un cerrojo que ya se ha cogido antes."""

    def __init__(self, cerrojo):
        self.cerrojo = cerrojo

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.cerrojo.release()


MOTIVO_SIN_TARJETA = {
    "sin_soporte": "se instaló sin soporte para tarjetas gráficas",
    "no_la_ve": "no la encuentra: puede que haga falta actualizar el driver de NVIDIA",
    "incompatible": "tu tarjeta es más nueva que la versión instalada",
}


def hay_nvidia() -> bool:
    """Si el PC tiene tarjeta NVIDIA (con su driver), aunque la voz no la esté usando."""
    if shutil.which("nvidia-smi"):
        return True
    return plataforma.ES_WINDOWS and (Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "nvidia-smi.exe").exists()


servidor_local = _ServidorLocal()
# Lo que más dice Jarvis: se prepara al encender, para que suene al momento (y no tarde en un PC sin gráfica)
FRASES_HECHAS = {"es": ["¿Sí?", "Hasta luego.", "Un momento, señor.", "Comprobando.", "Enseguida, señor.",
                        "Consultando.", "Lo miro, señor.", "Un instante."],
                 "en": ["Yes?", "See you later.", "One moment, sir.", "Checking.", "Right away, sir.",
                        "Looking into it.", "On it, sir.", "Just a moment."]}


def _ruta_local(texto: str, idioma: str) -> Path:
    marca = MUESTRA_LOCAL.stat().st_mtime  # si cambia la muestra, no se reutilizan audios viejos
    return CARPETA_AUDIO / f"local-{hashlib.sha1(json.dumps([texto, idioma, marca]).encode()).hexdigest()}.wav"


def _calentar_local(idioma: str) -> None:
    """Genera por detrás las frases hechas que falten, cediendo el paso a lo que Jarvis tenga que decir."""
    if not servidor_local.listo.wait(600):
        return
    for frase in FRASES_HECHAS.get(idioma, []):
        try:
            ruta = _ruta_local(frase, idioma)
            if ruta.exists() and ruta.stat().st_size > 0:
                continue
            while servidor_local.esperando:
                time.sleep(0.5)
            temporal = ruta.with_suffix(".tmp.wav")
            servidor_local.generar(frase, idioma, temporal, 5)
            temporal.replace(ruta)
        except Exception as e:
            print(f"(Voz del PC: no he podido preparar «{frase}»: {e})")
            return


def preparar_voz_local(config: dict, claves: dict) -> None:
    """Al encender Jarvis: carga la voz del PC por detrás (y crea la muestra si falta) para que esté lista."""
    if config.get("voz_motor") != "local" or not voz_local_instalada():
        return
    try:
        crear_muestra_local(config, claves)
    except ErrorVoz as e:
        print(f"(Voz del PC: {e})")
        return
    servidor_local.arrancar()
    idioma = config.get("idioma", "es-ES")[:2].lower()
    threading.Thread(target=_calentar_local, args=(idioma,), daemon=True).start()


def _trozos(texto: str, largo: int = 220) -> list[str]:
    """Parte el texto en frases (el modelo no puede con textos muy largos de una vez). La primera va sola,
    para empezar a hablar cuanto antes; las demás se juntan hasta «largo» caracteres."""
    frases = [f.strip() for f in re.split(r"(?<=[.!?…;:])\s+|\n+", texto) if f.strip()]
    partes: list[str] = []
    for f in frases:
        while len(f) > largo:  # una frase larguísima sin puntos: se corta por la última coma o espacio
            corte = max(f.rfind(", ", 0, largo), f.rfind(" ", 0, largo))
            corte = corte if corte > 0 else largo
            partes.append(f[:corte + 1].strip())
            f = f[corte + 1:].strip()
        if len(partes) > 1 and len(partes[-1]) + len(f) < largo:
            partes[-1] += " " + f
        elif f:
            partes.append(f)
    if partes and len(partes[0]) > PRIMERO:  # la primera, si es larga, se corta por una coma: empieza antes
        comas = [m.end() for m in re.finditer(r",\s", partes[0]) if 20 <= m.end() <= PRIMERO]
        if comas:
            partes[:1] = [partes[0][:comas[-1]].strip(), partes[0][comas[-1]:].strip()]
    return partes


PRIMERO = 90  # largo máximo del primer trozo (lo que tarda en empezar a hablar)


def _decir_local(texto: str, config: dict, claves: dict, espera: float) -> None:
    idioma = config.get("idioma", "es-ES")[:2].lower()
    if idioma not in IDIOMAS_LOCAL:
        raise Saltar("La voz del PC no habla este idioma.")
    if not voz_local_instalada():
        raise ErrorVoz(NO_HAY_VOZ_LOCAL)
    crear_muestra_local(config, claves)
    trozos = _trozos(texto)
    CARPETA_AUDIO.mkdir(exist_ok=True)
    guardar = len(trozos) == 1 and len(texto) <= 60  # las frases cortas se guardan, como con las otras voces

    base = f"{os.getpid()}-{threading.get_ident()}-{time.time_ns()}"

    def ruta_de(t: str, n: int) -> Path:
        # Las que no se guardan, con nombre propio: dos frases iguales no se pisan el audio
        return _ruta_local(t, idioma) if guardar else CARPETA_AUDIO / f"frase-{base}-{n}.wav"

    # Mientras suena una frase se genera la siguiente
    cola: queue.Queue = queue.Queue()

    def producir():
        try:
            for n, t in enumerate(trozos):
                if _callar.is_set():
                    break
                ruta = ruta_de(t, n)
                if not (guardar and ruta.exists() and ruta.stat().st_size > 0):
                    servidor_local.generar(t, idioma, ruta, espera)
                cola.put(ruta)
        except Exception as e:
            cola.put(e)
        finally:
            cola.put(None)

    threading.Thread(target=producir, daemon=True).start()
    dichos = 0
    while (cosa := cola.get()) is not None:
        if isinstance(cosa, Exception):
            if dichos == 0:
                raise cosa if isinstance(cosa, ErrorVoz) else ErrorVoz(f"La voz de Jarvis en tu PC ha fallado: {cosa}")
            print(f"(Voz del PC: {cosa}; sigo con Microsoft)")  # a medias: el resto, con otra voz
            try:
                decir_con("microsoft", " ".join(trozos[dichos:]), config, claves)
            except ErrorVoz:
                pass
            return
        if _callar.is_set():  # interrumpido: el resto ya no se dice
            if not guardar:
                cosa.unlink(missing_ok=True)
            continue
        try:
            _reproducir(cosa)
        except ErrorVoz as e:
            e.resto = " ".join(trozos[dichos:])
            threading.Thread(target=_vaciar, args=(cola,), daemon=True).start()
            raise
        finally:
            if not guardar:
                cosa.unlink(missing_ok=True)
        dichos += 1


_bloqueo_audio = threading.Lock()

# La ventana lo pone para que la bola se mueva al ritmo de la voz: al_sonar(niveles, paso)
al_sonar = None
PASO_ENVOLVENTE = 0.05  # un nivel cada 50 ms


def envolvente(ruta: Path, paso: float = PASO_ENVOLVENTE) -> list[float] | None:
    """Lo fuerte que suena la voz cada `paso` segundos (de 0 a 1), o None si no se puede leer el audio."""
    try:
        import miniaudio
        d = miniaudio.decode_file(str(ruta), output_format=miniaudio.SampleFormat.SIGNED16, nchannels=1,
                                  sample_rate=8000)
    except Exception:
        return None
    muestras, trozo = d.samples, max(1, int(8000 * paso))
    picos = [max(max(muestras[i:i + trozo]), -min(muestras[i:i + trozo]))
             for i in range(0, len(muestras), trozo)]
    if not picos:
        return None
    techo = sorted(picos)[int(len(picos) * 0.95)] or 1  # sin que un golpe suelto lo aplaste todo
    return [round(min(1.0, p / techo), 2) for p in picos]


def _avisar_sonido(ruta: Path) -> None:
    if al_sonar is None:
        return
    try:
        al_sonar(envolvente(ruta), PASO_ENVOLVENTE)
    except Exception:
        pass  # la animación nunca puede romper la voz


def _reproducir(ruta: Path) -> None:
    """Reproduce el mp3 o wav y espera a que acabe (Windows: sin librerías, con el reproductor del sistema)."""
    if os.name != "nt":
        with _bloqueo_audio:  # una frase detrás de otra, nunca dos a la vez
            try:
                _avisar_sonido(ruta)
                plataforma.reproducir(ruta, parar=_callar.is_set)
            except Exception as e:
                raise ErrorVoz(f"No he podido reproducir el audio: {e}")
        return
    import ctypes

    mci = ctypes.windll.winmm.mciSendStringW
    alias = f"jarvisvoz{threading.get_ident()}"

    def orden(texto: str) -> None:
        codigo = mci(texto, None, 0, 0)
        if codigo:
            error = ctypes.create_unicode_buffer(256)
            ctypes.windll.winmm.mciGetErrorStringW(codigo, error, 256)
            raise ErrorVoz(f"No he podido reproducir el audio: {error.value}")

    with _bloqueo_audio:  # una frase detrás de otra, nunca dos a la vez
        tipo = "waveaudio" if ruta.suffix == ".wav" else "mpegvideo"
        orden(f'open "{ruta}" type {tipo} alias {alias}')
        try:
            _avisar_sonido(ruta)
            orden(f"play {alias}")
            modo = ctypes.create_unicode_buffer(32)
            while not _callar.is_set():  # suena hasta que acaba o le interrumpen
                mci(f"status {alias} mode", modo, 32, 0)
                if modo.value != "playing":
                    break
                time.sleep(0.05)
        finally:
            mci(f"close {alias}", None, 0, 0)


VOCES_SISTEMA = {"es": ("spanish", "español", "es-es", "es_es", "helena", "laura", "sabina", "pablo", "monica",
                        "mónica", "jorge", "paulina"),
                 "ca": ("catalan", "català", "ca-es", "ca_es", "herena", "montserrat"),
                 "en": ("english", "en-gb", "en_gb", "en-us", "en_us", "hazel", "george", "daniel", "david", "zira",
                        "samantha")}


def _decir_windows(texto: str, velocidad: int = 185, idioma: str = "es-ES") -> None:
    global _motor_windows
    lengua = "es" if idioma == "es-ca" else idioma[:2].lower()
    preparar_hilo()  # cada hilo que habla (recordatorios, el móvil…) lo necesita
    try:
        import pyttsx3

        # En Windows pyttsx3 a veces se cuelga si se reutiliza el motor: se crea uno por frase.
        motor = pyttsx3.init()
        nombres = [(voz.id, f"{voz.name} {voz.id}".lower()) for voz in motor.getProperty("voices")]
        for l in ([lengua, "es"] if lengua == "ca" else [lengua]):  # sin voz catalana, la castellana
            elegida = next((i for i, nombre in nombres if any(k in nombre for k in VOCES_SISTEMA.get(l, ()))), None)
            if elegida:
                motor.setProperty("voice", elegida)
                break
        motor.setProperty("rate", velocidad)
        _motor_windows = motor
        if _callar.is_set():
            return
        motor.say(texto)
        motor.runAndWait()
        motor.stop()
    except Exception as e:
        print(f"(No se pudo usar la voz: {e})")
    finally:
        _motor_windows = None


class DetectorJarvis:
    """Oye «Jarvis» con modelos pequeños que funcionan en el PC, sin internet (openWakeWord):
    - «hey_jarvis», el oficial de openWakeWord: «Hey Jarvis» pronunciado en inglés;
    - «jarvis_es», entrenado para Jarvis (ver modelos/LEEME.md): «Jarvis» a secas y dicho en castellano («járvis»,
      con la j de jamón), en catalán o en inglés. Los de otros proyectos solo entienden la pronunciación inglesa."""

    MUESTRAS = 1280  # trozos de 80 ms a 16 kHz, lo que espera el modelo
    FRECUENCIA = 16000
    PROPIO = BASE / "modelos" / "jarvis_es.onnx"
    # Según Ajustes → «Cómo de fácil reacciona a Jarvis»: (umbral, veces seguidas). Cada modelo da cada 80 ms de
    # 0 a 1 lo seguro que está. Los de jarvis_es salen de probarlo con voces que no oyó al entrenar (modelos/LEEME.md)
    UMBRALES = {"alta": {"hey_jarvis": (0.3, 1), "jarvis_es": (0.9, 2)},
                "normal": {"hey_jarvis": (0.45, 1), "jarvis_es": (0.98, 2)},
                "estricta": {"hey_jarvis": (0.6, 1), "jarvis_es": (0.995, 3)}}
    ANTES = 2.5  # segundos que guarda de lo último que has dicho, para comprobar que era «Jarvis»

    def __init__(self, nivel: str = "alta"):
        import numpy
        import openwakeword
        import pyaudio
        from openwakeword.model import Model

        self.np, self.pyaudio = numpy, pyaudio
        # El aprendido con tu voz (Ajustes → «Enseñarle tu voz»), si lo hay, en lugar del general
        self.personal = None
        try:
            import personal

            if personal.existe():
                self.personal = personal.Modelo()
        except Exception as e:
            print(f"[Jarvis] No he podido cargar lo aprendido de tu voz: {e}")
        rutas = [openwakeword.models["hey_jarvis"]["model_path"]]
        if self.PROPIO.exists() and not self.personal:
            rutas.append(str(self.PROPIO))
        self.modelo = Model(wakeword_model_paths=rutas)
        self.pa = pyaudio.PyAudio()
        self.nivel = nivel
        self._seguidas: dict[str, int] = {}
        self.comprobar = False  # lo ha oído el modelo propio: hay que comprobar con el texto que era «Jarvis»

    def salta(self, predicciones: dict) -> str | None:
        """¿Algún modelo está bastante seguro de haber oído «Jarvis»? Devuelve cuál («hey_jarvis» o «jarvis_es»)."""
        umbrales = dict(self.UMBRALES.get(self.nivel, self.UMBRALES["alta"]))
        if self.personal:  # mismas veces seguidas; el umbral, el calculado al aprender tu voz
            umbrales["jarvis_es"] = (self.personal.umbrales.get(self.nivel, umbrales["jarvis_es"][0]),
                                     umbrales["jarvis_es"][1])
        for nombre, valor in predicciones.items():
            clave = "hey_jarvis" if nombre.startswith("hey_jarvis") else "jarvis_es"
            umbral, veces = umbrales[clave]
            self._seguidas[clave] = self._seguidas.get(clave, 0) + 1 if valor >= umbral else 0
            if self._seguidas[clave] >= veces:
                return clave
        return None

    def reiniciar(self) -> None:
        """Olvida lo oído. reset() de openWakeWord solo borra las predicciones, no el audio que tiene en memoria:
        sin esto, al volver a escuchar, el «Jarvis» de antes lo hacía saltar otra vez él solo."""
        silencio = self.np.zeros(self.MUESTRAS, dtype=self.np.int16)
        for _ in range(30):  # 2,4 s de silencio: más de lo que mira el modelo
            self.modelo.predict(silencio)
        self.modelo.reset()
        self._seguidas.clear()

    def _volumen(self, x) -> float:
        return float(self.np.sqrt(self.np.mean(x.astype(self.np.float32) ** 2)))

    def esperar(self, parar) -> bytes | None:
        """Espera a oír «Jarvis» o «Hey Jarvis». Devuelve el audio de lo que dice justo después (b"" si se calla;
        si hay que comprobar el «Jarvis», con los últimos segundos delante),
        o None si parar() se cumple antes."""
        np = self.np
        flujo = self.pa.open(format=self.pyaudio.paInt16, channels=1, rate=self.FRECUENCIA, input=True,
                             frames_per_buffer=self.MUESTRAS)
        try:
            self.reiniciar()
            volumenes: list[float] = []  # de los últimos segundos: para saber qué es silencio en esta habitación
            previo: list[bytes] = []  # lo último que ha oído (ANTES segundos)
            cabe = int(self.ANTES * self.FRECUENCIA / self.MUESTRAS)
            while not parar():
                datos = flujo.read(self.MUESTRAS, exception_on_overflow=False)
                x = np.frombuffer(datos, dtype=np.int16)
                previo = (previo + [datos])[-cabe:]
                volumenes = (volumenes + [self._volumen(x)])[-60:]
                predicciones = self.modelo.predict(x)
                if self.personal:
                    predicciones = {**predicciones,
                                    "jarvis_es": self.personal(self.modelo.preprocessor.get_features(16))}
                cual = self.salta(predicciones)
                if cual:
                    ruido = float(np.median(volumenes)) if volumenes else 0.0
                    audio = self._grabar_orden(flujo, umbral_voz=max(ruido * 2.5, 300.0))
                    self.reiniciar()
                    # «Hey Jarvis» casi nunca salta en falso. El propio, con nombres parecidos («Travis», «Javier»)
                    # sí puede: se pasa a texto también el «Jarvis» y se comprueba que lo has dicho
                    self.comprobar = cual == "jarvis_es"
                    return b"".join(previo) + audio if self.comprobar else audio
            return None
        finally:
            flujo.stop_stream()
            flujo.close()

    def _grabar_orden(self, flujo, umbral_voz: float, espera: float = 1.5, pausa: float = 0.8,
                      limite: float = 10) -> bytes:
        """Graba lo que dice después de «Jarvis», hasta que hace una pausa."""
        np = self.np
        trozo_s = self.MUESTRAS / self.FRECUENCIA
        grabado, hablando, silencio, tiempo = [], False, 0.0, 0.0
        while tiempo < limite:
            datos = flujo.read(self.MUESTRAS, exception_on_overflow=False)
            tiempo += trozo_s
            fuerte = self._volumen(np.frombuffer(datos, dtype=np.int16)) >= umbral_voz
            if fuerte:
                hablando, silencio = True, 0.0
            else:
                silencio += trozo_s
            if hablando:
                grabado.append(datos)
                if silencio >= pausa:
                    break
            elif tiempo >= espera:
                break  # solo ha dicho «Jarvis»
        return b"".join(grabado)


MODELOS_WHISPER = ("base", "small", "medium", "large-v3-turbo")


def whisper_instalado() -> bool:
    import importlib.util

    return importlib.util.find_spec("faster_whisper") is not None


class Whisper:
    """Pasa la voz a texto en tu PC con Whisper (faster-whisper): gratis, sin límite y sin enviar tu voz a nadie.

    El modelo se carga en segundo plano (la primera vez se descarga, ~500 MB el «small»); mientras tanto, o si
    falla, se sigue con Google. Con una gráfica NVIDIA va en la gráfica; si no, en el procesador.
    """

    # Frases que Whisper se inventa con ruido o silencio (vienen de subtítulos de vídeos)
    INVENTADAS = re.compile(r"amara\.org|subt[ií]tulos|suscr[ií]b|gracias por ver|nos vemos en el pr[oó]ximo|"
                            r"thanks for watching|^\W*(?:m[uú]sica|music|aplausos|risas)?\W*$", re.I)

    DUDA = 0.35  # si castellano y catalán están más cerca que esto, prueba en las dos

    def __init__(self, modelo: str = "small"):
        self.nombre = modelo or "small"
        self.modelo = None
        self.dispositivo = ""
        self.error: str | None = None
        self.ultimo_idioma = ""
        self.listo = threading.Event()
        threading.Thread(target=self._cargar, daemon=True).start()

    @staticmethod
    def _librerias_nvidia() -> None:
        """Las librerías de CUDA que trae la voz de tu PC (si está instalada) sirven también para Whisper."""
        if sys.platform != "win32":
            return
        for carpeta in (PYTHON_LOCAL.parent.parent / "Lib" / "site-packages" / "torch" / "lib",):
            if carpeta.is_dir():
                try:
                    os.add_dll_directory(str(carpeta))
                    os.environ["PATH"] = str(carpeta) + os.pathsep + os.environ.get("PATH", "")
                except OSError:
                    pass

    def _cargar(self) -> None:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            self.error = f"Para oírte en el PC falta Whisper: {REINSTALAR}. Mientras, sigo con Google."
            self.listo.set()
            return
        import numpy as np

        silencio = np.zeros(16000, dtype=np.float32)
        self._librerias_nvidia()
        for dispositivo, tipo in (("cuda", "float16"), ("cpu", "int8")):
            try:
                modelo = WhisperModel(self.nombre, device=dispositivo, compute_type=tipo,
                                      cpu_threads=min(8, os.cpu_count() or 4))
                list(modelo.transcribe(silencio, language="es", beam_size=1)[0])  # comprueba que funciona de verdad
                self.modelo, self.dispositivo = modelo, dispositivo
                print(f"(Whisper {self.nombre} listo en {'la gráfica' if dispositivo == 'cuda' else 'el procesador'})")
                break
            except Exception as e:
                print(f"(Whisper en {dispositivo}: {e!r})")
        if self.modelo is None:
            self.error = "No he podido preparar Whisper para oírte en el PC; sigo con Google."
        self.listo.set()

    def transcribir(self, audio, idioma: str, vocabulario: set[str] | frozenset = frozenset()) -> str | None:
        """audio: AudioData de speech_recognition. None si no se entiende nada."""
        import numpy as np

        datos = np.frombuffer(audio.get_raw_data(convert_rate=16000, convert_width=2), dtype=np.int16)
        muestras = datos.astype(np.float32) / 32768.0
        opciones = {"beam_size": 1 if self.dispositivo == "cpu" else 5, "vad_filter": True,
                    "condition_on_previous_text": False, "hotwords": "Jarvis"}
        if vocabulario:  # tus atajos y rutinas: Whisper las escribe mejor si sabe que existen
            opciones["hotwords"] = " ".join(["Jarvis"] + sorted(vocabulario - {"jarvis"})[:40])
        if idioma != "es-ca":
            segmentos, _ = self.modelo.transcribe(muestras, language=(idioma or "es").split("-")[0], **opciones)
            return self._limpiar(segmentos)
        # Castellano y catalán: Whisper mira en cuál hablas
        segmentos, info = self.modelo.transcribe(muestras, language=None, **opciones)
        probables = dict(info.all_language_probs or [])
        es, ca = probables.get("es", 0.0), probables.get("ca", 0.0)
        if info.language in ("es", "ca") and abs(es - ca) >= self.DUDA:
            self.ultimo_idioma = info.language
            return self._limpiar(segmentos)
        # Duda entre las dos (o cree que es otro idioma): escribe en las dos y el diccionario decide cuál tiene sentido
        candidatos = []
        for lengua in ("es", "ca"):
            if lengua == info.language:
                texto = self._limpiar(segmentos)
            else:
                texto = self._limpiar(self.modelo.transcribe(muestras, language=lengua, **opciones)[0])
            if texto:
                candidatos.append({"texto": texto, "lengua": lengua, "confianza": probables.get(lengua, 0.0)})
        if not candidatos:
            return None
        elegido = diccionario.mejor(candidatos, vocabulario)[0]
        self.ultimo_idioma = elegido["lengua"]
        return elegido["texto"]

    def _limpiar(self, segmentos) -> str | None:
        # Se tira si parece silencio (como hace Whisper: poco seguro de que hay voz Y de lo que ha escrito) o si es
        # un disparate. Antes bastaba una de las dos, y se perdían frases cortas como «Hola, Jarvis».
        partes = [s.text.strip() for s in segmentos
                  if not (s.no_speech_prob > 0.6 and s.avg_logprob < -1.0) and s.avg_logprob > -1.6
                  and not self.INVENTADAS.search(s.text)]
        texto = " ".join(p for p in partes if p).strip()
        return texto or None


class Oido:
    """Escucha el micrófono y pasa a texto con Google o, si lo eliges, con Whisper en tu PC."""

    vocabulario: set[str] | frozenset = frozenset()
    ultimo_idioma = ""
    umbral_base = 300.0
    _a_texto = threading.Semaphore(3)
    _micro = threading.Lock()

    def __init__(self, idioma: str, detector_local: bool = False, motor: str = "google", modelo_whisper: str = "small"):
        import speech_recognition as sr

        self.sr = sr
        self.idioma = idioma
        self.whisper: Whisper | None = None
        self.usar_whisper(motor == "whisper", modelo_whisper)
        self.rec = sr.Recognizer()
        self.rec.dynamic_energy_threshold = True
        self.rec.pause_threshold = 0.8
        self.mic = sr.Microphone()
        with self.mic as fuente:
            self.rec.adjust_for_ambient_noise(fuente, duration=1)
        self.umbral_base = self.rec.energy_threshold  # el ruido de tu habitación al encender
        self.rec.operation_timeout = 12  # si Google no contesta, no se queda colgado esperándolo
        self._micro = threading.Lock()  # el micrófono, de uno en uno (esperar «Jarvis» y preguntar «¿Lo hago?»)
        self._a_texto = threading.Semaphore(1 if motor == "whisper" else 3)  # cuántas frases se pasan a la vez
        self.detector: DetectorJarvis | None = None
        self.error_detector: str | None = None
        # Entre las frases que duda Google, cuál se queda (jarvis.py elige la que tenga «Jarvis»)
        self.elegir = lambda frases: frases[0] if frases else None
        # Tus atajos, rutinas y programas: se reconocen mejor y se corrigen hacia ellas («mudel» → «moodle»)
        self.vocabulario: set[str] = set()
        self.ultimo_idioma = ""  # «es» o «ca»: en cuál le hablaste la última vez (con castellano y catalán)
        diccionario.precargar(idioma)
        self.nivel_detector = "alta"
        self.usar_detector(detector_local)

    def reabrir(self) -> None:
        """Vuelve a abrir el micrófono (se desenchufó, el PC se suspendió…). Lanza un error si sigue sin haberlo."""
        detector, self.detector = self.detector, None
        if detector is not None:
            try:
                detector.pa.terminate()  # con esto abierto no se ven los micrófonos que se enchufan después
            except Exception:
                pass
        try:
            with self._micro:
                self.mic = self.sr.Microphone()
                with self.mic as fuente:
                    self.rec.adjust_for_ambient_noise(fuente, duration=0.5)
        finally:
            if detector is not None:
                detector.pa = detector.pyaudio.PyAudio()
                self.detector = detector

    def usar_whisper(self, activar: bool, modelo: str = "small") -> None:
        if not activar:
            self.whisper = None
        elif self.whisper is None or self.whisper.nombre != (modelo or "small"):
            self.whisper = Whisper(modelo)

    @property
    def local(self) -> bool:
        """¿Espera «Jarvis» dentro del PC?"""
        return self.detector is not None

    def usar_detector(self, activar: bool) -> None:
        self.error_detector = None
        if not activar:
            self.detector = None
        elif self.detector is None:
            try:
                self.detector = DetectorJarvis(self.nivel_detector)
            except Exception as e:
                print(f"(No se pudo cargar el detector de «Jarvis»: {e!r})")
                self.error_detector = ("No he podido preparar la detección de «Jarvis» en el PC; sigo con la "
                                       f"normal. Para arreglarlo, {REINSTALAR}.")

    def umbral_detector(self, nivel: str) -> None:
        """Lo fácil que salta «Jarvis» en el PC: más fácil, salta aunque no lo digas perfecto."""
        self.nivel_detector = nivel if nivel in DetectorJarvis.UMBRALES else "alta"
        if self.detector is not None:
            self.detector.nivel = self.nivel_detector

    def esperar_jarvis(self, parar) -> str | None:
        """Escucha en el PC hasta oír «Jarvis» o «Hey Jarvis»; hasta entonces no se envía nada.
        Con «Hey Jarvis» solo se pasa a texto lo que dices después: devuelve «jarvis <orden>» (o «jarvis»).
        Con «Jarvis» se pasa a texto también el «Jarvis», para comprobarlo: devuelve el texto tal cual (la app
        busca en él «Jarvis» y, si no está, no hace caso). None si parar() se cumple."""
        detector = self.detector  # si lo quitas en Ajustes mientras espera, este acaba con el suyo
        if detector is None:
            return None
        audio = detector.esperar(parar)
        if audio is None:
            return None
        texto = self._texto(self.sr.AudioData(audio, DetectorJarvis.FRECUENCIA, 2)) if audio else None
        if detector.comprobar:
            return texto or ""  # va con el «Jarvis»: si no lo has dicho, la app no le hace caso
        return f"jarvis {texto}" if texto else "jarvis"

    def _no_ensordecer(self) -> None:
        """El umbral de volumen se adapta solo, pero con la voz de Jarvis por los altavoces o con música sube y sube
        hasta que ya no te oye si no gritas: no se le deja pasar de unas veces el ruido de tu habitación."""
        techo = max(self.umbral_base * 3, 600)
        if self.rec.energy_threshold > techo:
            self.rec.energy_threshold = techo

    def esperar_frase_para_jarvis(self, parar, es_para_jarvis, al_oir=lambda texto: None) -> str | None:
        """Mientras espera «Jarvis»: graba frase tras frase sin dejar de escuchar mientras la anterior se pasa a texto.
        Antes, lo que dijeras mientras Google (o Whisper) pensaba se perdía, y era justo cuando decías «Jarvis».
        Devuelve la primera frase que es para Jarvis (si solo dijiste «Jarvis» y seguiste hablando, con lo siguiente
        pegado: «Jarvis… abre YouTube»), o None si parar() se cumple. Las demás frases van a al_oir."""
        pendientes: list[dict] = []  # en el orden en que las dijiste

        def pasar_a_texto(frase: dict, audio) -> None:
            with self._a_texto:
                try:
                    frase["texto"] = self._texto(audio)
                except Exception as e:
                    print(f"(Oído: {e!r})")
            frase["listo"].set()

        def siguiente_lista() -> str | None:
            while pendientes and pendientes[0]["listo"].is_set():
                texto = pendientes.pop(0)["texto"]
                if not texto:
                    continue
                if not es_para_jarvis(texto):
                    al_oir(texto)
                    continue
                if es_para_jarvis(texto) == "solo" and pendientes:  # «Jarvis» y luego la orden, en otra frase
                    pendientes[0]["listo"].wait(8)
                    resto = pendientes.pop(0)["texto"]
                    if resto:
                        texto = f"{texto} {resto}"
                return texto
            return None

        with self._micro, self.mic as fuente:
            while True:
                texto = siguiente_lista()
                if texto:
                    return texto
                if parar():
                    return None
                self._no_ensordecer()
                try:
                    audio = self.rec.listen(fuente, timeout=0.5, phrase_time_limit=7)
                except self.sr.WaitTimeoutError:
                    continue
                frase = {"texto": None, "listo": threading.Event()}
                pendientes.append(frase)
                threading.Thread(target=pasar_a_texto, args=(frase, audio), daemon=True).start()

    def escuchar(self, espera: float | None = None, limite: float = 10) -> str | None:
        self._no_ensordecer()
        with self._micro, self.mic as fuente:
            try:
                audio = self.rec.listen(fuente, timeout=espera, phrase_time_limit=limite)
            except self.sr.WaitTimeoutError:
                return None
        return self._texto(audio)

    def vigilar(self, seguir, al_oir) -> None:
        """Mientras Jarvis trabaja o habla, escucha por si le interrumpes («Jarvis, para», «calla», «Jarvis, mejor
        abre YouTube»). Abre el micrófono otra vez, en paralelo.
        seguir(): False para acabar. al_oir(texto) -> True si era una interrupción (entonces deja de vigilar)."""
        if self.local:  # con «Hey Jarvis» en el PC: su modelo no se confunde con la voz de Jarvis por los altavoces
            texto = self.esperar_jarvis(lambda: not seguir())
            if texto and seguir():
                al_oir(texto)
            return
        rec = self.sr.Recognizer()
        rec.dynamic_energy_threshold = True  # se adapta solo al volumen de su propia voz por los altavoces
        rec.energy_threshold = max(self.rec.energy_threshold, 300)
        rec.pause_threshold = 0.5
        with self.sr.Microphone() as fuente:
            while seguir():
                try:
                    audio = rec.listen(fuente, timeout=1, phrase_time_limit=5)
                except self.sr.WaitTimeoutError:
                    continue
                if not seguir():
                    return
                texto = self._texto(audio)
                if texto and seguir() and al_oir(texto):
                    return

    def _texto(self, audio) -> str | None:
        texto = self._reconocer(audio)
        if not texto or self.idioma.startswith("en"):  # el diccionario es de castellano y catalán
            return texto or None
        return diccionario.corregir(texto, self.vocabulario)

    def _reconocer(self, audio) -> str | None:
        w = self.whisper
        if w is not None and w.modelo is not None:
            try:
                texto = w.transcribir(audio, self.idioma, self.vocabulario)
                self.ultimo_idioma = w.ultimo_idioma or self.ultimo_idioma
                return texto
            except Exception as e:
                print(f"(Whisper: {e!r}; esta vez con Google)")
        if self.idioma == "es-ca":
            return self._google_bilingue(audio)
        try:
            frases = self._google(audio, self.idioma)
        except self.sr.UnknownValueError:
            return None
        except (self.sr.RequestError, OSError, ValueError, http.client.HTTPException) as e:  # sin internet, a medias…
            print(f"(Error del reconocimiento de voz: {e})")
            return None
        if self.idioma.startswith("en"):  # en inglés, el orden de Google (el diccionario es de castellano)
            return self.elegir([t for t, _ in frases if t.strip()]) or None
        lengua = "ca" if self.idioma.startswith("ca") else "es"
        candidatos = self._candidatos(frases, lengua)
        # Entre las que duda Google, la que tiene sentido en tu idioma (y, si dices «Jarvis», la que lo lleva)
        return self.elegir([c["texto"] for c in diccionario.mejor(candidatos, self.vocabulario)]) or None

    def _google(self, audio, idioma: str) -> list[tuple[str, float | None]]:
        """Las frases entre las que duda Google, con lo seguro que está de la primera."""
        resultado = self.rec.recognize_google(audio, language=idioma, show_all=True)
        if not isinstance(resultado, dict):
            raise self.sr.UnknownValueError()
        return [(a.get("transcript", ""), a.get("confidence")) for a in resultado.get("alternative", [])]

    def _candidatos(self, frases, lengua: str) -> list[dict]:
        """Google solo dice lo seguro que está de la primera: a las demás, un poco menos que a esa.
        Cada frase ya corregida hacia tus palabras: «abre el mudel» cuenta como «abre el moodle»."""
        primera = next((c for _, c in frases if c is not None), None)
        candidatos = []
        for puesto, (texto, confianza) in enumerate(frases):
            if not texto.strip():
                continue
            if confianza is None and primera is not None:
                confianza = max(0.0, primera - 0.08 * puesto)
            texto = diccionario.corregir(texto, self.vocabulario)
            candidatos.append({"texto": texto, "lengua": lengua, "confianza": confianza, "puesto": puesto})
        return candidatos

    def _google_bilingue(self, audio) -> str | None:
        """Castellano y catalán: Google escucha en los dos a la vez y el diccionario elige la frase que tiene sentido."""
        resultados: dict[str, list] = {}

        def pedir(lengua: str, codigo: str) -> None:
            try:
                resultados[lengua] = self._google(audio, codigo)
            except self.sr.UnknownValueError:
                resultados[lengua] = []
            except (self.sr.RequestError, OSError, ValueError, http.client.HTTPException) as e:
                print(f"(Error del reconocimiento de voz en {codigo}: {e})")
                resultados[lengua] = []

        hilos = [threading.Thread(target=pedir, args=a, daemon=True) for a in (("es", "es-ES"), ("ca", "ca-ES"))]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join(15)
        candidatos = []
        for lengua in ("es", "ca"):
            candidatos += self._candidatos(resultados.get(lengua) or [], lengua)
        if not candidatos:
            return None
        ordenados = diccionario.mejor(candidatos, self.vocabulario, self.ultimo_idioma)
        texto = self.elegir([c["texto"] for c in ordenados]) or None
        self.ultimo_idioma = next((c["lengua"] for c in ordenados if c["texto"] == texto), "")
        return texto
