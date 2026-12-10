"""Hablar en voz alta y escuchar el micrófono (reconocimiento de voz de Google).

Voces: Microsoft (las voces neuronales de Edge, gratis), ElevenLabs (la más realista, con clave) o la de
Windows (sin internet). Si una falla, se usa la siguiente para no quedarse mudo.
Opcional: detectar «Hey Jarvis» dentro del PC (openWakeWord), sin enviar nada a internet hasta oírlo.
"""

import hashlib
import json
import os
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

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
# La voz de Jarvis en ElevenLabs: original, diseñada para el proyecto (mayordomo británico que habla español).
# En una cuenta que no la tenga, se usa la que más se le parece de esa cuenta.
VOZ_JARVIS = "C51tWZh76Y1ePMWRNhHm"
MODELO_ELEVENLABS = "eleven_flash_v2_5"  # el más rápido y el que menos cupo gasta
FRASE_PRUEBA = "Buenos días. Todos los sistemas funcionan con normalidad. ¿En qué puedo ayudarle?"

CARPETA_AUDIO = Path(tempfile.gettempdir()) / "jarvis-voz"
avisar = lambda texto: None  # noqa: E731  (lo pone la app: enseña un aviso en la ventana)
_avisado: set[str] = set()
_descanso: dict[str, float] = {}  # voz -> hasta cuándo no se vuelve a intentar (tras un fallo)
_parecidas: dict[str, str] = {}  # voz que no está en tu cuenta -> la más parecida que sí está


class ErrorVoz(Exception):
    """No se ha podido hablar con esa voz (sin internet, sin cupo, clave mala…)."""


class SinClave(ErrorVoz):
    """No hay clave de ElevenLabs: se habla con Microsoft sin avisar (es lo normal si no tienes cuenta)."""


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


def decir(texto: str, config: dict | None = None, claves: dict | None = None) -> None:
    """Dice el texto con la voz elegida; si falla, con la siguiente (ElevenLabs -> Microsoft -> Windows)."""
    config, claves = config or {}, claves or {}
    motor = config.get("voz_motor", "microsoft")
    cadena = {"elevenlabs": ["elevenlabs", "microsoft", "windows"], "windows": ["windows"]}.get(
        motor, ["microsoft", "windows"])
    import time

    for m in cadena:
        if m != "windows" and time.time() < _descanso.get(m, 0):
            continue  # falló hace poco: ni se intenta, para no hacer esperar en cada frase
        try:
            decir_con(m, texto, config, claves)
            return
        except SinClave:
            continue
        except ErrorVoz as e:
            print(f"(Voz {m}: {e})")
            _descanso[m] = time.time() + (3600 if "cupo" in str(e) else 120)
            if m not in _avisado and m != "windows":
                _avisado.add(m)  # se avisa una vez por sesión, no en cada frase
                avisar(f"{e} Mientras, hablo con otra voz.")


def decir_con(motor: str, texto: str, config: dict, claves: dict) -> None:
    """Dice el texto con esa voz exactamente, o lanza ErrorVoz (para «Probar voz»)."""
    if not texto.strip():
        return
    if motor == "windows":
        _decir_windows(texto, config.get("velocidad_voz", 185))
        return
    if motor == "elevenlabs":
        clave, voz = claves.get("elevenlabs"), config.get("voz_elevenlabs") or VOZ_JARVIS
        if not clave:
            raise SinClave("Falta la clave de ElevenLabs.")
        datos = {"motor": motor, "voz": voz, "modelo": MODELO_ELEVENLABS, "idioma": config.get("idioma", "")}
        generar = lambda ruta: _elevenlabs_o_parecida(texto, voz, clave, config.get("idioma", "es-ES"), ruta)  # noqa: E731
    else:
        voz = config.get("voz_microsoft") or VOZ_POR_DEFECTO
        tono = "-8Hz" if config.get("voz_grave") else "+0Hz"
        datos = {"motor": motor, "voz": voz, "tono": tono}
        generar = lambda ruta: _microsoft(texto, voz, tono, ruta)  # noqa: E731
    # Las frases cortas («¿Sí?», «Hasta luego.») se guardan: la segunda vez suenan al instante
    clave_audio = hashlib.sha1(json.dumps([datos, texto], sort_keys=True).encode()).hexdigest()
    CARPETA_AUDIO.mkdir(exist_ok=True)
    ruta = CARPETA_AUDIO / f"{clave_audio}.mp3"
    guardar = len(texto) <= 60
    if not (guardar and ruta.exists() and ruta.stat().st_size > 0):
        generar(ruta)
    try:
        _reproducir(ruta)
    finally:
        if not guardar:
            ruta.unlink(missing_ok=True)


def _microsoft(texto: str, voz: str, tono: str, ruta: Path) -> None:
    import asyncio

    try:
        import edge_tts
    except ImportError:
        raise ErrorVoz("Falta instalar la voz de Microsoft (vuelve a ejecutar instalar.bat).")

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


def _peticion_elevenlabs(url: str, clave: str, datos: dict | None = None) -> bytes:
    cuerpo = json.dumps(datos).encode() if datos is not None else None
    peticion = urllib.request.Request(url, data=cuerpo, headers={"xi-api-key": clave, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(peticion, timeout=30) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        detalle = e.read().decode("utf-8", "replace")
        print(f"(ElevenLabs {e.code}: {detalle[:300]})")
        if "quota" in detalle.lower() or "credits" in detalle.lower():
            raise ErrorVoz("Se ha acabado el cupo de ElevenLabs de este mes.")
        if e.code == 401:
            raise ErrorVoz("La clave de ElevenLabs no vale.")
        if e.code == 429:
            raise ErrorVoz("ElevenLabs está saturado o has hecho demasiadas peticiones seguidas.")
        if e.code == 404 or "voice_not_found" in detalle:
            raise VozNoEncontrada("Esa voz no está en tu cuenta de ElevenLabs; elige otra en los ajustes.")
        raise ErrorVoz(f"ElevenLabs ha dado un error ({e.code}).")
    except (urllib.error.URLError, TimeoutError) as e:
        raise ErrorVoz(f"No he podido conectar con ElevenLabs ({e}).")


def _elevenlabs(texto: str, voz: str, clave: str, idioma: str, ruta: Path) -> None:
    datos = {"text": texto, "model_id": MODELO_ELEVENLABS}
    codigo = idioma[:2].lower()
    if codigo in ("es", "en"):
        datos["language_code"] = codigo  # que una voz inglesa pronuncie bien el español
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{urllib.parse.quote(voz)}?output_format=mp3_44100_128"
    audio = _peticion_elevenlabs(url, clave, datos)
    if not audio:
        raise ErrorVoz("ElevenLabs no ha devuelto audio.")
    ruta.write_bytes(audio)


def _elevenlabs_o_parecida(texto: str, voz: str, clave: str, idioma: str, ruta: Path) -> None:
    """Con la voz pedida; si tu cuenta no la tiene (p. ej. la de Jarvis en otra cuenta), con la más parecida."""
    try:
        _elevenlabs(texto, _parecidas.get(voz, voz), clave, idioma, ruta)
    except VozNoEncontrada:
        if voz in _parecidas:
            raise
        _, recomendada = voces_elevenlabs(clave)
        if not recomendada or recomendada == voz:
            raise
        _parecidas[voz] = recomendada
        print(f"(La voz {voz} no está en tu cuenta de ElevenLabs; uso {recomendada})")
        _elevenlabs(texto, recomendada, clave, idioma, ruta)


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


_bloqueo_audio = threading.Lock()


def _reproducir(ruta: Path) -> None:
    """Reproduce el mp3 y espera a que acabe (Windows: sin librerías, con el reproductor del sistema)."""
    if os.name != "nt":
        print(f"(Audio listo en {ruta}; solo se reproduce en Windows)")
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
        orden(f'open "{ruta}" type mpegvideo alias {alias}')
        try:
            orden(f"play {alias} wait")
        finally:
            mci(f"close {alias}", None, 0, 0)


def _decir_windows(texto: str, velocidad: int = 185) -> None:
    try:
        import pyttsx3

        # En Windows pyttsx3 a veces se cuelga si se reutiliza el motor: se crea uno por frase.
        motor = pyttsx3.init()
        for voz in motor.getProperty("voices"):
            nombre = (voz.name + " " + voz.id).lower()
            if any(k in nombre for k in ("spanish", "español", "es-es", "es_es", "helena", "laura", "sabina", "pablo")):
                motor.setProperty("voice", voz.id)
                break
        motor.setProperty("rate", velocidad)
        motor.say(texto)
        motor.runAndWait()
        motor.stop()
    except Exception as e:
        print(f"(No se pudo usar la voz: {e})")


class DetectorJarvis:
    """Oye «Hey Jarvis» con un modelo pequeño que funciona en el PC, sin internet."""

    MUESTRAS = 1280  # trozos de 80 ms a 16 kHz, lo que espera el modelo
    FRECUENCIA = 16000

    def __init__(self, umbral: float = 0.5):
        import numpy
        import openwakeword
        import pyaudio
        from openwakeword.model import Model

        self.np, self.pyaudio = numpy, pyaudio
        self.modelo = Model(wakeword_model_paths=[openwakeword.models["hey_jarvis"]["model_path"]])
        self.pa = pyaudio.PyAudio()
        self.umbral = umbral

    def _volumen(self, x) -> float:
        return float(self.np.sqrt(self.np.mean(x.astype(self.np.float32) ** 2)))

    def esperar(self, parar) -> bytes | None:
        """Espera a oír «Hey Jarvis». Devuelve el audio de lo que dice justo después (b"" si se calla),
        o None si parar() se cumple antes."""
        np = self.np
        flujo = self.pa.open(format=self.pyaudio.paInt16, channels=1, rate=self.FRECUENCIA, input=True,
                             frames_per_buffer=self.MUESTRAS)
        try:
            self.modelo.reset()
            volumenes: list[float] = []  # de los últimos segundos: para saber qué es silencio en esta habitación
            while not parar():
                x = np.frombuffer(flujo.read(self.MUESTRAS, exception_on_overflow=False), dtype=np.int16)
                volumenes = (volumenes + [self._volumen(x)])[-60:]
                if max(self.modelo.predict(x).values(), default=0) >= self.umbral:
                    ruido = float(np.median(volumenes)) if volumenes else 0.0
                    audio = self._grabar_orden(flujo, umbral_voz=max(ruido * 2.5, 300.0))
                    self.modelo.reset()
                    return audio
            return None
        finally:
            flujo.stop_stream()
            flujo.close()

    def _grabar_orden(self, flujo, umbral_voz: float, espera: float = 1.5, pausa: float = 0.8,
                      limite: float = 10) -> bytes:
        """Graba lo que dice después de «Hey Jarvis», hasta que hace una pausa."""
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
                break  # solo ha dicho «Hey Jarvis»
        return b"".join(grabado)


class Oido:
    """Escucha el micrófono y transcribe con el reconocedor de Google."""

    def __init__(self, idioma: str, detector_local: bool = False):
        import speech_recognition as sr

        self.sr = sr
        self.idioma = idioma
        self.rec = sr.Recognizer()
        self.rec.dynamic_energy_threshold = True
        self.rec.pause_threshold = 0.8
        self.mic = sr.Microphone()
        with self.mic as fuente:
            self.rec.adjust_for_ambient_noise(fuente, duration=1)
        self.detector: DetectorJarvis | None = None
        self.error_detector: str | None = None
        self.usar_detector(detector_local)

    @property
    def local(self) -> bool:
        """¿Espera «Hey Jarvis» dentro del PC?"""
        return self.detector is not None

    def usar_detector(self, activar: bool) -> None:
        self.error_detector = None
        if not activar:
            self.detector = None
        elif self.detector is None:
            try:
                self.detector = DetectorJarvis()
            except Exception as e:
                print(f"(No se pudo cargar el detector de «Hey Jarvis»: {e!r})")
                self.error_detector = ("No he podido preparar la detección de «Hey Jarvis» en el PC; sigo con la "
                                       "normal. Vuelve a ejecutar instalar.bat para instalar lo que falta.")

    def esperar_jarvis(self, parar) -> str | None:
        """Escucha en el PC hasta oír «Hey Jarvis»; solo lo que dices después se pasa a texto con Google.
        Devuelve «jarvis <orden>» (o «jarvis» si no ha dicho nada más), o None si parar() se cumple."""
        audio = self.detector.esperar(parar)
        if audio is None:
            return None
        texto = self._texto(self.sr.AudioData(audio, DetectorJarvis.FRECUENCIA, 2)) if audio else None
        return f"jarvis {texto}" if texto else "jarvis"

    def escuchar(self, espera: float | None = None, limite: float = 10) -> str | None:
        with self.mic as fuente:
            try:
                audio = self.rec.listen(fuente, timeout=espera, phrase_time_limit=limite)
            except self.sr.WaitTimeoutError:
                return None
        return self._texto(audio)

    def _texto(self, audio) -> str | None:
        try:
            return self.rec.recognize_google(audio, language=self.idioma)
        except self.sr.UnknownValueError:
            return None
        except self.sr.RequestError as e:
            print(f"(Error del reconocimiento de voz: {e})")
            return None
