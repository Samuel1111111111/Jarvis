# Novedades

Lo que trae cada versión de Jarvis. Para instalar la última, entra en
[Releases](https://github.com/Samuel1111111111/Jarvis/releases/latest) y descarga la de tu sistema.

## 1.15.0

- **La app de Android se actualiza sola, encima**, sin borrarla ni perder los ajustes, como en el PC. La primera vez,
  Android pide un permiso; desde Android 12, las siguientes se ponen al salir de la app, y en los de antes confirmas
  con un toque. También con «actualízate» o en *Ajustes → Buscar actualizaciones*.
  **Esta versión hay que instalarla a mano una última vez** (encima de la que tienes, sin borrarla).
- **El móvil obedece muchas más órdenes sin IA**, en castellano, catalán e inglés:
  - Dice lo que le mandes: «di Darío pesado», «dile a Darío que es un pesado», «di hola a Ana», «di hola tres veces», «repite».
  - «Pausa», «siguiente canción», «pon el volumen al 40», «¿cuánta batería queda?», «haz una foto», «llévame a Girona».
  - «¿Cuánto es 25 por 4?», «cara o cruz», «tira un dado», «dime un número del 1 al 10», «elige entre pizza y pasta».

## 1.14.1

Repaso de todo el código (PC, ventana, instalador y Android) y arreglo de los fallos encontrados.

- **Ya no se queda sordo.** Si se desenchufaba el micrófono, se iban los auriculares Bluetooth o el PC se suspendía,
  Jarvis dejaba de oírte hasta que lo reiniciabas; lo mismo si fallaba una orden. Ahora lo dice y vuelve solo.
- **Preguntas de permiso**:
  - Si pedías algo escribiendo y tenías micrófono, la pregunta «¿Lo hago?» fallaba. También valen ya los botones.
  - «Claro que no», «siguiente» o «silencio» ya no cuentan como un «sí».
  - Se ve escrito el comando de verdad que va a ejecutar. Abrir un programa descargado (.exe, .bat…) pide permiso, y
    la IA no puede poner nada en las carpetas de arranque.
- **Recordatorios**: «a las 12 de la noche», «a las 5 y 10», «pasado mañana», «el viernes a las 10», «en una hora y 20
  minutos» y «la reunión de 2 horas» se ponen bien (antes, a otra hora o sin avisar). «Cancela el recordatorio de la
  pizza» quita ese y no otro. «Recuérdame quedar con Ana» ya no se apunta como «dar con Ana».
- **Dictado**: «dos puntos» escribía un punto; ahora escribe «:».
- **Notas**: «apunta reunión a las 10:30» se guarda con sus tildes y mayúsculas.
- **Rutinas**: las que no necesitan IA funcionan aunque no haya ninguna configurada, y «busca un cine» ya no lanza la
  rutina «cine».
- **Despedidas**: «escribe una carta de adiós» ya no cierra la conversación.
- **Ajustes**: si el PC se apagaba mientras guardaba, Jarvis no volvía a abrirse. Ahora se guardan de golpe y, si
  el archivo está roto, lo aparta y arranca.
- **La IA**: si el chat guardado de Claude o ChatGPT ya no existe, empieza otro con lo último hablado; si cancelas, no
  sigue otra IA por su cuenta; en inglés y catalán también elige bien entre la IA ligera y la completa.
- **Inglés**: no se «corrigen» palabras con el diccionario español, la voz de Windows es inglesa, y alarmas a las 5 de
  la mañana ya no se ponen a las 5 de la tarde. «Enseñarle tu voz» pide frases en inglés.
- **Mac y Linux**: la rueda del ratón se movía 120 veces de más.
- **Android**: ya no se cierra con una hora imposible, no se atasca pidiendo permiso de contactos, entiende «las 12 de
  la noche» y «la una menos cuarto», y dice si el fallo es que el reloj del móvil no coincide con el del PC.

## 1.14.0

- **Jarvis en inglés.** En *Ajustes → Idioma*, **English**:
  - La ventana entera se pone en inglés (ajustes, paneles, avisos, la bandeja) y vuelve al español al cambiarlo.
  - Te entiende en inglés: la hora, recordatorios («remind me in 10 minutes to…»), temporizadores, el tiempo,
    tu música, notas, Wikipedia en inglés, apagar o bloquear el PC… sin gastar IA, igual que en castellano.
  - La IA te contesta en inglés, de mayordomo británico, con la voz «Ryan» de Microsoft.
  - Dictado en inglés: «comma», «period», «new paragraph», «question mark», «scratch that», «end dictation».
  - Si el ordenador está en inglés, Jarvis empieza en inglés. El instalador de Windows va en inglés si Windows
    lo está, y deja Jarvis en inglés.
  - **La app de Android también**: órdenes del móvil en inglés («set an alarm for 7:30 am», «call mum», «turn on
    the flashlight»…), la app en inglés y voz inglesa. Empieza en inglés si el móvil lo está.
  - Guía completa en inglés: [README.en.md](README.en.md).
- **Dictado**: «cierra interrogación» seguido de «nuevo párrafo» ya no se come el salto de línea.

## 1.13.1

- **Gasta mucho menos plan de Claude en cosas sencillas.** Una pregunta tonta («¿qué tal estás?») leía unos
  40.000 tokens; ahora, unos 3.300. Las tareas en Chrome o en el PC, la mitad.
  - Lo que no necesita manejar Chrome ni el PC (charlar, preguntas, abrir algo, el volumen…) va **ligero**:
    sin cargar esas herramientas (solo Claude in Chrome ya son unos 12.000 tokens en cada paso) y con Haiku o
    Sonnet según lo difícil que sea. Si hacía falta Chrome o el PC, Jarvis lo repite con todo.
  - Claude entrega la respuesta a la primera. Antes la escribía como texto y Claude Code le pedía repetirla,
    así que cada orden se releía dos veces.
  - Claude Code ya no carga tus conectores de claude.ai, plugins, skills ni comandos en Jarvis, que no los usa.
  - [Cómo funciona](README.md#gastar-menos-y-el-modo-gratis).

## 1.13.0

- **Jarvis en Android.** Nueva app para el móvil, `Jarvis-Android.apk`:
  - Lo del móvil lo hace sola, sin IA y en castellano o catalán: alarmas, temporizadores, linterna, volumen,
    llamar, WhatsApp, música (Spotify, YouTube), buscar y abrir apps.
  - Para lo demás, le pregunta a **tu PC** por la wifi de casa, con tu plan de Claude, tus atajos y tu memoria.
    También le puedes pedir cosas al PC: «pon música en el PC». O usa Groq o Gemini gratis, también de reserva
    cuando estás fuera de casa.
  - Se puede poner como asistente del móvil: mantienes pulsado el botón de inicio y te escucha.
  - En el PC, *Ajustes → Jarvis en el móvil*. Va cifrado y firmado, solo por tu red, y está apagado hasta que lo
    activas. [Cómo funciona](README.md#jarvis-en-el-móvil).
- **Rutinas a una hora** (idea de las tareas programadas de [OpenJarvis](https://github.com/open-jarvis/OpenJarvis)):
  en cada rutina, *Sola a las* y los días. Por ejemplo, «noticias» a las 8:00 de lunes a viernes. Si el PC estaba
  dormido, la hace al despertar (hasta una hora tarde).
- **Noticias en el resumen de la mañana** (como su *morning digest*): tres titulares de Google Noticias en tu
  idioma, o del RSS que quieras. Se quita en *Ajustes → Tu día*.
- **Cómo quieres que te llame**: pon «señor» (o tu nombre) en *Ajustes → Tu día*. Te saluda así por la mañana y
  la IA lo usa de vez en cuando, no en cada frase.

## 1.12.1

- **Gasta bastante menos plan de Claude.**
  - Las tareas en Chrome o en el PC (leer el correo y el Moodle, hacer un resumen…) van con Sonnet y esfuerzo
    medio aunque sean largas. Antes, palabras como «resumen» las mandaban a Opus con esfuerzo alto. Son muchos
    pasos, y cada uno relee todo, así que eran lo que más gastaba. Si hay código, sigue con tu modelo.
  - En un mismo chat ya no baja de Opus a Sonnet. Al cambiar de modelo no sirve la caché y relee todo lo hablado
    a precio completo, así que bajar costaba más que seguir.
  - Si una tarea deja el chat muy largo, lo siguiente va en un chat nuevo con solo lo último que hablasteis.
  - En Chrome, Claude lee el texto de las páginas en vez de hacer capturas siempre que puede.
- «Resumen del día, fin de la orden»: el «fin de la orden» del final ya no cuenta. Antes, con eso pegado, el
  resumen del día (que Jarvis hace solo, sin IA) acababa en Claude.

## 1.12.0

- **Enséñale tu voz.** En *Ajustes*, debajo de *Detectar «Jarvis» en el PC*, el botón *Enseñarle mi voz*:
  - Dices «Jarvis» 8 veces y 2 frases sin él. Si una grabación no vale (muy flojita, mucho ruido, cortada),
    te pide repetirla.
  - En un minuto, en tu PC y sin internet, ajusta el modelo de «Jarvis» a tu voz, tu micrófono y tu
    habitación. Tus grabaciones no se guardan, solo lo aprendido. *Olvidar mi voz* lo borra.
  - Donde más ayuda es donde el modelo de siempre falla: micrófonos malos, eco, voces muy graves o agudas. En
    las pruebas, con eco y un micrófono malo pasó de oír «Jarvis» 12 de 30 veces a 28 de 30.
    [Cómo se probó](modelos/LEEME.md#cómo-se-probó-1).
- **Claude in Chrome con varios perfiles de Chrome.** La extensión solo funciona en el perfil donde está
  instalada, y Jarvis abría Chrome con el último que usaste. Ahora busca el perfil que tiene la extensión y abre
  Chrome con él. Si ya tienes Chrome abierto con otro perfil, abre una ventana del bueno.
  - Si tienes la extensión en varios perfiles, o en ninguno, elige en *Ajustes → Perfil de Chrome que usa
    Jarvis*. Si no la encuentra, te da el enlace para instalarla.
  - Si aun así Claude no conecta con Chrome, te dice qué revisar.

## 1.11.1

- **La voz de Jarvis en tu PC, más rápida con tarjeta NVIDIA**: usa TF32, que en las RTX 30 y más nuevas hace las
  cuentas bastante más deprisa, casi sin diferencia en el sonido.
- **Dice por qué va lenta.** En *Ajustes → Voz de Jarvis* pone qué tarjeta usa, cuánta memoria le queda libre y
  cuánto tarda por cada segundo que habla.
  - Si la memoria de la tarjeta está llena (la IA del PC, Whisper y la voz a la vez), Windows tira de la memoria
    normal del PC y todo va varias veces más lento. Jarvis te lo dice y te propone cómo dejarle sitio.

## 1.11.0

- **Entiende mejor «Hola, Jarvis».** Cuando Google escribe un nombre inglés sin la s («Hola Harvey»,
  «oye Jervi»), justo después de un saludo cuenta como «Jarvis».
- **Diccionario más completo.** Además de las listas de palabras, Jarvis lleva los diccionarios del corrector de
  LibreOffice en castellano y catalán. Conocen todas las formas de cada verbo, también con pronombres pegados
  («pónmelo», «búscamelo», «quítamela», «obriu-lo», «recorda'm»). Antes, esas palabras contaban como inventadas,
  y a veces Jarvis elegía otra frase que no era la que habías dicho.
  - El de catalán solo se carga si hablas en catalán (ocupa unos 170 MB de memoria).
- **Whisper ya no tira frases cortas** como «Hola, Jarvis»: antes bastaba con que dudara un poco para
  descartarlas.
- Si tienes tarjeta NVIDIA y usas Google, *Ajustes → Cómo te oye* te propone Whisper con el modelo «El mejor».

## 1.10.0

- **Detectar «Jarvis» en el PC ahora entiende «Jarvis» a secas**, dicho en castellano, en catalán o en inglés.
  Antes había que decir «Hey Jarvis» en inglés: dicho en castellano, lo oía entre 1 y 4 veces de cada 100.
  - Lleva un modelo propio entrenado para Jarvis: con voces que no oyó al entrenar, acierta el 96 % de las veces
    en castellano y el 90 % en catalán.
  - Para no activarse con «Travis» o «Javier», cuando cree oír «Jarvis» pasa a texto esos últimos segundos y
    comprueba que lo has dicho.
  - *Cómo de fácil reacciona a «Jarvis»* también ajusta lo seguro que tiene que estar.
  - Cómo se entrenó y cómo se probó: [modelos/LEEME.md](modelos/LEEME.md).
- Arreglado: después de oír «Jarvis», el detector del PC podía volver a saltar solo, porque se quedaba con el
  «Jarvis» anterior en memoria.

## 1.9.1

- **La voz de Jarvis en tu PC usa de verdad tu tarjeta NVIDIA.** A veces se instalaba la versión de PyTorch
  que solo usa el procesador (o una que no sirve para las RTX 50), y la voz iba muy lenta.
  - En *Ajustes → Voz de Jarvis* ahora pone si usa tu tarjeta o el procesador.
  - Si tienes NVIDIA y usa el procesador, Jarvis te avisa, y el botón **Arreglar la voz del PC** lo instala bien
    y la vuelve a cargar, sin reinstalar Jarvis.
  - Si la tarjeta no funciona con la versión instalada, usa el procesador en vez de fallar.
  - El instalador comprueba al final que la voz calcula en la tarjeta.

## 1.9.0

- **Habla antes.** Las respuestas largas se dicen frase a frase: la primera suena mientras prepara las
  siguientes. La entonación entre frases sigue siendo natural.
- **La voz de Jarvis en tu PC**:
  - prepara al encender las frases que más dice («¿Sí?», «Un momento, señor»…), y suenan al momento;
  - corta el principio de las respuestas largas por una coma, para empezar a hablar antes;
  - si tu PC va más lento que la voz (por ejemplo, sin tarjeta NVIDIA), te lo dice una vez y te propone otra voz;
  - si al encender aún se está cargando, te dice por qué suena otra voz.
- **ElevenLabs**:
  - si tu cuenta no tiene la voz «Jarvis», busca la más parecida una vez y la guarda en Ajustes;
  - cada error se explica: clave no válida, sin cupo, «actividad inusual» (suele ser la VPN), falta el
    permiso «Text to Speech», voz solo de pago o servidor saturado;
  - si falla a media respuesta, otra voz sigue donde lo dejó, sin repetir.
- **Confunde menos palabras.** El diccionario de la 1.8.0 cambiaba nombres propios y palabras poco comunes por
  otras más frecuentes. Ahora solo corrige lo que de verdad no existe.
- **No se pierde lo que dices** mientras espera «Jarvis»: escucha sin huecos mientras pasa a texto la frase
  anterior, y junta «Jarvis» y la orden si las dices en dos frases.
- Con música o con la voz de Jarvis por los altavoces, el micrófono ya no se vuelve «sordo».
- **Salir desde el icono del reloj cierra Jarvis del todo**, aunque algo se haya quedado colgado.

## 1.8.1

- **Logo nuevo**: el núcleo de la pantalla (una esfera de puntos de luz con anillos) sobre un cuadrado oscuro.
  Se ve bien en barras de tareas claras y oscuras.
- **Windows**: la barra de tareas ya muestra el logo de Jarvis y no el de Python. Los accesos directos se
  rehacen al actualizar. Si tenías Jarvis anclado a la barra de tareas, desáncalo y vuelve a anclarlo.
- **La clave de ElevenLabs se puede cambiar y borrar**: ahora está siempre a la vista en *Ajustes → Voz de
  Jarvis*, uses la voz que uses. Dice cómo acaba la guardada, tiene botones **Ver** y **Borrar**, y al guardar
  comprueba con ElevenLabs que existe. Una clave mal copiada ya no se guarda.
- El aviso «La clave de ElevenLabs no vale» ya dice dónde cambiarla.
- La clave de la IA (ChatGPT, Groq, Gemini) también tiene botón **Borrar**.

## 1.8.0

- **Te entiende mejor en castellano y en catalán.** Jarvis lleva dentro los diccionarios completos de las dos
  lenguas (unas 248.000 y 136.000 palabras) y ya no confunde tanto las palabras:
  - Con **«Español y català a la vez»** y Google, escucha cada frase en los dos idiomas a la vez y se queda con
    la que tiene sentido. Antes solo escuchaba en castellano, y por eso escribía mal el catalán.
  - Con Whisper, si duda entre castellano y catalán, escribe la frase en los dos y elige con el diccionario.
  - Entre las frases que duda el reconocimiento, se queda con la que está hecha de palabras de verdad.
  - **Corrige hacia tus palabras**: tus atajos, tus rutinas y los programas más usados. «pon espotifai» →
    «pon spotify», «obre el mudel» → «obre el moodle».
  - Acierta mejor en qué idioma le hablas, para contestarte en el mismo.

## 1.7.0

- **Pantalla nueva, como ver a través de un casco**: la bola en el centro dentro de una mira de análisis,
  paneles holográficos inclinados a los lados, una ciudad de noche al fondo con un suelo de rejilla en 3D que
  avanza, y un dock abajo con los accesos.
- **Pantalla completa**: con **F11**, con el botón ⛶ de arriba o desde el dock. En *Ajustes → Ventana* puedes
  hacer que se abra siempre así. **Esc** la quita.
- **Paneles nuevos**:
  - **Estado del sistema**: procesador, memoria, disco, red y batería.
  - **Entorno**: el tiempo de ahora en tu ciudad.
  - **Asistente de voz**: una onda que se mueve con su voz.
  - **Pendiente**: tus próximos recordatorios.
  - **Hoy**: cuántas órdenes le has dado y cuántas ha hecho sin gastar tu IA.
- **Dock**: atajos, rutinas (púlsala y la hace), hablar, chat nuevo, ajustes y pantalla completa.
- Al poner el ratón sobre un panel o al escribir, la pantalla deja de mecerse para que aciertes al pulsar.
- Todo lo que se pulsa se comprueba ahora en las pruebas, a varios tamaños y mientras habla.

## 1.6.1

- Arreglado: en la 1.6.0 no se podía escribir en la conversación ni pulsar los atajos (los paneles girados en
  3D no recibían los clics).

## 1.6.0

- **El núcleo, en 3D como en la peli**: ahora es una esfera de luz hecha de puntos, con anillos que giran a su
  alrededor en distintas direcciones. Al abrir Jarvis, los puntos vuelan y se juntan para formarla.
- **Se mueve al ritmo de su voz**: Jarvis mide lo fuerte que suena cada trozo de lo que dice, y la bola se
  infla, late y se balancea a la vez que él. Al pensar, una franja de luz la recorre; al escucharte, ondea.
- **La ventana también es 3D**: los paneles se inclinan como pantallas holográficas, todo sigue un poco al ratón
  y se mece mientras habla. Las respuestas aparecen «descifrándose» y una línea de luz barre la pantalla.
- **Tócala o gírala**: un toque en la bola y te escucha (o se calla, si estaba hablando); arrástrala para
  darle vueltas.
- Si el ordenador va justo, *Ajustes → Colores de la ventana → Efectos 3D* deja la ventana quieta.

## 1.5.0

- **Córtale mientras habla**: «Jarvis, para», «calla», «basta» o «prou» y se calla al momento; «Jarvis, mejor
  abre YouTube» y deja lo que hacía para hacer lo nuevo. No se confunde con su propia voz por los altavoces.
  El botón *Parar* también le corta la voz. Se puede apagar en Ajustes.
- **Te entiende con tu acento**: «Sharvis» (Argentina), «Jalvis» (Caribe), «Jarvi» (Andalucía), «Xàrvis»
  (catalán), «Jahvis» (inglés), «Jorvis», «Járavis»… Tiene en cuenta cómo cambia cada acento la j, la r, la s
  final y las vocales, sin confundirlo con palabras parecidas («Javi», «jarabe», «Davis»).
- **Varias pantallas y escalado real**: la IA ve todas tus pantallas (no solo la principal) y tiene en cuenta el
  escalado de cada una (125 %, 150 %, Retina), así que los clics caen donde deben.

## 1.4.0

- **Jarvis para Mac y Linux**: ahora hay una app para cada sistema, con Python dentro (no hay que instalar nada
  más):
  - **Mac**: `Jarvis-Mac.dmg` (chip M) y `Jarvis-Mac-Intel.dmg`. Se arrastra a Aplicaciones y vive en el Dock.
  - **Ubuntu** (y Debian, Linux Mint…): `Jarvis-Ubuntu.deb`.
  - **Fedora**: `Jarvis-Fedora.rpm`.
  - **Windows**: el mismo `Jarvis-Instalador.exe` de siempre.
- Lo hace todo igual que en Windows: abrir programas y webs, el volumen y la música, apagar, bloquear y
  suspender, capturas, el dictado, las teclas, usar Chrome y el resto del ordenador con la IA… En Mac usa sus
  atajos (⌘ en vez de Ctrl) y en la IA, zsh o bash en vez de PowerShell.
- En Mac y Linux, **Ajustes → Programas que usa Jarvis** instala con un botón Claude Code, Codex u Ollama, y
  ahí mismo eliges si Jarvis se abre al encender.
- Lo que aún no está: la voz de Jarvis en tu PC (Chatterbox) es solo para Windows. En Linux con Wayland, el
  control del ratón y el teclado, el dictado y las teclas necesitan la sesión Xorg (ver el README).
- **Se actualiza solo**: cuando sale una versión nueva, Jarvis la descarga, comprueba que es exactamente la
  publicada en GitHub y la instala cuando llevas un rato sin usarlo (luego se vuelve a abrir solo). También
  sale un botón **Actualizar** arriba. Se puede apagar en *Ajustes → Actualizaciones*. Esta es la última vez que
  hay que instalarlo a mano.
- **Te entiende aunque digas «Jarvis» mal**: si el reconocimiento escribe «Yarvis», «Jervis», «Harvis»,
  «Travis» o «Jar vis», lo reconoce igual (compara cómo suena). Y si Google duda entre varias frases, elige la
  que tiene «Jarvis». Se ajusta en *Ajustes → Cómo de fácil reacciona a «Jarvis»*.
- Nuevo botón **Cerrar Jarvis del todo** en Ajustes.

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
