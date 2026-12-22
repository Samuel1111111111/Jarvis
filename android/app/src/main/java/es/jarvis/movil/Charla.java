package es.jarvis.movil;

import java.math.BigDecimal;
import java.math.MathContext;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Random;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Más cosas que el móvil hace solo, sin IA: decir en voz alta lo que le mandes («di Darío pesado»), repetir, cuentas,
 * cara o cruz, un dado, elegir, la batería, la canción siguiente, el volumen exacto, fotos, cómo llegar, la wifi…
 * En castellano, catalán e inglés, y sin nada de Android (como Ordenes).
 */
final class Charla {
    private Charla() {}

    static Random azar = new Random();

    private static Pattern p(String regex) { return Pattern.compile(regex); }

    /** Castellano, catalán o inglés, según hable. */
    private static String t(boolean ca, String castellano, String catalan, String ingles) {
        return En.activo ? ingles : ca ? catalan : castellano;
    }

    private static Ordenes.Resultado r(String texto) { return new Ordenes.Resultado(texto, null); }

    private static Ordenes.Resultado r(String texto, String tipo, String valor) {
        return new Ordenes.Resultado(texto, new Ordenes.Accion(tipo, valor, ""));
    }

    // ---------------------------------------------------------------- «di…»

    private static final Pattern DI = p("^(?:di|repite conmigo|repite|repeteix amb mi|pronuncia|grita|digues|repeteix|crida|pots dir"
            + "|puedes decir|quiero que digas|vull que diguis)(?: en voz alta| en veu alta)? (.+)$");
    private static final Pattern DI_EN = p("^(?:say|repeat after me|repeat|shout)(?: out loud)? (.+)$");
    private static final Pattern DILE = p("^(?:dile|di) a (.+?) que (es|esta|tiene|eres|estas|tienes) (.+)$|"
            + "^(?:digue-li|digues) (?:a l'|al |a la |a en |a na |a )(.+?) que (es|esta|te) (.+)$");
    private static final Pattern DILE_EN = p("^tell (.+?) (?:that )?(?:he's|she's|they're|he is|she is|they are|you're|you are) (.+)$");
    private static final Pattern SALUDA = p("^(?:di |digues )?(hola|adios|gracias|felicidades|buenos dias|buenas tardes"
            + "|buenas noches|feliz cumpleanos|adeu|gracies|felicitats|bon dia|bona tarda|bona nit)"
            + " (?:a l'|al |a la |a )(.+)$|^(?:saluda) (?:a l'|al |a la |a )(.+)$");
    private static final Pattern SALUDA_EN = p("^say (hello|hi|goodbye|bye|thanks|thank you|happy birthday|good morning"
            + "|good night) to (.+)$|^greet (.+)$");
    /** Pide pensar algo, no repetirlo: «di algo gracioso», «di hola en japonés», «di por qué…». */
    private static final Pattern PENSAR = p("^(?:algo|alguna|algun|una cosa|cualquier|lo que|lo mismo|un chiste|una broma|un poema"
            + "|una frase|un numero|un nombre|un acudit|un poema|el que|les coses|alguna cosa|something|anything|a joke|a poem"
            + "|a number|a word|por que|cual|cuanto|cuanta|cuantos|cuando|donde|quien|per que|quant|quan|on es|qui es"
            + "|quins|quines|what|why|who|when|where|how|la verdad sobre|tu opinion|la teva opinio)\\b.*|"
            + ".* (?:en|in) (?:ingles|frances|aleman|italiano|portugues|catalan|castellano|espanol|chino|japones|ruso|arabe"
            + "|euskera|gallego|latin|angles|alemany|italia|catala|castella|espanyol|xines|japones|rus|english|french|german"
            + "|italian|spanish|catalan|portuguese|chinese|japanese|russian|arabic)$");
    private static final Pattern VECES = p("^(.+) (\\S+) (?:veces|vegades|cops|times)$");
    private static final Pattern VECES_ANTES = p("^(\\S+) (?:veces|vegades|cops|times) (.+)$");

    private static String limpio(String s) { return s.replaceAll("[«»\"“”]", "").trim(); }

    private static String frase(String s) {
        s = limpio(s);
        if (s.isEmpty()) return s;
        s = s.substring(0, 1).toUpperCase(Locale.ROOT) + s.substring(1);
        return s.matches(".*[.!?…]$") ? s : s + ".";
    }

    private static Ordenes.Resultado di(String n, String dicho, boolean ca, LocalDateTime ahora) {
        Matcher m = (En.activo ? DILE_EN : DILE).matcher(n);
        if (m.matches()) {
            if (En.activo) return r(frase(Ordenes.original(dicho, m.group(1)) + ", you're " + Ordenes.original(dicho, m.group(2))));
            boolean cat = m.group(4) != null;
            String verbo = m.group(cat ? 5 : 2);
            if (cat) verbo = verbo.equals("es") ? "ets" : verbo.equals("te") ? "tens" : "estàs";
            else verbo = verbo.startsWith("est") ? "estás" : verbo.startsWith("tiene") ? "tienes" : "eres";
            return r(frase(Ordenes.original(dicho, m.group(cat ? 4 : 1)) + ", " + verbo + " "
                    + Ordenes.original(dicho, m.group(cat ? 6 : 3))));
        }
        m = (En.activo ? SALUDA_EN : SALUDA).matcher(n);
        if (m.matches()) {
            String que = m.group(1) == null ? (En.activo ? "Hello" : "Hola") : Ordenes.original(dicho, m.group(1));
            return r(frase(que + ", " + Ordenes.original(dicho, m.group(2) != null ? m.group(2) : m.group(3))));
        }
        m = (En.activo ? DI_EN : DI).matcher(n);
        if (!m.matches()) return null;
        String que = m.group(1);
        if (que.matches("(?:la|l'|que|quina|the)? ?(?:hora|hora es|time)")) return Ordenes.entender(En.activo ? "time" : ca ? "quina hora es" : "que hora es", ca, ahora);
        if (que.matches("que dia es(?: hoy)?|el dia|la fecha|quin dia es(?: avui)?|the date"))
            return Ordenes.entender(En.activo ? "what's the date" : ca ? "quin dia es" : "que dia es", ca, ahora);
        if (PENSAR.matcher(que).matches()) return null;
        int veces = 1;
        Matcher v = VECES.matcher(que);
        if (v.matches() && cuantas(v.group(2)) > 0) {
            veces = cuantas(v.group(2));
            que = v.group(1);
        } else if ((v = VECES_ANTES.matcher(que)).matches() && cuantas(v.group(1)) > 0) {
            veces = cuantas(v.group(1));
            que = v.group(2);
        }
        String texto = Ordenes.original(dicho, que);
        if (texto.toLowerCase(Locale.ROOT).startsWith("qué ")) return null;  // «di qué tiempo hace»: es una pregunta
        texto = texto.replaceFirst("^(?i)(?:que|that) ", "");
        if (texto.isEmpty()) return null;
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < Math.min(veces, 20); i++) b.append(i > 0 ? " " : "").append(frase(texto));
        return r(b.toString());
    }

    private static int cuantas(String palabra) { return En.activo ? Ordenes.numeroEn(palabra) : Ordenes.numero(palabra); }

    // ---------------------------------------------------------------- cuentas

    private static final Pattern CUENTA = p("^(?:cuanto (?:es|son|da|hace)|calcula(?:me)?|quant (?:es|son|fa|fan)|calcula'm"
            + "|what is|what's|whats|how much is|calculate|cuentame cuanto es|dime cuanto es) (.+)$");
    private static final String[][] SIGNOS = {{" dividido entre ", "/"}, {" dividido por ", "/"}, {" dividit entre ", "/"},
            {" dividit per ", "/"}, {" divided by ", "/"}, {" multiplicado por ", "*"}, {" multiplicat per ", "*"},
            {" multiplied by ", "*"}, {" por ciento de ", "%"}, {" per cent de ", "%"}, {" percent of ", "%"}, {"% de ", "%"},
            {"% of ", "%"}, {" mas ", "+"}, {" mes ", "+"}, {" plus ", "+"}, {" menos ", "-"}, {" menys ", "-"},
            {" minus ", "-"}, {" por ", "*"}, {" per ", "*"}, {" times ", "*"}, {" x ", "*"}, {" entre ", "/"}};

    /** «25 por 4», «doce más 3», «15 % de 80», «7,5 entre 2». null si no es una cuenta. */
    static String cuenta(String dicho, boolean ca) {
        String n = dicho.replaceAll("(\\d)[.](\\d{3})(?!\\d)", En.activo ? "$1.$2" : "$1$2")
                .replaceAll("(\\d),(\\d{3})(?!\\d)", En.activo ? "$1$2" : "$1,$2").replaceAll("(\\d),(\\d)", "$1.$2")
                .replace('×', '*').replace('÷', '/').replaceAll("(\\d) ?x ?(\\d)", "$1 x $2");
        n = Texto.normalizar(n);
        Matcher m = CUENTA.matcher(n);
        boolean pedida = m.matches();
        if (!pedida && !n.matches(".*\\d.*")) return null;  // «uno por uno» no es una cuenta
        n = " " + (pedida ? m.group(1) : n).replaceFirst("^(?:el|the) ", "").replace(" %", "%") + " ";
        for (String[] s : SIGNOS) n = n.replace(s[0], " " + s[1] + " ");
        n = n.replaceAll("([*/+%])", " $1 ").replaceAll("(?<=[\\d ])-(?=[\\d ])", " - ").trim();
        List<BigDecimal> numeros = new ArrayList<>();
        List<String> signos = new ArrayList<>();
        for (String trozo : n.split(" (?=[*/+%-] )|(?<= [*/+%-]) ")) {
            trozo = trozo.trim();
            if (trozo.isEmpty()) continue;
            boolean signo = trozo.matches("[*/+%-]");
            if (signo != (numeros.size() > signos.size())) return null;
            if (signo) signos.add(trozo);
            else if (trozo.matches("\\d{1,15}(?:\\.\\d{1,10})?")) numeros.add(new BigDecimal(trozo));
            else {
                int v = cuantas(trozo);
                if (v < 0) return null;
                numeros.add(BigDecimal.valueOf(v));
            }
        }
        if (signos.isEmpty() || numeros.size() != signos.size() + 1) return null;
        for (String grupo : new String[]{"*/%", "+-"}) {
            for (int i = 0; i < signos.size(); ) {
                if (!grupo.contains(signos.get(i))) { i++; continue; }
                BigDecimal a = numeros.get(i), b = numeros.remove(i + 1), x;
                switch (signos.remove(i)) {
                    case "*": x = a.multiply(b); break;
                    case "%": x = a.multiply(b).divide(BigDecimal.valueOf(100)); break;
                    case "+": x = a.add(b); break;
                    case "-": x = a.subtract(b); break;
                    default:
                        if (b.signum() == 0) return t(ca, "Entre cero no se puede dividir.", "Entre zero no es pot dividir.",
                                "You can't divide by zero.");
                        x = a.divide(b, MathContext.DECIMAL64);
                }
                numeros.set(i, x);
            }
        }
        BigDecimal total = numeros.get(0), corto = total.setScale(4, java.math.RoundingMode.HALF_UP);
        String s = corto.stripTrailingZeros().toPlainString();
        if (!En.activo) s = s.replace('.', ',');
        return (corto.compareTo(total) == 0 ? "" : t(ca, "Más o menos ", "Més o menys ", "About ")) + s + ".";
    }

    // ---------------------------------------------------------------- lo demás

    private static final Pattern REPETIR = p("^(?:repite|repitelo|repitemelo|otra vez|que has dicho|que|como has dicho|no te he oido"
            + "|repeteix|repeteix-ho|torna-ho a dir|que has dit|no t'he sentit|repeat that|repeat|say that again|say it again"
            + "|what did you say|come again|pardon)$");
    private static final Pattern MONEDA = p("^(?:(?:tira|lanza|echa) (?:una moneda|a cara o cruz)(?: al aire)?|cara o cruz|(?:tira|llenca)"
            + " una moneda|cara o creu|(?:flip|toss) a coin|heads or tails)$");
    private static final Pattern DADO = p("^(?:(?:tira|lanza|echa|llenca) (?:un dado|el dado|los dados|dos dados|un dau|el dau|dos daus)"
            + "|roll (?:a|the) (?:dice|die)|roll (?:two|2) dice)$");
    private static final Pattern NUMERO = p("^(?:di(?:me)? |dame |elige |digue'm |digues |tria |pick |give me |choose )(?:un numero|a number|a random number)"
            + "(?: al azar| aleatorio| a l'atzar)?(?: (?:del|de|entre|between|from) (?:el |l')?(\\S+) (?:al|a|y|i|and|to) (?:el )?(\\S+))?$");
    private static final Pattern ELEGIR = p("^(?:elige|escoge|decide|tria|escull|choose|pick)"
            + "(?: (?:entre|between) (.+?) (?:o|u|y|i|or|and) (.+)| (.+?) (?:o|u|or) (.+))$");
    private static final Pattern BATERIA = p("^(?:(?:cuanta|que|quanta|quina) (?:bateria)(?: (?:me |em )?(?:queda|tengo|tiene el movil|tinc|te el mobil))?"
            + "|como (?:va|esta|voy de) (?:la )?bateria|(?:nivel de )?(?:la )?bateria|com (?:va|esta) la bateria"
            + "|how much battery(?: do i have| is left)?(?: left)?|battery(?: level)?|what's my battery(?: level)?)$");
    private static final Pattern PAUSA = p("^(?:pausa|pausar|pausala|(?:para|quita|deten|atura|treu|pausa) (?:la )?(?:musica|cancion|canco|video)"
            + "|pause|(?:pause|stop) (?:the )?(?:music|song|video))$");
    private static final Pattern SIGUE = p("^(?:reanuda|play|quita la pausa|(?:reanuda|continua|sigue con|repren) (?:amb )?(?:la )?"
            + "(?:musica|cancion|canco|video)|resume|(?:resume|continue) (?:the )?(?:music|song|video))$");
    private static final Pattern SIGUIENTE = p("^(?:(?:pon |pasa a |posa |passa a )?(?:la )?(?:siguiente|proxima|seguent|propera)(?: cancion| canco| pista)?"
            + "|(?:pasa|salta|passa)(?: de| la| esta| aquesta)? (?:cancion|canco)|next(?: song| track)?|skip(?: this)?(?: song| track)?)$");
    private static final Pattern ANTERIOR = p("^(?:(?:pon |vuelve a |posa |torna a )?(?:la )?(?:cancion|canco|pista) (?:anterior|de antes|d'abans)"
            + "|anterior|(?:play )?(?:the )?previous(?: song| track)?)$");
    private static final Pattern VOLUMEN = p("^(?:pon(?:me)?|sube|baja|posa|puja|abaixa|set|turn|put)?(?: up| down)? ?(?:el |the )?(?:volumen|volum|volume)"
            + "(?: del movil| del mobil)? (?:(?:al|a|to|at) )?(?:el )?(maximo|tope|maxim|max|maximum|full|minimo|minim|minimum|mitad|la mitad|la meitat|half|\\S+?)"
            + "(?: por ciento| per cent| percent| ?%)?$");
    private static final Pattern FOTO = p("^(?:haz(?:me)?|saca(?:me)?|toma|fes(?:-me)?|fes-nos|haznos|take)(?: una| un| a)? "
            + "(foto|selfi|selfie|fotografia|picture|photo|video)$");
    private static final Pattern MAPA = p("^(?:llevame|guiame|como (?:llego|voy|se va|puedo ir)|quiero ir|ruta|porta'm|guia'm"
            + "|com (?:arribo|vaig|s'hi va|puc anar)|vull anar|navigate|take me|directions|how do i get)"
            + " (?:hasta |hacia |para ir |fins |cap )?(?:a l'|al |a la |a |to )(.+)$|^(?:donde esta|on es|where is) (.+) (?:en el mapa|al mapa|on the map)$");
    private static final Pattern RED = p("^(?:activa|desactiva|enciende|apaga|conecta|desconecta|pon|quita|abre|encen|engega|obre|treu"
            + "|connecta|desconnecta|turn on|turn off|enable|disable|open)(?: el| la| l'| the)? "
            + "(wifi|wi-fi|bluetooth|datos|datos moviles|dades|dades mobils|mobile data|modo avion|mode avio|airplane mode|gps|ubicacion|ubicacio|location)$");
    private static final Pattern ACTUALIZAR = p("^(?:actualizate|actualiza(?: jarvis| la app)?|busca actualizaciones|hay (?:alguna )?"
            + "(?:actualizacion|actualizaciones|version nueva)|actualitza't|actualitza(?: jarvis| l'app)?|busca actualitzacions"
            + "|update(?: yourself| jarvis| the app)?|check for updates|is there an update)$");
    private static final Pattern HOLA = p("^(?:hola|hola que tal|hey|ei|ey|hello|hi|hi there)$");
    private static final Pattern GRACIAS = p("^(?:(?:muchas |moltes )?(?:gracias|gracies|merci)|thanks|thank you|thank you very much)$");
    private static final Pattern ADIOS = p("^(?:adios|hasta luego|hasta manana|adeu|fins ara|fins dema|bye|goodbye|see you|see you later)$");
    private static final Pattern QUIEN = p("^(?:quien eres|como te llamas|qui ets|com et dius|who are you|what's your name|what is your name)$");
    private static final Pattern QUE_SABES = p("^(?:ayuda|que (?:puedes|sabes) hacer|que te puedo pedir|ajuda|que (?:pots|saps) fer|help|what can you do)$");

    /** Lo que va antes que las demás órdenes, o null. */
    static Ordenes.Resultado entender(String n, String dicho, boolean ca, LocalDateTime ahora) {
        Matcher m;
        if (REPETIR.matcher(n).matches())
            return r(t(ca, "Todavía no he dicho nada.", "Encara no he dit res.", "I haven't said anything yet."), "repetir", "");
        if ((m = NUMERO.matcher(n)).matches()) {
            int de = m.group(1) == null ? 1 : cuantas(m.group(1)), a = m.group(2) == null ? 100 : cuantas(m.group(2));
            if (de < 0 || a < 0) return null;
            return r(Math.min(de, a) + azar.nextInt(Math.abs(a - de) + 1) + ".");
        }
        Ordenes.Resultado di = di(n, dicho, ca, ahora);
        if (di != null) return di;
        if (MONEDA.matcher(n).matches())
            return r(azar.nextBoolean() ? t(ca, "Cara.", "Cara.", "Heads.") : t(ca, "Cruz.", "Creu.", "Tails."));
        if (DADO.matcher(n).matches()) {
            int uno = 1 + azar.nextInt(6), dos = 1 + azar.nextInt(6);
            if (!n.matches(".*\\b(?:dados|daus|two dice|2 dice)$")) return r(uno + ".");
            return r(uno + t(ca, " y ", " i ", " and ") + dos + ": " + (uno + dos) + ".");
        }
        if ((m = ELEGIR.matcher(n)).matches())
            return r(frase(Ordenes.original(dicho, m.group((m.group(1) == null ? 3 : 1) + azar.nextInt(2)))));
        if (BATERIA.matcher(n).matches()) return r("", "bateria", "");
        if (PAUSA.matcher(n).matches()) return r(t(ca, "Pausado.", "Pausat.", "Paused."), "multimedia", "pausa");
        if (SIGUE.matcher(n).matches()) return r(t(ca, "Sigo.", "Continuo.", "Resuming."), "multimedia", "sigue");
        if (SIGUIENTE.matcher(n).matches()) return r(t(ca, "Siguiente.", "Següent.", "Next."), "multimedia", "siguiente");
        if (ANTERIOR.matcher(n).matches()) return r(t(ca, "Anterior.", "Anterior.", "Previous."), "multimedia", "anterior");
        if ((m = VOLUMEN.matcher(n)).matches()) {
            String que = m.group(1).replace("%", "");
            int v = que.matches("max.*|tope|full") ? 100 : que.matches("min.*") ? 0 : que.matches("(?:la )?(?:mitad|meitat)|half") ? 50 : cuantas(que);
            if (v >= 0 && v <= 100) return r(t(ca, "Volumen al " + v + " %.", "Volum al " + v + " %.", "Volume at " + v + "%."), "volumen", String.valueOf(v));
        }
        if ((m = FOTO.matcher(n)).matches())
            return r(t(ca, "Abro la cámara.", "Obro la càmera.", "Opening the camera."), "camara", m.group(1).equals("video") ? "video" : "foto");
        if ((m = MAPA.matcher(n)).matches()) {
            String donde = Ordenes.original(dicho, m.group(1) != null ? m.group(1) : m.group(2));
            return r(t(ca, "Te llevo a ", "Et porto a ", "Directions to ") + donde + ".", "mapa", donde);
        }
        if ((m = RED.matcher(n)).matches())
            return r(t(ca, "Te lo abro: Android solo deja que lo cambies tú.", "T'ho obro: Android només deixa que ho canviïs tu.",
                    "Here it is: Android only lets you change it yourself."), "ajuste", m.group(1));
        if (ACTUALIZAR.matcher(n).matches())
            return r(t(ca, "Miro si hay una versión nueva.", "Miro si hi ha una versió nova.", "Checking for a new version."), "actualizar", "");
        if (HOLA.matcher(n).matches()) return r(t(ca, "Hola. ¿Qué necesitas?", "Hola. Què necessites?", "Hello. What do you need?"));
        if (GRACIAS.matcher(n).matches()) return r(t(ca, "De nada.", "De res.", "You're welcome."));
        if (ADIOS.matcher(n).matches()) return r(t(ca, "Hasta luego.", "Fins ara.", "Goodbye."));
        if (QUIEN.matcher(n).matches()) return r(t(ca, "Soy Jarvis, tu asistente.", "Soc en Jarvis, el teu assistent.", "I'm Jarvis, your assistant."));
        if (QUE_SABES.matcher(n).matches())
            return r(t(ca, "Sin IA puedo decir lo que me mandes («di hola a Ana»), llamar, preparar un WhatsApp, poner alarmas, "
                            + "temporizadores y música, hacer cuentas, encender la linterna, abrir apps, hacer fotos y llevarte a un sitio.",
                    "Sense IA puc dir el que em manis («digues hola a l'Anna»), trucar, preparar un WhatsApp, posar alarmes, "
                            + "temporitzadors i música, fer comptes, encendre la llanterna, obrir apps, fer fotos i portar-te a un lloc.",
                    "Without AI I can say whatever you tell me (“say hello to Anna”), call, get a WhatsApp ready, set alarms and "
                            + "timers, play music, do sums, turn on the flashlight, open apps, take photos and give you directions."));
        String cuenta = cuenta(Texto.sinJarvis(dicho), ca);
        return cuenta == null ? null : r(cuenta);
    }
}
