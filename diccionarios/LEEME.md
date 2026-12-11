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

## Los correctores de LibreOffice

Las listas de wordfreq traen las palabras que más se usan, pero no todas las formas de cada verbo. Por ejemplo,
casi no traen las que llevan pronombres pegados («pónmelo», «apágalo», «obriu-lo», «recorda'm»). Para eso,
Jarvis usa también los diccionarios del corrector ortográfico de LibreOffice, leídos con
[spylls](https://github.com/zverok/spylls) (licencia MPL 2.0):

- **es_ES.zip**: `es_ES.aff` y `es_ES.dic`, el diccionario de castellano de España del proyecto
  [RLA-ES](https://github.com/sbosio/rla-es), de Santiago Bosio, en la versión de LibreOffice 24.2. Licencia: a
  elegir entre GPL 3 o posterior, LGPL 3 o posterior y MPL 1.1 o posterior. Aquí se usa bajo la MPL.
- **ca.zip**: `ca.aff` y `ca.dic`, el diccionario de catalán de
  [Softcatalà](https://github.com/Softcatala/catalan-dict-tools), versión 3.0.8. Licencia: GPL 2 o posterior y
  LGPL 2.1 o posterior.

Van tal cual, sin cambios, solo comprimidos en zip. Si una palabra no está en las listas pero el corrector la da
por buena, cuenta como una palabra que existe, aunque sea rara.

El de catalán ocupa unos 170 MB de memoria, así que solo se carga si hablas en catalán (*Ajustes → Idioma*).
