# Diccionarios de castellano y catalán

Jarvis los usa para entenderte mejor (ver `diccionario.py`):

- **es.txt.gz**: unas 248.000 palabras del castellano.
- **ca.txt.gz**: unas 136.000 palabras del catalán.

Cada línea es `palabra<TAB>frecuencia`. La frecuencia va en escala zipf multiplicada por 10: 70 es «de», 50 es
«ordenador» y 13 es una palabra muy rara.

## De dónde salen

Salen de [wordfreq](https://github.com/rspeer/wordfreq) 3.1.1, de Robyn Speer. Son las listas «large» de cada
lengua, solo con palabras de letras y con frecuencia zipf de 1,3 o más.

Los datos de wordfreq tienen la licencia
[Creative Commons Atribución-CompartirIgual 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Por eso estos
dos archivos también la tienen, y no la licencia MIT del resto de Jarvis. Puedes copiarlos y cambiarlos si citas
la fuente y los compartes con la misma licencia.

wordfreq junta frecuencias de muchas fuentes de texto. Los créditos de todas están en su página.
