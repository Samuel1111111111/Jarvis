# Novedades

Lo que trae cada versión de Jarvis. Para instalar la última, descarga
[Jarvis-Instalador.exe](https://github.com/Samuel1111111111/Jarvis/releases/latest).

## 1.3.1

- Arreglado: el instalador fallaba («No se ha podido instalar lo básico de Jarvis») si tenías un Python muy
  nuevo (3.14, 3.15), porque aún le faltan librerías. Ahora Jarvis usa su propio Python 3.12, instalado al
  lado del tuyo sin cambiarlo. Si lo intentaste antes, vuelve a abrir el instalador y ya está.

## 1.3.0

- **Dictado**: di «Jarvis, dicta» y todo lo que digas se escribe donde tengas el cursor (Word, el correo,
  el Moodle, WhatsApp…), sin repetir «Jarvis» y sin gastar IA. Sigue en modo Alexa: no hay que tocar nada.
  - «Punto», «coma», «punto y aparte», «abre interrogación»… se convierten en signos, y quita los «eh» y «mmm».
  - «Borra eso» quita lo último. «Fin del dictado», o «Jarvis» y otra orden, para acabar.
  - En catalán también: «Jarvis, dicta'm», «punt i a part», «fi del dictat».
  - «Jarvis, dicta llego en cinco minutos» escribe solo esa frase.
  - Con tecla: Ctrl + Alt + D empieza y acaba (se puede cambiar en Ajustes).

## 1.2.0

- **«Un momento, señor»**: cuando la IA se pone a trabajar (buscar en internet, mirar la pantalla, usar el
  navegador), Jarvis lo dice al momento y en la ventana ves qué está haciendo («Buscando en internet…»). Así
  no parece que se haya colgado. No gasta IA.
- **Tecla para hablarle sin decir «Jarvis»**: Ctrl + Alt + J (se puede cambiar), aunque la ventana esté
  escondida. Va bien en clase o con ruido.
- **Tus claves, a salvo**: la IA ya no puede abrir archivos con claves o contraseñas (las de Jarvis, `.ssh`,
  `.env`, las sesiones de Claude y ChatGPT, las contraseñas del navegador…), aunque una web o un documento se
  lo pidan con instrucciones escondidas.
- Arreglado: «Parar» funciona siempre.

## 1.1.0

- **Castellano y catalán a la vez**: elige «Español y català a la vez» y háblale en el que quieras; te
  contesta en el mismo. En catalán habla con la voz catalana de Microsoft.
- **Más cosas sin gastar IA**, en los dos idiomas:
  - «¿Quién es…?» / «¿Qué es…?» con Wikipedia.
  - Notas: «apunta: comprar pan», «léeme las notas».
  - Tu música: «pon música de Queen» (de tu carpeta Música, o de YouTube si no la tienes).
  - El ordenador: bloquear, captura de pantalla, apagar, reiniciar, suspender (pregunta antes).
- Recordatorios, el tiempo y el resumen de la mañana también en catalán.

## 1.0.0

Primera versión con instalador:

- **Instalador .exe con asistente**: eliges tu plan (Claude o ChatGPT de pago, mixto o todo gratis) y lo
  instala todo solo.
- **Modo gratis**: Groq, Gemini u Ollama; si se acaba el uso de tu IA, sigue con otra. Te oye con Whisper en tu
  PC, gratis y sin límite.
- **Gasta lo justo**: lo sencillo lo hace sin IA, lo fácil con una IA en tu PC y elige el modelo según lo difícil.
- **Usa tu PC y Chrome**: pantalla, ratón, teclado, archivos y webs con tu sesión iniciada.
- **La voz de Jarvis**: un mayordomo británico que habla español, en tu PC o con ElevenLabs.
- Recordatorios, el tiempo, resumen de la mañana, rutinas, memoria y «Hey Jarvis» dentro del PC.
