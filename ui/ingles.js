// JARVIS — la ventana en inglés. Si en Ajustes eliges «English», se traducen los textos de la ventana (los de
// aquí y los que manda Python, que vienen de ingles.py) sin tocar app.js: se mira lo que hay en pantalla y lo que
// va cambiando. Al volver al español se deja todo como estaba.
"use strict";

const Ingles = (() => {
  // [castellano, inglés]. «{}» es un hueco: lo que vaya ahí también se traduce si se puede.
  const TEXTOS = [
    // Barra, núcleo y estados
    ["Comando de voz", "Voice command"],
    ["Arrancando", "Starting"],
    ["Arrancando…", "Starting…"],
    ["Esperando", "Waiting"],
    ["Iniciando", "Starting"],
    ["Pausado", "Paused"],
    ["Escuchando", "Listening"],
    ["Pensando", "Thinking"],
    ["Hablando", "Speaking"],
    ["Dictando", "Dictating"],
    ["En pausa", "Paused"],
    ["Error", "Error"],
    ["Te escucho…", "I'm listening…"],
    ["Un momento…", "One moment…"],
    ["En pausa. No escucho hasta que me reanudes.", "Paused. I won't listen until you resume me."],
    ["Escribo lo que digas donde tengas el cursor. Di «fin del dictado» para acabar.",
      "I'll type what you say wherever your cursor is. Say “end dictation” to finish."],
    ["Di «Jarvis» y lo que necesites", "Say “Jarvis” and what you need"],
    ["Instalar la versión nueva de Jarvis", "Install the new version of Jarvis"],
    ["Actualizar", "Update"],
    ["Actualizar a {}", "Update to {}"],
    ["Descargando {}… {} %", "Downloading {}… {} %"],
    ["Instalar {}", "Install {}"],
    ["Instalando {}…", "Installing {}…"],
    ["Pausar (no escuchar)", "Pause (stop listening)"],
    ["Pausar", "Pause"],
    ["Reanudar", "Resume"],
    ["Ajustes", "Settings"],
    ["Pantalla completa (F11)", "Full screen (F11)"],
    ["Pantalla completa", "Full screen"],
    ["Salir de pantalla completa (F11)", "Exit full screen (F11)"],
    ["Minimizar", "Minimize"],
    ["Esconder (sigue escuchando)", "Hide (keeps listening)"],
    ["Esconder", "Hide"],
    ["Estado del sistema", "System status"],
    ["Memoria", "Memory"],
    ["Disco", "Disk"],
    ["Red", "Network"],
    ["Batería", "Battery"],
    ["Batería ⚡", "Battery ⚡"],
    ["Entorno", "Surroundings"],
    ["Mirando el tiempo…", "Checking the weather…"],
    ["Inteligencia", "Intelligence"],
    ["Cambiar en los ajustes", "Change in settings"],
    ["Asistente de voz", "Voice assistant"],
    ["Análisis", "Analysis"],
    ["Tócala para hablarle · Arrástrala para girarla", "Tap it to talk · Drag it to spin it"],
    ["Jarvis: tócala para hablarle", "Jarvis: tap it to talk"],
    ["Parar", "Stop"],
    ["Sí, hazlo", "Yes, do it"],
    ["No", "No"],
    ["Conversación", "Conversation"],
    ["Lo siguiente empieza sin lo de antes", "What comes next starts fresh"],
    ["Nuevo chat", "New chat"],
    ["Chat nuevo", "New chat"],
    ["Otro tema: chat nuevo", "New topic: new chat"],
    ["Chat terminado", "Chat ended"],
    ["Chat nuevo con los ajustes nuevos", "New chat with the new settings"],
    ["Aquí verás lo que le pides a Jarvis y lo que te contesta.", "Here you'll see what you ask Jarvis and what it answers."],
    ["Escribe una orden…", "Type a command…"],
    ["Hablar sin decir «Jarvis»", "Talk without saying “Jarvis”"],
    ["Hablar", "Talk"],
    ["Enviar", "Send"],
    ["Pendiente", "Coming up"],
    ["Hoy", "Today"],
    ["Aún no le has pedido nada hoy", "You haven't asked for anything today"],
    ["{} orden hoy", "{} command today"],
    ["{} órdenes hoy", "{} commands today"],
    ["{} sin gastar tu IA (sin IA, la de tu PC o un modelo ligero)", "{} without spending your AI (no AI, your PC's AI or a light model)"],
    ["Aquí verás cuántas hace sin gastar tu IA", "Here you'll see how many it does without spending your AI"],
    ["Nada pendiente. Prueba: «Jarvis, recuérdame a las seis llamar a casa».", "Nothing coming up. Try: “Jarvis, remind me at six to call home”."],
    ["Accesos", "Shortcuts"],
    ["Atajos", "Shortcuts"],
    ["Rutinas", "Routines"],
    ["Hablar (o hacer que se calle)", "Talk (or make it stop)"],
    ["No hay micrófono. Escríbeme la orden.", "There's no microphone. Type me the command."],
    ["Modelo automático", "Automatic model"],
    ["{}, esfuerzo {}", "{}, effort {}"],
    ["poco", "low"], ["normal", "normal"], ["alto", "high"], ["muy alto", "very high"], ["máximo", "max"],
    ["Todavía no tienes atajos.", "You don't have any shortcuts yet."],
    ["Todavía no tienes rutinas.", "You don't have any routines yet."],
    ["Añadir uno", "Add one"],
    ["Crear una", "Create one"],
    ["Abrir {}", "Open {}"],
    ["Hacer la rutina «{}»", "Run the routine “{}”"],
    ["Sin conexión para mirar el tiempo.", "No connection to check the weather."],
    ["Pon tu ciudad en", "Set your city in"],
    ["y aquí verás el tiempo.", "and you'll see the weather here."],
    ["Ajustes → Tu día", "Settings → Your day"],
    ["Humedad {}%", "Humidity {}%"],
    ["Lluvia {}%", "Rain {}%"],
    ["Viento {} km/h", "Wind {} km/h"],

    // Ajustes: la IA
    ["Cerrar ajustes", "Close settings"],
    ["Qué inteligencia usa", "Which AI it uses"],
    ["Claude Code (tu plan de Claude)", "Claude Code (your Claude plan)"],
    ["Codex (tu plan de ChatGPT)", "Codex (your ChatGPT plan)"],
    ["Ollama (IA gratis en tu PC)", "Ollama (free AI on your PC)"],
    ["{}: instalado", "{}: installed"],
    ["{}: no instalado", "{}: not installed"],
    ["Claude (plan Pro)", "Claude (Pro plan)"],
    ["ChatGPT (plan Plus o Pro)", "ChatGPT (Plus or Pro plan)"],
    ["ChatGPT (clave de API)", "ChatGPT (API key)"],
    ["Groq (gratis, muy rápido)", "Groq (free, very fast)"],
    ["Ollama (local, gratis)", "Ollama (local, free)"],
    ["Usa tu suscripción de Claude. Puede usar tu Chrome y tu PC.", "Uses your Claude subscription. It can use your Chrome and your PC."],
    ["Usa tu suscripción de ChatGPT (Plus, Pro, Business, Edu o Enterprise). Puede usar Chrome y tu PC.",
      "Uses your ChatGPT subscription (Plus, Pro, Business, Edu or Enterprise). It can use Chrome and your PC."],
    ["Necesita una clave de la API de OpenAI (de pago).", "Needs an OpenAI API key (paid)."],
    ["Gratis con una clave de Groq: la opción gratis con más uso al día.", "Free with a Groq key: the free option with the most daily use."],
    ["Clave gratis de Google AI Studio, pero con pocas peticiones al día.", "Free Google AI Studio key, but with few requests a day."],
    ["Gratis y en tu PC. Necesita Ollama instalado.", "Free and on your PC. Needs Ollama installed."],
    ["Programas que usa Jarvis", "Programs Jarvis uses"],
    ["Abrir Jarvis al encender el ordenador", "Open Jarvis when the computer starts"],
    ["Se instalan con su instalador oficial en una terminal. Claude Code y Codex te piden iniciar sesión al acabar: hazlo y vuelve a abrir los ajustes. Codex necesita",
      "They're installed with their official installer in a terminal. Claude Code and Codex ask you to sign in when they finish: do it and open the settings again. Codex needs"],
    ["{}: instalándose en la terminal…", "{}: installing in the terminal…"],
    ["Reinstalar", "Reinstall"],
    ["Instalar", "Install"],
    ["Hecho", "Done"],
    ["Clave de la API", "API key"],
    ["Borrar", "Delete"],
    ["Conseguir una clave", "Get a key"],
    [". Se guarda solo en este PC.", ". It's only saved on this PC."],
    ["Clave de {}", "{} key"],
    ["{}: guardada", "{}: saved"],
    ["Ya hay uno guardado", "There's one saved already"],
    ["Pega aquí la nueva para cambiarla", "Paste the new one here to change it"],
    ["Pega aquí tu clave", "Paste your key here"],
    ["No he podido borrarla.", "I couldn't delete it."],
    ["Borrada. Pega la nueva y pulsa Guardar.", "Deleted. Paste the new one and press Save."],
    ["Hay una guardada, la que acaba en «…{}». Para cambiarla, pega la nueva y pulsa Guardar.",
      "There's one saved, ending in “…{}”. To change it, paste the new one and press Save."],
    ["Hay una guardada. Para cambiarla, pega la nueva y pulsa Guardar.", "There's one saved. To change it, paste the new one and press Save."],
    ["Modelo", "Model"],
    ["Buscar modelos", "Find models"],
    ["Pulsa Buscar modelos para ver los que tienes disponibles.", "Press Find models to see the ones you have."],
    ["{} modelos disponibles. Te he marcado uno rápido.", "{} models available. I've picked a fast one for you."],
    ["No hay modelos. En Ollama, descarga uno con «ollama pull nombre».", "No models. In Ollama, download one with “ollama pull name”."],
    ["Automático (el de tu plan)", "Automatic (your plan's)"],
    ["Automático (uno rápido)", "Automatic (a fast one)"],
    ["Opus (el más listo del día a día)", "Opus (the smartest for every day)"],
    ["Sonnet (rápido, gasta menos)", "Sonnet (fast, uses less)"],
    ["Haiku (el más rápido)", "Haiku (the fastest)"],
    ["Fable (el más potente, si tu plan lo incluye)", "Fable (the most powerful, if your plan includes it)"],
    ["Descarga modelos con «ollama pull nombre» y pulsa Buscar modelos. Para que use el navegador y el PC, elige uno que sepa usar herramientas (qwen3, llama3.1…).",
      "Download models with “ollama pull name” and press Find models. To let it use the browser and the PC, pick one that can use tools (qwen3, llama3.1…)."],
    ["Automático usa el modelo que tu plan de ChatGPT tenga por defecto (el mejor que incluya).",
      "Automatic uses your ChatGPT plan's default model (the best it includes)."],
    ["Cuánto piensa antes de contestar", "How much it thinks before answering"],
    ["Poco (responde antes)", "Low (answers sooner)"],
    ["Normal", "Normal"],
    ["Alto", "High"],
    ["Muy alto", "Very high"],
    ["Máximo (tarda más y gasta más uso)", "Max (slower and uses more)"],
    ["Más esfuerzo hace mejor las tareas difíciles, pero tarda más y gasta más límite de tu plan.",
      "More effort does hard tasks better, but takes longer and uses more of your plan's limit."],

    // Ahorro
    ["Ahorro", "Saving"],
    ["Modelo y esfuerzo según lo difícil que sea", "Model and effort depending on how hard it is"],
    ["Con tu plan de Claude o ChatGPT: lo sencillo va con un modelo más ligero y poco esfuerzo; lo difícil, con lo que has elegido arriba (nunca algo más caro). Tu límite dura mucho más.",
      "With your Claude or ChatGPT plan: simple things go to a lighter model with low effort; hard ones, to what you chose above (never anything pricier). Your limit lasts much longer."],
    ["Lo fácil, con una IA en tu PC (gratis)", "Easy things with an AI on your PC (free)"],
    ["Modelo de Ollama para lo fácil", "Ollama model for easy things"],
    ["Chistes, datos, cuentas o traducciones cortas los contesta Ollama en tu PC; lo que necesita internet, el navegador o pensar mucho, tu IA principal.",
      "Jokes, facts, sums or short translations are answered by Ollama on your PC; anything that needs the internet, the browser or a lot of thinking goes to your main AI."],
    ["Con una tarjeta de 8 GB va bien qwen3:8b.", "With an 8 GB graphics card, qwen3:8b works well."],
    ["Ahora mismo Ollama no está abierto (o no está instalado: ollama.com).", "Ollama isn't running right now (or isn't installed: ollama.com)."],
    ["Falta descargar el modelo: abre una terminal y escribe «ollama pull {}».", "The model isn't downloaded yet: open a terminal and type “ollama pull {}”."],
    ["Si se acaba el uso de mi IA, seguir con otra gratis", "If my AI runs out of use, carry on with a free one"],
    ["Usa las IAs gratis que tengas configuradas (Groq, Gemini u Ollama) hasta que vuelva a haber uso; a la media hora prueba otra vez con la tuya. Claves gratis para la reserva (",
      "Uses the free AIs you have set up (Groq, Gemini or Ollama) until there's use again; after half an hour it tries yours again. Free keys for the backup ("],
    ["Clave de Groq para la reserva", "Groq key for the backup"],
    ["Clave de Gemini para la reserva", "Gemini key for the backup"],
    ["Hoy todavía no me has pedido nada.", "You haven't asked me for anything today."],
    ["Hoy: {}. Has ahorrado {} de {} ({} %).", "Today: {}. You've saved {} of {} ({} %)."],
    ["sin IA", "without AI"],
    ["con la IA de tu PC", "with your PC's AI"],
    ["con un modelo más ligero", "with a lighter model"],
    ["con una IA de reserva", "with a backup AI"],
    ["con tu IA al completo", "with your full AI"],
    ["Cada tarea queda apuntada en uso_ia.csv (se abre con Excel).", "Every task is logged in uso_ia.csv (opens with Excel)."],

    // Tu día
    ["Tu día", "Your day"],
    ["Tu ciudad", "Your city"],
    ["Tu ciudad (para el tiempo)", "Your city (for the weather)"],
    ["Al encenderlo por la mañana, darme el resumen del día", "When I turn it on in the morning, give me the daily briefing"],
    ["Con tres titulares de las noticias", "With three news headlines"],
    ["Noticias de (dirección RSS)", "News from (RSS address)"],
    ["Noticias de (RSS; vacío: Google Noticias)", "News from (RSS; empty: Google News)"],
    ["Cómo quieres que te llame", "What you'd like it to call you"],
    ["Cómo quieres que te llame (p. ej. señor, o tu nombre)", "What you'd like it to call you (e.g. sir, or your name)"],
    ["La hora, el tiempo y tus recordatorios de hoy. También cuando dices «buenos días». Los recordatorios no gastan IA: «avísame en 10 minutos de sacar la pizza», «recuérdame a las 18:00 entregar la práctica», «¿qué recordatorios tengo?».",
      "The time, the weather and today's reminders. Also when you say “good morning”. Reminders don't spend AI: “remind me in 10 minutes to take out the pizza”, “remind me at 6 pm to hand in the assignment”, “what reminders do I have?”."],
    ["Apuntar solo lo que cuento de mí (con la IA de mi PC)", "Note down what I tell it about me on its own (with my PC's AI)"],
    ["Si dices «me llamo…», «estudio…» o «me encanta…», la IA de tu PC lo apunta en la memoria, gratis. Necesita «Lo fácil, con una IA en tu PC». Lo apuntado se ve y se borra en «Memoria».",
      "If you say “my name is…”, “I study…” or “I love…”, your PC's AI notes it in its memory, for free. Needs “Easy things with an AI on your PC”. What it notes can be seen and deleted in “Memory”."],
    ["«¿Quién es…?» y «¿qué es…?», con Wikipedia", "“Who is…?” and “what is…?”, with Wikipedia"],
    ["Lo contesta Wikipedia sin gastar IA; si no encuentra algo claro, contesta la IA. Tampoco gastan IA: «apunta: comprar pan» y «léeme las notas» (un archivo en el escritorio), «pon música de Queen» (de tu carpeta Música), «haz una captura», «bloquea el ordenador» y «apaga el ordenador» (pregunta antes).",
      "Wikipedia answers it without spending AI; if it finds nothing clear, the AI answers. These don't spend AI either: “take a note: buy bread” and “read my notes” (a file on the desktop), “play music by Queen” (from your Music folder), “take a screenshot”, “lock the computer” and “shut down the computer” (it asks first)."],
    ["Empezar un chat nuevo cuando cambio de tema", "Start a new chat when I change the subject"],
    ["También empieza uno nuevo al salir de Jarvis, al decir «adiós» o tras 10 minutos sin hablar. Esconder o minimizar la ventana no lo cambia.",
      "It also starts a new one when you quit Jarvis, say “goodbye” or after 10 minutes without talking. Hiding or minimizing the window doesn't change it."],
    ["Decir «Un momento» cuando se pone a trabajar", "Say “One moment” when it gets to work"],
    ["Cuando la IA tiene que buscar, mirar la pantalla o usar el navegador, lo dice al momento (si no, tanto rato callado parece que se ha colgado). En la ventana ves qué está haciendo.",
      "When the AI has to search, look at the screen or use the browser, it says so right away (otherwise, staying quiet so long looks like it froze). The window shows what it's doing."],

    // Teclas y dictado
    ["Tecla para hablarle sin decir «Jarvis»", "Key to talk to it without saying “Jarvis”"],
    ["Tecla para hablarle", "Talk key"],
    ["Ctrl + Alt + J (recomendada)", "Ctrl + Alt + J (recommended)"],
    ["Ctrl + Alt + Espacio", "Ctrl + Alt + Space"],
    ["Ninguna", "None"],
    ["Funciona aunque Jarvis esté escondido: pulsa, suena un pitido y dile la orden. Va bien en clase o con ruido.",
      "Works even when Jarvis is hidden: press it, there's a beep, and say the command. Handy in class or with noise."],
    ["Dictado", "Dictation"],
    ["Tecla para dictar", "Dictation key"],
    ["Ctrl + Alt + D (recomendada)", "Ctrl + Alt + D (recommended)"],
    ["Ninguna (solo con la voz)", "None (voice only)"],
    ["Di «Jarvis, dicta» (o pulsa la tecla) y lo que digas se escribe donde tengas el cursor: Word, el correo, WhatsApp… Sin gastar IA. «Punto y aparte», «abre interrogación» y «borra eso» funcionan. Acaba con «fin del dictado» o «Jarvis» y otra orden.",
      "Say “Jarvis, dictate” (or press the key) and what you say is typed wherever your cursor is: Word, email, WhatsApp… Without spending AI. “Comma”, “new paragraph”, “question mark” and “scratch that” work. Finish with “end dictation” or “Jarvis” and another command."],

    // Oído
    ["Cómo de fácil reacciona a «Jarvis»", "How easily it reacts to “Jarvis”"],
    ["Fácil: aunque lo digas o te entienda mal (recomendada)", "Easy: even if you say it or it hears it wrong (recommended)"],
    ["Normal: si suena casi igual («Yarvis», «Harvis», «Travis»…)", "Normal: if it sounds almost the same (“Yarvis”, “Harvis”, “Travis”…)"],
    ["Solo si lo entiende bien (si se activa cuando no le hablas)", "Only if it hears it right (if it wakes up when you're not talking to it)"],
    ["Google a veces escribe «Yarvis», «Jervis», «Travis» o «Jar vis». Jarvis compara cómo suena, no cómo se escribe, y si Google duda entre varias frases elige la que tiene «Jarvis». Mientras dictas siempre es estricto, para no cortarte el texto.",
      "Google sometimes writes “Yarvis”, “Jervis”, “Travis” or “Jar vis”. Jarvis compares how it sounds, not how it's spelled, and if Google hesitates between several phrases it picks the one with “Jarvis”. While you dictate it's always strict, so it doesn't cut your text."],
    ["Cortarle con la voz mientras habla o trabaja", "Interrupt it with your voice while it talks or works"],
    ["Di «Jarvis, para», «calla», «basta» o «prou» y se calla al momento; o «Jarvis, mejor abre YouTube» y cambia de tarea. Distingue tu voz de la suya por los altavoces, pero con auriculares va mejor. Con el volumen muy alto, si se corta solo, apágalo.",
      "Say “Jarvis, stop”, “shut up” or “enough” and it goes quiet right away; or “Jarvis, open YouTube instead” and it switches task. It tells your voice from its own through the speakers, but headphones work better. With the volume very high, if it cuts itself off, turn this off."],
    ["Detectar «Jarvis» en el PC, sin internet (beta)", "Detect “Jarvis” on the PC, offline (beta)"],
    ["Más rápido y privado: no se envía nada hasta que dices «Jarvis» (o «Hey Jarvis»), en castellano, catalán o inglés. Lo que dices después se pasa a texto como elijas en «Cómo te oye». Si no te reconoce bien, sube «Cómo de fácil reacciona a Jarvis» o apágalo.",
      "Faster and private: nothing is sent until you say “Jarvis” (or “Hey Jarvis”), in English, Spanish or Catalan. What you say next is turned into text the way you choose in “How it hears you”. If it doesn't recognize you well, raise “How easily it reacts to Jarvis” or turn it off."],
    ["Enseñarle mi voz", "Teach it my voice"],
    ["Volver a enseñarle mi voz", "Teach it my voice again"],
    ["Olvidar mi voz", "Forget my voice"],
    ["Dices «Jarvis» 8 veces y 2 frases sin él (un minuto). Aprende en tu PC, sin internet, a reconocerte a ti con tu micrófono. Activa la detección en el PC.",
      "You say “Jarvis” 8 times and 2 phrases without it (one minute). It learns on your PC, offline, to recognize you with your microphone. It turns on detection on the PC."],
    ["Grabar", "Record"],
    ["Cancelar", "Cancel"],
    ["Ya conoce tu voz (desde el {}). {}", "It already knows your voice (since {}). {}"],
    ["En la prueba, con grabaciones que no usó para aprender, te reconoció {} de {}", "In the test, with recordings it didn't learn from, it recognized you {} out of {}"],
    ["{}. Ya te entendía bien así; ahora está afinado a tu voz y tu micrófono.", "{}. It already understood you well; now it's tuned to your voice and microphone."],
    ["{} (sin enseñarle, {}).", "{} (without teaching it, {})."],
    ["Pulsa Grabar y dilo como le hablas normalmente", "Press Record and say it the way you normally talk to it"],
    ["Ahora una frase sin «Jarvis», normal", "Now a normal phrase without “Jarvis”"],
    ["Mientras, Jarvis no te escucha. Mejor en un sitio tranquilo y con el micrófono de siempre.", "Meanwhile, Jarvis isn't listening. Best in a quiet place with your usual microphone."],
    ["Ahora: dilo ({} segundos)…", "Now: say it ({} seconds)…"],
    ["¡Bien! La siguiente.", "Good! Next one."],
    ["Pulsa Grabar otra vez.", "Press Record again."],
    ["Tarda un minuto más o menos.", "It takes about a minute."],
    ["Aprendiendo…", "Learning…"],
    ["¡Listo! Ya conoce tu voz. {} La detección en el PC queda activada.", "Done! It knows your voice now. {} Detection on the PC is now on."],
    ["Olvidada. Usa otra vez el modelo general.", "Forgotten. It's using the general model again."],

    // Control del PC y Chrome
    ["Dejar que use todo el PC: ver la pantalla, ratón y teclado", "Let it use the whole PC: see the screen, mouse and keyboard"],
    ["También busca, lee y ordena tus archivos. Para pararlo en cualquier momento: botón Parar, o mueve el ratón a la esquina de arriba a la izquierda.",
      "It also finds, reads and sorts your files. To stop it at any time: the Stop button, or move the mouse to the top-left corner."],
    ["Dejar que use mi Chrome con la extensión Claude in Chrome", "Let it use my Chrome with the Claude in Chrome extension"],
    ["Dejar que use Chrome (entrar en webs, leer, rellenar…)", "Let it use Chrome (visit sites, read, fill in…)"],
    ["Cuando Jarvis usa Chrome, lo pone delante para que lo veas trabajar. Ábrelo con «Jarvis, abre Chrome» para que no salga el aviso amarillo de arriba.",
      "When Jarvis uses Chrome, it brings it to the front so you can watch it work. Open it with “Jarvis, open Chrome” so the yellow warning at the top doesn't appear."],
    ["Perfil de Chrome que usa Jarvis", "Chrome profile Jarvis uses"],
    ["Automático: el que tiene Claude in Chrome", "Automatic: the one with Claude in Chrome"],
    ["✓ Claude in Chrome", "✓ Claude in Chrome"],
    ["No encuentro Chrome en este PC.", "I can't find Chrome on this PC."],
    ["No encuentro la extensión Claude in Chrome en ningún perfil.", "I can't find the Claude in Chrome extension in any profile."],
    ["Instálala", "Install it"],
    ["en el perfil donde tienes tus sesiones (Moodle, Gmail…) e inicia sesión en ella con tu cuenta de Claude.",
      "in the profile where you're signed in (Moodle, Gmail…) and sign in to it with your Claude account."],
    ["Jarvis abre Chrome con este perfil. Si tu cuenta de Claude está en otro, elígelo aquí.",
      "Jarvis opens Chrome with this profile. If your Claude account is in another one, pick it here."],
    ["Sin nada más, Jarvis abre su propio Chrome: inicia sesión allí una vez (Moodle, Gmail…) y se queda guardado. Para que use",
      "With nothing else, Jarvis opens its own Chrome: sign in there once (Moodle, Gmail…) and it stays saved. To make it use"],
    ["tu", "your"],
    ["Chrome con tus sesiones, instala la", "Chrome with your sign-ins, install the"],
    ["extensión Playwright", "Playwright extension"],
    [", pulsa su icono y pega aquí el token:", ", press its icon and paste the token here:"],
    ["Buscar en internet", "Web search"],
    ["Gratis con DuckDuckGo. Si tienes una clave de", "Free with DuckDuckGo. If you have a key for"],
    [", pégala aquí para búsquedas más fiables (opcional):", ", paste it here for more reliable searches (optional):"],
    ["Opcional", "Optional"],

    // Idioma y oído
    ["Idioma en el que le hablas", "Language you speak to it in"],
    ["Háblale en inglés: te contesta en inglés, con la voz británica de Microsoft. La ventana se pone en inglés al guardar.",
      "Talk to it in English: it answers in English with Microsoft's British voice."],
    ["Talk to it in English: it answers in English with Microsoft's British voice.",
      "Talk to it in English: it answers in English with Microsoft's British voice."],
    ["Español y català a la vez", "Spanish and Catalan at once"],
    ["Háblale en castellano o en catalán: te contesta en el mismo. En catalán habla con la voz catalana de Microsoft.",
      "Talk to it in Spanish or Catalan: it answers in the same one. In Catalan it speaks with Microsoft's Catalan voice."],
    ["Háblale en castellano o en catalán: Google escucha en los dos a la vez y Jarvis se queda con la frase que tiene sentido. Te contesta en el mismo idioma.",
      "Talk to it in Spanish or Catalan: Google listens in both at once and Jarvis keeps the phrase that makes sense. It answers in the same language."],
    ["Cómo te oye", "How it hears you"],
    ["Google: rápido y sin instalar nada (con internet)", "Google: fast, nothing to install (online)"],
    ["Whisper en tu PC: gratis, sin límite y privado", "Whisper on your PC: free, unlimited and private"],
    ["Modelo de Whisper", "Whisper model"],
    ["Ligero (para PCs lentos)", "Light (for slow PCs)"],
    ["Normal (recomendado)", "Normal (recommended)"],
    ["Preciso (mejor con gráfica)", "Accurate (better with a graphics card)"],
    ["El mejor (con gráfica NVIDIA)", "The best (with an NVIDIA graphics card)"],
    ["Tu voz se envía a Google para pasarla a texto. Tienes tarjeta NVIDIA: con Whisper y el modelo «El mejor» te entenderá mejor, sobre todo en catalán y con nombres, y sin internet. Si te contesta lento, elige el modelo «Normal».",
      "Your voice is sent to Google to turn it into text. You have an NVIDIA card: with Whisper and the “The best” model it'll understand you better, especially with names, and offline. If it answers slowly, choose the “Normal” model."],
    ["Tu voz se envía a Google para pasarla a texto. Gratis, pero con internet.", "Your voice is sent to Google to turn it into text. Free, but online."],
    ["Tu voz no sale del PC. La primera vez descarga el modelo (de 150 MB a 1,6 GB según el que elijas) y al encender tarda unos segundos en cargarse; mientras, usa Google.",
      "Your voice never leaves the PC. The first time it downloads the model (150 MB to 1.6 GB depending on which you pick) and at startup it takes a few seconds to load; meanwhile it uses Google."],
    ["Whisper no está instalado: ejecuta instalar.bat y elige «todo gratis» o di que sí a «oírte en tu PC». Mientras, usa Google.",
      "Whisper isn't installed: run instalar.bat and choose “all free” or say yes to “hear you on your PC”. Meanwhile, it uses Google."],
    ["Whisper no está en esta instalación: vuelve a instalar Jarvis. Mientras, usa Google.", "Whisper isn't in this installation: reinstall Jarvis. Meanwhile, it uses Google."],

    // Voz
    ["Voz de Jarvis", "Jarvis's voice"],
    ["Qué voz usa", "Which voice it uses"],
    ["La voz de Jarvis en tu PC: ilimitada y sin internet", "Jarvis's voice on your PC: unlimited and offline"],
    ["La voz de Jarvis (ElevenLabs, con tu clave gratis)", "Jarvis's voice (ElevenLabs, with your free key)"],
    ["Microsoft: gratis, sin clave y muy natural", "Microsoft: free, no key and very natural"],
    ["Windows: sin internet, más robótica", "Windows: offline, more robotic"],
    ["Voz de Microsoft", "Microsoft voice"],
    ["Álvaro: España, grave y serena (recomendada)", "Álvaro: Spain, deep and calm (Spanish)"],
    ["Elvira: España", "Elvira: Spain (Spanish)"],
    ["Jorge: México", "Jorge: Mexico (Spanish)"],
    ["Dalia: México", "Dalia: Mexico (Spanish)"],
    ["Enric: català", "Enric: Catalan"],
    ["Joana: català", "Joana: Catalan"],
    ["Andrew: habla español con acento inglés", "Andrew: American English"],
    ["Ryan: inglés británico (para hablarle en inglés)", "Ryan: British English (recommended)"],
    ["Un poco más grave", "A bit deeper"],
    ["Arreglar la voz del PC", "Fix the PC voice"],
    ["Voz de ElevenLabs", "ElevenLabs voice"],
    ["Buscar voces", "Find voices"],
    ["Pulsa Buscar voces", "Press Find voices"],
    ["Te he marcado la que más se parece a un mayordomo británico. Pulsa Probar voz.", "I've picked the one closest to a British butler. Press Try voice."],
    ["Tu cuenta no tiene voces. Añade alguna en la web de ElevenLabs.", "Your account has no voices. Add some on the ElevenLabs website."],
    ["Clave de ElevenLabs", "ElevenLabs key"],
    ["Ver lo que has escrito", "Show what you typed"],
    ["Ver", "Show"],
    ["Ocultar", "Hide"],
    ["(en tu perfil de ElevenLabs, «API Keys»). Se guarda solo en este PC. Sin clave, o cuando se acaba el cupo gratis del mes, Jarvis habla con la voz de Microsoft.",
      "(in your ElevenLabs profile, “API Keys”). It's only saved on this PC. Without a key, or when the month's free quota runs out, Jarvis speaks with the Microsoft voice."],
    ["Probar voz", "Try voice"],
    ["Copia tu voz «Jarvis» de ElevenLabs (solo la primera vez usa tu clave) y luego habla en tu PC, sin límite. Al encender Jarvis tarda unos segundos en cargarse; mientras, habla con Microsoft.",
      "Copies your “Jarvis” voice from ElevenLabs (only the first time uses your key) and then speaks on your PC, without limits. When Jarvis starts it takes a few seconds to load; meanwhile, it speaks with Microsoft."],
    ["No está instalada: ejecuta instalar.bat y di que sí a «la voz de Jarvis en tu PC». Mientras, habla con Microsoft.",
      "It isn't installed: run instalar.bat and say yes to “Jarvis's voice on your PC”. Meanwhile, it speaks with Microsoft."],
    ["Por ahora solo está en Windows. Mientras, habla con Microsoft.", "For now it's only on Windows. Meanwhile, it speaks with Microsoft."],
    ["Se está cargando (al encender Jarvis tarda un poco).", "It's loading (it takes a moment when Jarvis starts)."],
    ["Usa tu tarjeta: {}.", "Using your graphics card: {}."],
    ["Memoria libre: {} de {} GB.", "Free memory: {} of {} GB."],
    ["Tarda {} s por cada segundo que habla.", "It takes {} s for every second of speech."],
    ["Tarda {} s por cada segundo que habla: va lenta (con menos de 1 iría fluida).", "It takes {} s for every second of speech: it's slow (under 1 would be smooth)."],
    ["Usa el procesador y no tu tarjeta NVIDIA: por eso va lenta. Pulsa Arreglar: se abre una ventana que lo instala bien (unos 3 GB) y luego vuelve a cargarla.",
      "It's using the processor, not your NVIDIA card: that's why it's slow. Press Fix: a window opens that installs it properly (about 3 GB) and then reloads it."],
    ["Usa el procesador y no tu tarjeta NVIDIA ({}): por eso va lenta. Pulsa Arreglar: se abre una ventana que lo instala bien (unos 3 GB) y luego vuelve a cargarla.",
      "It's using the processor, not your NVIDIA card ({}): that's why it's slow. Press Fix: a window opens that installs it properly (about 3 GB) and then reloads it."],
    ["Usa el procesador (no hay tarjeta NVIDIA): tarda unos segundos por frase.", "It's using the processor (there's no NVIDIA card): it takes a few seconds per sentence."],
    ["Arreglando en la otra ventana… Mientras, habla con Microsoft. Te aviso al acabar.", "Fixing it in the other window… Meanwhile, it speaks with Microsoft. I'll let you know when it's done."],
    ["No he podido arreglarla.", "I couldn't fix it."],
    ["Cargando", "Loading"],
    ["Hablando…", "Speaking…"],

    // Ventana
    ["Ventana", "Window"],
    ["Colores de la ventana", "Window colours"],
    ["Azul (el de siempre)", "Blue (the classic)"],
    ["Rojo y dorado", "Red and gold"],
    ["Efectos 3D: la ventana se inclina como un holograma y se mueve mientras Jarvis habla", "3D effects: the window tilts like a hologram and moves while Jarvis speaks"],
    ["Si el ordenador va justo o te mareas, quítalo: la bola sigue girando, pero la ventana se queda quieta.",
      "If your computer struggles or it makes you dizzy, turn it off: the orb keeps spinning, but the window stays still."],
    ["Abrir Jarvis a pantalla completa (F11 la pone y la quita)", "Open Jarvis in full screen (F11 toggles it)"],

    // Atajos y rutinas
    ["Webs que puedes pedir por su nombre: «Jarvis, abre el Moodle de Xarxes Locals».", "Websites you can ask for by name: “Jarvis, open my class Moodle”."],
    ["Añadir atajo", "Add shortcut"],
    ["Quitar atajo", "Remove shortcut"],
    ["Nombre", "Name"],
    ["Nombre (p. ej. modo clase)", "Name (e.g. class mode)"],
    ["Varias cosas de una vez diciendo su nombre: «Jarvis, modo clase». Escribe un paso por línea, como se lo dirías. Lo simple (abrir un atajo, una web o un programa, el volumen) lo hace al momento sin gastar IA. Si la llamas «al encender», se hace sola al arrancar el PC. Con una hora, se hace sola esos días (si el PC estaba dormido, hasta una hora tarde): p. ej. «noticias», a las 8:00 de lunes a viernes, con «dime el tiempo y las noticias».",
      "Several things at once by saying its name: “Jarvis, class mode”. Write one step per line, as you'd say it. Simple things (opening a shortcut, a website or a program, the volume) happen right away without spending AI. If you name it “al encender”, it runs by itself when the PC starts. With a time, it runs by itself on those days (if the PC was asleep, up to an hour late): e.g. “news”, at 8:00 Monday to Friday, with “tell me the weather and the news”."],
    ["Añadir rutina", "Add routine"],
    ["Quitar rutina", "Remove routine"],
    ["Sola a las", "On its own at"],
    ["Hora a la que se hace sola (vacío: nunca)", "Time it runs by itself (empty: never)"],
    ["abre moodle xarxes locals\nabre la carpeta de apuntes de Xarxes\nsilencia", "open moodle\nopen my notes folder\nmute"],
    ["lunes", "Monday"], ["martes", "Tuesday"], ["miércoles", "Wednesday"], ["jueves", "Thursday"],
    ["viernes", "Friday"], ["sábado", "Saturday"], ["domingo", "Sunday"],

    // Móvil, actualizaciones, memoria, pie
    ["Jarvis en el móvil", "Jarvis on your phone"],
    ["Dejar que la app de Android use este PC", "Let the Android app use this PC"],
    ["Desde el móvil, con la wifi de casa, le preguntas a la misma IA que aquí (con tu plan, tus atajos y tu memoria) y le pides cosas al PC: «pon música en el PC». Instala",
      "From your phone, on your home Wi-Fi, you ask the same AI as here (with your plan, your shortcuts and your memory) and ask the PC for things: “play music on the PC”. Install"],
    ["la app de Android", "the Android app"],
    ["(el archivo Jarvis-Android.apk) y escribe en ella este código. Todo va cifrado y solo por tu red; si Windows pregunta por el firewall, permite las redes privadas.",
      "(the Jarvis-Android.apk file) and type this code in it. Everything is encrypted and stays on your network; if Windows asks about the firewall, allow private networks."],
    ["Código", "Code"],
    ["Los móviles emparejados tendrán que poner el nuevo", "Paired phones will have to enter the new one"],
    ["Otro código", "New code"],
    ["Al guardar, saldrá aquí el código para el móvil.", "When you save, the code for your phone will appear here."],
    ["Se pondrá en marcha al guardar.", "It'll start when you save."],
    ["Último móvil: {}.", "Last phone: {}."],
    ["Actualizaciones", "Updates"],
    ["Actualizarse solo", "Update automatically"],
    ["Cuando sale una versión nueva, Jarvis la descarga, comprueba que es la publicada en GitHub y la instala cuando llevas un rato sin usarlo. Tus ajustes, claves y lo que recuerda no se tocan.",
      "When a new version comes out, Jarvis downloads it, checks it's the one published on GitHub and installs it once you haven't used it for a while. Your settings, keys and what it remembers aren't touched."],
    ["Cuando sale una versión nueva, Jarvis te avisa y sale el botón «Actualizar» arriba: la instala con un clic (Linux te pide tu contraseña). Tus ajustes, claves y lo que recuerda no se tocan.",
      "When a new version comes out, Jarvis lets you know and an “Update” button appears at the top: it installs it in one click (Linux asks for your password). Your settings, keys and what it remembers aren't touched."],
    ["Buscar ahora", "Check now"],
    ["Buscando…", "Checking…"],
    ["Mirando…", "Checking…"],
    ["Versión {}", "Version {}"],
    ["Lo que recuerda", "What it remembers"],
    ["Lo que le has pedido con «Jarvis, recuerda que…». Lo tiene en cuenta en todas las conversaciones. Quita lo que ya no sirva, o dile «Jarvis, olvida…».",
      "What you've asked with “Jarvis, remember that…”. It keeps it in mind in every conversation. Remove what's no longer useful, or tell it “Jarvis, forget…”."],
    ["Nada todavía.", "Nothing yet."],
    ["Olvidar esto", "Forget this"],
    ["Deja de escuchar hasta que vuelvas a abrirlo", "Stops listening until you open it again"],
    ["Cerrar Jarvis del todo", "Quit Jarvis completely"],
    ["Guardar", "Save"],
    ["Guardando…", "Saving…"],
    ["Guardado, pero: {}", "Saved, but: {}"],
    ["Guardado. Pon el código en el móvil.", "Saved. Enter the code on your phone."],
  ];

  let activo = false;
  const exactos = new Map();
  let patrones = [];
  const originales = new WeakMap();  // nodo -> {es, en}: para no traducir dos veces y para volver al español
  const ATRIBUTOS = ["title", "placeholder", "aria-label"];

  const limpio = (s) => s.replace(/\s+/g, " ").trim();
  const escapar = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

  function preparar(lista) {
    for (const [es, en] of lista) {
      const clave = limpio(es);
      if (!clave || exactos.has(clave)) continue;
      exactos.set(clave, en);
      if (clave.includes("{}")) {
        const re = new RegExp("^" + clave.split("{}").map(escapar).join("(.+?)") + "$", "s");
        patrones.push([re, en, clave.length]);
      }
    }
    patrones.sort((a, b) => b[2] - a[2]);  // los largos (más concretos) primero
  }
  preparar(TEXTOS);

  function rellenar(en, grupos, nivel) {
    let i = 0;
    return en.replace(/\{\}/g, () => traducir(grupos[i++] ?? "", nivel + 1));
  }

  function una(s, nivel) {
    if (exactos.has(s) && !s.includes("{}")) return exactos.get(s);
    for (const [re, en] of patrones) {
      const m = re.exec(s);
      if (m) return rellenar(en, m.slice(1), nivel);
    }
    return null;
  }

  // El texto en inglés si se conoce (entero, con huecos o frase a frase); si no, tal cual
  function traducir(texto, nivel = 0) {
    if (!activo || typeof texto !== "string" || nivel > 3) return texto;
    const s = limpio(texto);
    if (!s || !/[a-záéíóúñ]/i.test(s)) return texto;
    const entero = una(s, nivel);
    if (entero != null) {
      const [, antes, , despues] = texto.match(/^(\s*)([\s\S]*?)(\s*)$/);
      return antes + entero + despues;
    }
    if (nivel > 0) return texto;
    const frases = s.replace(/([.!?…])\s+/g, "$1\u0000").split(/\u0000|\s+·\s+/);  // sin «(?<=…)»: Macs antiguos
    if (frases.length < 2) return texto;
    let cambiado = false;
    const partes = frases.map((f) => { const t = una(f, nivel); if (t != null) cambiado = true; return t ?? f; });
    if (!cambiado) return texto;
    const separador = s.includes(" · ") && !/[.!?…]\s/.test(s) ? " · " : " ";
    return partes.join(separador);
  }

  function sinTraducir(el, contenido = true) {
    return el && el.closest && el.closest(contenido ? "#chat li.tu, script, style, textarea, [data-sin-traducir]"
                                                    : "#chat li.tu, [data-sin-traducir]");
  }

  function texto(nodo) {
    if (sinTraducir(nodo.parentElement)) return;
    const guardado = originales.get(nodo);
    const actual = nodo.nodeValue;
    if (guardado && actual === (activo ? guardado.en : guardado.es)) return;
    if (!activo) return;
    const en = traducir(actual);
    if (en !== actual) { originales.set(nodo, { es: actual, en }); nodo.nodeValue = en; }
    else originales.delete(nodo);
  }

  function atributos(el) {
    if (sinTraducir(el, false)) return;
    let guardados = originales.get(el);
    for (const a of ATRIBUTOS) {
      const actual = el.getAttribute(a);
      if (actual == null) continue;
      const g = guardados && guardados[a];
      if (g && actual === g.en) continue;
      const en = traducir(actual);
      if (en !== actual) {
        if (!guardados) { guardados = {}; originales.set(el, guardados); }
        guardados[a] = { es: actual, en };
        el.setAttribute(a, en);
      }
    }
  }

  function recorrer(raiz) {
    if (raiz.nodeType === Node.TEXT_NODE) { texto(raiz); return; }
    if (raiz.nodeType !== Node.ELEMENT_NODE) return;
    atributos(raiz);
    const andador = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    for (let n = andador.nextNode(); n; n = andador.nextNode()) {
      if (n.nodeType === Node.TEXT_NODE) texto(n); else atributos(n);
    }
  }

  function restaurar(raiz) {
    const andador = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    for (let n = raiz; n; n = andador.nextNode()) {
      const g = originales.get(n);
      if (!g) continue;
      if (n.nodeType === Node.TEXT_NODE) { if (n.nodeValue === g.en) n.nodeValue = g.es; }
      else for (const a of ATRIBUTOS) if (g[a] && n.getAttribute(a) === g[a].en) n.setAttribute(a, g[a].es);
      originales.delete(n);
    }
  }

  const observador = new MutationObserver((cambios) => {
    if (!activo) return;
    for (const c of cambios) {
      if (c.type === "characterData") texto(c.target);
      else if (c.type === "attributes") atributos(c.target);
      else c.addedNodes.forEach(recorrer);
    }
  });

  function activar(si, textosPython) {
    if (textosPython) preparar(textosPython);
    if (si === activo) { if (si) recorrer(document.body); return; }
    activo = si;
    document.documentElement.lang = si ? "en" : "es";
    if (si) {
      recorrer(document.body);
      observador.observe(document.body, { subtree: true, childList: true, characterData: true,
                                          attributes: true, attributeFilter: ATRIBUTOS });
    } else {
      observador.disconnect();
      restaurar(document.body);
    }
  }

  return {
    activar, traducir,
    get activo() { return activo; },
    get locale() { return activo ? "en-GB" : "es-ES"; },
  };
})();
