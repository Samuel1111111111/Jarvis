# Modelo para oír «Jarvis» en el PC

`jarvis_es.onnx` es el modelo que usa *Ajustes → Detectar «Jarvis» en el PC* (ver `DetectorJarvis` en `voz.py`).
Entiende «Jarvis» a secas dicho en castellano (con la j de «jamón»), en catalán o en inglés, y también con
saludos delante («oye Jarvis», «hola Jarvis», «escolta Jarvis», «hey Jarvis»).

Los modelos de openWakeWord y de otros proyectos solo entienden la pronunciación inglesa («yárvis»). Dicho en
castellano lo oían entre 1 y 4 veces de cada 100.

## Cómo funciona

Funciona sobre [openWakeWord](https://github.com/dscripka/openWakeWord): usa su modelo de audio para sacar
características de cada 80 ms y mira los últimos 1,28 segundos (16 × 96 números). Es una red pequeña:
1536 → 64 → 32 → 1. Da, de 0 a 1, lo seguro que está de haber oído «Jarvis».

Jarvis no le hace caso a la primera:
- Pide un mínimo de seguridad durante 2 o 3 trozos seguidos de 80 ms, según *Cómo de fácil reacciona a «Jarvis»*.
- Después pasa a texto los últimos 2,5 segundos y lo que dices a continuación, y solo atiende si en ese texto
  está «Jarvis». Así, nombres parecidos («Travis», «Javier», «Harvard») no lo activan.

## Cómo se entrenó

1. **Voces sintéticas** con [Kokoro](https://github.com/hexgrad/kokoro) (licencia Apache 2.0), con
   [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx):
   - 1.600 frases con «Jarvis», en castellano (60 %), catalán (15 %) e inglés (25 %), y 1.520 sin él.
   - Las frases sin «Jarvis» van cargadas de palabras parecidas («Javier», «Travis», «jardín», «Harvard»,
     «Xavi», «jarabe»…).
   - Voces de los 54 timbres de Kokoro y mezclas entre ellos, a distintas velocidades.
2. **Aumentos**:
   - cambios de volumen y de tono;
   - eco de habitación y ruido;
   - voz y música de fondo, con fragmentos de LibriSpeech y música de los ejemplos de librosa.
3. **Clasificador** de scikit-learn (MLP), con la normalización metida dentro de la primera capa, guardado a
   mano en ONNX con la misma forma que los modelos de openWakeWord.

## Cómo se probó

Se probó con 50 voces que no se usaron al entrenar, con ruido y música de fondo distintos:

| Cómo de fácil reacciona | Umbral | Seguidas | Castellano | Catalán | Inglés | Salta en voz real y música |
|---|---|---|---|---|---|---|
| Fácil (`alta`) | 0,9 | 2 | 96 % | 90 % | 96 % | 2 veces en 15 min |
| Normal | 0,98 | 2 | 95 % | 88 % | 93 % | 1 vez en 15 min |
| Solo si lo entiende bien (`estricta`) | 0,995 | 3 | 90 % | 85 % | 89 % | 0 en 15 min |

Con 21 minutos seguidos de frases llenas de nombres parecidos, salta entre 4 y 22 veces, según el nivel. Esas
veces las para la comprobación con el texto.

Son voces sintéticas: con tu voz y tu micrófono puede ir algo distinto. Si no te reconoce bien, pon *Fácil*.

## Licencia

El modelo es de Jarvis, con la misma licencia MIT que el resto. Para funcionar necesita openWakeWord y sus
modelos de audio, que tienen su propia licencia.
