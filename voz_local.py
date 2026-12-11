"""La voz de Jarvis en tu PC: ilimitada, gratis y sin internet (con Chatterbox, de Resemble AI, licencia MIT).

Copia la voz de una muestra corta (muestra_voz_jarvis.mp3) y genera con ella todo lo que Jarvis dice.
Se ejecuta con su propio Python (.voz_local), porque sus librerías son muy pesadas y piden versiones
concretas. Jarvis lo arranca por detrás y le pasa las frases: una línea JSON por petición y otra de respuesta.

    python voz_local.py             -> espera frases por la entrada estándar
    python voz_local.py --preparar  -> solo descarga el modelo (unos 3 GB, la primera vez) y comprueba que carga
"""

import json
import os
import sys
import time
import wave


def guardar_wav(ruta: str, audio, frecuencia: int) -> None:
    import numpy as np

    muestras = (np.clip(audio, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(ruta, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(frecuencia)
        f.writeframes(muestras.tobytes())


def elegir_dispositivo(torch) -> tuple[str, str, str]:
    """La tarjeta NVIDIA si de verdad funciona; si no, el procesador y por qué (para decírtelo).
    problema: "" | "sin_soporte" (PyTorch instalado sin soporte de tarjeta) | "no_la_ve" (driver)
    | "incompatible" (tarjeta más nueva que este PyTorch, p. ej. una RTX 50 con CUDA 12.4)"""
    if torch.version.cuda is None:
        return "cpu", "", "sin_soporte"
    if not torch.cuda.is_available():
        return "cpu", "", "no_la_ve"
    tarjeta = torch.cuda.get_device_name(0)
    try:
        if float((torch.ones(1, device="cuda") * 2).item()) == 2.0:
            return "cuda", tarjeta, ""
    except Exception as e:
        print(f"La tarjeta no funciona con este PyTorch: {e}", file=sys.stderr)
    return "cpu", tarjeta, "incompatible"


def memoria(torch, dispositivo: str) -> dict:
    """La memoria de la tarjeta (en MB): si está casi llena (la IA del PC, Whisper y la voz a la vez), Windows
    usa la memoria normal del PC y todo va varias veces más lento."""
    if dispositivo != "cuda":
        return {}
    try:
        libre, total = torch.cuda.mem_get_info()
        return {"memoria_libre": libre // 2**20, "memoria_total": total // 2**20}
    except Exception:
        return {}


def main() -> int:
    for flujo in (sys.stdin, sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8")
    respuestas = sys.stdout
    sys.stdout = sys.stderr  # lo que impriman las librerías va al registro, no se mezcla con las respuestas

    def responder(**datos) -> None:
        respuestas.write(json.dumps(datos, ensure_ascii=False) + "\n")
        respuestas.flush()

    try:
        import torch
        from chatterbox.mtl_tts import SUPPORTED_LANGUAGES, ChatterboxMultilingualTTS

        dispositivo, tarjeta, problema = elegir_dispositivo(torch)
        if dispositivo == "cuda":
            # TF32: las RTX 30 y más nuevas hacen las cuentas de 32 bits bastante más deprisa, casi sin diferencia
            torch.backends.cuda.matmul.allow_tf32 = True
            torch.backends.cudnn.allow_tf32 = True
            torch.backends.cudnn.benchmark = True
        modelo = ChatterboxMultilingualTTS.from_pretrained(device=dispositivo)
    except Exception as e:
        responder(ok=False, error=f"No he podido cargar la voz en tu PC: {type(e).__name__}: {e}")
        return 1
    responder(ok=True, listo=True, dispositivo=dispositivo, tarjeta=tarjeta, problema=problema, **memoria(torch, dispositivo))
    if "--preparar" in sys.argv:
        return 0

    cargada = None  # la muestra con la que está preparada la voz
    for linea in sys.stdin:
        if not linea.strip():
            continue
        try:
            p = json.loads(linea)
            idioma = p.get("idioma", "es")
            if idioma not in SUPPORTED_LANGUAGES:
                raise ValueError(f"no habla ese idioma ({idioma})")
            expresividad = float(p.get("expresividad", 0.5))
            muestra = (p["muestra"], os.path.getmtime(p["muestra"]), expresividad)
            if muestra != cargada:
                modelo.prepare_conditionals(p["muestra"], exaggeration=expresividad)
                cargada = muestra
            inicio = time.monotonic()
            audio = modelo.generate(p["texto"], language_id=idioma, exaggeration=expresividad,
                                    cfg_weight=float(p.get("ritmo", 0.5)))
            muestras = audio.squeeze(0).cpu().numpy()
            guardar_wav(p["salida"], muestras, modelo.sr)
            # cuánto ha tardado y cuánto dura: así Jarvis sabe si tu PC va justo y te lo puede decir
            responder(ok=True, segundos=round(time.monotonic() - inicio, 2), duracion=round(len(muestras) / modelo.sr, 2),
                      **memoria(torch, dispositivo))
        except Exception as e:
            responder(ok=False, error=f"{type(e).__name__}: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
