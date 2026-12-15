<div align="center">

# JARVIS

### El asistente de voz de Iron Man, para Windows, Mac, Linux y Android. En Español y en Català.

Le hablas y hace cosas en tu PC: entra en webs con tu sesión iniciada, usa tus programas, maneja tus archivos,
te avisa, te pone música… Con tu plan de Claude o de ChatGPT, o **totalmente gratis**.

[![Descargar para Windows](https://img.shields.io/badge/Windows-Jarvis--Instalador.exe-2ea7ff?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Instalador.exe)
[![Descargar para Mac](https://img.shields.io/badge/Mac-Jarvis--Mac.dmg-2ea7ff?style=for-the-badge&logo=apple&logoColor=white)](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Mac.dmg)
[![Descargar para Ubuntu](https://img.shields.io/badge/Ubuntu-Jarvis--Ubuntu.deb-2ea7ff?style=for-the-badge&logo=ubuntu&logoColor=white)](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Ubuntu.deb)
[![Descargar para Fedora](https://img.shields.io/badge/Fedora-Jarvis--Fedora.rpm-2ea7ff?style=for-the-badge&logo=fedora&logoColor=white)](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Fedora.rpm)
[![Descargar para Android](https://img.shields.io/badge/Android-Jarvis--Android.apk-2ea7ff?style=for-the-badge&logo=android&logoColor=white)](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Android.apk)

[![Última versión](https://img.shields.io/github/v/release/Samuel1111111111/Jarvis?label=versi%C3%B3n)](NOVEDADES.md)
[![Descargas](https://img.shields.io/github/downloads/Samuel1111111111/Jarvis/total?label=descargas)](https://github.com/Samuel1111111111/Jarvis/releases)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-green)](LICENSE)
![Windows, Mac y Linux](https://img.shields.io/badge/Windows%20%7C%20Mac%20%7C%20Linux-0078D6?logo=windows&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)

**[English](#in-english) · [Català](#en-català) · [Novedades](NOVEDADES.md) · [Instalar](#instalar)**

![Jarvis esperando una orden](docs/captura.png)

</div>

> «Jarvis, abre Chrome y entra al Moodle de Xarxes Locals»
> «Jarvis, mira qué tareas tengo pendientes en el Moodle»
> «Jarvis, avísame en 10 minutos de sacar la pizza»
> «Jarvis, posa música de Txarango»
> «Jarvis, dicta» … y escribe lo que digas en Word, el correo o WhatsApp

| | |
|---|---|
| **Hace, no solo habla** | Usa tu Chrome con tus sesiones (Moodle, Gmail…), cualquier programa (mira la pantalla, ratón y teclado) y tus archivos. |
| **Gratis si quieres** | Groq, Gemini u Ollama, y te oye y habla en tu PC. Con Claude o ChatGPT usa tu plan, sin pagar más. |
| **Gasta lo mínimo** | La hora, recordatorios, el tiempo, tu música, Wikipedia, apagar el PC… sin IA. Lo demás, con el modelo justo. |
| **Dictado gratis** | «Jarvis, dicta» y lo que digas se escribe en cualquier programa, con puntos y comas. Sin IA. |
| **Castellano y catalán** | A la vez: te contesta en el que le hables. |
| **En tu sistema** | Windows (un `.exe` con asistente), Mac (`.dmg`), Ubuntu (`.deb`) y Fedora (`.rpm`). Python incluido. |
| **Y en el móvil** | La app de Android usa la IA de tu PC por la wifi de casa (cifrado), o Groq/Gemini gratis. |
| **Con cuidado** | Pregunta antes de lo que no se puede deshacer y la IA no puede abrir tus claves ni contraseñas. |

## Qué hace

- Funciona con la IA que prefieras, **de pago** (con tu plan de Claude o de ChatGPT) o **gratis**
  (Groq, Gemini u Ollama). Mira [Qué IA elegir](#qué-ia-elegir).
- Con cualquiera de ellas puede:
  - **usar Chrome**: entrar en webs con tu sesión iniciada (Moodle, Gmail…), leer, hacer clics y rellenar cosas;
  - **usar todo tu PC**: mirar la pantalla y mover el ratón y el teclado en cualquier programa
    (Word, el Explorador, Packet Tracer, la configuración de Windows…);
  - **manejar tus archivos**: buscar, leer (PDF, Word…), crear carpetas, mover y renombrar;
  - **buscar en internet** y leer páginas.
- **Te contesta en voz alta con su propia voz**: un mayordomo británico que habla español. Puede generarla
  en tu PC, sin límite y sin internet (mejor con tarjeta NVIDIA), o con ElevenLabs (clave gratis, con cupo).
  Sin nada de eso, habla gratis con las voces de Microsoft.
- **Te entiende en castellano y en catalán a la vez** y te contesta en el que le hables. Mira [Castellano y catalán](#castellano-y-catalán).
- **Gasta lo justo**: lo sencillo (la hora, el volumen, abrir algo, recordatorios, el tiempo, notas, tu música,
  «¿quién es…?» con Wikipedia, apagar o bloquear el PC) lo hace sin IA;
  lo fácil puede contestarlo una IA gratis en tu PC; y con tu plan de Claude o ChatGPT elige un modelo más
  ligero cuando basta. Si se acaba el uso de tu IA, sigue con otra gratis. Mira [Gastar menos](#gastar-menos-y-el-modo-gratis).
- **Todo gratis si quieres**: IA en tu PC, Groq o Gemini de reserva, te oye con Whisper y habla con su voz, todo en tu PC.
- **Rutinas**: varias cosas de una vez con una frase («Jarvis, modo clase»).
- **Memoria**: «Jarvis, recuerda que la clase de Xarxes es los martes» y lo tendrá en cuenta siempre.
- **Recordatorios y temporizadores**: «Jarvis, avísame en 10 minutos de sacar la pizza».
- **Resumen del día**: «Jarvis, buenos días» y te dice la hora, el tiempo y tus recordatorios de hoy.
- Opcional: detecta **«Jarvis»** dentro del PC (en castellano, catalán o inglés), sin enviar nada a internet hasta oírlo.
- **Tecla para hablarle** sin decir «Jarvis» (Ctrl + Alt + J), aunque la ventana esté escondida.
- **Dictado**: «Jarvis, dicta» y todo lo que digas se escribe donde tengas el cursor (Word, el correo, el Moodle,
  WhatsApp…), en castellano o en catalán, sin gastar IA. También con la tecla Ctrl + Alt + D.
- Cuando la IA tiene que trabajar (buscar, mirar la pantalla, usar el navegador) dice al momento **«Un momento,
  señor»**, y en la ventana ves qué está haciendo: así no parece que se haya colgado.
- Se queda en segundo plano junto al reloj y se abre solo al encender el PC.
- Antes de algo que no se puede deshacer (entregar una tarea, enviar un correo, borrar, ejecutar comandos)
  te pregunta y espera tu «sí».

## Instalar

### Windows (10 y 11)

1. Descarga **[Jarvis-Instalador.exe](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Instalador.exe)**
   (también en [Releases](https://github.com/Samuel1111111111/Jarvis/releases)).
2. Ábrelo y sigue el asistente. Te pregunta **qué quieres hacer**:
   1. **Usar tu plan de pago** (Claude o ChatGPT).
   2. **Mixto**: tu plan de pago y, para lo fácil, una IA gratis en tu PC (el límite del plan dura mucho más).
   3. **Todo gratis**: sin pagar nada (ver [El modo gratis](#el-modo-gratis)).
   4. **Elegir tú la IA** de una lista.

   Luego te pide las claves gratis que hagan falta (con un botón que abre la página para conseguirlas) y qué
   extras quieres: la IA de tu PC, oírte con Whisper y la voz de Jarvis en tu PC. Instala solo lo necesario,
   **Python incluido**, sin pedir permisos de administrador.

Al terminar, Jarvis se abre y queda en el menú Inicio (y, si quieres, en el escritorio y al encender el PC).
Para quitarlo: *Configuración de Windows → Aplicaciones → Jarvis → Desinstalar*.

**Windows protegió su PC**: el instalador no está firmado (firmarlo cuesta dinero cada año), así que Windows
avisa la primera vez. Pulsa **Más información → Ejecutar de todas formas**. El código está entero aquí, y el
`.exe` lo compila GitHub a partir de él ([`instalador/jarvis.iss`](instalador/jarvis.iss)).

**Sin el .exe**: descarga el proyecto (**Code → Download ZIP**), descomprímelo en una carpeta fija (por ejemplo
`C:\jarvis`) y haz doble clic en **`instalar.bat`**: pregunta lo mismo, pero en una ventana de texto.

### Mac (macOS 11 o más nuevo)

1. Descarga **[Jarvis-Mac.dmg](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Mac.dmg)** si tu Mac tiene chip M (M1, M2, M3, M4…) o
   **[Jarvis-Mac-Intel.dmg](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Mac-Intel.dmg)** si es de los de Intel (*Menú  → Acerca de este Mac*
   te lo dice).
2. Ábrelo y arrastra **Jarvis** a **Aplicaciones**.
3. **La primera vez**, macOS dice que no puede comprobar la app (no está firmada por Apple: cuesta 99 $ al año).
   Ve a *Ajustes del Sistema → Privacidad y seguridad*, baja hasta el final y pulsa **Abrir igualmente**.
4. Dale los permisos que pida, en *Ajustes del Sistema → Privacidad y seguridad*:
   - **Micrófono**: para oírte.
   - **Accesibilidad** y **Grabación de pantalla**: para que la IA pueda usar el ratón, el teclado y ver la
     pantalla (opción *Controlar todo el PC*), y para el dictado.
   - **Monitorización de entrada**: para las teclas (Control + Opción + J para hablarle, Control + Opción + D para dictar).

Como no está firmada por Apple, **después de cada actualización macOS puede volver a pedirte esos permisos**:
si Jarvis deja de oírte o de hacer clics, quítalo y vuelve a añadirlo en esas listas.

Jarvis vive en el Dock (la X lo esconde; para cerrarlo del todo, ⌘ + Q o *Ajustes → Cerrar Jarvis del todo*) y
se abre solo al encender el Mac (se puede quitar en Ajustes).

### Linux: Ubuntu y Fedora

- **Ubuntu** (y Debian, Linux Mint, Pop!_OS…): descarga **[Jarvis-Ubuntu.deb](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Ubuntu.deb)** y ábrelo
  con doble clic, o en una terminal: `sudo apt install ./Jarvis-Ubuntu.deb`
- **Fedora**: descarga **[Jarvis-Fedora.rpm](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Fedora.rpm)** y ábrelo con doble clic, o:
  `sudo dnf install ./Jarvis-Fedora.rpm`

Queda en el menú de aplicaciones y se abre solo al encender (se puede quitar en Ajustes). Para quitarlo:
`sudo apt remove jarvis-asistente` o `sudo dnf remove jarvis-asistente`.

**Wayland** (lo normal en Ubuntu y Fedora): por seguridad, no deja que un programa mueva el ratón, pulse teclas
en otras ventanas ni use teclas globales. Jarvis te oye, habla, abre cosas y usa Chrome igual, pero para
*Controlar todo el PC*, el dictado y las teclas elige **«Ubuntu en Xorg»** (o «GNOME en Xorg») en la rueda de
la pantalla de inicio de sesión.

### Android (8 o más nuevo)

Descarga **[Jarvis-Android.apk](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Android.apk)**
desde el móvil y ábrelo. Android pedirá permiso para «instalar apps de origen desconocido» al navegador: acéptalo
(solo para esta). Lo que hace está en [Jarvis en el móvil](#jarvis-en-el-móvil).

### Lo que va igual en todos

En Mac y Linux, la primera vez abre *Ajustes → Programas que usa Jarvis*: desde ahí instalas con un botón
Claude Code, Codex u Ollama (según la IA que elijas) y los conectas con tu cuenta. Las claves gratis (Groq,
Gemini) se ponen en *Ajustes → Inteligencia*.

Por ahora, **la voz de Jarvis en tu PC** (Chatterbox) es solo para Windows; en Mac y Linux, Jarvis habla con
las voces de Microsoft (gratis) o con ElevenLabs.

## Qué IA elegir

Jarvis no trae una IA dentro: usa la que elijas. Se puede cambiar cuando quieras en Ajustes.

### IA de pago

| IA | Qué necesitas | Coste | Cómo va |
|---|---|---|---|
| **Claude** (recomendado) | Una cuenta de Claude **Pro o Max**. El instalador pone Claude Code, que Jarvis usa por detrás. | Incluido en tu plan, sin pagar más | La mejor en tareas largas (Moodle, rellenar cosas, usar programas). Usa tu Chrome con la extensión Claude in Chrome. |
| **ChatGPT con tu plan** | Una cuenta de ChatGPT **Plus, Pro, Business, Edu o Enterprise**. El instalador pone Codex (el programa de OpenAI), que Jarvis usa por detrás, y te pide iniciar sesión. Necesita Node.js (lo instala solo). | Incluido en tu plan, sin pagar más | Muy buena. Usa Chrome y el PC con las herramientas de Jarvis. Cada orden gasta del mismo límite que Codex en tu plan. |
| **ChatGPT con clave de API** | Una clave de la API de OpenAI ([crear clave](https://platform.openai.com/api-keys)). Es aparte de la suscripción: se paga por uso. | Pago por uso (céntimos por tarea) | Muy buena. Para quien no tiene plan de ChatGPT. |

### IA gratis

| IA | Qué necesitas | Límite | Cómo va |
|---|---|---|---|
| **Groq** (la mejor gratis) | Una clave gratis ([crear clave](https://console.groq.com/keys)). No pide tarjeta. | Cupo diario gratis; es el más generoso de los servicios gratis | Rapidísima. Buena con el navegador, el PC y los archivos. El modelo que elige Jarvis no ve imágenes: se apaña leyendo la pantalla como texto. |
| **Gemini** | Una clave gratis de Google AI Studio ([crear clave](https://aistudio.google.com/apikey)). | Pocas peticiones al día en el plan gratis | Buena y ve imágenes, pero el cupo se acaba pronto si le pides tareas largas. |
| **Ollama** | [Ollama](https://ollama.com/download) instalado y un modelo que sepa usar herramientas (el instalador propone `qwen3:4b`). | **Sin límites**: funciona dentro de tu PC, sin internet | Privada del todo. Con un PC normal va más lenta y se lía más en tareas largas. |

Los cupos gratis los decide cada empresa y cambian a menudo: mira el tuyo en su web
([Groq](https://console.groq.com), [Gemini](https://aistudio.google.com)). Cuando se acaba,
Jarvis sigue solo con otra IA gratis que tengas (ver [Reservas](#gastar-menos-y-el-modo-gratis)). En los planes
gratis, estas empresas pueden usar lo que les envías para mejorar sus modelos.

Cada tarea que hace cosas (entrar al Moodle, mover archivos…) gasta varias peticiones; charlar o preguntar
algo gasta una. Para que el cupo dure, Jarvis solo le manda a la IA las herramientas que necesita en cada momento.

Si tu centro o empresa te da Gemini solo con la cuenta del trabajo o la escuela (Google Workspace), no se puede
conectar a Jarvis: ese Gemini solo funciona en su web. Usa Groq o Gemini con tu cuenta personal.

Con las IA que no son Claude, el instalador pone también **Node.js**, que hace falta para que Jarvis use Chrome
(con [Playwright MCP](https://github.com/microsoft/playwright-mcp), de Microsoft).

## Gastar menos (y el modo gratis)

Inspirado en [OpenJarvis](https://github.com/open-jarvis/openjarvis) (Stanford): cada orden va a lo más barato
que pueda con ella.

1. **Sin IA**: la hora, la fecha, el volumen, la música, abrir tus atajos, programas y webs, los pasos sencillos
   de las rutinas, los recordatorios, el tiempo y el resumen del día. Contesta al momento y no gasta nada.
   Saber si cambias de tema tampoco gasta IA (antes se le preguntaba en cada orden).
2. **La IA de tu PC** (opcional, *Ajustes → Ahorro → Lo fácil, con una IA en tu PC*): chistes, datos, cuentas o
   traducciones cortas las contesta [Ollama](https://ollama.com) en tu PC, gratis. Lo que necesita internet, el
   navegador o pensar mucho va a tu IA principal. Las dos comparten la conversación.
3. **Modelo según lo difícil que sea** (con Claude o ChatGPT con tu plan, encendido por defecto): lo sencillo va
   con un modelo más ligero y poco esfuerzo; lo difícil, con lo que hayas elegido (nunca algo más caro).
   Jarvis lo decide con reglas (largo de la orden, si hay código, si pide explicar o redactar…), sin gastar IA.
   - Con Claude, lo que se hace en Chrome o en el PC (leer el Moodle o el correo, hacer un resumen…) va con
     Sonnet y esfuerzo medio aunque sea largo: son muchos pasos y cada uno relee todo, así que con Opus y
     esfuerzo alto era lo que más gastaba. Si hay código de por medio, va con el tuyo.
   - Dentro de un mismo chat no baja de modelo: con otro modelo no sirve la caché y tendría que releer todo lo
     hablado a precio completo, que gasta más. Al cambiar de tema, o pasados unos minutos, vuelve a elegir.
   - Si un chat se hace muy largo (páginas y capturas de una tarea larga en Chrome), lo siguiente va en uno nuevo
     con solo lo último que hablasteis. Así no arrastra todo eso en cada orden.
4. **Respuestas ligeras** (con Claude, encendido por defecto): lo que no necesita manejar Chrome ni el PC
   (charlar, preguntas, explicar algo, abrir una web o un programa, el volumen, recordar algo…) va sin cargar
   esas herramientas y sin chat guardado: lo último que habéis hablado va dentro de la pregunta. Lo fácil, con
   Haiku; lo normal, con Sonnet y esfuerzo bajo; lo difícil, con tu modelo. Si para hacerlo hacía falta Chrome
   o el PC, Claude lo dice y Jarvis lo repite con todo. Una pregunta tonta pasa de unos 40.000 tokens leídos a
   unos 3.300. En todas las órdenes, además:
   - Claude Code no carga tus conectores de claude.ai, plugins, skills ni comandos: Jarvis no los usa y se
     releían en cada paso. Claude in Chrome y las herramientas del PC de Jarvis siguen igual.
   - Claude entrega la respuesta a la primera. Antes la escribía como texto y Claude Code le pedía repetirla,
     así que cada orden releía todo dos veces.
5. **Reservas**: si se acaba el uso de tu IA (el límite del plan o el cupo gratis del día), Jarvis sigue con
   otra gratis que tengas (Groq, Gemini o la de tu PC), te avisa una vez y a la media hora vuelve a probar con
   la tuya. Las claves gratis de reserva se ponen en *Ajustes → Ahorro*.

En *Ajustes → Ahorro* ves cuántas órdenes de hoy han ido sin IA, con la IA de tu PC, con un modelo más ligero o
con tu IA al completo.

**Cuánto gasta cada tarea** (con Claude): pregunta «Jarvis, **¿cuánto has gastado?**» o mira *Ajustes → Ahorro*.
Cada tarea queda apuntada en `uso_ia.csv` (se abre con Excel): pasos, tokens leídos (y cuántos de caché, que
cuestan mucho menos), tokens escritos, modelo y lo que costaría con la API. Sirve para comparar con Claude a secas:
haz la misma tarea de las dos formas y mira también el porcentaje de uso en claude.ai (*Ajustes → Uso*).

### El modo gratis

Elige **«Todo gratis»** en `instalar.bat`. Te pide las claves gratis de Groq y Gemini (no piden tarjeta) y
deja:

- **Groq** como IA principal (rápida y lista), **Gemini** de reserva y **la IA de tu PC** para lo fácil y para
  cuando se acabe el cupo del día de las otras. Sin claves, todo lo hace la IA de tu PC.
- **Whisper** para oírte en tu PC (sin Google).
- **La voz de Jarvis en tu PC** (opcional, unos 5 GB).

El instalador elige el modelo de Ollama según tu tarjeta: `qwen3:8b` con 8 GB o más, `qwen3:4b` si no.
Con una tarjeta de 8 GB que comparten la IA, Whisper y la voz, a veces va algo más lenta; si te molesta, pon
`qwen3:4b` en *Ajustes → Ahorro*.

## Usarlo

- **Siempre está escuchando, como Alexa**: no hay que pulsar nada. Arranca solo al encender el PC
  (escondido junto al reloj) y reacciona cuando oye **«Jarvis»**.
- Di **«Jarvis»** y lo que quieras en la misma frase. Oirás un pitido cuando te haya oído.
- Después de contestar sigue escuchando unos segundos: puedes seguir hablando **sin repetir «Jarvis»**.
  Di «adiós» o «eso es todo» para cortar.
- **Córtale cuando quieras**: mientras habla o trabaja, di **«Jarvis, para»**, **«calla»**, **«basta»** o
  **«prou»** y se calla al momento; o **«Jarvis, mejor abre YouTube»** y deja lo que hacía para hacer lo nuevo.
  No se confunde con su propia voz por los altavoces (con auriculares, aún mejor).
- Te entiende **con tu acento**: «Yarvis», «Sharvis» (Argentina), «Jalvis» (Caribe), «Jarvi» (Andalucía),
  «Xàrvis» (catalán), «Jahvis» (inglés)… Ver [Ajustes](#ajustes).
- Si prefieres, también puedes **escribirle** abajo a la derecha. El botón del **micrófono** es opcional: solo sirve
  para hablarle una vez sin decir «Jarvis».
- La **X** solo esconde la ventana: Jarvis sigue escuchando. Para cerrarlo del todo, clic derecho en el icono
  junto al reloj → **Salir**.

### Rutinas

Una rutina hace varias cosas de una vez. Se crean en **Ajustes → Rutinas**: le pones un nombre y escribes
un paso por línea, como se lo dirías. Por ejemplo, una rutina llamada **modo clase**:

```
abre moodle xarxes locals
abre la carpeta de apuntes de Xarxes
silencia
mira si tengo tareas nuevas en el Moodle
```

Luego dices **«Jarvis, modo clase»** (o «activa el modo clase»). Los pasos sencillos (abrir un atajo, una web
o un programa, subir, bajar o quitar el volumen) los hace al momento, sin gastar IA. El resto se lo pide a la IA
de una vez. Si llamas a una rutina **al encender**, se hace sola cada vez que arranca el PC.

**A una hora**: debajo de cada rutina, *Sola a las* y los días (L M X J V S D). Por ejemplo, una rutina
**noticias** a las 8:00 de lunes a viernes con «dime el tiempo y las noticias», o una **fin de clase** a las
14:30 que silencie y abra tu música. Si el PC estaba dormido a esa hora, la hace al despertar (hasta una hora
tarde; más tarde, ya no). Mientras Jarvis está en pausa no se hacen.

### Memoria

- «Jarvis, **recuerda que** la clase de Xarxes Locals es los martes a las 15:00.»
- «Jarvis, **recuerda que** mi profe de Xarxes se llama Jordi.»

Lo tiene en cuenta en todas las conversaciones, con cualquier IA. Para borrar algo: «Jarvis, **olvida** lo del
profe», o en **Ajustes → Lo que recuerda** con la X. Se guarda solo en tu PC (en `config.json`).

**Memoria automática** (con la IA de tu PC): si cuentas algo de ti («me llamo…», «estudio…», «me encanta…»),
la IA de tu PC lo apunta sola, gratis, y te lo dice en la ventana. Se apaga en *Ajustes → Tu día*.

### Recordatorios y temporizadores

Sin gastar IA:

- «Jarvis, **avísame en 10 minutos** de sacar la pizza» · «pon un **temporizador** de 5 minutos»
- «Jarvis, **recuérdame a las 18:00** entregar la práctica» · «recuérdame **mañana a las 9 y media** que tengo examen»
- «Jarvis, **¿qué recordatorios tengo?**» · «**cancela** el temporizador» · «**borra todos** los recordatorios»

Para cosas más complicadas («recuérdame el viernes a las 10 que…») se lo pide a la IA, que también sabe ponerlos.
Si Jarvis estaba apagado cuando tocaba, te lo dice al encenderlo.

### El tiempo y el resumen del día

Pon tu ciudad en *Ajustes → Tu día*. Luego, sin gastar IA:

- «Jarvis, **¿qué tiempo hace?**» · «**¿va a llover mañana?**» · «¿qué tiempo hace en Girona?»
- «Jarvis, **buenos días**» o «**dame el resumen**»: la hora, el tiempo, tus recordatorios de hoy y tres
  titulares de las noticias. También te lo da solo la primera vez que lo enciendes por la mañana (se puede
  apagar).

El tiempo viene de [Open-Meteo](https://open-meteo.com), gratis y sin clave. Las noticias, de Google Noticias
en tu idioma (o del RSS que pongas en *Ajustes → Tu día*). En *Cómo quieres que te llame* puedes poner
«señor» (o tu nombre): te saluda así y la IA lo usa de vez en cuando, no en cada frase.

### Más cosas que hace sin gastar IA

- **Wikipedia**: «Jarvis, **¿quién es Marie Curie?**» · «**¿qué es la fotosíntesis?**». Te lee el principio del
  artículo. Solo con preguntas cortas de enciclopedia; si no encuentra algo claro (o la pregunta es «¿qué es
  mejor…?», «¿quién es mi…?»), contesta la IA. Se puede apagar en *Ajustes → Tu día*.
- **Notas**: «Jarvis, **apunta: comprar pan**» · «**léeme las notas**» · «abre las notas» · «borra las notas»
  (pregunta antes). Se guardan en `Notas de Jarvis.txt`, en el escritorio, con la fecha.
- **Tu música**: «Jarvis, **pon música de Queen**» · «pon la canción de Bohemian Rhapsody» · «pon mi música».
  Busca en tu carpeta *Música* (por artista, disco o título) y lo abre con tu reproductor. Si no lo tienes, lo
  busca en YouTube.
- **El ordenador**: «**bloquea el ordenador**» · «**haz una captura**» (se guarda en *Imágenes\Jarvis*) ·
  «**apaga el ordenador**» · «reinicia el ordenador» · «suspende el ordenador» · «cierra la sesión». Para
  apagar, reiniciar, suspender o cerrar la sesión pregunta antes; al apagar espera 10 segundos, por si dices
  «**cancela el apagado**».

### Dictado

Para escribir hablando en cualquier programa, sin gastar IA y sin dejar de ser «modo Alexa»:

1. Pon el cursor donde quieras escribir (un Word, un correo, el chat de WhatsApp, una tarea del Moodle…).
2. Di **«Jarvis, dicta»** (o «Jarvis, modo dictado» / «Jarvis, dicta'm»). Contesta «Dicto».
3. Habla normal: todo lo que digas se escribe, **sin repetir «Jarvis»**. Quita los «eh» y «mmm».
4. Acaba con **«fin del dictado»** («fi del dictat»), o di **«Jarvis, …»** con otra orden: deja de dictar y
   la hace. Si te quedas callado minuto y medio, también acaba solo.

Mientras dictas:

| Dices | Escribe |
|---|---|
| «punto» (al final de la frase) · «punto y seguido» | `.` |
| «coma» · «punto y coma» · «dos puntos» | `,` `;` `:` |
| «punto y aparte» · «nueva línea» · «nuevo párrafo» | `.` y salto de línea · salto de línea · línea en blanco |
| «abre interrogación» … «cierra interrogación» | `¿…?` (igual con exclamación, paréntesis y comillas) |
| «borra eso» («esborra això») | borra lo último que ha escrito |

En catalán: «punt», «coma», «punt i a part», «obre interrogant»… Pone mayúscula al empezar cada frase.

- **Una frase suelta**: «Jarvis, dicta llego en cinco minutos punto» escribe solo eso.
- **Con tecla**: **Ctrl + Alt + D** empieza y acaba el dictado (se puede cambiar en Ajustes).
- Escribe pegando (para que salgan bien las tildes y la ñ) y luego te deja el portapapeles como estaba.
- Con **Whisper** (*Ajustes → Cómo te oye*) entiende mejor y nada sale de tu PC.

### Castellano y catalán

En *Ajustes → Idioma* elige **«Español y català a la vez»**. Luego háblale en el que quieras, incluso cambiando
de una frase a otra:

- Con **Google**, Jarvis escucha cada frase en castellano y en catalán a la vez (no tarda más) y se queda con
  la que tiene sentido.
- Con **Whisper** (*Ajustes → Cómo te oye*), Whisper mira si hablas en castellano o en catalán. Si duda, escribe
  la frase en los dos y Jarvis se queda con la que tiene sentido.
- Jarvis te contesta en el mismo idioma. Las órdenes sin IA también van en los dos: «quina hora és?»,
  «puja el volum», «obre el YouTube», «avisa'm d'aquí a 10 minuts de treure la pizza», «recorda'm a les 6 de
  la tarda que truqui a la mare», «quins recordatoris tinc?», «quin temps farà demà?», «bon dia», «apunta:
  comprar llet», «llegeix-me les notes», «posa música de Txarango», «qui és Pau Casals?» (en la Wikipedia en
  catalán), «bloqueja l'ordinador», «apaga l'ordinador».
- En catalán habla con la voz catalana de Microsoft (Enric), porque la voz de Jarvis no sabe catalán. Si en
  *Voz de Jarvis* eliges Joana, usa Joana.
- Para decirle que sí vale «sí», «d'acord», «endavant» o «vinga».

### Cómo acierta las palabras

Jarvis lleva dentro los diccionarios completos de castellano (unas 248.000 palabras) y de catalán (unas 136.000),
con lo común que es cada palabra. Además lleva los del corrector de LibreOffice, que conocen todas las formas de
cada verbo, también con pronombres pegados («pónmelo», «búscamelo», «obriu-lo», «recorda'm»). Funcionan sin
internet. Con ellos:

- **Elige la frase con sentido.** Cuando el reconocimiento duda entre varias frases («obre el mudel de chars as
  locals» u «obre el Moodle de xarxes locals»), se queda con la que está hecha de palabras de verdad en ese
  idioma.
- **Corrige hacia tus palabras.** Conoce los nombres de tus atajos, de tus rutinas y de los programas más
  usados. Si oye una palabra que no existe pero suena casi igual que una de esas, la cambia: «pon espotifai» →
  «pon spotify», «abre el maincraft» → «abre el minecraft», «activa el modo clas» → «activa el modo clase».
  Las palabras normales no las toca: «modelo» no se vuelve «moodle».
- **Sabe en qué idioma le hablas**, para contestarte en el mismo, aunque no uses palabras típicas de una
  lengua.

Cuantos más atajos y rutinas tengas, mejor te entiende: por ejemplo, si creas el atajo «moodle», ya no lo
confundirá.

Los diccionarios solo eligen entre lo que ha entendido el reconocimiento de voz. Si con Google sigue
confundiendo palabras y tienes tarjeta NVIDIA, prueba *Ajustes → Cómo te oye → Whisper*, con el modelo
«El mejor»: entiende mejor el catalán y los nombres.

## Jarvis en el móvil

La app de Android hace sola, al momento y sin IA, lo del móvil, en castellano y en catalán:

- «Pon una alarma a las 7 y media» · «despiértame a las 8 menos cuarto» · «posa'm una alarma a les set»
- «Pon un temporizador de 10 minutos» · «avísame en 5 minutos de sacar la pizza»
- «Enciende la linterna» · «sube el volumen» · «silencia el móvil»
- «Llama a mamá» · «manda un WhatsApp a Pablo diciendo que llego tarde»
- «Pon Bad Bunny en Spotify» · «pon música» · «busca recetas de lentejas» · «abre WhatsApp»
- «¿Qué hora es?» · «¿qué día es hoy?»

Para lo demás piensa con una IA, que eliges en sus *Ajustes* (⚙):

- **Mi PC**: le pregunta al Jarvis de tu ordenador por la wifi de casa. Así usa tu plan de Claude o de ChatGPT,
  tus atajos y tu memoria, y le puedes pedir cosas al PC: «pon música en el PC», «¿qué tengo en el Moodle?».
  En el PC: *Ajustes → Jarvis en el móvil* → activa *Dejar que la app de Android use este PC*. Sale un código de
  12 letras: escríbelo en la app y toca *Buscar mi PC y probar* (lo encuentra solo en la wifi).
- **Groq** o **Gemini**, gratis con tu clave (se queda solo en el móvil). Si eliges *Mi PC* y estás fuera de
  casa, puede usar estas de reserva.

Para abrirlo sin buscarlo, ponlo como asistente del móvil (*Ajustes de Android → Aplicaciones → Aplicaciones
predeterminadas → Asistente digital → Jarvis*): al mantener pulsado el botón de inicio, se abre escuchando.
También manteniendo pulsado su icono → *Hablar*. Cuando hay una versión nueva, te lo dice arriba.

**Seguridad del enlace con el PC**: está apagado hasta que lo activas y solo escucha en tu red. El código no
viaja nunca: con él, el móvil y el PC sacan una clave para cifrar y otra para firmar cada mensaje, con la hora
y un número que no se repite (no se pueden leer, cambiar ni repetir). Si alguien prueba códigos, se le ignora un
rato. Lo delicado (apagar, comandos) no se hace desde el móvil: hay que confirmarlo en el PC. *Otro código*
desempareja los móviles. En Windows, si pregunta por el firewall, permite las redes privadas.

La app se firma con una clave que está en el repositorio (así cada versión se instala encima de la anterior).
Descárgala solo de la página de [Releases](https://github.com/Samuel1111111111/Jarvis/releases).

## La pantalla principal

![Partes de la pantalla principal, numeradas](docs/pantalla.png)

Es como ver a través de un casco: la bola en el centro, paneles holográficos a los lados inclinados hacia ti,
una ciudad de noche al fondo y los accesos abajo. **F11** (o el botón ⛶) la pone a **pantalla completa**; para
abrirla siempre así, *Ajustes → Ventana*.

**Arriba**

1. **Comando de voz**: qué está haciendo: *Esperando*, *Escuchando*, *Pensando*, *Hablando*, *Pausado* o un error.
2. **Hora y fecha**.
3. **Botones**: **Pausa** (‖, deja de escuchar el micrófono hasta que lo vuelvas a pulsar), **Ajustes**,
   **Pantalla completa**, **Minimizar** y **Esconder** (X: la ventana se va, pero Jarvis **sigue escuchando**
   desde el icono junto al reloj; clic derecho en ese icono → *Salir* para cerrarlo del todo).

**Izquierda**

4. **Estado del sistema**: procesador, memoria, disco, red (lo que se baja y se sube ahora mismo) y batería.
5. **Entorno**: el tiempo de ahora en tu ciudad (temperatura, cielo, máxima y mínima, humedad, lluvia y
   viento). Pon tu ciudad en *Ajustes → Tu día*.
6. **Inteligencia**: qué IA está usando, con qué modelo y qué esfuerzo. Púlsalo para cambiarla. Si no está
   disponible (sin sesión, sin clave, límite agotado), aquí sale en rojo el porqué.
7. **Asistente de voz**: una onda que se mueve con la voz de Jarvis y mientras te escucha. Debajo, **lo que ha
   oído**, tal cual lo ha entendido: si ha oído mal, repítelo o escríbelo.

**Centro**

8. **El núcleo**: una bola de luz en 3D con anillos que giran a su alrededor, dentro de una mira de análisis.
   Mientras Jarvis habla, **se mueve al ritmo de su voz** (se infla, late y se balancea con cada sílaba) y la
   pantalla entera se mece con ella. Al pensar, una franja de luz la recorre; al escucharte, ondea.
   - **Tócala** para hablarle. Si está hablando o trabajando, tocarla **le hace callar**.
   - **Arrástrala** para girarla con el ratón.

   Cambia de color según lo que hace:

   | Color | Significa |
   |---|---|
   | Azul | Esperando a que digas «Jarvis» |
   | Verde | Te está escuchando |
   | Ámbar | Pensando o haciendo la tarea |
   | Morado | Dictando |
   | Gris | En pausa, no escucha |
   | Rojo | Algo ha fallado (el motivo sale en el chat y en *Inteligencia*) |
9. **Lo que dice**: su respuesta (aparece «descifrándose») o lo que está haciendo («Un momento…»). Mientras
   trabaja sale **Parar**, que corta la tarea al momento.

   Antes de algo que no se puede deshacer (enviar una entrega, mandar un correo, borrar archivos,
   ejecutar un comando) Jarvis te pregunta primero y contestas «sí» o «no» de voz. Si no tienes micrófono,
   aparece aquí un aviso con los botones **Sí, hazlo** / **No**.

**Derecha**

10. **Conversación**: lo que le has pedido (a la derecha) y lo que te ha contestado (a la izquierda), con la
    hora. Si cambias de tema, Jarvis lo nota solo y pone la línea *«Otro tema: chat nuevo»*. Abajo, **escribe**
    una orden y pulsa Intro; el **micrófono** sirve para hablarle una vez sin decir «Jarvis» (igual que
    **Ctrl + Alt + J** desde cualquier programa).
11. **Pendiente**: tus próximos recordatorios y temporizadores.
12. **Hoy**: cuántas órdenes le has dado hoy y qué parte ha hecho sin gastar tu IA (sin IA, con la IA de tu PC o
    con un modelo más ligero). Ver [Gastar menos](#gastar-menos-y-el-modo-gratis).

**Abajo**

13. **El dock**: **Atajos** (tus webs y programas guardados: púlsalos para abrirlos), **Rutinas** (púlsala y la
    hace), **Hablar**, **Nuevo chat**, **Ajustes** y **Pantalla completa**.

Al poner el ratón encima de un panel o al escribir, la pantalla deja de mecerse, para que aciertes al pulsar.

## Ajustes

Botón de la rueda (arriba a la derecha):

![Ajustes de Jarvis](docs/ajustes.png)

- **Qué inteligencia usa**: Claude, ChatGPT (con tu plan o con clave), Groq, Gemini u Ollama. Las claves se guardan solo en tu PC
  (en `claves.json`, que nunca se sube a GitHub).
- **Modelo**: con Claude, Opus (por defecto), Sonnet, Haiku o Fable. Con ChatGPT con tu plan, *Automático*
  usa el mejor modelo que incluya tu plan. Con las demás, pulsa *Buscar modelos*
  y Jarvis te enseña los que tienes disponibles; en *Automático* elige uno rápido.
- **Cuánto piensa antes de contestar** (Claude y ChatGPT con tu plan): de *poco* a *máximo*. Por defecto, *alto*.
  Más esfuerzo hace mejor las tareas difíciles, pero tarda más y gasta más límite de tu plan.
- **Chat nuevo al cambiar de tema**: si empiezas con «Jarvis» y hablas de otra cosa, Jarvis empieza un chat
  nuevo para no mezclar temas. También empieza uno nuevo al salir de Jarvis (icono → Salir), al decir «adiós»,
  con el botón *Nuevo chat* o tras 10 minutos sin hablar. Esconder o minimizar la ventana no cierra el chat. Con Claude, cada chat se guarda con nombre y lo puedes retomar
  con `claude --resume`.
- **Decir «Un momento» cuando se pone a trabajar** (encendido): en cuanto la IA empieza a buscar, mirar la
  pantalla, leer archivos o usar el navegador, lo dice una vez (en catalán si le hablas en catalán) y debajo
  del núcleo pone qué está haciendo («Buscando en internet…»). No gasta IA: son frases guardadas.
- **Tecla para hablarle sin decir «Jarvis»**: Ctrl + Alt + J (por defecto), Ctrl + Alt + Espacio, F9 o
  ninguna. Funciona aunque Jarvis esté escondido: pulsa, suena un pitido y dile la orden. Si otro programa ya
  usa esa tecla, Jarvis te avisa para que elijas otra.
- **Dictado**: la tecla que empieza y acaba el dictado: Ctrl + Alt + D (por defecto), F8 o ninguna (solo con
  la voz, «Jarvis, dicta»). Ver [Dictado](#dictado).
- **Controlar todo el PC**: Jarvis hace capturas de pantalla, mueve el ratón, hace clics,
  escribe y pulsa teclas en cualquier programa. Para pararlo en cualquier momento: botón **Parar** (bajo el
  núcleo), icono junto al reloj → *Parar lo que está haciendo*, o lleva el ratón de golpe a la **esquina de
  arriba a la izquierda** de la pantalla. Antes de ejecutar comandos de PowerShell te pide permiso.
  Las capturas se envían a la IA para que vea la pantalla: apágalo si tienes algo privado a la vista.
  (Si tu modelo de Ollama no ve imágenes, Jarvis se apaña leyendo los botones como texto.)
  Para ir rápido y gastar poco límite, Jarvis primero lee los botones de la ventana como texto (como hace
  el lector de pantalla de Windows), usa atajos de teclado, y solo hace capturas cuando de verdad necesita ver.
- **Archivos**: con el control del PC, Jarvis también busca, lee (texto, PDF, imágenes), crea, mueve, renombra
  y copia archivos directamente, sin ratón ni capturas. Solo dentro de tu carpeta de usuario, nunca
  sobrescribe nada, y para borrar los manda a la papelera y te pide permiso.
- **Usar Chrome**:
  - Con **Claude** usa la extensión Claude in Chrome (con la misma cuenta). La extensión solo funciona en el
    perfil de Chrome donde está instalada: Jarvis busca ese perfil y abre Chrome con él (si ya tienes Chrome
    abierto con otro perfil, abre una ventana del bueno). Si tienes varios, elige cuál en *Ajustes → Perfil de
    Chrome que usa Jarvis*.
  - Con **las demás IA** usa Playwright MCP. Sin hacer nada más, Jarvis abre **su propio Chrome**:
    inicia sesión allí una vez en tus webs (Moodle, Gmail…) y se queda guardado. Si prefieres que use
    **tu Chrome de siempre** con tus sesiones, instala la
    [extensión Playwright](https://chromewebstore.google.com/detail/playwright-extension/mmlmfjhmonkocbjadbfplnigmagldckm),
    pulsa su icono, copia el token y pégalo en Ajustes. Jarvis lee las páginas como texto, así que funciona
    también con modelos que no ven imágenes.
- **Buscar en internet** (las IA que no son Claude): gratis con DuckDuckGo. Si tienes una clave de
  [Brave Search](https://brave.com/search/api/), pégala en Ajustes para búsquedas más fiables.
- Con Claude, cuando Jarvis usa Chrome lo pone delante para que lo veas trabajar, y siempre habla como Jarvis.
  Para que no salga el aviso amarillo de Chrome («… ha empezado a depurar este navegador»), deja que Chrome
  lo abra Jarvis: cierra Chrome y di «Jarvis, abre Chrome». Las marcas que la extensión pone en sus pestañas
  no se pueden quitar desde fuera.
- **Cómo de fácil reacciona a «Jarvis»**: el reconocimiento de voz a veces escribe «Yarvis», «Jervis»,
  «Harvis», «Travis» o «Jar vis», y cada acento lo dice a su manera («Sharvis», «Jalvis», «Jarvi», «Xàrvis»,
  «Jahvis»). Jarvis compara **cómo suena**, teniendo en cuenta lo que cambian los acentos (la j, la r, la s
  final, las vocales), y si Google duda entre varias frases se queda con la que tiene «Jarvis».
  - **Fácil** (por defecto): aunque lo digas o te entienda mal.
  - **Normal**: solo si suena casi igual.
  - **Solo si lo entiende bien**: por si se activa cuando no le hablas.

  Mientras dictas siempre es estricto, para no cortarte el texto.
- **Actualizaciones**: con **Actualizarse solo** (encendido), cuando sale una versión nueva Jarvis la descarga,
  comprueba que es exactamente la publicada en GitHub (su huella SHA-256) y la instala cuando llevas 5 minutos
  sin usarlo; luego se vuelve a abrir solo. En Linux sale el botón **Actualizar** arriba (pide tu contraseña).
  Con **Buscar ahora** lo miras al momento. Tus ajustes, claves y lo que recuerda no se tocan.
- **Detectar «Jarvis» en el PC, sin internet** (beta, apagado por defecto): mientras espera, no envía nada
  a ningún sitio y responde más rápido. Basta con **«Jarvis»**, dicho en castellano (con la j de «jamón»), en
  catalán o en inglés, o con «Hey Jarvis». Usa [openWakeWord](https://github.com/dscripka/openWakeWord) con dos
  modelos: el suyo de «hey jarvis» y uno propio entrenado para Jarvis (ver [modelos/LEEME.md](modelos/LEEME.md)).
  - Cuando cree oír «Jarvis» con el modelo propio, pasa a texto también esos últimos segundos para comprobar
    que de verdad lo has dicho. Así, «Travis» o «Javier» no lo activan.
  - *Cómo de fácil reacciona a «Jarvis»* también cambia lo seguro que tiene que estar.
  - **Enseñarle tu voz**: en *Ajustes*, debajo de esta opción, pulsa *Enseñarle mi voz*. Dices «Jarvis» 8 veces y
    2 frases sin él, y en un minuto aprende a reconocerte a ti, con tu micrófono y tu habitación. Se hace en tu
    PC, sin internet, y tus grabaciones no se guardan: solo lo aprendido (`jarvis_personal.npz`, en la carpeta
    de Jarvis). *Olvidar mi voz* lo borra. Cómo funciona: [modelos/LEEME.md](modelos/LEEME.md#enseñarle-tu-voz).
- **Ahorro**: modelo según lo difícil que sea, lo fácil con la IA de tu PC, reservas cuando se acaba el uso de tu
  IA (con sus claves gratis) y el contador de lo que has ahorrado hoy. Ver [Gastar menos](#gastar-menos-y-el-modo-gratis).
- **Tu día**: tu ciudad (para el tiempo), el resumen al encender por la mañana y la memoria automática.
- **Cómo te oye**: con Google (rápido, sin instalar nada) o con **Whisper en tu PC** (gratis, sin límite y tu voz
  no sale del PC). Whisper se instala con `instalar.bat`; la primera vez descarga el modelo (*Normal* ocupa unos
  500 MB). Con tarjeta NVIDIA va en la gráfica; si no, en el procesador. Mientras se carga, usa Google.
- **Rutinas** y **Lo que recuerda**: ver [Rutinas](#rutinas) y [Memoria](#memoria).
- **Voz de Jarvis**: cómo te contesta en voz alta. Pulsa **Probar voz** para oírla antes de guardar.
  - **La voz de Jarvis en tu PC** (la mejor si tu PC puede): ilimitada, gratis y sin internet. Usa
    [Chatterbox](https://github.com/resemble-ai/chatterbox) (licencia MIT), que copia la voz de Jarvis a partir
    de una muestra de unos 12 segundos. Se instala con `instalar.bat` (di que sí a «la voz de Jarvis en tu
    PC»). Ocupa unos 5 GB. Con tarjeta NVIDIA habla casi al momento; sin ella tarda unos segundos por frase.
    - Las frases que más dice («¿Sí?», «Un momento, señor»…) las prepara al encender, y suenan al momento.
    - Si tu PC tarda más en generar la voz de lo que dura, Jarvis te lo dice una vez. Para que conteste al
      momento, elige la voz de ElevenLabs o la de Microsoft.
    - Debajo dice si usa tu tarjeta NVIDIA o el procesador. Si tienes NVIDIA y usa el procesador (va lenta),
      pulsa **Arreglar la voz del PC**: abre una ventana que instala PyTorch para tu tarjeta (unos 3 GB) y la
      vuelve a cargar. Funciona también con las RTX 50, que piden una versión más nueva.
    - La primera vez crea la muestra (`muestra_voz_jarvis.mp3`) con tu voz «Jarvis» de ElevenLabs. Para eso
      necesita tu clave una sola vez (unos 200 caracteres de tu cupo); después ya no usa ElevenLabs.
    - Suena muy parecida a la de ElevenLabs, no idéntica.
    - Al encender Jarvis tarda unos segundos en cargarse; mientras, habla con Microsoft.
    - Habla español e inglés; en catalán usa Microsoft.
    - Si algo falla, mira el registro `voz_local.log` en la carpeta temporal de Windows (`%TEMP%\jarvis-voz`).
  - **La voz de Jarvis** (por defecto): una voz propia y original, hecha para este proyecto con ElevenLabs:
    un mayordomo británico que habla español con un ligero acento inglés, grave y tranquilo. Para oírla
    necesitas una clave gratis de ElevenLabs: crea una cuenta en [elevenlabs.io](https://elevenlabs.io),
    copia tu clave (perfil → *API Keys*), pégala y pulsa **Probar voz**. La primera vez, Jarvis **crea la voz en
    tu cuenta** con su «receta» (misma descripción y misma semilla, así sale la misma voz): gasta un poco de tu
    cupo y ocupa uno de tus huecos de voz. Si no puede crearla (por ejemplo, sin huecos libres), usa la que
    más se le parece de las tuyas; con **Buscar voces** puedes elegir otra. El plan gratis
    trae unos 10.000 caracteres al mes; cuando se acaban, Jarvis te avisa y sigue con la voz de Microsoft.
    **Sin clave** habla directamente con la voz de Microsoft, sin avisos ni errores.

    **Cambiar o borrar la clave**: en *Ajustes → Voz de Jarvis → Clave de ElevenLabs* verás cómo acaba la que
    tienes guardada («…a1b2»). Para cambiarla, pega la nueva encima y pulsa **Guardar**. **Borrar** la quita.
    Con **Ver** compruebas lo que has pegado. Al guardar, Jarvis pregunta a ElevenLabs si la clave existe: si
    está mal copiada, no la guarda y te lo dice en rojo.

    **Tu propia voz**: en ElevenLabs, *Voices → Create a voice → Voice Design*, describe la voz (por ejemplo:
    «hombre británico de mediana edad que habla español con un ligero acento inglés; grave, suave y cálida,
    educado e imperturbable, con un toque de ironía»), escucha las muestras y guarda la que te guste con el
    nombre **Jarvis**. Al pulsar **Buscar voces**, la que se llame «Jarvis» sale marcada siempre.
  - **Microsoft**: gratis, sin clave y muy natural. Elige la voz (Álvaro, grave y serena, es la recomendada;
    también hay de México, en catalán, o Andrew, que habla español con acento inglés) y si la quieres
    **un poco más grave**. Es también la que se usa cuando la de Jarvis no puede.
  - **Windows**: la voz de siempre, sin internet. También es la que usa si las otras fallan.

  No imita la voz de ningún actor de verdad: clonar la voz de una persona sin su permiso no está permitido
  (ElevenLabs tampoco lo deja). Lo que sí puedes hacer es elegir una voz con ese estilo: grave, tranquila y elegante.
- **Ventana**: los colores (azul, el de siempre, o rojo y dorado) y si se abre a pantalla completa.

  ![Colores: azul y rojo y dorado](docs/colores.png)
- **Efectos 3D** (encendido): los paneles se inclinan como pantallas holográficas, la ciudad del fondo y su
  suelo se mueven, todo sigue un poco al ratón y se mece mientras Jarvis habla. Si el ordenador va justo o te
  mareas, apágalo: la bola sigue en 3D, pero lo demás se queda plano y quieto. (Si tu sistema
  tiene activado *reducir movimiento*, Jarvis lo respeta.)
- **Idioma**: español, catalán, los dos a la vez (te contesta en el que le hables) o inglés.
- **Atajos**: tus webs con nombre. Por ejemplo, «moodle xarxes locals» con la dirección del curso.
  Jarvis las entiende aunque lo digas distinto («el Moodle de redes locales»).

## Ejemplos

- «Jarvis, abre Chrome y entra al Moodle de Xarxes Locals»
- «Jarvis, entra al Moodle y dime qué tareas tengo para esta semana» *(Chrome)*
- «Jarvis, mira en mi Gmail si me ha escrito el profe» *(Chrome)*
- «Jarvis, busca en Google qué es una VLAN»
- «Jarvis, abre Spotify y pon música»
- «Jarvis, explícame la diferencia entre un switch y un router»
- «Jarvis, crea una carpeta en el escritorio que se llame Prácticas» *(te pide confirmación)*
- «Jarvis, abre el Word que tengo abierto y ponle el título en negrita» *(control del PC)*
- «Jarvis, mira la pantalla y dime qué error me sale» *(control del PC)*
- «Jarvis, mete en una carpeta del escritorio los PDFs de Xarxes que tengo en descargas» *(control del PC)*
- «Jarvis, léete el PDF del tema 4 y hazme un resumen» *(control del PC)*
- «Jarvis, activa el modo oscuro en la configuración de Windows» *(control del PC)*
- «Jarvis, modo clase» *(rutina)*
- «Jarvis, dicta» y luego «hola Marta coma mañana no puedo ir punto» *(dictado, en el programa donde tengas el cursor)*
- «Jarvis, recuerda que el examen de Xarxes es el 15 de enero» y, días después, «Jarvis, ¿cuándo era el examen?»

## Si algo falla

- Abre **`probar_con_consola.bat`** (cierra antes el otro Jarvis): verás en una ventana todo lo que oye y hace.
  En Mac y Linux, mira el registro: `~/Library/Application Support/Jarvis/jarvis.log` (Mac) o
  `~/.config/jarvis/jarvis.log` (Linux), o abre `jarvis` desde una terminal.
- **Mac: no me oye o no hace clics**: revisa los permisos de *Privacidad y seguridad* (ver [Mac](#mac-macos-11-o-más-nuevo))
  y vuelve a abrir Jarvis después de darlos.
- **Linux: la tecla para hablarle o el dictado no van**: estás en Wayland; usa la sesión Xorg (ver arriba).
- **Linux: no sale el icono junto al reloj**: en Ubuntu viene puesto; en Fedora instala la extensión
  *AppIndicator and KStatusNotifierItem Support*. Sin icono, la X minimiza la ventana en vez de esconderla.
- **No hace nada en Chrome o se queda en ámbar mucho rato**: mira si la extensión te pide permiso en Chrome.
- **Con una IA que no es Claude no usa Chrome**: vuelve a ejecutar `instalar.bat` para que instale Node.js.
- **«No has iniciado sesión en ChatGPT»**: vuelve a abrir `instalar.bat`, elige ChatGPT con tu plan e inicia
  sesión (o en una terminal: `codex login`).
- **ChatGPT con tu plan no hace nada o tarda mucho la primera vez**: es normal la primera orden, porque
  prepara el navegador. Si sigue, abre `probar_con_consola.bat` y mira el error de Codex.
- **«Has llegado al límite de uso de tu plan»** o **«Has gastado el uso gratis»**: se ha acabado el uso por
  ahora. Si tienes reservas (claves gratis de Groq o Gemini, u Ollama), Jarvis sigue solo con ellas; si no,
  ponlas en *Ajustes → Ahorro* o espera a que se renueve.
- **Whisper no te entiende o no arranca**: Jarvis te lo dice en la ventana y sigue con Google. Prueba otro
  modelo en *Ajustes → Cómo te oye* o vuelve a ejecutar `instalar.bat`.
- **El tiempo no funciona**: pon tu ciudad en *Ajustes → Tu día*. Sin ciudad, se lo pregunta a la IA.
- **Ollama no responde**: comprueba que Ollama está abierto y que has descargado un modelo (`ollama pull qwen3:4b`).
- **Con Ollama solo contesta, no hace cosas**: ese modelo no sabe usar herramientas. Prueba con `qwen3`
  o `llama3.1`. Los modelos pequeños se lían con tareas largas: para eso, mejor Claude, ChatGPT o Gemini.
- **Hace clics donde no es**: Jarvis tiene en cuenta el escalado de cada pantalla (125 %, 150 %, Retina…) y
  ve todas las pantallas, pero empieza por la principal: si lo que quieres está en otra, díselo («en la pantalla
  de la izquierda»). Para pararlo, botón *Parar* o ratón a la esquina de arriba a la izquierda.
- **Se corta solo mientras habla**: con los altavoces muy altos, a veces se oye a sí mismo. Baja el volumen, usa
  auriculares o apaga *Ajustes → Cortarle con la voz mientras habla o trabaja*.
- **No te entiende**: en el panel *Asistente de voz* ves lo que ha oído. Habla más cerca del micro.
- **Se activa cuando no le hablas** (alguien dice algo que suena a «Jarvis»): en *Ajustes → Cómo de fácil
  reacciona a «Jarvis»*, elige *Normal* o *Solo si lo entiende bien*.
- **Vuelve a hablar con la voz robótica**: la voz elegida no ha funcionado (sin internet, sin cupo de ElevenLabs
  o clave mala). Jarvis te dice el motivo en el chat. En Ajustes, pulsa **Probar voz** para comprobarla.
  Con ElevenLabs, los motivos más comunes son:
  - **«Actividad inusual»**: ElevenLabs bloquea la cuenta gratis si usas VPN o varias cuentas. Quita la VPN.
  - **Sin cupo**: has gastado los caracteres del mes.
  - **Falta el permiso «Text to Speech»**: crea una clave nueva con ese permiso.
- **Tarda en empezar a hablar**: habla frase a frase, así que la primera suena enseguida. Con la voz de Jarvis
  en tu PC y sin tarjeta NVIDIA, cada frase tarda unos segundos en prepararse; con ElevenLabs o Microsoft no.
- **Con «Detectar «Jarvis» en el PC» no reacciona**: pulsa *Enseñarle mi voz* en *Ajustes*, o pon *Cómo de
  fácil reacciona a «Jarvis»* en *Fácil*. Si aun así no, apaga la opción: sin ella, Jarvis te oye igual.
- **«No consigo conectar con Chrome»** (con Claude): la extensión Claude in Chrome tiene que estar instalada y
  con tu cuenta de Claude iniciada en el perfil de Chrome que usa Jarvis. Si la tienes en otro perfil, elígelo en
  *Ajustes → Perfil de Chrome que usa Jarvis*, o instálala en el que abre Jarvis.
- **Una rutina no se activa**: di su nombre tal cual («Jarvis, modo clase»). Si la frase es muy larga, lo toma
  como una orden normal.

## Privacidad

- Para hablar con voz natural, el texto de cada respuesta se envía a Microsoft o a ElevenLabs (según la voz
  que elijas) y vuelve como audio. Con la voz de Jarvis en tu PC o la de Windows no sale de tu PC.
- Solo reacciona cuando oye «Jarvis». Lo que dices se pasa a texto con el reconocimiento de voz de Google
  (o con Whisper, dentro de tu PC, si lo eliges) y se envía a la IA que hayas elegido (con Ollama, la IA no
  sale de tu PC).
- En el modo normal, para saber si has dicho «Jarvis», las frases que oye se pasan a texto con Google.
  Con **Detectar «Jarvis» en el PC** encendido, eso se hace dentro de tu PC: no se envía nada hasta que
  oye «Jarvis». Entonces se envían los últimos 2,5 segundos (para comprobar que has dicho «Jarvis») y lo que
  dices después. Con «Hey Jarvis», solo lo que dices después.
- Con *Controlar todo el PC* encendido, las capturas de pantalla que hace se envían a la IA elegida
  (con Ollama no salen de tu PC).
- Para el tiempo, se envía tu ciudad a Open-Meteo (nada más).
- Con «¿quién es…?» / «¿qué es…?», lo que preguntas se busca en Wikipedia.
- Nunca escribe contraseñas ni datos de pago.
- La IA no puede abrir ni tocar archivos con claves o contraseñas, aunque estén en tu carpeta: el `claves.json`
  de Jarvis, `.ssh`, `.env`, las sesiones de Claude y ChatGPT, las contraseñas guardadas del navegador, etc.
  Así, si una web o un documento traen instrucciones escondidas para robarlas, no puede (ver `secretos.py`).

## Cómo está hecho

| Archivo | Qué hace |
|---|---|
| `jarvis.py` | La app: ventana, icono junto al reloj, escucha y órdenes. |
| `cerebros.py` | Conexión con Claude (vía Claude Code), ChatGPT (vía Codex o con clave), Groq, Gemini y Ollama. |
| `escritorio_mcp.py` | Herramientas para usar el PC: botones de la ventana, captura de cada pantalla (varias pantallas y su escalado, con [mss](https://github.com/BoboTiG/python-mss)), zoom, ratón, teclado y archivos. |
| `web_mcp.py` | Buscar en internet y leer páginas (para las IA que no son Claude). |
| `herramientas.py` | Conecta las IA que no son Claude con las herramientas (PC, web y Chrome con Playwright MCP). |
| `rapido.py` | Lo que hace sin IA (la hora, el volumen, abrir cosas) y saber si cambias de tema. |
| `ordenes.py` | Más órdenes sin IA: apagar, bloquear y capturas, notas, tu música y Wikipedia. |
| `secretos.py` | Los archivos con claves o contraseñas que la IA nunca puede abrir. |
| `teclas.py` | Las teclas para hablarle sin decir «Jarvis» y para dictar (RegisterHotKey en Windows, pynput en Mac y Linux). |
| `plataforma.py` | Lo que cambia según el sistema (Windows, Mac o Linux): abrir programas, sonido, volumen, apagar, ventanas, carpetas, dónde guarda los datos. |
| `dictado.py` | El dictado: entender «dicta», poner signos y quitar muletillas con reglas, y escribir donde está el cursor. |
| `despertar.py` | Saber si has dicho «Jarvis» aunque se haya entendido mal: compara cómo suena («yarvis», «harvis», «jar vis»…). |
| `actualizar.py` | El actualizador: mira en Releases, descarga la versión de tu sistema, comprueba su huella SHA-256 y la instala. |
| `idioma.py` | Saber si le hablas en castellano o en catalán (sin IA) y decir la hora y la fecha en los dos. |
| `enrutador.py` | Cada orden a la IA más barata que pueda con ella, el modelo según la dificultad y las reservas. |
| `extras.py` | Recordatorios, el tiempo, el resumen del día (con titulares), las rutinas a una hora, la memoria automática y el contador de ahorro. |
| `movil.py` | El enlace con la app de Android: un servidor en tu red que solo acepta mensajes cifrados y firmados con el código de emparejamiento. |
| `android/` | La app de Android (Java, sin librerías de fuera). La compila GitHub Actions (`.github/workflows/android.yml`). |
| `acciones.py` | Lo que puede hacer en el PC: abrir webs, programas, volumen, comandos (PowerShell, zsh o bash). |
| `diccionario.py` | Los diccionarios de castellano y catalán: elegir la frase con sentido, saber el idioma y corregir hacia tus palabras. |
| `voz.py` | Hablar (la voz de Jarvis en tu PC, ElevenLabs, voces de Microsoft con [edge-tts](https://github.com/rany2/edge-tts) o Windows), escuchar (micrófono, con Google o con Whisper en tu PC) y detectar «Jarvis» en el PC (openWakeWord y el modelo propio de `modelos/`). |
| `voz_local.py` | La voz de Jarvis en tu PC con Chatterbox. Funciona con su propio Python (`.voz_local`) y Jarvis le pasa las frases. |
| `instalar.ps1` | El instalador de Windows por pasos: lo usan el asistente (`instalador/jarvis.iss`, Inno Setup) e `instalar.bat`. |
| `instalador/` | Las apps de Mac y Linux: `jarvis.spec` (PyInstaller, Python incluido), `empaquetar_mac.sh` (.dmg) y `empaquetar_linux.sh` (.deb y .rpm). Las monta GitHub Actions. |
| `ui/` | La interfaz (HTML, CSS y JavaScript, mostrada con pywebview). |

Para probarlo sin micrófono ni ventana: `.venv\Scripts\python jarvis.py --texto` (en Mac y Linux, desde el código:
`pip install -r instalador/requisitos-app.txt` y `python jarvis.py --texto`).

## Ayudar

- **¿Algo falla o tienes una idea?** Abre un [issue](https://github.com/Samuel1111111111/Jarvis/issues/new/choose):
  hay un formulario para fallos y otro para ideas. Se aceptan en español, català o English.
- **¿Quieres programar algo?** Los *pull requests* son bienvenidos. Mira [Cómo está hecho](#cómo-está-hecho) y
  pruébalo con `.venv\Scripts\python jarvis.py --texto`.
- **¿Te sirve?** Dale una ⭐ arriba a la derecha y compártelo: así lo encuentra más gente.

  [![Compartir en X](https://img.shields.io/badge/Compartir_en_X-000000?style=for-the-badge&logo=x&logoColor=white)](https://x.com/intent/tweet?text=Jarvis%3A%20el%20asistente%20de%20voz%20de%20Iron%20Man%20para%20Windows%2C%20Mac%20y%20Linux%2C%20en%20espa%C3%B1ol%20y%20en%20catal%C3%A0.%20Gratis%20y%20de%20c%C3%B3digo%20abierto&url=https%3A%2F%2Fgithub.com%2FSamuel1111111111%2FJarvis)
  [![Compartir en WhatsApp](https://img.shields.io/badge/Compartir_en_WhatsApp-25D366?style=for-the-badge&logo=whatsapp&logoColor=white)](https://wa.me/?text=Jarvis%2C%20el%20asistente%20de%20voz%20de%20Iron%20Man%20para%20Windows%2C%20Mac%20y%20Linux%20%28gratis%29%3A%20https%3A%2F%2Fgithub.com%2FSamuel1111111111%2FJarvis)

## In English

**JARVIS is an Iron Man–style voice assistant for Windows, macOS, Linux (Ubuntu, Fedora) and Android.** The app and docs are in Spanish, and it
understands **Spanish and Catalan at the same time** (it can also be set to English). Talk to it and it acts
on your PC: it browses with your logged-in Chrome, uses any program by looking at the screen and moving the
mouse and keyboard, manages your files, sets reminders, plays your music and more.

- **Your choice of AI**: your **Claude Pro/Max** or **ChatGPT** subscription (through Claude Code or Codex, no
  API key, no extra cost), or **free**: Groq, Gemini or a local Ollama model.
- **Cheap by design**: simple commands (time, volume, reminders, weather, music, Wikipedia, shutdown…) run
  without any AI; easy questions can go to a local model; harder ones get a model picked by difficulty; if
  your quota runs out, it switches to a free AI.
- **Voice**: Whisper speech recognition on your PC, a custom British-butler voice (local or ElevenLabs) or free
  Microsoft voices. Optional on-device «Jarvis» wake word (Spanish, Catalan and English; custom model) and a global push-to-talk key.
- **Dictation**: say «Jarvis, dicta» and everything you say is typed wherever your cursor is, with punctuation
  and filler words removed, no AI needed (Spanish and Catalan).
- **Careful**: it asks before anything irreversible, and the AI can't open files holding keys or passwords.
- **Install**: Windows: [Jarvis-Instalador.exe](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Instalador.exe) (a wizard that installs
  everything, Python included, no admin rights). Mac: [Jarvis-Mac.dmg](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Mac.dmg) (Apple Silicon) or
  [Jarvis-Mac-Intel.dmg](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Mac-Intel.dmg); unsigned, so allow it in *System Settings → Privacy &
  Security → Open Anyway*. Linux: [Jarvis-Ubuntu.deb](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Ubuntu.deb) or
  [Jarvis-Fedora.rpm](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Fedora.rpm); screen/keyboard control needs an Xorg session.
- **Android**: [Jarvis-Android.apk](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Android.apk) handles phone
  commands (alarms, timers, calls, WhatsApp, music, flashlight, apps) without AI and asks your PC's Jarvis over
  your home Wi-Fi (encrypted and authenticated with a 12-character pairing code), or Groq/Gemini for free.

Issues and pull requests in English are welcome. MIT licensed.

## En català

**JARVIS és un assistent de veu per a Windows, Mac, Linux i Android, a l'estil del d'Iron Man**, que t'entén en **català i castellà
alhora** i et contesta en la llengua que li parlis. Li parles i fa coses a l'ordinador: entra a webs amb la
sessió iniciada (Moodle, Gmail…), fa servir programes, gestiona els fitxers, et posa recordatoris i música…

- Funciona amb el teu pla de **Claude** o **ChatGPT**, o **totalment gratis** (Groq, Gemini o Ollama).
- Moltes ordres **no gasten IA**: «quina hora és?», «avisa'm d'aquí a 10 minuts de treure la pizza», «quin temps
  farà demà?», «posa música de Txarango», «qui és Pau Casals?», «apunta: comprar llet», «bloqueja l'ordinador».
- En català parla amb la veu catalana de Microsoft.
- **Dictat**: «Jarvis, dicta'm» i tot el que diguis s'escriu on tinguis el cursor (Word, el correu, WhatsApp…),
  amb «punt», «coma», «punt i a part»… Acaba amb «fi del dictat». Sense IA.
- **Per instal·lar-lo**: baixa [Jarvis-Instalador.exe](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Instalador.exe) (Windows),
  [Jarvis-Mac.dmg](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Mac.dmg) (Mac), [Jarvis-Ubuntu.deb](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Ubuntu.deb) (Ubuntu) o
  [Jarvis-Fedora.rpm](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Fedora.rpm) (Fedora) i segueix l'assistent o obre'l amb doble clic. Després, a *Ajustes → Idioma*, tria **«Español y català a la vez»**.
- **Al mòbil**: [Jarvis-Android.apk](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Android.apk). Posa alarmes,
  temporitzadors, truca, envia WhatsApps, posa música i obre apps sense IA («posa'm una alarma a les set»), i per
  a la resta pregunta al Jarvis del teu ordinador per la wifi de casa (xifrat) o a Groq/Gemini gratis.
- Porta els **diccionaris complets** de català i castellà: tria la frase que té sentit i corregeix les paraules
  que sonen com els teus programes, dreceres i rutines («obre el mudel» → «obre el moodle»).

## Licencia

MIT. Puedes usarlo, cambiarlo y compartirlo.

Las listas de palabras de `diccionarios/` (`es.txt.gz` y `ca.txt.gz`) salen de
[wordfreq](https://github.com/rspeer/wordfreq), de Robyn Speer, y tienen la licencia
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Los correctores (`es_ES.zip` y `ca.zip`) son los
de LibreOffice (RLA-ES y Softcatalà), con sus licencias libres. Más detalles en
[diccionarios/LEEME.md](diccionarios/LEEME.md).

El modelo `modelos/jarvis_es.onnx` es de Jarvis (MIT). Cómo se entrenó, en [modelos/LEEME.md](modelos/LEEME.md).
