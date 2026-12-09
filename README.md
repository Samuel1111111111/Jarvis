# JARVIS: asistente de voz para Windows con Claude

Una app que se queda en segundo plano (un icono junto al reloj) y a la que le hablas:

> "Jarvis, abre Chrome y entra al Moodle de Xarxes Locals"
> "Jarvis, mira qué tareas tengo pendientes en el Moodle"
> "Jarvis, sube el volumen"

Funciona con **tu cuenta de Claude Pro** (no pagas nada más) y usa tu **extensión Claude in Chrome**
para hacer cosas en tu Chrome de verdad, con tus sesiones ya iniciadas.

## Instalar (solo una vez)

1. Instala **Python 3.12** desde https://www.python.org/downloads/ y marca **"Add python.exe to PATH"**.
2. Ten **Chrome** abierto con la extensión **Claude in Chrome** (con la cuenta del Pro).
3. Descomprime esta carpeta donde quieras que se quede (por ejemplo, `C:\jarvis`). No la muevas después.
4. Doble clic en **`instalar.bat`** y sigue lo que te diga:
   - Instala lo necesario.
   - Te pide iniciar sesión con tu cuenta de Claude, una vez.
   - Abre Claude conectado a Chrome para que aceptes los permisos de la extensión, una vez.
   - Crea un acceso directo **Jarvis** en el escritorio y hace que **se abra solo al encender el PC**.
5. Pon la dirección de tu Moodle: clic derecho en el icono de Jarvis → **Editar atajos**.
   Cambia `https://TU-MOODLE/...` por la dirección que ves en Chrome cuando estás en el curso. Guarda y,
   desde el icono, **Salir**. Luego vuelve a abrir Jarvis desde el escritorio.

Ya está. A partir de aquí no tienes que abrir nada: enciendes el PC y le hablas.

## Cómo se usa

- Di **"Jarvis"** y lo que quieras en la misma frase. Oirás un pitido cuando te haya oído.
  También vale decir solo "Hola Jarvis", esperar a que diga "¿Sí?" y entonces pedirle algo.
- Después de contestar, se queda unos segundos escuchando: puedes seguir hablando **sin repetir "Jarvis"**.
- Si le pides algo en una web y Chrome está cerrado, lo abre él.
- Antes de **entregar una tarea, enviar un correo, comprar, borrar** o ejecutar comandos en el PC,
  te pregunta y espera a que digas **"sí"**.

El color del icono te dice qué hace:
🔵 esperando a que digas "Jarvis" · 🟢 escuchándote · 🟠 pensando o trabajando · ⚪ en pausa · 🔴 error

Clic derecho en el icono: **Pausar** (deja de escuchar), **Editar atajos**, **Ver registro**, **Salir**.

## Ejemplos

- "Jarvis, abre Chrome y entra al Moodle de Xarxes Locals"
- "Jarvis, entra al Moodle y dime qué tareas tengo para esta semana"
- "Jarvis, busca en Google qué es una VLAN"
- "Jarvis, abre Spotify y pon música"
- "Jarvis, ¿qué tiempo hará mañana?"
- "Jarvis, explícame la diferencia entre un switch y un router"
- "Jarvis, crea una carpeta en el escritorio que se llame Prácticas"

## Ajustes (`config.json`)

| Opción | Qué hace |
|---|---|
| `atajos` | Tus webs con nombre (Moodle, asignaturas…). Claude las entiende aunque lo digas distinto. |
| `modelo` | `sonnet` (rápido, recomendado), `opus` (más listo, gasta más límite) o `haiku` (el más rápido). |
| `usar_chrome` | `false` si no quieres que toque tu Chrome. |
| `idioma` | `es-ES` para hablarle en español, `ca-ES` en catalán. |
| `segundos_conversacion` | Cuánto rato sigue escuchando sin "Jarvis" después de responder. |
| `palabras_clave` | Variantes de "Jarvis" que acepta (a veces entiende "yarvis"). |

Después de cambiar algo: icono → **Salir**, y vuelve a abrir Jarvis desde el escritorio.

## Si algo falla

- Abre **`probar_con_consola.bat`**: es Jarvis, pero viendo en una ventana todo lo que oye y hace.
  (Cierra antes el otro desde el icono → Salir.)
- **No hace nada en Chrome o se queda en naranja mucho rato**: mira si la extensión te está pidiendo permiso en Chrome.
- **"Puede que hayas llegado al límite"**: has gastado el uso de tu plan Pro por ahora. Se renueva a las pocas horas.
- **No te entiende**: en el registro (icono → Ver registro) verás qué ha entendido. Habla más cerca del micro.

## Privacidad y seguridad

- Solo reacciona cuando oye "Jarvis". Lo que dices se envía a Google (para pasarlo a texto) y a Claude.
- Cada orden gasta un poco del límite de tu plan Pro, el mismo que usas en claude.ai.
- Nunca escribe contraseñas ni datos de pago. Lo que no se puede deshacer siempre te lo pregunta antes.
