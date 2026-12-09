# JARVIS: asistente de voz para Windows

Le hablas y hace cosas en tu PC:

> «Jarvis, abre Chrome y entra al Moodle de Xarxes Locals»
> «Jarvis, mira qué tareas tengo pendientes en el Moodle»
> «Jarvis, sube el volumen y pon música»

![Jarvis esperando una orden](docs/captura.png)

- Funciona con la IA que prefieras: **Claude** (con tu plan Pro, sin pagar más), **ChatGPT**, **Gemini**
  u **Ollama** (gratis, dentro de tu PC).
- Con Claude puede usar tu **Chrome de verdad** gracias a la extensión Claude in Chrome: entra en webs con tu
  sesión iniciada, lee, hace clics y rellena cosas.
- Se queda en segundo plano junto al reloj y se abre solo al encender el PC.
- Antes de algo que no se puede deshacer (entregar una tarea, enviar un correo, borrar, ejecutar comandos)
  te pregunta y espera tu «sí».

## Instalar

1. Instala **Python 3.12** desde https://www.python.org/downloads/ y marca **«Add python.exe to PATH»**.
2. Descarga este proyecto (botón verde **Code → Download ZIP**) y descomprímelo en una carpeta fija,
   por ejemplo `C:\jarvis`. No la muevas después.
3. Doble clic en **`instalar.bat`**. Te pregunta qué IA quieres usar y te guía:

| IA | Qué necesitas | Coste |
|---|---|---|
| **Claude** (recomendado) | Una cuenta de Claude Pro o Max. El instalador pone Claude Code, que Jarvis usa por detrás. | Incluido en tu plan |
| **ChatGPT** | Una clave de la API de OpenAI ([crear clave](https://platform.openai.com/api-keys)). | Pago por uso |
| **Gemini** | Una clave de Google AI Studio ([crear clave](https://aistudio.google.com/apikey)). | Tiene uso gratis |
| **Ollama** | [Ollama](https://ollama.com/download) instalado y un modelo descargado. | Gratis, en tu PC |

Al terminar, Jarvis se abre y queda un acceso directo en el escritorio.

## Usarlo

- Di **«Jarvis»** y lo que quieras en la misma frase. Oirás un pitido cuando te haya oído.
- Después de contestar sigue escuchando unos segundos: puedes seguir hablando **sin repetir «Jarvis»**.
  Di «adiós» o «eso es todo» para cortar.
- También puedes **escribirle** abajo a la derecha, o pulsar el **micrófono** para hablarle sin decir «Jarvis».
- La **X** solo esconde la ventana: Jarvis sigue escuchando. Para cerrarlo del todo, clic derecho en el icono
  junto al reloj → **Salir**.

El núcleo cambia de color según lo que hace: azul esperando, verde escuchándote, ámbar pensando,
gris en pausa, rojo si algo falla.

## Ajustes

Botón de la rueda (arriba a la derecha):

![Ajustes de Jarvis](docs/ajustes.png)

- **Qué inteligencia usa**: Claude, ChatGPT, Gemini u Ollama. Las claves se guardan solo en tu PC
  (en `claves.json`, que nunca se sube a GitHub).
- **Modelo**: con Claude, Opus (por defecto), Sonnet, Haiku o Fable. Con las demás, pulsa *Buscar modelos*
  y Jarvis te enseña los que tienes disponibles; en *Automático* elige uno rápido.
- **Cuánto piensa antes de contestar** (solo Claude): de *poco* a *máximo*. Por defecto, *alto*.
  Más esfuerzo hace mejor las tareas difíciles, pero tarda más y gasta más límite de tu plan.
- **Chat nuevo al cambiar de tema**: si empiezas con «Jarvis» y hablas de otra cosa, Jarvis empieza un chat
  nuevo para no mezclar temas. También empieza uno nuevo al salir de Jarvis (icono → Salir), al decir «adiós»,
  con el botón *Nuevo chat* o tras 10 minutos sin hablar. Esconder o minimizar la ventana no cierra el chat. Con Claude, cada chat se guarda con nombre y lo puedes retomar
  con `claude --resume`.
- **Usar mi Chrome**: solo con Claude. Necesita la extensión Claude in Chrome con la misma cuenta.
- Cuando Jarvis usa Chrome, lo pone delante para que lo veas trabajar, y siempre habla como Jarvis.
  Para que no salga el aviso amarillo de Chrome («… ha empezado a depurar este navegador»), deja que Chrome
  lo abra Jarvis: cierra Chrome y di «Jarvis, abre Chrome». Las marcas que la extensión pone en sus pestañas
  no se pueden quitar desde fuera.
- **Idioma**: español, catalán o inglés.
- **Atajos**: tus webs con nombre. Por ejemplo, «moodle xarxes locals» con la dirección del curso.
  Jarvis las entiende aunque lo digas distinto («el Moodle de redes locales»).

## Ejemplos

- «Jarvis, abre Chrome y entra al Moodle de Xarxes Locals»
- «Jarvis, entra al Moodle y dime qué tareas tengo para esta semana» *(Claude + Chrome)*
- «Jarvis, mira en mi Gmail si me ha escrito el profe» *(Claude + Chrome)*
- «Jarvis, busca en Google qué es una VLAN»
- «Jarvis, abre Spotify y pon música»
- «Jarvis, explícame la diferencia entre un switch y un router»
- «Jarvis, crea una carpeta en el escritorio que se llame Prácticas» *(te pide confirmación)*

## Si algo falla

- Abre **`probar_con_consola.bat`** (cierra antes el otro Jarvis): verás en una ventana todo lo que oye y hace.
- **No hace nada en Chrome o se queda en ámbar mucho rato**: mira si la extensión te pide permiso en Chrome.
- **«Puede que hayas llegado al límite»**: has gastado el uso de tu plan por ahora. Se renueva en unas horas.
- **Ollama no responde**: comprueba que Ollama está abierto y que has descargado un modelo (`ollama pull llama3.2`).
- **No te entiende**: debajo del núcleo ves lo que ha oído. Habla más cerca del micro.

## Privacidad

- Solo reacciona cuando oye «Jarvis». Lo que dices se pasa a texto con el reconocimiento de voz de Google
  y se envía a la IA que hayas elegido (con Ollama, la IA no sale de tu PC).
- Nunca escribe contraseñas ni datos de pago.

## Cómo está hecho

| Archivo | Qué hace |
|---|---|
| `jarvis.py` | La app: ventana, icono junto al reloj, escucha y órdenes. |
| `cerebros.py` | Conexión con Claude (vía Claude Code), ChatGPT, Gemini y Ollama. |
| `acciones.py` | Lo que puede hacer en el PC: abrir webs, programas, volumen, PowerShell. |
| `voz.py` | Hablar (voz de Windows) y escuchar (micrófono). |
| `ui/` | La interfaz (HTML, CSS y JavaScript, mostrada con pywebview). |

Para probarlo sin micrófono ni ventana: `.venv\Scripts\python jarvis.py --texto`

## Licencia

MIT. Puedes usarlo, cambiarlo y compartirlo.
