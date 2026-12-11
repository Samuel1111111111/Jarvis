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

## Enseñarle tu voz

*Ajustes → Enseñarle mi voz* ajusta este mismo modelo a tu voz, en tu PC y sin internet (ver `personal.py`):

1. Grabas «Jarvis» 8 veces (a secas y con saludos) y 2 frases sin él. Si una grabación no vale (no se oye, hay
   mucho ruido o se corta), te pide repetirla.
2. De cada grabación salen 12 copias distintas (otra velocidad, volumen, eco, ruido inventado o el de tu
   habitación). Las ventanas que acaban justo al terminar «Jarvis» cuentan como «sí»; lo de antes de hablar y
   las frases sin «Jarvis», como «no».
3. Se ajusta la red con eso mezclado con unas 19.000 ventanas de otras voces que trae la app
   (`ajustar_jarvis.npz`: los pesos de `jarvis_es.onnx` y ventanas de 16 × 96 sacadas de los datos de
   entrenamiento y de prueba). Así no olvida lo que sabía ni empieza a saltar con cualquier cosa. Además, se le
   impide alejarse mucho de la red original. Se ajusta 3 veces con distinto azar y se promedian las 3 redes:
   sale más estable que una sola.
4. Para cada nivel de *Cómo de fácil reacciona*, busca el umbral con el que salta en falso, con voces que no ha
   oído, como mucho tan a menudo como el modelo de siempre.
5. Para decirte si ha servido, aprende 4 veces dejando fuera 2 de tus grabaciones cada vez, y mira si
   reconoce las que no ha oído.

Se guarda en `jarvis_personal.npz` (unos 400 KB), en la carpeta de datos de Jarvis. Tus grabaciones no se
guardan.

### Cómo se probó

Con 4 «personas» simuladas con voces que el modelo no oyó al entrenar, cada una con su micrófono: voz más grave
con micrófono de teléfono y eco; voz más aguda con mucho ruido; eco fuerte con micrófono malo; y una normal.
Se le enseñó a cada una con sus 10 grabaciones y se probó con otras 30 órdenes («Jarvis, abre YouTube»…) y 30
frases sin «Jarvis» llenas de nombres parecidos, todo grabado aparte. Sumando las 4:

| Cómo de fácil reacciona | Oye «Jarvis», antes → después | Salta con frases sin «Jarvis», antes → después |
|---|---|---|
| Fácil | 89 → 112 de 120 | 7 → 14 de 120 |
| Normal | 81 → 103 de 120 | 2 → 6 de 120 |
| Solo si lo entiende bien | 57 → 89 de 120 | 2 → 2 de 120 |

Donde más gana es donde el modelo de siempre fallaba (eco con micrófono malo: de 12 a 28 de 30 en *Fácil*). Con
la voz normal ya lo oía casi todo, y queda igual o mejor. Lo que salta de más lo frena la comprobación con el
texto. Si después de enseñarle salta solo, pon *Normal*.

## Licencia

El modelo es de Jarvis, con la misma licencia MIT que el resto. Para funcionar necesita openWakeWord y sus
modelos de audio, que tienen su propia licencia.
