"""Enseñarle a Jarvis tu voz: dices «Jarvis» unas veces y aprende a reconocerte a ti, con tu micrófono.

Parte del modelo de Jarvis (modelos/jarvis_es.onnx) y lo ajusta en tu PC, sin internet y en pocos segundos:
- con tus grabaciones de «Jarvis» (y copias con más o menos volumen, ruido, eco y velocidad);
- con lo que dices sin «Jarvis» y el ruido de tu habitación, para que eso no lo active;
- y con miles de trozos de otras voces que trae la app (modelos/ajustar_jarvis.npz), para que no olvide lo
  que ya sabía ni empiece a saltar con cualquier cosa.

Luego busca el umbral con el que salta en falso tan poco como el modelo de siempre, y lo guarda en
DATOS/jarvis_personal.npz. Solo usa numpy (y openWakeWord para sacar lo que oye el modelo).
"""

import time
from pathlib import Path

import numpy as np

from plataforma import BASE, DATOS

FRECUENCIA = 16000
TROZO = 1280  # 80 ms: lo que procesa openWakeWord de cada vez
DATOS_BASE = BASE / "modelos" / "ajustar_jarvis.npz"
RUTA = DATOS / "jarvis_personal.npz"
SEGUNDOS = 3.0  # lo que graba cada vez con «Jarvis»
SEGUNDOS_FRASE = 5.0  # y con las frases sin él
VECES = 8  # veces que se le pide «Jarvis»
FRASES = 2  # y frases sin «Jarvis»

# Lo que se le pide decir, por orden (las frases sin «Jarvis» van al final)
QUE_DECIR = {
    "es": ["Jarvis", "Jarvis", "Hola Jarvis", "Jarvis", "Oye Jarvis", "Jarvis", "Hey Jarvis", "Jarvis",
           "Hoy hace buen día y luego voy a clase", "Javier, ¿has visto mis llaves?"],
    "ca": ["Jarvis", "Jarvis", "Hola Jarvis", "Jarvis", "Escolta Jarvis", "Jarvis", "Ei Jarvis", "Jarvis",
           "Avui fa bon dia i després vaig a classe", "Xavi, has vist les meves claus?"],
    "en": ["Jarvis", "Jarvis", "Hello Jarvis", "Jarvis", "Okay Jarvis", "Jarvis", "Hey Jarvis", "Jarvis",
           "It's a nice day today and later I'm going to class", "Travis, have you seen my keys?"],
}
NIVELES = ("alta", "normal", "estricta")
SEGUIDAS = {"alta": 2, "normal": 2, "estricta": 3}  # veces seguidas, como el modelo de siempre
UMBRAL_BASE = {"alta": 0.9, "normal": 0.98, "estricta": 0.995}


def que_decir(idioma: str) -> list[str]:
    return QUE_DECIR.get(idioma.lower().split("-")[0], QUE_DECIR["es"])


def existe() -> bool:
    return RUTA.exists()


def borrar() -> None:
    RUTA.unlink(missing_ok=True)


def info() -> dict | None:
    """Lo que se aprendió (fecha y resultado), para los ajustes."""
    if not RUTA.exists():
        return None
    try:
        d = np.load(RUTA)
        return {"fecha": str(d["fecha"]), "antes": int(d["antes"]), "despues": int(d["despues"]),
                "pruebas": int(d["pruebas"])}
    except Exception:
        return None


# ---------------------------------------------------------------- la red (1536 → 64 → 32 → 1)

def adelante(p: dict, x: np.ndarray) -> np.ndarray:
    h1 = np.maximum(x @ p["W0"] + p["b0"], 0)
    h2 = np.maximum(h1 @ p["W1"] + p["b1"], 0)
    z = (h2 @ p["W2"] + p["b2"])[:, 0]
    return 1 / (1 + np.exp(-np.clip(z, -60, 60)))


def _gradientes(p: dict, x: np.ndarray, y: np.ndarray, peso: np.ndarray) -> tuple[dict, float]:
    h1p = x @ p["W0"] + p["b0"]
    h1 = np.maximum(h1p, 0)
    h2p = h1 @ p["W1"] + p["b1"]
    h2 = np.maximum(h2p, 0)
    z = (h2 @ p["W2"] + p["b2"])[:, 0]
    s = 1 / (1 + np.exp(-np.clip(z, -60, 60)))
    perdida = float(np.sum(peso * -(y * np.log(s + 1e-7) + (1 - y) * np.log(1 - s + 1e-7))) / peso.sum())
    dz = (peso * (s - y) / peso.sum())[:, None]
    g = {"W2": h2.T @ dz, "b2": dz.sum(0)}
    d2 = (dz @ p["W2"].T) * (h2p > 0)
    g["W1"], g["b1"] = h1.T @ d2, d2.sum(0)
    d1 = (d2 @ p["W1"].T) * (h1p > 0)
    g["W0"], g["b0"] = x.T @ d1, d1.sum(0)
    return g, perdida


def _detecta(puntos: np.ndarray, umbral: float, seguidas: int) -> bool:
    cuenta = 0
    for v in puntos:
        cuenta = cuenta + 1 if v >= umbral else 0
        if cuenta >= seguidas:
            return True
    return False


# ---------------------------------------------------------------- lo que oye el modelo

class Oido:
    """Pasa audio a las ventanas de 16 × 96 que ve el modelo, igual que mientras escucha (en trozos de 80 ms)."""

    def __init__(self):
        from openwakeword.utils import AudioFeatures

        self.f = AudioFeatures()
        self._vacio = self.f.feature_buffer.copy()

    def ventanas(self, audio: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """(instante final de cada ventana en muestras, ventanas N × 1536)."""
        f = self.f
        f.raw_data_buffer.clear()
        f.melspectrogram_buffer = np.ones((76, 32))
        f.accumulated_samples = 0
        f.feature_buffer = self._vacio.copy()
        tiempos, ventanas = [], []
        for i in range(0, len(audio) - TROZO + 1, TROZO):
            f(audio[i:i + TROZO])
            tiempos.append(i + TROZO)
            ventanas.append(f.get_features(16)[0].reshape(-1))
        return np.array(tiempos), np.array(ventanas, np.float32)


# ---------------------------------------------------------------- grabaciones

def volumen(audio: np.ndarray) -> float:
    return float(np.sqrt(np.mean(audio.astype(np.float32) ** 2))) if len(audio) else 0.0


def donde_habla(audio: np.ndarray) -> tuple[int, int, float, float] | None:
    """(inicio, final en muestras, volumen de la voz, del ruido) de lo que se dice en la grabación, o None."""
    paso = 160  # 10 ms
    n = len(audio) // paso
    if n < 10:
        return None
    rms = np.sqrt(np.mean(audio[:n * paso].astype(np.float32).reshape(n, paso) ** 2, axis=1))
    ruido = float(np.percentile(rms, 20))  # buena parte de la grabación es silencio
    pico = float(np.percentile(rms, 99))
    if pico < max(ruido * 4, 150):
        return None  # no se oye nada (o casi)
    umbral = max(ruido * 2.5, pico * 0.05, 60)
    # voz es lo que pasa el umbral durante 50 ms seguidos (así no cuentan chasquidos ni picos del ruido)
    fuerte = rms >= umbral
    seguidos = np.convolve(fuerte, np.ones(5), "valid") >= 5  # seguidos[i]: de i a i+4
    if not seguidos.any():
        return None
    marcas = np.where(seguidos)[0]
    inicio = max(int(marcas[0]) - 5, 0)
    final = int(marcas[-1]) + 5
    # la «s» final de «Jarvis» es flojita: se alarga mientras siga claramente por encima del ruido
    while final < n and rms[final] >= max(ruido * 1.8, 40):
        final += 1
    return inicio * paso, final * paso, pico, ruido


def revisar(audio: np.ndarray, con_jarvis: bool) -> str | None:
    """Si la grabación no vale, por qué (para decírselo al usuario); None si vale."""
    zona = donde_habla(audio)
    if not zona:
        return "No te he oído. Acércate al micrófono o habla un poco más alto."
    inicio, final, pico, ruido = zona
    if pico < 300:
        return "Te oigo muy flojito. Acércate al micrófono o sube su volumen."
    if pico < ruido * 4:
        return "Hay mucho ruido. Prueba en un sitio más tranquilo."
    if np.mean(np.abs(audio.astype(np.int32)) >= 32000) > 0.002:
        return "Te oigo saturado. Aléjate un poco del micrófono."
    if con_jarvis:
        if len(audio) - final < 0.25 * FRECUENCIA:
            return "Lo has dicho un poco tarde y se ha cortado. Repítelo justo al ver «Ahora»."
        if final - inicio > 2.2 * FRECUENCIA:
            return "Era demasiado largo. Di solo lo que sale en pantalla."
    return None


def grabar(segundos: float = SEGUNDOS) -> np.ndarray:
    """Graba del micrófono (16 kHz, mono)."""
    import pyaudio

    pa = pyaudio.PyAudio()
    try:
        flujo = pa.open(format=pyaudio.paInt16, channels=1, rate=FRECUENCIA, input=True, frames_per_buffer=TROZO)
        try:
            trozos = [flujo.read(TROZO, exception_on_overflow=False)
                      for _ in range(int(segundos * FRECUENCIA / TROZO))]
        finally:
            flujo.stop_stream()
            flujo.close()
    finally:
        pa.terminate()
    return np.frombuffer(b"".join(trozos), dtype=np.int16).copy()


# ---------------------------------------------------------------- aumentos

def _aumentar(audio: np.ndarray, final: int, r: np.random.RandomState, ruido_sala: np.ndarray) -> tuple[np.ndarray, int]:
    """Una copia distinta: otra velocidad, volumen, ruido o eco, y empezando en otro punto del trozo de 80 ms."""
    a = audio.astype(np.float32)
    f = r.uniform(0.92, 1.08)
    n = int(len(a) / f)
    a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
    final = int(final / f)
    if r.rand() < 0.35:  # eco de habitación
        largo = int(r.uniform(0.1, 0.4) * FRECUENCIA)
        ir = (r.randn(largo) * np.exp(-6.9 * np.arange(largo) / largo)).astype(np.float32)
        ir[0] = 1
        ir /= np.sqrt(np.sum(ir ** 2))
        a = np.fft.irfft(np.fft.rfft(a, len(a) + largo) * np.fft.rfft(ir, len(a) + largo))[:len(a)].astype(np.float32)
    if r.rand() < 0.6:  # más ruido: el de la habitación, o uno inventado
        if len(ruido_sala) > 1000 and r.rand() < 0.5:
            extra = np.resize(ruido_sala.astype(np.float32), len(a))
            extra = np.roll(extra, r.randint(len(extra)))
        else:
            extra = r.randn(len(a)).astype(np.float32)
            if r.rand() < 0.5:
                extra = np.cumsum(extra) * 0.05
                extra -= np.convolve(extra, np.ones(400) / 400, "same")
        voz = volumen(a) + 1e-6
        extra *= voz / (volumen(extra) + 1e-6) / (10 ** (r.uniform(8, 30) / 20))
        a = a + extra
    a *= r.uniform(0.35, 1.6)
    antes = r.randint(TROZO)  # que no caiga siempre igual en los trozos de 80 ms
    relleno = np.resize(ruido_sala.astype(np.float32), antes) if len(ruido_sala) else np.zeros(antes, np.float32)
    a = np.concatenate([relleno, a])
    return np.clip(a, -32768, 32767).astype(np.int16), final + antes


def _con_entrada(audio: np.ndarray, ruido_sala: np.ndarray) -> tuple[np.ndarray, int]:
    """Pone 1,2 s del ruido de la habitación delante, como cuando Jarvis lleva rato escuchando."""
    delante = int(1.2 * FRECUENCIA)
    relleno = np.resize(ruido_sala, delante) if len(ruido_sala) else np.zeros(delante, np.int16)
    return np.concatenate([relleno.astype(np.int16), audio]), delante


def ruido_de_sala(grabaciones: list[np.ndarray]) -> np.ndarray:
    """Los trozos más tranquilos de las grabaciones: el ruido de fondo de la habitación."""
    trozos = []
    for a in grabaciones:
        zona = donde_habla(a)
        if zona and zona[0] > 0.2 * FRECUENCIA:
            trozos.append(a[:max(zona[0] - 800, 0)])
    trozos = [t for t in trozos if len(t) > 1600]
    return np.concatenate(trozos) if trozos else np.zeros(0, np.int16)


def ejemplos(oido: Oido, audio: np.ndarray, jarvis: bool, copias: int, r: np.random.RandomState,
             sala: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Ventanas de una grabación (y de `copias` copias cambiadas) con su etiqueta: 1 las que acaban justo al
    terminar «Jarvis» (como al entrenar el modelo de siempre), 0 las de antes de empezar a hablar y todas las de
    las frases sin «Jarvis»."""
    zona = donde_habla(audio)
    if not zona:
        return np.zeros((0, 1536), np.float32), np.zeros(0, np.float32)
    inicio, final = zona[0], zona[1]
    X, y = [], []
    for c in range(copias + 1):
        b, fin = (audio, final) if c == 0 else _aumentar(audio, final, r, sala)
        b, delante = _con_entrada(b, sala)
        fin += delante
        ini = inicio + delante  # aproximado en las copias: solo se usa con margen
        tiempos, ventanas = oido.ventanas(b)
        d = (tiempos - fin) / FRECUENCIA
        if jarvis:
            pos = (d >= -0.08) & (d <= 0.32)
            neg = tiempos < ini - 0.1 * FRECUENCIA
        else:
            pos = np.zeros(len(d), bool)
            neg = tiempos >= ini
        neg &= tiempos >= int(0.6 * FRECUENCIA)
        X += [ventanas[pos], ventanas[neg]]
        y += [np.ones(pos.sum(), np.float32), np.zeros(neg.sum(), np.float32)]
    return np.concatenate(X), np.concatenate(y)


# ---------------------------------------------------------------- ajustar

def _base() -> tuple[dict, np.ndarray, np.ndarray, np.ndarray]:
    d = np.load(DATOS_BASE)
    pesos = {k: d[k].astype(np.float32) for k in ("W0", "b0", "W1", "b1", "W2", "b2")}
    tramos = d["tramos"]
    entreno = tramos[d["entreno"]].astype(np.float32).reshape(len(d["entreno"]), -1)
    calibrar = tramos[d["calibrar"]].astype(np.float32).reshape(len(d["calibrar"]), -1)
    return pesos, entreno, d["entreno_y"].astype(np.float32), calibrar


def ajustar(pesos: dict, Xu: np.ndarray, yu: np.ndarray, Xg: np.ndarray, yg: np.ndarray, pasos: int = 500,
            semilla: int = 0, lr: float = 2e-4, ancla: float = 1e-3, peso_tuyo: float = 1.0) -> dict:
    """Ajusta la red con lo del usuario y lo genérico mezclado en cada lote, sin alejarse mucho de la original."""
    r = np.random.RandomState(semilla)
    p = {k: v.copy() for k, v in pesos.items()}
    m = {k: np.zeros_like(v) for k, v in p.items()}
    v2 = {k: np.zeros_like(v) for k, v in p.items()}
    up, un = np.where(yu == 1)[0], np.where(yu == 0)[0]
    gp, gn = np.where(yg == 1)[0], np.where(yg == 0)[0]
    b1, b2 = 0.9, 0.999
    for t in range(1, pasos + 1):
        trozos = [Xu[r.choice(up, 48)], Xg[r.choice(gn, 160)], Xg[r.choice(gp, 24)]]
        etiquetas = [np.ones(48), np.zeros(160), np.ones(24)]
        pesos_lote = [np.full(48, peso_tuyo), np.full(160, 1.5), np.full(24, 0.5)]
        if len(un):
            trozos.append(Xu[r.choice(un, 48)])
            etiquetas.append(np.zeros(48))
            pesos_lote.append(np.full(48, 1.5))
        x = np.concatenate(trozos)
        g, _ = _gradientes(p, x, np.concatenate(etiquetas).astype(np.float32),
                           np.concatenate(pesos_lote).astype(np.float32))
        for k in p:
            g[k] = g[k] + ancla * (p[k] - pesos[k])  # que no olvide lo que sabía
            m[k] = b1 * m[k] + (1 - b1) * g[k]
            v2[k] = b2 * v2[k] + (1 - b2) * g[k] ** 2
            p[k] -= lr * (m[k] / (1 - b1 ** t)) / (np.sqrt(v2[k] / (1 - b2 ** t)) + 1e-8)
    return p


def umbrales(pesos_base: dict, p: dict, calibrar: np.ndarray, Xu_neg: np.ndarray) -> dict:
    """Para cada nivel, el umbral con el que salta en falso (con voces que no ha oído) como mucho tan a menudo
    como el modelo de siempre."""
    base = adelante(pesos_base, calibrar)
    nuevo = np.sort(adelante(p, calibrar))
    propios = adelante(p, Xu_neg) if len(Xu_neg) else np.zeros(0)
    resultado = {}
    for nivel in NIVELES:
        falsos = int(np.sum(base >= UMBRAL_BASE[nivel]))
        # el valor que dejan por encima solo `falsos` ventanas
        u = float(nuevo[-falsos - 1]) + 1e-6 if falsos < len(nuevo) else 0.5
        if len(propios):  # y que tampoco salte con lo que has dicho sin «Jarvis»
            u = max(u, float(np.percentile(propios, 99.5)) + 1e-6)
        resultado[nivel] = float(np.clip(max(u, UMBRAL_BASE[nivel] - 0.2), 0.5, 0.9999))
    return resultado


def _puntos(oido: Oido, p: dict, audio: np.ndarray, sala: np.ndarray) -> np.ndarray:
    b, _ = _con_entrada(audio, sala)
    b = np.concatenate([b, np.resize(sala, int(0.5 * FRECUENCIA)) if len(sala) else np.zeros(8000, np.int16)])
    return adelante(p, oido.ventanas(b)[1])


def entrenar(grabaciones: list[np.ndarray], con_jarvis: list[bool], nivel: str = "alta",
             avance=lambda texto: None) -> dict:
    """Aprende la voz del usuario y lo guarda. Devuelve cuántas de sus grabaciones reconocía antes y ahora
    (cada una comprobada con un modelo que no la había oído)."""
    inicio_t = time.time()
    oido = Oido()
    pesos, Xg, yg, calibrar = _base()
    sala = ruido_de_sala(grabaciones)
    con = [i for i, j in enumerate(con_jarvis) if j]
    sin = [i for i, j in enumerate(con_jarvis) if not j]
    nivel = nivel if nivel in NIVELES else "alta"
    r = np.random.RandomState(0)
    por_grabacion = []
    for i, (audio, jarvis) in enumerate(zip(grabaciones, con_jarvis)):
        avance(f"Escuchando tus grabaciones ({i + 1} de {len(grabaciones)})…")
        por_grabacion.append(ejemplos(oido, audio, jarvis, 12, r, sala))

    def juntar(cuales):
        return (np.concatenate([por_grabacion[i][0] for i in cuales]),
                np.concatenate([por_grabacion[i][1] for i in cuales]))

    # Prueba justa: se quita una parte de las grabaciones, se aprende con el resto y se prueba con la quitada
    grupos = [con[i::4] for i in range(4)]
    antes = despues = 0
    for n, fuera in enumerate(grupos):
        avance(f"Comprobando ({n + 1} de {len(grupos)})…")
        Xu, yu = juntar([i for i in range(len(grabaciones)) if i not in fuera])
        p = ajustar(pesos, Xu, yu, Xg, yg, semilla=n)
        u = umbrales(pesos, p, calibrar, Xu[yu == 0])
        for i in fuera:
            antes += _detecta(_puntos(oido, pesos, grabaciones[i], sala), UMBRAL_BASE[nivel], SEGUIDAS[nivel])
            despues += _detecta(_puntos(oido, p, grabaciones[i], sala), u[nivel], SEGUIDAS[nivel])

    avance("Aprendiendo tu voz…")
    Xu, yu = juntar(range(len(grabaciones)))
    # Tres ajustes con distinto azar, promediados: sale más estable que uno solo
    varios = [ajustar(pesos, Xu, yu, Xg, yg, semilla=k) for k in (101, 102, 103)]
    p = {k: np.mean([v[k] for v in varios], axis=0).astype(np.float32) for k in pesos}
    u = umbrales(pesos, p, calibrar, Xu[yu == 0])
    falsos = {nivel_: float(np.mean(adelante(p, calibrar) >= u[nivel_])) for nivel_ in NIVELES}
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    temporal = RUTA.with_suffix(".tmp.npz")
    np.savez(temporal, **p, umbrales=np.array([u[n_] for n_ in NIVELES], np.float32),
             fecha=time.strftime("%Y-%m-%d %H:%M"), antes=antes, despues=despues, pruebas=len(con))
    temporal.replace(RUTA)
    return {"antes": antes, "despues": despues, "pruebas": len(con), "umbrales": u, "falsos": falsos,
            "segundos": round(time.time() - inicio_t, 1), "ventanas": int(len(yu)), "sin_jarvis": len(sin)}


class Modelo:
    """El modelo aprendido, para el detector: puntúa cada ventana como jarvis_es."""

    def __init__(self, ruta: Path | None = None):
        d = np.load(ruta or RUTA)
        self.pesos = {k: d[k].astype(np.float32) for k in ("W0", "b0", "W1", "b1", "W2", "b2")}
        self.umbrales = dict(zip(NIVELES, (float(x) for x in d["umbrales"])))

    def __call__(self, ventana: np.ndarray) -> float:
        return float(adelante(self.pesos, ventana.reshape(1, -1).astype(np.float32))[0])
