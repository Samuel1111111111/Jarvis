"""Hablar en voz alta (voz de Windows) y escuchar el micrófono (reconocimiento de voz de Google).

Opcional: detectar «Hey Jarvis» dentro del PC (openWakeWord), sin enviar nada a internet hasta oírlo.
"""

import os


def preparar_hilo() -> None:
    """La voz de Windows (SAPI) necesita esto en cada hilo que la use."""
    if os.name == "nt":
        try:
            import comtypes
            comtypes.CoInitialize()
        except Exception:
            pass


def decir(texto: str, velocidad: int = 185) -> None:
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
