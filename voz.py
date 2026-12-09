"""Hablar en voz alta (voz de Windows) y escuchar el micrófono (reconocimiento de voz de Google)."""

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


class Oido:
    """Escucha el micrófono y transcribe con el reconocedor de Google."""

    def __init__(self, idioma: str):
        import speech_recognition as sr

        self.sr = sr
        self.idioma = idioma
        self.rec = sr.Recognizer()
        self.rec.dynamic_energy_threshold = True
        self.rec.pause_threshold = 0.8
        self.mic = sr.Microphone()
        with self.mic as fuente:
            self.rec.adjust_for_ambient_noise(fuente, duration=1)

    def escuchar(self, espera: float | None = None, limite: float = 10) -> str | None:
        with self.mic as fuente:
            try:
                audio = self.rec.listen(fuente, timeout=espera, phrase_time_limit=limite)
            except self.sr.WaitTimeoutError:
                return None
        try:
            return self.rec.recognize_google(audio, language=self.idioma)
        except self.sr.UnknownValueError:
            return None
        except self.sr.RequestError as e:
            print(f"(Error del reconocimiento de voz: {e})")
            return None
