package es.jarvis.movil;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * La app en inglés (Ajustes → Idioma: English). Los textos fijos se escriben en castellano y aquí se pasan al
 * inglés al enseñarlos o decirlos. «{}» es un hueco: lo que vaya ahí se deja (o se traduce, si se conoce).
 * Lo que no está en la lista (lo que contesta la IA, nombres…) se queda tal cual.
 */
final class En {
    private En() {}

    static volatile boolean activo = false;

    private static final String[][] TEXTOS = {
            // Pantalla principal
            {"Hola. Ya puedo poner alarmas, temporizadores, llamar, abrir apps, poner música o encender la linterna. "
                    + "Para todo lo demás, conéctame a tu PC (en el PC: Ajustes, «Jarvis en el móvil») o pon una clave "
                    + "gratis de Groq o Gemini. Toca ⚙ arriba.",
                    "Hi. I can already set alarms and timers, make calls, open apps, play music or turn on the flashlight. "
                            + "For everything else, connect me to your PC (on the PC: Settings, “Jarvis on your phone”) or add "
                            + "a free Groq or Gemini key. Tap ⚙ at the top."},
            {"Toca la bola y habla", "Tap the orb and talk"},
            {"O escríbele…", "Or type to it…"},
            {"Te escucho…", "I'm listening…"},
            {"Pensando…", "Thinking…"},
            {"Toca para que calle", "Tap to make it stop"},
            {"Hablar con Jarvis", "Talk to Jarvis"},
            {"Hablar", "Talk"},
            {"Con tu PC", "With your PC"},
            {"Con tu PC · {}", "With your PC · {}"},
            {"Con tu PC (si no, IA gratis)", "With your PC (otherwise, free AI)"},
            {"Con tu PC · {} (si no, IA gratis)", "With your PC · {} (otherwise, free AI)"},
            {"Con Groq (gratis)", "With Groq (free)"},
            {"Con Gemini (gratis)", "With Gemini (free)"},
            {"Sin IA: solo órdenes del móvil", "No AI: phone commands only"},
            {"Este móvil no tiene reconocimiento de voz. Instala o activa «Google» (o «Speech Services by Google»), o escríbeme abajo.",
                    "This phone has no speech recognition. Install or enable “Google” (or “Speech Services by Google”), or type to me below."},
            {"Me falta el permiso del micrófono.", "I don't have microphone permission."},
            {"Sin internet no te entiendo de voz. Escríbeme abajo.", "Without internet I can't understand speech. Type to me below."},
            {"Este móvil no reconoce ese idioma. Cámbialo en Ajustes.", "This phone doesn't recognize that language. Change it in Settings."},
            {"Sin el micrófono no te oigo, pero puedes escribirme abajo.", "Without the microphone I can't hear you, but you can type to me below."},
            {"¿Sí?", "Yes?"},
            {"Un momento, aún estoy con lo anterior.", "One moment, I'm still on the last thing."},
            {"Algo ha fallado con el PC: {}", "Something went wrong with the PC: {}"},
            {"Para eso necesito una IA: conéctame a tu PC o pon una clave de Groq o Gemini en Ajustes.",
                    "For that I need an AI: connect me to your PC or add a Groq or Gemini key in Settings."},
            {"Hecho.", "Done."},
            {"Hay una versión nueva de Jarvis ({}). Toca aquí para actualizar.", "There's a new version of Jarvis ({}). Tap here to update."},
            {"Hay una versión nueva ({}). Se pone sola al salir; toca aquí para ponerla ya.",
                    "There's a new version ({}). It installs itself when you leave; tap here to install it now."},
            {"Me he actualizado a la {}.", "I've updated myself to {}."},
            {"Ya estoy con la actualización.", "I'm already updating."},
            {"Ya tienes la última versión ({}).", "You already have the latest version ({})."},
            {"Para actualizarme sin borrar nada, Android me pide un permiso: activa «Permitir de esta fuente» y vuelve.",
                    "To update without deleting anything, Android asks for a permission: turn on “Allow from this source” and come back."},
            {"Me actualizo a la {}. Me cierro un momento: vuelve a abrirme enseguida.",
                    "Updating to {}. I'll close for a moment: open me again right after."},
            {"No he podido actualizarme. ¿Tienes internet?", "I couldn't update. Do you have internet?"},
            {"Actualizaciones", "Updates"},
            {"Jarvis se actualiza encima, sin borrar la app ni tus ajustes. La primera vez, Android te pide permiso. Desde "
                    + "Android 12, después se pone sola al salir; en los de antes, con un toque.",
                    "Jarvis updates in place, without deleting the app or your settings. The first time, Android asks for "
                            + "permission. From Android 12 on, it then installs itself when you leave; on older ones, with one tap."},
            {"Actualizarse sola", "Update by itself"},
            {"Buscar actualizaciones", "Check for updates"},
            {"Buscando…", "Checking…"},

            // Lo que hace en el móvil
            {"No tengo ninguna app para hacer eso.", "I don't have an app to do that."},
            {"Me falta un permiso para hacer eso.", "I'm missing a permission to do that."},
            {"No lo puedo mirar.", "I can't check that."},
            {"No puedo usar la linterna ahora.", "I can't use the flashlight right now."},
            {"Este móvil no tiene linterna.", "This phone has no flashlight."},
            {"No encuentro a «{}» en tus contactos.", "I can't find “{}” in your contacts."},
            {"No encuentro ninguna app que se llame «{}».", "I can't find any app called “{}”."},

            // Enlace con el PC
            {"La respuesta no viene de tu PC.", "The answer didn't come from your PC."},
            {"La hora del móvil y la del PC no coinciden. Pon las dos en automático.",
                    "The phone's time and the PC's time don't match. Set both to automatic."},
            {"No he podido hacer eso.", "I couldn't do that."},
            {"No sé qué app quieres.", "I don't know which app you want."},
            {"Sin el permiso de los contactos no sé a qué número llamar.",
                    "Without the contacts permission I don't know which number to call."},
            {"No he entendido lo que ha contestado {}. Prueba otra vez.", "I didn't understand what {} answered. Try again."},
            {"No sé dónde está tu PC.", "I don't know where your PC is."},
            {"El código no coincide con el del PC. Míralo en Ajustes, «Jarvis en el móvil».",
                    "The code doesn't match the PC's. Check it in Settings, “Jarvis on your phone”."},
            {"El PC ha visto demasiados intentos con un código malo. Espera un minuto.",
                    "The PC has seen too many attempts with a wrong code. Wait a minute."},
            {"El PC ha contestado con un error ({}).", "The PC answered with an error ({})."},
            {"Tu PC tarda demasiado en contestar.", "Your PC is taking too long to answer."},
            {"No encuentro tu PC. ¿Está encendido, con Jarvis abierto y en la misma wifi?",
                    "I can't find your PC. Is it on, with Jarvis open and on the same Wi-Fi?"},

            // IA gratis
            {"La clave de {} no vale. Revísala en Ajustes.", "The {} key isn't valid. Check it in Settings."},
            {"Se ha acabado el uso gratis de {} por ahora. Prueba en un rato.", "The free use of {} has run out for now. Try again in a while."},
            {"{} ha dado un error ({}).", "{} gave an error ({})."},
            {"No llego a {}. ¿Tienes internet?", "I can't reach {}. Do you have internet?"},
            {"{} no tiene modelos disponibles.", "{} has no models available."},
            {"Falta la clave de {}. Ponla en Ajustes.", "The {} key is missing. Add it in Settings."},

            // Ajustes
            {"Ajustes", "Settings"},
            {"Con quién piensa", "Who does the thinking"},
            {"Mi PC (el Jarvis del ordenador, por la wifi de casa)", "My PC (the computer's Jarvis, over your home Wi-Fi)"},
            {"Groq: gratis y muy rápido (con tu clave)", "Groq: free and very fast (with your key)"},
            {"Gemini: gratis (con tu clave)", "Gemini: free (with your key)"},
            {"Mi PC", "My PC"},
            {"En el PC: Ajustes → «Jarvis en el móvil» → activa «Dejar que la app de Android use este PC» y escribe aquí "
                    + "el código que sale. Así usa tu plan de Claude, tus atajos y tu memoria, y puedes pedirle cosas al "
                    + "PC: «pon música en el PC». Va cifrado y solo por tu wifi.",
                    "On the PC: Settings → “Jarvis on your phone” → turn on “Let the Android app use this PC” and type the "
                            + "code it shows here. That way it uses your Claude plan, your shortcuts and your memory, and you "
                            + "can ask the PC for things: “play music on the PC”. It's encrypted and only over your Wi-Fi."},
            {"Código (p. ej. ABCD-EFGH-JKLM)", "Code (e.g. ABCD-EFGH-JKLM)"},
            {"IP del PC (vacío: la busca sola)", "PC's IP (empty: it finds it by itself)"},
            {"Buscar mi PC y probar", "Find my PC and test"},
            {"Último PC: {} ({})", "Last PC: {} ({})"},
            {"Si el PC no contesta (fuera de casa), usar Groq o Gemini", "If the PC doesn't answer (away from home), use Groq or Gemini"},
            {"IA gratis", "Free AI"},
            {"Las claves se quedan solo en este móvil. Se sacan gratis en un minuto:", "Keys stay only on this phone. You can get them free in a minute:"},
            {"Sacar la clave de Groq (console.groq.com)", "Get a Groq key (console.groq.com)"},
            {"Clave de Groq (gsk_…)", "Groq key (gsk_…)"},
            {"Sacar la clave de Gemini (aistudio.google.com)", "Get a Gemini key (aistudio.google.com)"},
            {"Clave de Gemini", "Gemini key"},
            {"Idioma y voz", "Language and voice"},
            {"Castellano", "Spanish"},
            {"Los dos (te contesta en el que le hables)", "Spanish and Catalan (it answers in the one you use)"},
            {"Cómo quieres que te llame (p. ej. señor, o tu nombre)", "What you'd like it to call you (e.g. sir, or your name)"},
            {"Velocidad de la voz: {} %", "Voice speed: {} %"},
            {"Si te pregunta algo, seguir escuchando", "If it asks you something, keep listening"},
            {"Voces del móvil (instalar la voz en catalán, cambiar de voz…)", "Phone voices (install a voice, change voice…)"},
            {"Abrirlo sin buscarlo", "Open it without looking for it"},
            {"Ponlo como asistente del móvil y se abre escuchando al mantener pulsado el botón de inicio (o el de "
                    + "encendido, según el móvil): Ajustes → Aplicaciones → Aplicaciones predeterminadas → Asistente "
                    + "digital → Jarvis. También puedes mantener pulsado el icono de Jarvis → «Hablar».",
                    "Set it as the phone's assistant and it opens listening when you hold the home button (or the power "
                            + "button, depending on the phone): Settings → Apps → Default apps → Digital assistant → Jarvis. "
                            + "You can also long-press the Jarvis icon → “Talk”."},
            {"Abrir las aplicaciones predeterminadas", "Open default apps"},
            {"El código tiene 12 letras y números. Míralo en el PC: Ajustes, «Jarvis en el móvil».",
                    "The code has 12 letters and numbers. Check it on the PC: Settings, “Jarvis on your phone”."},
            {"Buscando tu PC…", "Looking for your PC…"},
            {"No encuentro tu PC en la wifi. ¿Está encendido, con Jarvis abierto y «Jarvis en el móvil» activado? Si "
                    + "sigue sin salir, escribe su IP (sale en esos ajustes del PC).",
                    "I can't find your PC on the Wi-Fi. Is it on, with Jarvis open and “Jarvis on your phone” turned on? If "
                            + "it still doesn't show up, type its IP (it's in those PC settings)."},
            {"Conectado con {} ({}). Ya puedes preguntarle.", "Connected to {} ({}). You can ask it now."},
    };

    private static final Map<String, String> EXACTOS = new HashMap<>();
    private static final List<Object[]> PATRONES = new ArrayList<>();  // {Pattern, inglés}

    static {
        for (String[] par : TEXTOS) {
            EXACTOS.put(par[0], par[1]);
            if (par[0].contains("{}")) {
                StringBuilder re = new StringBuilder("^");
                String[] trozos = par[0].split("\\{\\}", -1);
                for (int i = 0; i < trozos.length; i++) {
                    if (i > 0) re.append("(.+?)");
                    re.append(Pattern.quote(trozos[i]));
                }
                PATRONES.add(new Object[]{Pattern.compile(re.append("$").toString(), Pattern.DOTALL), par[1]});
            }
        }
        PATRONES.sort((a, b) -> ((Pattern) b[0]).pattern().length() - ((Pattern) a[0]).pattern().length());
    }

    /** El texto en inglés si la app va en inglés y se conoce; si no, tal cual. */
    static String t(String texto) {
        if (!activo || texto == null) return texto;
        return traducir(texto, 0);
    }

    private static String traducir(String texto, int nivel) {
        String s = texto.trim();
        if (s.isEmpty() || nivel > 2) return texto;
        String exacto = EXACTOS.get(s);
        if (exacto != null && !s.contains("{}")) return exacto;
        for (Object[] p : PATRONES) {
            Matcher m = ((Pattern) p[0]).matcher(s);
            if (!m.matches()) continue;
            StringBuilder b = new StringBuilder();
            String[] trozos = ((String) p[1]).split("\\{\\}", -1);
            for (int i = 0; i < trozos.length; i++) {
                if (i > 0) b.append(i <= m.groupCount() ? traducir(m.group(i), nivel + 1) : "");
                b.append(trozos[i]);
            }
            return b.toString();
        }
        return texto;
    }
}
