"""Jarvis en inglés (Ajustes → «Idioma en el que le hablas» → English).

Jarvis se escribió en castellano (y catalán). Para el inglés no se ha duplicado cada orden: se traduce en los
bordes, sin IA y al instante.

- Lo que oye: «what time is it», «turn the volume up», «remind me in 10 minutes to…» se convierten en la orden
  equivalente en castellano, la que ya entienden las órdenes sin IA (a_castellano). Lo que no es una orden
  sencilla va a la IA tal cual, en inglés, y la IA contesta en inglés.
- Lo que dice: las frases hechas de Jarvis (avisos, errores, confirmaciones) se traducen con la tabla de abajo
  (traducir). Las frases que se montan con datos (el tiempo, los recordatorios, la hora) se escriben ya en
  inglés donde se montan, con el cuarto argumento de _t().

Si falta alguna traducción, Jarvis la dice en castellano: no se rompe nada.
"""

import re

ACTIVO = False  # ¿Jarvis va en inglés? Lo pone activar() al cargar o guardar los ajustes


def activar(config: dict) -> bool:
    global ACTIVO
    ACTIVO = str(config.get("idioma", "")).lower().startswith("en")
    return ACTIVO


# ---------- Lo que oye: inglés -> la orden en castellano ----------

_NUMEROS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
            "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20,
            "thirty": 30, "forty": 40, "forty five": 45, "fifty": 50, "sixty": 60, "ninety": 90}
_N = r"(?:\d+(?:[.,]\d+)?|" + "|".join(sorted(map(re.escape, _NUMEROS), key=len, reverse=True)) + ")"
_UNIDADES = {"second": "segundos", "sec": "segundos", "minute": "minutos", "min": "minutos", "hour": "horas"}
_PC = r"(?:the |my |this )?(?:computer|pc|laptop|machine)"


def _numero(texto: str) -> str:
    texto = texto.strip().lower()
    return str(_NUMEROS.get(texto, texto))


def _unidad(texto: str) -> str:
    texto = texto.lower().rstrip("s")
    return next((v for k, v in _UNIDADES.items() if texto.startswith(k)), "minutos")


def _duracion(m: re.Match) -> str:
    """«10 minutes», «an hour», «half an hour», «an hour and a half» -> «10 minutos», «media hora»…"""
    if m["media"]:
        return "media hora"
    if m["horaymedia"]:
        return "una hora y media"
    return f"{_numero(m['n'])} {_unidad(m['u'])}"


_DURACION = (r"(?:(?P<media>half an hour)|(?P<horaymedia>an hour and a half|one and a half hours)|"
             r"(?P<n>" + _N + r") (?P<u>seconds?|secs?|minutes?|mins?|hours?))")


def _hora(m: re.Match) -> str:
    """«5», «5:30», «5 pm», «17:30», «noon» -> «a las 5 de la tarde», «a las 17:30»…"""
    if m["mediodia"]:
        return "a las 12:00"
    if m["medianoche"]:
        return "a las 0:00"
    h = int(_numero(m["h"]))
    minuto = m["m"] or ""
    parte = (m["ampm"] or "").replace(".", "").lower()
    if parte == "pm" and h < 12:
        h += 12
    elif parte == "am" and h == 12:
        h = 0
    manana = " de la manana" if parte == "am" and h else ""  # «5 am» no puede acabar siendo las 5 de la tarde
    if minuto or parte:
        return f"a las {h}:{minuto or '00'}{manana}"
    return f"a las {h}"


_HORA = (r"(?:(?P<mediodia>noon|midday)|(?P<medianoche>midnight)|(?P<h>\d{1,2}|" +
         "|".join(k for k in _NUMEROS if k not in ("a", "an") and " " not in k) + r")"
         r"(?:[:.](?P<m>\d{2}))?(?: ?(?P<ampm>a\.?m\.?|p\.?m\.?))?(?: o'?clock)?)")


def _que_hacer(*textos: str | None) -> str:
    return next((t.strip() for t in textos if t and t.strip()), "")


def _recordatorio_duracion(m: re.Match) -> str:
    texto = _que_hacer(m["t1"], m["t2"])
    return f"recuerdame en {_duracion(m)}" + (f" que {texto}" if texto else "")


def _recordatorio_hora(m: re.Match) -> str:
    texto = _que_hacer(m.groupdict().get("t1"), m["t2"])
    manana = "manana " if m["manana1"] or m["manana2"] else ""
    return f"recuerdame {manana}{_hora(m)}" + (f" que {texto}" if texto else "")


def _wiki(m: re.Match) -> str:
    que = re.sub(r"^(?:the|a|an) ", "", m["que"].strip(), flags=re.I)
    return ("quien es " if m["quien"].lower() == "who" else "que es ") + que


_YA = r"(?: (?:now|right now|please|for me))*"
_REGLAS: list[tuple[re.Pattern, object]] = [(re.compile("(?:" + p + ")$", re.I), r) for p, r in [
    # La hora y la fecha
    (r"(?:what(?:'s| is) the time|what time is it|tell me the time|do you (?:know|have) the time)" + _YA, "que hora es"),
    (r"(?:what(?:'s| is) (?:the date|today's date|the date today)|what day is (?:it|today)(?: today)?|"
     r"what's today|what date is it(?: today)?)" + _YA, "que dia es hoy"),
    # Dictado (antes que «start…» y «open…»)
    (r"(?:start )?(?:dictation|dictating)(?: mode)?|dictate|take (?:a )?dictation|type what i say", "dicta"),
    (r"(?:dictate|type)[:,]? (?P<x>.+)", lambda m: "dicta " + m["x"]),
    # El volumen y la música
    (r"(?:turn|crank|bump) (?:it|the volume|the sound|the music) up(?: a bit)?|turn up the (?:volume|sound|music)|"
     r"volume up|louder|(?:raise|increase) the volume", "sube el volumen"),
    (r"(?:turn) (?:it|the volume|the sound|the music) down(?: a bit)?|turn down the (?:volume|sound|music)|"
     r"volume down|quieter|(?:lower|decrease|reduce) the volume", "baja el volumen"),
    (r"(?:mute|unmute)(?: the (?:sound|computer|pc|volume))?", "silencia"),
    (r"(?:play|put on|shuffle) (?:my|some) music|play music", "pon mi musica"),
    (r"(?:play|put on) (?:some )?(?:music|songs?|tracks?|the album|the record) (?:by|from|of) (?P<x>.+)",
     lambda m: "pon musica de " + m["x"]),
    (r"(?:pause|resume|stop|continue)(?: the)? (?:music|song|video|track)|pause|resume|unpause", "pausa la musica"),
    (r"(?:next|skip)(?: (?:the )?(?:song|track|video))?(?: song)?|play the next (?:song|track)|skip this(?: song)?",
     "siguiente cancion"),
    (r"(?:previous|last) (?:song|track)|go back a (?:song|track)|play the previous (?:song|track)", "cancion anterior"),
    # El ordenador
    (r"(?:shut ?down|turn off|power off|switch off) " + _PC, "apaga el ordenador"),
    (r"(?:restart|reboot) " + _PC, "reinicia el ordenador"),
    (r"(?:put|send) " + _PC + r" to sleep|(?:sleep|suspend) " + _PC, "suspende el ordenador"),
    (r"(?:log|sign) (?:me )?out", "cierra la sesion"),
    (r"lock (?:" + _PC + r"|the screen)", "bloquea el ordenador"),
    (r"(?:take|grab|make|do) (?:a )?screenshot|screenshot|capture the screen", "haz una captura"),
    (r"cancel (?:the )?(?:shutdown|restart|reboot)|don't (?:shut ?down|turn off|restart)(?: " + _PC + r")?",
     "cancela el apagado"),
    # Notas
    (r"(?:take|make) (?:a )?note(?: that)?[:,]? (?P<x>.+)|(?:note|write down|jot down)[:,]? (?P<y>.+)",
     lambda m: "apunta: " + (m["x"] or m["y"])),
    (r"(?:read|tell me|what are)(?: me)? (?:my|the) notes|what notes do i have", "lee mis notas"),
    (r"open (?:my|the) notes", "abre mis notas"),
    (r"(?:delete|clear|erase|remove)(?: all)?(?: of)?(?: my| the)? notes", "borra las notas"),
    # Recordatorios y temporizadores
    (r"(?:set (?:a |an )?)?(?:timer|alarm) (?:for )?" + _DURACION, lambda m: f"pon un temporizador de {_duracion(m)}"),
    (r"(?:set )?(?:a |an )?" + _DURACION.replace("(?P<u>seconds?|secs?|minutes?|mins?|hours?)",
                                                  "(?P<u>second|sec|minute|min|hour)") + " timer",
     lambda m: f"pon un temporizador de {_duracion(m)}"),
    (r"(?:remind me|set a reminder|reminder)(?: to (?P<t1>.+?))? in " + _DURACION + r"(?: (?:to|that|about) (?P<t2>.+))?",
     _recordatorio_duracion),
    (r"(?:remind me|set a reminder|reminder|wake me up)(?: to (?P<t1>.+?))?(?: (?P<manana1>tomorrow))? at " + _HORA +
     r"(?: (?P<manana2>tomorrow))?(?: (?:to|that|about) (?P<t2>.+))?", _recordatorio_hora),
    (r"(?:(?:set|put|create) )?(?:me )?(?:an? |the |my )?alarm (?:for |at )(?:(?P<manana1>tomorrow) (?:at )?)?" + _HORA +
     r"(?: (?P<manana2>tomorrow))?(?: (?:to|that|about) (?P<t2>.+))?",
     lambda m: _recordatorio_hora(m).replace("recuerdame", "avisame", 1)),
    (r"(?:what|which) (?:reminders|timers|alarms) do i have(?: set| left)?|(?:read|tell me|list)(?: me)? "
     r"(?:my|the) reminders|do i have any reminders", "que recordatorios tengo"),
    (r"(?:cancel|delete|remove|clear|stop) (?P<todos>all (?:of )?)?(?:my |the )?(?P<que>reminders?|timers?|alarms?)"
     r"(?: (?:to|about|for|of) (?P<cual>.+))?",
     lambda m: "cancela " + ("todos " if m["todos"] else "") + {"reminder": "el recordatorio",
     "reminders": "los recordatorios", "timer": "el temporizador", "timers": "los temporizadores",
     "alarm": "la alarma", "alarms": "las alarmas"}[m["que"].lower()] + (f" de {m['cual']}" if m["cual"] else "")),
    # El tiempo y el resumen
    (r"(?:what(?:'s| is| will)|how(?:'s| is| will)) the weather(?: be)?(?: like)?(?: (?:today|now|tomorrow))?"
     r"(?: in (?P<ciudad>[\w .'-]+?))?(?: (?:today|now|tomorrow))?|"
     r"(?:what's|what is) the weather going to be like(?: tomorrow)?(?: in (?P<ciudad2>[\w .'-]+?))?(?: tomorrow)?|"
     r"(?:is it going to|will it) rain(?: (?:today|tomorrow))?(?: in (?P<ciudad3>[\w .'-]+?))?(?: (?:today|tomorrow))?",
     lambda m: _tiempo(m)),
    (r"(?:give me |tell me |what's )?(?:my |the )?(?:daily |morning )?(?:briefing|summary|rundown)(?: for today)?|"
     r"what do i have (?:on )?today|what's my day(?: like)?", "resumen del dia"),
    # Lo que ha gastado
    (r"how much (?:have you|did you|did that) (?:spend|spent|use|used|cost)(?: on (?:that|the last task))?",
     "cuanto has gastado"),
    # Abrir algo (al final: «open…» abre atajos, programas y webs)
    (r"(?:open|launch|start|go to|bring up|fire up)(?: up)? (?P<x>.+)", lambda m: "abre " + m["x"]),
    # Wikipedia
    (r"(?P<quien>who|what)(?:'s| is| was| are| were) (?P<que>.+)", _wiki),
]]


def _tiempo(m: re.Match) -> str:
    texto = m.group(0).lower()
    ciudad = (m["ciudad"] or m["ciudad2"] or m["ciudad3"] or "").strip()
    base = "va a llover" if "rain" in texto else "que tiempo hace"
    cuando = "manana" if "tomorrow" in texto else ""
    return " ".join(x for x in (base, cuando, f"en {ciudad}" if ciudad else "") if x)


_ANTES = re.compile(r"^(?:(?:hey |ok |okay )?jarvis[,.!]?\s+)?(?:(?:can|could|would|will) you\s+|please\s+|"
                    r"i(?:'d| would) like (?:you )?to\s+|i want (?:you )?to\s+)?", re.I)
_DESPUES = re.compile(r"[\s,]*(?:please|for me|thanks|thank you|now)?[\s.!?]*$", re.I)


def a_castellano(orden: str) -> str:
    """La orden en inglés como la dirías en castellano, si es de las que Jarvis hace sin IA. Si no, tal cual."""
    if not ACTIVO:
        return orden
    texto = _DESPUES.sub("", _ANTES.sub("", orden.strip()))
    texto = re.sub(r"\s+", " ", texto.replace("’", "'"))
    for patron, castellano in _REGLAS:
        m = patron.match(texto)
        if m:
            return castellano(m) if callable(castellano) else castellano
    return orden


# Para cortarle, decir que sí y despedirse (se añaden a las listas de jarvis.py)
PARAR = {"stop", "quiet", "silence", "enough", "wait", "hush", "shush", "cancel", "shut", "up", "hold", "on"}
RELLENO_PARAR = {"please", "ok", "okay", "now", "that's", "thats", "it", "jarvis", "talking", "be", "just"}
SI = ("yes", "yeah", "yep", "sure", "do it", "go ahead", "okay", "ok", "of course", "please do", "confirm",
      "absolutely", "affirmative", "go on")
DESPEDIDA = ("goodbye", "good bye", "bye", "bye bye", "see you", "see you later", "bye jarvis", "thanks jarvis",
             "thank you jarvis", "that's all", "thats all", "that will be all", "nothing else")
RELLENO_DESPEDIDA = set("""no thanks thank you very much for now ok okay jarvis good night well today later then i'm im done
all right alright""".split())
ESTADOS = {"iniciando": "starting", "esperando": "waiting", "escuchando": "listening", "pensando": "thinking",
           "hablando": "speaking", "pausado": "paused", "error": "error", "dictando": "dictating"}


# ---------- Lo que dice: castellano -> inglés ----------

# Frases hechas. «{}» es un trozo que cambia (un nombre, un número, un error…), y también se traduce si puede.
TEXTOS = {
    # jarvis.py
    "No se pudo preparar la IA: {}": "I couldn't set up the AI: {}",
    "Eso solo lo hago si me lo confirmas en el PC.": "I'll only do that if you confirm it on the PC.",
    "Desde el móvil: {}": "From the phone: {}",
    "He escrito: {}": "I typed: {}",
    "No tengo ninguna IA configurada.": "I don't have any AI set up.",
    "Algo ha fallado. Mira el registro.": "Something went wrong. Check the log.",
    "Comando que quiere ejecutar: {}": "Command it wants to run: {}",
    "Lo que quiere ejecutar: {}": "What it wants to run: {}",
    "Quiero abrir el programa {}. ¿Lo hago?": "I want to open the program {}. Shall I?",
    "He perdido el micrófono. En cuanto vuelva, sigo escuchando.":
        "I've lost the microphone. As soon as it's back, I'll keep listening.",
    "Ya vuelvo a tener micrófono: te escucho.": "I have a microphone again: I'm listening.",
    "Buenos días. Todos los sistemas funcionan con normalidad. ¿En qué puedo ayudarle?":
        "Good morning. All systems are running normally. How may I help you?",
    "No encuentro ningún micrófono para dictar.": "I can't find a microphone for dictation.",
    "No he podido escribir. ¿Tienes el cursor en algún sitio donde se pueda escribir?":
        "I couldn't type. Is the cursor somewhere you can type?",
    "He apuntado en la memoria: {}": "I've saved this to memory: {}",
    "Toca la rutina «{}» (programada a las {}).": "Time for the “{}” routine (scheduled for {}).",
    "Ha habido un problema: {}": "There was a problem: {}",
    "{} Pero: {}": "{} But: {}",
    "Desde el móvil no se hace sin confirmar: {}": "From the phone, this needs confirming first: {}",
    "No encuentro ningún micrófono. Puedes escribirme las órdenes aquí abajo.":
        "I can't find a microphone. You can type your commands down here.",
    "No he podido mirar si hay versión nueva (¿sin internet?).": "I couldn't check for a new version (no internet?).",
    "Tienes la última versión ({}).": "You have the latest version ({}).",
    "Hay una versión nueva de Jarvis ({}). Descárgala en {}": "There's a new version of Jarvis ({}). Download it at {}",
    "Hay una versión nueva de Jarvis ({}). Pulsa «Actualizar», arriba, para instalarla{}.":
        "There's a new version of Jarvis ({}). Press “Update” at the top to install it{}.",
    " (te pedirá tu contraseña)": " (it will ask for your password)",
    "Hay una versión nueva: {}.": "There's a new version: {}.",
    "No he podido descargar la versión {}: {}. Lo vuelvo a intentar más tarde.":
        "I couldn't download version {}: {}. I'll try again later.",
    "sin conexión": "no connection",
    "Actualizando Jarvis a la versión {}. Se vuelve a abrir solo en un momento.":
        "Updating Jarvis to version {}. It will reopen by itself in a moment.",
    "No he podido instalar la versión {}.": "I couldn't install version {}.",
    "Pausar (no escuchar)": "Pause (stop listening)",
    "Seguir escuchando": "Resume listening",
    "Parar lo que está haciendo": "Stop what it's doing",
    "Mostrar Jarvis": "Show Jarvis",
    "Reanudar": "Resume",
    "Listo: {}.": "Done: {}.",
    "Salir": "Quit",
    "Estás en Wayland: Jarvis te oye y te contesta, pero dictar, usar el ratón y el teclado por ti y las teclas "
    "rápidas no funcionan en todas las ventanas. Para que funcione todo, al iniciar sesión elige «Ubuntu en Xorg» "
    "(la rueda de abajo a la derecha).":
        "You're on Wayland: Jarvis hears you and answers, but dictation, using the mouse and keyboard for you and "
        "the hotkeys don't work in every window. For everything to work, choose “Ubuntu on Xorg” when you log in "
        "(the gear at the bottom right).",
    "No he podido abrir el enlace con el móvil (puerto {}): {}": "I couldn't open the phone link (port {}): {}",
    "no sé instalar eso": "I don't know how to install that",
    "antes instala Node.js (te abro su web)": "install Node.js first (I'm opening its website)",
    "no encuentro ninguna terminal para instalarlo": "I can't find a terminal to install it",
    "Pega primero tu clave de ElevenLabs.": "Paste your ElevenLabs key first.",
    "No he podido consultar las voces: {}": "I couldn't fetch the voices: {}",
    "No he podido probar la voz: {}": "I couldn't test the voice: {}",
    "La voz de Jarvis en tu PC, por ahora, solo está en Windows.": "Jarvis's voice on your PC is only on Windows for now.",
    "No he podido abrir el instalador: {}": "I couldn't open the installer: {}",
    "No puedo usar el micrófono: {}": "I can't use the microphone: {}",
    "No he podido aprender tu voz: {}": "I couldn't learn your voice: {}",
    "No he podido consultar los modelos: {}": "I couldn't fetch the models: {}",
    "No conozco esa clave.": "I don't know that key.",
    "Hecho.": "Done.",
    "Dicto. Di «fin del dictado» cuando acabes.": "Dictating. Say “end dictation” when you're done.",
    "Fin del dictado.": "Dictation ended.",
    "Rutina «{}». Haz esto, en orden:\n{}": "Routine “{}”. Do this, in order:\n{}",
    # ordenes.py (preguntas antes de apagar)
    "¿Apago el ordenador?": "Shall I shut down the computer?",
    "¿Reinicio el ordenador?": "Shall I restart the computer?",
    "¿Suspendo el ordenador?": "Shall I put the computer to sleep?",
    "¿Cierro la sesión? Lo que no hayas guardado se perderá.": "Shall I sign out? Anything you haven't saved will be lost.",
    # acciones.py
    "Abierto: {}": "Opened: {}",
    "Abriendo {}.": "Opening {}.",
    "Error: solo se pueden abrir direcciones http o https.": "Error: only http or https addresses can be opened.",
    "Error: no tengo ningún atajo llamado {}.": "Error: I don't have a shortcut called {}.",
    "Error: primero tienes que poner la dirección real de ese atajo en los ajustes.":
        "Error: first you need to set that shortcut's real address in the settings.",
    "Error: no encuentro ninguna aplicación llamada {}.": "Error: I can't find an app called {}.",
    "Error: no he podido abrir {}.": "Error: I couldn't open {}.",
    "Error: no sé hacer {}.": "Error: I don't know how to do {}.",
    "Error: no encuentro ningún reproductor de música abierto.": "Error: I can't find an open music player.",
    "Error: no he podido cambiar el volumen.": "Error: I couldn't change the volume.",
    "no encuentro ningún reproductor de música abierto.": "I can't find an open music player.",
    "no he podido cambiar el volumen.": "I couldn't change the volume.",
    "Quiero {}. ¿Lo hago?": "I'm about to {}. Shall I go ahead?",
    "ejecutar un comando": "run a command",
    "Vale, no lo hago.": "OK, I won't.",
    "Error: el comando ha fallado. {}": "Error: the command failed. {}",
    "Error: el comando tardó demasiado y se canceló.": "Error: the command took too long and was cancelled.",
    "Error: no sé qué tengo que recordar.": "Error: I don't know what to remember.",
    "Error: no tenía nada guardado sobre eso.": "Error: I had nothing saved about that.",
    "Error: acción desconocida {}": "Error: unknown action {}",
    "Error: no he entendido para cuándo es el recordatorio.": "Error: I didn't understand when the reminder is for.",
    "Error: esa hora ya ha pasado.": "Error: that time has already passed.",
    "Recordado.": "I'll remember that.",
    "Olvidado.": "Forgotten.",
    "Lo he olvidado todo.": "I've forgotten everything.",
    # cerebros.py
    "No te he entendido.": "I didn't understand you.",
    "Claude ha tardado demasiado y lo he parado.": "Claude took too long, so I stopped it.",
    "ChatGPT ha tardado demasiado y lo he parado.": "ChatGPT took too long, so I stopped it.",
    "Vale, paro.": "OK, stopping.",
    "Claude Code ha dado un error. Mira el registro para más detalles.":
        "Claude Code gave an error. Check the log for details.",
    "Codex ha dado un error. Mira el registro para más detalles.": "Codex gave an error. Check the log for details.",
    "No tienes Claude Code instalado.": "You don't have Claude Code installed.",
    "No tienes Codex instalado (lo que usa Jarvis para hablar con ChatGPT).":
        "You don't have Codex installed (what Jarvis uses to talk to ChatGPT).",
    "Abre instalar.bat y elige Claude, o elige otra IA en los ajustes.":
        "Open instalar.bat and choose Claude, or choose another AI in the settings.",
    "Ve a Ajustes → «Programas que usa Jarvis» → Instalar Claude Code, o elige otra IA.":
        "Go to Settings → “Programs Jarvis uses” → Install Claude Code, or choose another AI.",
    "Abre instalar.bat y elige ChatGPT con tu plan, o elige otra IA en los ajustes.":
        "Open instalar.bat and choose ChatGPT with your plan, or choose another AI in the settings.",
    "Ve a Ajustes → «Programas que usa Jarvis» → Instalar Codex (necesita Node.js), o elige otra IA.":
        "Go to Settings → “Programs Jarvis uses” → Install Codex (needs Node.js), or choose another AI.",
    "No has iniciado sesión en ChatGPT.": "You're not signed in to ChatGPT.",
    "Vuelve a abrir instalar.bat y elige ChatGPT con tu plan para iniciarla, o elige otra IA en los ajustes.":
        "Open instalar.bat again and choose ChatGPT with your plan to sign in, or choose another AI in the settings.",
    "Ve a Ajustes → «Programas que usa Jarvis» → Instalar Codex: al acabar te pide iniciar sesión.":
        "Go to Settings → “Programs Jarvis uses” → Install Codex: it asks you to sign in when it finishes.",
    "No has iniciado sesión en Claude.": "You're not signed in to Claude.",
    "Vuelve a abrir instalar.bat y elige Claude para iniciarla, o elige otra IA en los ajustes.":
        "Open instalar.bat again and choose Claude to sign in, or choose another AI in the settings.",
    "Ve a Ajustes → «Programas que usa Jarvis» → Instalar Claude Code: al acabar te pide iniciar sesión.":
        "Go to Settings → “Programs Jarvis uses” → Install Claude Code: it asks you to sign in when it finishes.",
    "Si no, o elige otra IA en los ajustes.": "Otherwise, choose another AI in the settings.",
    "Has llegado al límite de uso de tu plan de ChatGPT por ahora. Se renueva en unas horas; mientras, puedes bajar "
    "el esfuerzo o cambiar a otra IA en los ajustes.":
        "You've reached your ChatGPT plan's usage limit for now. It resets in a few hours; meanwhile, you can lower "
        "the effort or switch to another AI in the settings.",
    "Ese nivel de esfuerzo no lo admite tu modelo de ChatGPT. Bájalo en los ajustes.":
        "Your ChatGPT model doesn't support that effort level. Lower it in the settings.",
    "Tu plan de ChatGPT no incluye ese modelo. En los ajustes, deja el modelo en Automático.":
        "Your ChatGPT plan doesn't include that model. In the settings, set the model to Automatic.",
    "ChatGPT está saturado ahora mismo. Prueba otra vez en un momento.":
        "ChatGPT is overloaded right now. Try again in a moment.",
    "ChatGPT no ha podido responder. Mira jarvis.log para más detalles.":
        "ChatGPT couldn't answer. Check jarvis.log for details.",
    "Tu cuenta de Claude no incluye Claude Code: hace falta el plan Pro o Max. Elige otra IA en los ajustes (Gemini "
    "tiene uso gratis).":
        "Your Claude account doesn't include Claude Code: you need the Pro or Max plan. Choose another AI in the "
        "settings (Gemini has free usage).",
    "Has llegado al límite de uso de tu plan de Claude por ahora. Se renueva en unas horas; mientras, puedes cambiar "
    "a Sonnet o a otra IA en los ajustes.":
        "You've reached your Claude plan's usage limit for now. It resets in a few hours; meanwhile, you can switch "
        "to Sonnet or to another AI in the settings.",
    "Claude está saturado ahora mismo. Prueba otra vez en un momento.":
        "Claude is overloaded right now. Try again in a moment.",
    "Claude no ha podido responder. Mira jarvis.log para más detalles.":
        "Claude couldn't answer. Check jarvis.log for details.",
    "Falta la clave de {}. Ponla en los ajustes.": "The {} key is missing. Add it in the settings.",
    "No puedo hablar con Ollama. Comprueba que está abierto.": "I can't talk to Ollama. Check that it's running.",
    "No tengo conexión a internet.": "I have no internet connection.",
    "La clave de {} no es válida. Revísala en los ajustes.": "The {} key isn't valid. Check it in the settings.",
    "{} no tiene ese modelo. Elige otro en los ajustes.": "{} doesn't have that model. Choose another one in the settings.",
    "Has gastado el uso gratis de {} por ahora; se renueva cada día. Mientras, puedes elegir otra IA gratis en los "
    "ajustes.":
        "You've used up {}'s free usage for now; it resets every day. Meanwhile, you can choose another free AI in "
        "the settings.",
    "{} dice que has llegado al límite de uso o que no te queda saldo.":
        "{} says you've reached the usage limit or have no credit left.",
    "{} ha dado un error ({}).": "{} gave an error ({}).",
    "Error con {}.": "Error with {}.",
    "No encuentro ningún modelo en {}. Elige uno en los ajustes.": "I can't find any model in {}. Choose one in the settings.",
    "Lo dejo aquí: me está costando demasiados pasos. ¿Lo intento de otra forma?":
        "I'll stop here: this is taking too many steps. Shall I try another way?",
    "Todavía no he hecho ninguna tarea con Claude desde que me encendiste.":
        "I haven't done any task with Claude since I started.",
    "La última tarea{} gastó {} tokens leídos (el {} % de caché) y {} escritos, con {}.":
        "The last task{} used {} tokens read ({} % from cache) and {} written, with {}.",
    " en {} pasos": " in {} steps",
    # enrutador.py
    "Se ha acabado el uso de {} por ahora; sigo con {}. {}": "{}'s usage has run out for now; I'll carry on with {}. {}",
    "Se ha acabado el uso de {} por ahora; sigo con {}.": "{}'s usage has run out for now; I'll carry on with {}.",
    "la IA de tu PC": "your PC's AI",
    "Se ha acabado el uso de todas tus IAs por ahora. Prueba dentro de un rato o añade otra IA gratis en los ajustes "
    "(Groq, Gemini u Ollama).":
        "All your AIs have run out of usage for now. Try again in a while, or add another free AI in the settings "
        "(Groq, Gemini or Ollama).",
    # movil.py
    "Algo ha fallado en el PC: {}": "Something went wrong on the PC: {}",
    # personal.py (enseñarle tu voz)
    "No te he oído. Acércate al micrófono o habla un poco más alto.":
        "I didn't hear you. Move closer to the microphone or speak a little louder.",
    "Te oigo muy flojito. Acércate al micrófono o sube su volumen.":
        "You sound very quiet. Move closer to the microphone or turn its volume up.",
    "Hay mucho ruido. Prueba en un sitio más tranquilo.": "It's very noisy. Try somewhere quieter.",
    "Te oigo saturado. Aléjate un poco del micrófono.": "You sound distorted. Move a little away from the microphone.",
    "Lo has dicho un poco tarde y se ha cortado. Repítelo justo al ver «Ahora».":
        "You said it a little late and it got cut off. Say it again right when you see “Now”.",
    "Era demasiado largo. Di solo lo que sale en pantalla.": "That was too long. Say only what's on the screen.",
    "Escuchando tus grabaciones ({} de {})…": "Listening to your recordings ({} of {})…",
    "Comprobando ({} de {})…": "Checking ({} of {})…",
    "Aprendiendo tu voz…": "Learning your voice…",
    # voz.py
    "{} Mientras, hablo con otra voz.": "{} Meanwhile, I'll speak with another voice.",
    "Falta la clave de ElevenLabs.": "The ElevenLabs key is missing.",
    "No he podido preparar la voz ({}).": "I couldn't set up the voice ({}).",
    "Falta instalar la voz de Microsoft ({}).": "The Microsoft voice needs installing ({}).",
    "No he podido usar la voz de Microsoft ({}); ¿hay internet?": "I couldn't use the Microsoft voice ({}); is there internet?",
    "La voz de Microsoft no ha devuelto audio.": "The Microsoft voice didn't return any audio.",
    "ElevenLabs ha bloqueado el plan gratis de tu cuenta por «actividad inusual» (pasa con VPN, o con varias cuentas "
    "gratis en el mismo PC o red). Sin VPN, o con un plan de pago, vuelve a funcionar.":
        "ElevenLabs has blocked your account's free plan for “unusual activity” (it happens with a VPN, or with "
        "several free accounts on the same PC or network). Without a VPN, or with a paid plan, it works again.",
    "Se ha acabado el cupo de ElevenLabs de este mes.": "This month's ElevenLabs quota has run out.",
    "Tu clave de ElevenLabs no tiene permiso para hablar («Text to Speech»). En ElevenLabs, crea otra clave con ese "
    "permiso y pégala en Ajustes → Voz de Jarvis.":
        "Your ElevenLabs key isn't allowed to speak (“Text to Speech”). In ElevenLabs, create another key with that "
        "permission and paste it in Settings → Jarvis's voice.",
    "La clave de ElevenLabs no vale: cámbiala en Ajustes → Voz de Jarvis.":
        "The ElevenLabs key doesn't work: change it in Settings → Jarvis's voice.",
    "Esa voz de ElevenLabs necesita un plan de pago (las voces de la biblioteca no se pueden usar gratis desde otras "
    "apps). En Ajustes → Voz de Jarvis pulsa «Buscar voces» y elige una tuya.":
        "That ElevenLabs voice needs a paid plan (library voices can't be used for free from other apps). In "
        "Settings → Jarvis's voice, press “Find voices” and choose one of yours.",
    "ElevenLabs está saturado o has hecho demasiadas peticiones seguidas.":
        "ElevenLabs is overloaded, or you've made too many requests in a row.",
    "Esa voz no está en tu cuenta de ElevenLabs; elige otra en los ajustes.":
        "That voice isn't in your ElevenLabs account; choose another in the settings.",
    "ElevenLabs ha dado un error ({}).": "ElevenLabs gave an error ({}).",
    "No he podido conectar con ElevenLabs ({}).": "I couldn't connect to ElevenLabs ({}).",
    "ElevenLabs no ha devuelto audio.": "ElevenLabs didn't return any audio.",
    "ElevenLabs no ha devuelto las muestras de la voz de Jarvis.": "ElevenLabs didn't return the Jarvis voice samples.",
    "La clave no puede tener espacios: cópiala otra vez entera, sin nada más.":
        "The key can't contain spaces: copy the whole key again, with nothing else.",
    "ElevenLabs dice que esa clave no existe. Cópiala otra vez entera desde tu perfil de ElevenLabs («API Keys») y "
    "pégala aquí.":
        "ElevenLabs says that key doesn't exist. Copy the whole key again from your ElevenLabs profile (“API Keys”) "
        "and paste it here.",
    "La voz de Jarvis en tu PC no está instalada: ejecuta instalar.bat y di que sí a instalarla.":
        "Jarvis's voice on your PC isn't installed: run instalar.bat and say yes to installing it.",
    "Para copiar la voz de Jarvis en tu PC hace falta, solo la primera vez, tu clave de ElevenLabs (o el archivo "
    "muestra_voz_jarvis.mp3 en la carpeta de Jarvis).":
        "To copy Jarvis's voice to your PC you need your ElevenLabs key, only the first time (or the file "
        "muestra_voz_jarvis.mp3 in the Jarvis folder).",
    "La voz de Jarvis en tu PC va lenta porque usa el procesador y no tu tarjeta NVIDIA ({}). Para arreglarlo: "
    "Ajustes → Voz de Jarvis → «Arreglar la voz del PC».":
        "Jarvis's voice on your PC is slow because it uses the processor instead of your NVIDIA card ({}). To fix "
        "it: Settings → Jarvis's voice → “Fix the PC voice”.",
    "La voz de Jarvis en tu PC no ha arrancado (mira {}).": "Jarvis's voice on your PC didn't start (see {}).",
    "La voz de Jarvis en tu PC se está arreglando.": "Jarvis's voice on your PC is being fixed.",
    "La voz de Jarvis en tu PC se ha cerrado (mira {}).": "Jarvis's voice on your PC has closed (see {}).",
    "La voz de Jarvis en tu PC aún se está cargando.": "Jarvis's voice on your PC is still loading.",
    "La voz de Jarvis en tu PC ha fallado: {}": "Jarvis's voice on your PC failed: {}",
    "La voz de Jarvis en tu PC va lenta {}. Tarda unos {} segundos por cada segundo que habla. Si quieres que "
    "conteste al momento, en Ajustes → Voz de Jarvis elige la de ElevenLabs o la de Microsoft.":
        "Jarvis's voice on your PC is slow {}. It takes about {} seconds for every second of speech. If you want "
        "instant answers, choose the ElevenLabs or Microsoft voice in Settings → Jarvis's voice.",
    "porque tu PC no tiene tarjeta gráfica NVIDIA": "because your PC has no NVIDIA graphics card",
    "Voz del PC reinstalada. Se está cargando de nuevo.": "PC voice reinstalled. It's loading again.",
    "No he podido arreglar la voz del PC: mira lo que dice la ventana del instalador.":
        "I couldn't fix the PC voice: see what the installer window says.",
    "La voz del PC no habla este idioma.": "The PC voice doesn't speak this language.",
    "No he podido reproducir el audio: {}": "I couldn't play the audio: {}",
    "Para oírte en el PC falta Whisper: {}. Mientras, sigo con Google.":
        "Whisper is missing to hear you on the PC: {}. Meanwhile, I'll keep using Google.",
    "No he podido preparar Whisper para oírte en el PC; sigo con Google.":
        "I couldn't set up Whisper to hear you on the PC; I'll keep using Google.",
    "No he podido preparar la detección de «Jarvis» en el PC; sigo con la normal. Para arreglarlo, {}.":
        "I couldn't set up “Jarvis” detection on the PC; I'll use the normal one. To fix it, {}.",
    "vuelve a ejecutar instalar.bat": "run instalar.bat again",
    "vuelve a instalar Jarvis": "reinstall Jarvis",
    "No he podido cargar la voz en tu PC: {}: {}": "I couldn't load the voice on your PC: {}: {}",
    # actualizar.py
    "Esta versión no trae archivo para tu sistema.": "This version has no file for your system.",
    "GitHub no da la huella del archivo: por seguridad, no se instala sola.":
        "GitHub doesn't give the file's checksum: for safety, it won't install by itself.",
    "La descarga no coincide con la publicada (huella distinta): no se instala.":
        "The download doesn't match the published one (different checksum): it won't be installed.",
    "No puedo cambiar Jarvis en su carpeta: te abro el .dmg, arrastra Jarvis a Aplicaciones y elige «Reemplazar».":
        "I can't change Jarvis in its folder: I'm opening the .dmg, drag Jarvis to Applications and choose “Replace”.",
    "Te abro el paquete nuevo: pulsa «Instalar» o «Actualizar» y luego vuelve a abrir Jarvis.":
        "I'm opening the new package: press “Install” or “Update” and then open Jarvis again.",
    "No se ha actualizado: hace falta tu contraseña.": "It wasn't updated: your password is needed.",
}

_PATRONES: list[tuple[re.Pattern, str]] = []
_EXACTOS: dict[str, str] = {}


def _preparar() -> None:
    for castellano, ingles in TEXTOS.items():
        if "{}" not in castellano:
            _EXACTOS[castellano] = ingles
            _EXACTOS.setdefault(castellano.strip(), ingles.strip())
            continue
        partes = [re.escape(p) for p in castellano.split("{}")]
        patron = re.compile("^" + "(.+?)".join(partes[:-1]) + ("(.+)" if len(partes) > 1 else "") + partes[-1] + "$",
                            re.S)
        _PATRONES.append((patron, ingles))
    _PATRONES.sort(key=lambda p: -len(p[0].pattern))  # los más concretos primero


_preparar()
_FRASES = re.compile(r"(?<=[.!?…])\s+(?=[¿¡A-ZÁÉÍÓÚÑ«])")


def _una(texto: str, nivel: int) -> str | None:
    if texto in _EXACTOS:
        return _EXACTOS[texto]
    for patron, ingles in _PATRONES:
        m = patron.match(texto)
        if m:
            return _rellenar(ingles, [traducir(g, nivel + 1) if nivel < 3 else g for g in m.groups()])
    return None


def _rellenar(plantilla: str, trozos: list[str]) -> str:
    salida = plantilla
    for t in trozos:
        salida = salida.replace("{}", t, 1)
    return salida


def traducir(texto: str, nivel: int = 0) -> str:
    """La frase en inglés si Jarvis va en inglés y la conoce; si no, tal cual."""
    if not ACTIVO or not isinstance(texto, str) or not texto.strip():
        return texto
    entero = _una(texto, nivel) if nivel < 4 else None
    if entero is not None:
        return entero
    frases = _FRASES.split(texto)
    if len(frases) > 1:
        return " ".join(traducir(f, nivel + 1) for f in frases)
    return texto


def traducir_datos(datos):
    """Lo mismo dentro de lo que se manda a la ventana (diccionarios y listas)."""
    if not ACTIVO:
        return datos
    if isinstance(datos, str):
        return traducir(datos)
    if isinstance(datos, list):
        return [traducir_datos(d) for d in datos]
    if isinstance(datos, dict):
        return {k: (v if k in _NO_TRADUCIR else traducir_datos(v)) for k, v in datos.items()}
    return datos


_NO_TRADUCIR = {"quien", "tipo", "valor", "motor", "modelo", "voz", "clave", "codigo", "ip", "atajos", "rutinas",
                "memoria", "version", "url", "ruta", "hora", "id", "nombre"}
