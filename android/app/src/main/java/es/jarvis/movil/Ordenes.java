package es.jarvis.movil;

import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Lo que el móvil hace solo, al momento y sin gastar IA: la hora, alarmas, temporizadores, la linterna, el volumen,
 * llamar, WhatsApp, música, buscar y abrir apps. En castellano, catalán e inglés. Lo de hablar, en Charla.
 * Sin nada de Android: así se puede probar en cualquier ordenador.
 */
final class Ordenes {
    private Ordenes() {}

    /** Algo que hacer en el móvil. tipo: hora, alarma, temporizador, linterna, volumen, llamar, whatsapp, musica,
     *  buscar, abrir, web, parar, y las de Charla: repetir, bateria, multimedia, camara, mapa, ajuste, actualizar. */
    static final class Accion {
        final String tipo, valor, extra;

        Accion(String tipo, String valor, String extra) {
            this.tipo = tipo;
            this.valor = valor == null ? "" : valor;
            this.extra = extra == null ? "" : extra;
        }

        @Override public String toString() { return tipo + "(" + valor + (extra.isEmpty() ? "" : " | " + extra) + ")"; }
    }

    static final class Resultado {
        final String texto;
        final Accion accion;

        Resultado(String texto, Accion accion) { this.texto = texto; this.accion = accion; }
    }

    private static String t(boolean ca, String castellano, String catalan) { return ca ? catalan : castellano; }

    // ---------------------------------------------------------------- números dichos con palabras

    private static final Map<String, Integer> NUMEROS = new HashMap<>();

    static {
        String[][] grupos = {
                {"0", "cero", "zero"}, {"1", "un", "una", "uno", "u"}, {"2", "dos", "dues"}, {"3", "tres"},
                {"4", "cuatro", "quatre"}, {"5", "cinco", "cinc"}, {"6", "seis", "sis"}, {"7", "siete", "set"},
                {"8", "ocho", "vuit"}, {"9", "nueve", "nou"}, {"10", "diez", "deu"}, {"11", "once", "onze"},
                {"12", "doce", "dotze"}, {"13", "trece", "tretze"}, {"14", "catorce", "catorze"},
                {"15", "quince", "quinze"}, {"16", "dieciseis", "setze"}, {"17", "diecisiete", "disset"},
                {"18", "dieciocho", "divuit"}, {"19", "diecinueve", "dinou"}, {"20", "veinte", "vint"},
                {"21", "veintiuno", "veintiun", "veintiuna"}, {"22", "veintidos"}, {"23", "veintitres"},
                {"24", "veinticuatro"}, {"25", "veinticinco"}, {"26", "veintiseis"}, {"27", "veintisiete"},
                {"28", "veintiocho"}, {"29", "veintinueve"}, {"30", "treinta", "trenta"},
                {"40", "cuarenta", "quaranta"}, {"50", "cincuenta", "cinquanta"}, {"60", "sesenta", "seixanta"},
                {"90", "noventa", "noranta"}, {"100", "cien", "cent"}};
        for (String[] g : grupos) {
            int valor = Integer.parseInt(g[0]);
            for (int i = 1; i < g.length; i++) NUMEROS.put(g[i], valor);
        }
    }

    /** «25», «veinticinco», «treinta y cinco», «trenta-cinc», «vint-i-cinc». -1 si no es un número. */
    static int numero(String texto) {
        String n = texto.trim().replaceAll("^(?:el|la|las|les|los|els) ", "");
        if (n.matches("\\d{1,4}")) return Integer.parseInt(n);
        n = n.replace("-i-", " ").replace('-', ' ').replace(" y ", " ").replace(" i ", " ");
        int total = 0;
        boolean alguno = false;
        for (String p : n.split(" ")) {
            if (p.isEmpty()) continue;
            Integer v = p.matches("\\d{1,3}") ? Integer.valueOf(p) : NUMEROS.get(p);
            if (v == null) return -1;
            total += v;
            alguno = true;
        }
        return alguno ? total : -1;
    }

    // ---------------------------------------------------------------- horas y duraciones

    private static final Pattern HORA = Pattern.compile(
            "^(?:a |per |para )?(?:las |la |les |l')?(\\d{1,2}|[a-z]+(?:-i-[a-z]+)?)(?:[:.h ](\\d{2}))?"
                    + "(?: (y media|i mitja|y cuarto|i quart|menos cuarto|menys quart|en punto|en punt|y (\\S+)|i (\\S+)))?"
                    + "(?: (de la manana|del mati|de la tarde|de la tarda|de la noche|de la nit|de la madrugada))?"
                    + "(?: (?:para|que|per a|per|de) (.+))?$");

    /** {hora, minuto, resto} o null. «7», «7:30», «las siete y media», «8 de la tarde», «les 7 i quart». */
    static Object[] hora(String texto) {
        Matcher m = HORA.matcher(texto.trim());
        if (!m.matches()) return null;
        int h = numero(m.group(1));
        if (h < 0 || h > 24) return null;
        int min = m.group(2) != null ? Integer.parseInt(m.group(2)) : 0;
        String ajuste = m.group(3);
        if (ajuste != null) {
            if (ajuste.endsWith("media") || ajuste.endsWith("mitja")) min = 30;
            else if (ajuste.equals("y cuarto") || ajuste.equals("i quart")) min = 15;
            else if (ajuste.startsWith("menos") || ajuste.startsWith("menys")) { min = 45; h = h == 0 ? 23 : h == 1 ? 12 : h - 1; }
            else if (m.group(4) != null || m.group(5) != null) {
                int extra = numero(m.group(4) != null ? m.group(4) : m.group(5));
                if (extra < 0 || extra > 59) return null;
                min = extra;
            }
        }
        String momento = m.group(6);
        if (momento != null && h < 12) {
            if (momento.contains("tard")) h += 12;
            else if (momento.contains("noche") || momento.contains("nit")) { if (h >= 7) h += 12; }
        } else if (momento != null && h == 12 && !momento.contains("tard") && !momento.contains("mana") && !momento.contains("mati")) {
            h = 0;  // las doce de la noche
        }
        if (h == 24) h = 0;
        if (min > 59) return null;
        return new Object[]{h, min, m.group(7) == null ? "" : m.group(7)};
    }

    /** {segundos, resto} o null. «10 minutos», «una hora y media», «media hora», «2 minuts i 30 segons». */
    static Object[] duracion(String texto) {
        String n = texto.trim();
        String resto = "";
        Matcher r = Pattern.compile("^(.+?) (?:para|de|que|per a|per|d')\\s?(.+)$").matcher(n);
        if (r.matches() && duracionSola(r.group(1)) > 0) {
            n = r.group(1);
            resto = r.group(2);
        }
        int s = duracionSola(n);
        return s > 0 ? new Object[]{s, resto} : null;
    }

    private static final Pattern TROZO = Pattern.compile(
            "^(?:y |i )?(.+?) (segundos?|segons?|minutos?|minuts?|horas?|hores?)( y media| i mitja)?(?: |$)");

    private static int duracionSola(String texto) {
        String n = texto.trim();
        if (n.matches("(?:una )?media hora|(?:una )?mitja hora")) return 1800;
        if (n.matches("(?:un )?cuarto de hora|(?:un )?quart d'hora")) return 900;
        int total = 0;
        while (!n.isEmpty()) {
            Matcher m = TROZO.matcher(n);
            if (!m.find()) return -1;
            int v = numero(m.group(1));
            if (v <= 0) return -1;
            String unidad = m.group(2);
            int por = unidad.startsWith("seg") ? 1 : unidad.startsWith("min") ? 60 : 3600;
            total += v * por + (m.group(3) != null ? por / 2 : 0);
            n = n.substring(m.end()).trim();
        }
        return total;
    }

    private static String duracionDicha(int s, boolean ca) {
        int h = s / 3600, m = (s % 3600) / 60, seg = s % 60;
        StringBuilder b = new StringBuilder();
        if (h > 0) b.append(h).append(h == 1 ? t(ca, " hora", " hora") : t(ca, " horas", " hores"));
        if (m > 0) b.append(b.length() > 0 ? t(ca, " y ", " i ") : "").append(m)
                .append(m == 1 ? t(ca, " minuto", " minut") : t(ca, " minutos", " minuts"));
        if (seg > 0) b.append(b.length() > 0 ? t(ca, " y ", " i ") : "").append(seg)
                .append(seg == 1 ? t(ca, " segundo", " segon") : t(ca, " segundos", " segons"));
        return b.toString();
    }

    static String horaDicha(int h, int m, boolean ca) {
        String hh = m == 0 ? String.valueOf(h) : String.format(Locale.ROOT, "%d:%02d", h, m);
        if (ca) return (h == 1 ? "a la " : "a les ") + hh;
        return (h == 1 ? "a la " : "a las ") + hh;
    }

    // ---------------------------------------------------------------- las órdenes

    private static Pattern p(String regex) { return Pattern.compile(regex); }

    private static final Pattern HORA_P = p("^(?:que hora es|que horas son|me dices la hora|dime la hora|la hora"
            + "|quina hora es|quina hora tenim|em dius l'hora|digues-me l'hora|digue'm l'hora|l'hora)$");
    private static final Pattern FECHA_P = p("^(?:que dia es hoy|que dia es|a que dia estamos|a que estamos(?: hoy)?"
            + "|que fecha es(?: hoy)?|quin dia es(?: avui)?|a quin dia som|a quants som(?: avui)?|quina data es(?: avui)?)$");
    private static final Pattern ALARMA_P = p("^(?:pon(?:me)?|crea(?:me)?|programa(?:me)?|activa|posa(?:'m)?|fes|"
            + "configura) (?:una |la )?(?:alarma|despertador) (?:a |para |per a |per |de )?(.+)$|"
            + "^(?:despiertame|despierta'm|desperta'm|despertame|levantame) (?:a |per a |per |para )?(.+)$");
    private static final Pattern TEMPORIZADOR_P = p("^(?:pon(?:me)?|crea(?:me)?|inicia|activa|posa(?:'m)?|engega|fes)"
            + " (?:un |el )?(?:temporizador|temporitzador|cronometro|cronometre|timer) (?:de |d')?(.+)$|"
            + "^(?:temporizador|temporitzador) (?:de |d')?(.+)$|"
            + "^(?:avisame|avisa'm|avisa-me) (?:en|dentro de|d'aqui|d'aqui a|en|dintre de) (.+)$");
    private static final Pattern LINTERNA_ON = p("^(?:enciende|encienda|prende|activa|pon|encen|engega|obre|abre)"
            + " (?:la |el )?(?:linterna|llanterna|flash|luz del movil|llum del mobil)$");
    private static final Pattern LINTERNA_OFF = p("^(?:apaga|desactiva|quita|treu|tanca|cierra)"
            + " (?:la |el )?(?:linterna|llanterna|flash|luz del movil|llum del mobil)$");
    private static final Pattern SUBIR = p("^(?:sube|subir|subeme|aumenta|puja|apuja|puja'm)(?: el| la)?"
            + " (?:volumen|volum|musica|veu|voz)(?: un poco| una mica| mas| mes)?$|^mas (?:alto|volumen)$|^mes (?:alt|volum)$");
    private static final Pattern BAJAR = p("^(?:baja|bajar|bajame|baixa|abaixa|abaixa'm|disminuye|redueix)(?: el| la)?"
            + " (?:volumen|volum|musica|veu|voz)(?: un poco| una mica| mas| mes)?$|^mas (?:bajo|flojo)$|^mes (?:baix|fluix)$");
    private static final Pattern SILENCIO = p("^(?:silencia|silencialo|pon(?:lo)? en silencio|posa(?:'l)? en silenci"
            + "|silencia'l|mute|modo silencio|mode silenci)(?: el movil| el mobil)?$");
    private static final Pattern PARAR = p("^(?:para|parar|calla|callate|calla't|silencio|stop|prou|ya|vale ya"
            + "|para ya|deja de hablar|ja esta|ja n'hi ha prou)$");
    private static final Pattern LLAMAR = p("^(?:llama|llamar|llamame a|telefonea|marca|truca|trucar|truca'm a|fes una"
            + " trucada|haz una llamada)(?: a la| al| a)? (?:la |el |en |na |l')?(.+)$");
    private static final Pattern WHATSAPP = p("^(?:manda|mandale|envia|enviale|envia-li|escribe|escribele|escriu|"
            + "escriu-li)(?: un| una)? (?:whatsapp|wasap|guasap|mensaje|missatge|mensaje de whatsapp|missatge de whatsapp)"
            + "(?: por whatsapp| per whatsapp)? (?:a la |a l'|al |a |para la |para |per a la |per a l'|per a )(.+?)(?: diciendo(?:le)?| que diga"
            + "| que digui| dient(?:-li)?| que posi| que ponga| con el texto| amb el text|:| que) (.+)$");
    private static final Pattern MUSICA_EN = p("^(?:pon(?:me)?|posa(?:'m)?|reproduce|reprodueix|toca|busca)"
            + " (.+?) (?:en|a|amb|con) (spotify|youtube music|youtube)$");
    private static final Pattern MUSICA = p("^(?:pon(?:me)?|posa(?:'m)?|reproduce|reprodueix|quiero escuchar|"
            + "vull escoltar|escuchar|escoltar) (?:musica|la musica|algo de musica|una mica de musica|cancion(?:es)?"
            + "|canco|cancons|la cancion|la canco|el disco|el disc|l'album|el album)(?: (?:de |del |d')?(.*))?$|"
            + "^(?:reproduce|reprodueix) (.+)$");
    private static final Pattern BUSCAR = p("^(?:busca(?:me)?|buscar|cerca(?:'m)?|googlea|consulta)"
            + "(?: en google| a google| en internet| a internet| en la web| a la web)? (.+)$");
    private static final Pattern WEB = p("^(?:abre|abreme|obre|obre'm|ves a|ve a|vete a|entra en|entra a|navega a)"
            + " (?:la web |la pagina |la pagina web |el sitio |la web de |el web )?([a-z0-9-]+(?:\\.[a-z0-9-]+)+(?:/\\S*)?)$");
    private static final Pattern ABRIR = p("^(?:abre(?:me)?|abrir|obre(?:'m)?|inicia|lanza|executa|ejecuta|arranca"
            + "|engega)(?: la app| l'app| la aplicacion| l'aplicacio| el| la)? (?:l')?(.+)$");

    /** Lo que el móvil puede hacer solo, o null si hay que preguntárselo a la IA. ahora: para probar. */
    static Resultado entender(String dicho, boolean ca, LocalDateTime ahora) {
        String n = Texto.normalizar(Texto.sinJarvis(dicho));
        n = n.replaceAll("^(?:por favor|si us plau|sisplau|porfa) ", "").replaceAll(" (?:por favor|si us plau|sisplau|porfa)$", "");
        if (n.isEmpty() || Texto.esParaElPc(n)) return null;
        Resultado charla = Charla.entender(En.activo ? sinCortesia(n) : n, dicho, ca, ahora);
        if (charla != null) return charla;
        if (En.activo) return entenderEn(n, dicho, ahora);
        Matcher m;
        if (PARAR.matcher(n).matches()) return new Resultado("", new Accion("parar", "", ""));
        if (HORA_P.matcher(n).matches()) {
            int h = ahora.getHour(), min = ahora.getMinute();
            String hh = min == 0 ? String.valueOf(h) : String.format(Locale.ROOT, "%d:%02d", h, min);
            return new Resultado(ca ? (h == 1 ? "És la " : "Són les ") + hh + "."
                    : (h == 1 ? "Es la " : "Son las ") + hh + ".", null);
        }
        if (FECHA_P.matcher(n).matches()) return new Resultado(fecha(ahora, ca), null);
        if ((m = ALARMA_P.matcher(n)).matches()) {
            Object[] h = hora(m.group(1) != null ? m.group(1) : m.group(2));
            if (h == null) return null;
            int hh = (int) h[0], mm = (int) h[1];
            String que = (String) h[2];
            return new Resultado(t(ca, "Alarma puesta ", "Alarma posada ") + horaDicha(hh, mm, ca) + ".",
                    new Accion("alarma", String.format(Locale.ROOT, "%02d:%02d", hh, mm), que));
        }
        if ((m = TEMPORIZADOR_P.matcher(n)).matches()) {
            String que = m.group(1) != null ? m.group(1) : m.group(2) != null ? m.group(2) : m.group(3);
            Object[] d = duracion(que);
            if (d == null) return null;
            int s = (int) d[0];
            return new Resultado(t(ca, "Temporizador de ", "Temporitzador de ") + duracionDicha(s, ca) + ".",
                    new Accion("temporizador", String.valueOf(s), (String) d[1]));
        }
        if (LINTERNA_ON.matcher(n).matches())
            return new Resultado(t(ca, "Linterna encendida.", "Llanterna encesa."), new Accion("linterna", "on", ""));
        if (LINTERNA_OFF.matcher(n).matches())
            return new Resultado(t(ca, "Linterna apagada.", "Llanterna apagada."), new Accion("linterna", "off", ""));
        if (SUBIR.matcher(n).matches()) return new Resultado(t(ca, "Subido.", "Apujat."), new Accion("volumen", "subir", ""));
        if (BAJAR.matcher(n).matches()) return new Resultado(t(ca, "Bajado.", "Abaixat."), new Accion("volumen", "bajar", ""));
        if (SILENCIO.matcher(n).matches())
            return new Resultado(t(ca, "En silencio.", "En silenci."), new Accion("volumen", "silencio", ""));
        if ((m = WHATSAPP.matcher(n)).matches()) {
            String mensaje = Texto.sinJarvis(original(dicho, m.group(2)));
            return new Resultado(t(ca, "Te preparo el WhatsApp para ", "Et preparo el WhatsApp per a ") + m.group(1) + ".",
                    new Accion("whatsapp", m.group(1), mensaje));
        }
        if ((m = LLAMAR.matcher(n)).matches())
            return new Resultado(t(ca, "Llamo a ", "Truco a ") + m.group(1) + ".", new Accion("llamar", m.group(1), ""));
        if ((m = MUSICA_EN.matcher(n)).matches())
            return new Resultado(t(ca, "Pongo ", "Poso ") + m.group(1) + t(ca, " en ", " a ") + nombreApp(m.group(2)) + ".",
                    new Accion("musica", m.group(1), m.group(2)));
        if ((m = MUSICA.matcher(n)).matches()) {
            String que = (m.group(1) != null ? m.group(1) : m.group(2) != null ? m.group(2) : "").trim();
            return new Resultado(que.isEmpty() ? t(ca, "Pongo música.", "Poso música.")
                    : t(ca, "Pongo ", "Poso ") + que + ".", new Accion("musica", que, ""));
        }
        if ((m = BUSCAR.matcher(n)).matches())
            return new Resultado(t(ca, "Lo busco.", "Ho busco."), new Accion("buscar", original(dicho, m.group(1)), ""));
        if ((m = WEB.matcher(n)).matches())
            return new Resultado(t(ca, "Abro ", "Obro ") + m.group(1) + ".", new Accion("web", m.group(1), ""));
        if ((m = ABRIR.matcher(n)).matches()) {
            String app = m.group(1).trim();
            if (app.split(" ").length > 4) return null;  // una frase larga: mejor que lo entienda la IA
            return new Resultado(t(ca, "Abro ", "Obro ") + app + ".", new Accion("abrir", app, ""));
        }
        return null;
    }

    // ---------------------------------------------------------------- en inglés

    private static final Map<String, Integer> NUMEROS_EN = new HashMap<>();

    static {
        String[] palabras = {"zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
                "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"};
        for (int i = 0; i < palabras.length; i++) NUMEROS_EN.put(palabras[i], i);
        NUMEROS_EN.put("a", 1);
        NUMEROS_EN.put("an", 1);
        NUMEROS_EN.put("thirty", 30);
        NUMEROS_EN.put("forty", 40);
        NUMEROS_EN.put("fifty", 50);
        NUMEROS_EN.put("sixty", 60);
        NUMEROS_EN.put("ninety", 90);
    }

    /** «25», «twenty five», «twenty-five», «an». -1 si no es un número. */
    static int numeroEn(String texto) {
        String n = texto.trim().replace('-', ' ');
        if (n.matches("\\d{1,4}")) return Integer.parseInt(n);
        int total = 0;
        boolean alguno = false;
        for (String p : n.split(" ")) {
            if (p.isEmpty() || p.equals("and")) continue;
            Integer v = p.matches("\\d{1,3}") ? Integer.valueOf(p) : NUMEROS_EN.get(p);
            if (v == null) return -1;
            total += v;
            alguno = true;
        }
        return alguno ? total : -1;
    }

    private static final String NO_MINUTOS = "(?!(?:a\\.?m|p\\.?m|in|at|to|for|that|tonight)\\b)";
    private static final Pattern HORA_EN = Pattern.compile(
            "^(?:at |for )?(?:(half past|quarter past|quarter to) )?(\\d{1,2}|[a-z]+)"
                    + "(?:[:.](\\d{2})| (o'?clock)| " + NO_MINUTOS + "([a-z]+(?:[ -][a-z]+)?|\\d{2}))?"
                    + "(?: ?(a\\.?m\\.?|p\\.?m\\.?|in the morning|in the afternoon|in the evening|at night|tonight))?"
                    + "(?: (?:to|for|that) (.+))?$");

    /** {hora, minuto, resto} o null. «7», «7:30 am», «seven thirty pm», «half past six», «8 in the evening». */
    static Object[] horaEn(String texto) {
        Matcher m = HORA_EN.matcher(texto.trim());
        if (!m.matches()) return null;
        int h = numeroEn(m.group(2));
        if (h < 0 || h > 24) return null;
        int min = 0;
        if (m.group(3) != null) min = Integer.parseInt(m.group(3));
        else if (m.group(5) != null) min = numeroEn(m.group(5));
        if (min < 0 || min > 59) return null;
        String antes = m.group(1);
        if (antes != null) {
            if (antes.equals("half past")) min = 30;
            else if (antes.equals("quarter past")) min = 15;
            else { min = 45; h = h == 0 ? 23 : h == 1 ? 12 : h - 1; }
        }
        String momento = m.group(6);
        if (momento != null && h < 12) {
            if (momento.startsWith("p") || momento.contains("afternoon") || momento.contains("evening")) h += 12;
            else if ((momento.contains("night") || momento.equals("tonight")) && h >= 6) h += 12;
        } else if (momento != null && h == 12 && (momento.startsWith("a") || momento.equals("tonight"))) h = 0;
        if (h == 24) h = 0;
        return new Object[]{h, min, m.group(7) == null ? "" : m.group(7)};
    }

    private static final Pattern TROZO_EN = Pattern.compile(
            "^(?:and )?(.+?) (seconds?|secs?|minutes?|mins?|hours?|hrs?)( and a half)?(?: |$)");

    private static int duracionSolaEn(String texto) {
        String n = texto.trim();
        if (n.matches("half an hour|half hour|a half hour")) return 1800;
        if (n.matches("(?:a )?quarter of an hour|(?:a )?quarter hour")) return 900;
        int total = 0;
        while (!n.isEmpty()) {
            Matcher m = TROZO_EN.matcher(n);
            if (!m.find()) return -1;
            int v = numeroEn(m.group(1));
            if (v <= 0) return -1;
            String unidad = m.group(2);
            int por = unidad.startsWith("s") ? 1 : unidad.startsWith("m") ? 60 : 3600;
            total += v * por + (m.group(3) != null ? por / 2 : 0);
            n = n.substring(m.end()).trim();
        }
        return total;
    }

    /** {segundos, resto} o null. «10 minutes», «an hour and a half», «half an hour to take out the pizza». */
    static Object[] duracionEn(String texto) {
        String n = texto.trim();
        String resto = "";
        Matcher r = Pattern.compile("^(.+?) (?:to|for|that|about) (.+)$").matcher(n);
        if (r.matches() && duracionSolaEn(r.group(1)) > 0) {
            n = r.group(1);
            resto = r.group(2);
        }
        int s = duracionSolaEn(n);
        return s > 0 ? new Object[]{s, resto} : null;
    }

    private static String duracionDichaEn(int s) {
        int h = s / 3600, m = (s % 3600) / 60, seg = s % 60;
        StringBuilder b = new StringBuilder();
        if (h > 0) b.append(h).append(h == 1 ? " hour" : " hours");
        if (m > 0) b.append(b.length() > 0 ? " and " : "").append(m).append(m == 1 ? " minute" : " minutes");
        if (seg > 0) b.append(b.length() > 0 ? " and " : "").append(seg).append(seg == 1 ? " second" : " seconds");
        return b.toString();
    }

    static String horaDichaEn(int h, int m) {
        int h12 = h % 12 == 0 ? 12 : h % 12;
        return (m == 0 ? String.valueOf(h12) : String.format(Locale.ROOT, "%d:%02d", h12, m)) + (h < 12 ? " am" : " pm");
    }

    private static final Pattern HORA_EN_P = p("^(?:what time is it|what's the time|whats the time|what is the time"
            + "|tell me the time|the time|time)(?: now| please)?$");
    private static final Pattern FECHA_EN_P = p("^(?:what day is it|what's the date|whats the date|what is the date"
            + "|what's today's date|what is today's date|what day is today|what's today|whats today)(?: today)?$");
    private static final Pattern ALARMA_EN_P = p("^(?:set|create|make|put)(?: me)? (?:an |a |the )?alarm (?:for |at )?(.+)$"
            + "|^(?:wake me up|wake me) (?:at )?(.+)$|^alarm (?:for |at )?(.+)$");
    private static final Pattern TEMPORIZADOR_EN_P = p("^(?:set|start|put on|make)(?: me)? (?:a |an |the )?(?:timer|countdown)"
            + " (?:for |of )?(.+)$|^(?:set|start)(?: me)? (?:a |an )?(.+?) timer$|^timer (?:for )?(.+)$"
            + "|^(?:remind me|let me know|tell me|alert me) in (.+)$");
    private static final Pattern LINTERNA_ON_EN = p("^(?:(?:turn|switch) on (?:the )?(?:flashlight|torch|flash|light)"
            + "|(?:turn|switch) (?:the )?(?:flashlight|torch|flash) on|(?:flashlight|torch) on|enable (?:the )?(?:flashlight|torch))$");
    private static final Pattern LINTERNA_OFF_EN = p("^(?:(?:turn|switch) off (?:the )?(?:flashlight|torch|flash|light)"
            + "|(?:turn|switch) (?:the )?(?:flashlight|torch|flash) off|(?:flashlight|torch) off|disable (?:the )?(?:flashlight|torch))$");
    private static final Pattern SUBIR_EN = p("^(?:turn (?:it|the volume|the music) up|turn up (?:the )?(?:volume|music)"
            + "|volume up|louder|raise (?:the )?volume|increase (?:the )?volume)(?: a bit| a little)?$");
    private static final Pattern BAJAR_EN = p("^(?:turn (?:it|the volume|the music) down|turn down (?:the )?(?:volume|music)"
            + "|volume down|quieter|lower (?:the )?volume|decrease (?:the )?volume)(?: a bit| a little)?$");
    private static final Pattern SILENCIO_EN = p("^(?:mute(?: the phone)?|silent mode|put (?:the phone |it )?on silent"
            + "|silence (?:the )?phone)$");
    private static final Pattern PARAR_EN = p("^(?:stop|shut up|be quiet|quiet|enough|that's enough|thats enough"
            + "|stop talking|hold on)$");
    private static final Pattern LLAMAR_EN = p("^(?:call|phone|ring|dial)(?: up)? (.+)$");
    private static final Pattern WHATSAPP_EN = p("^(?:send(?: an?)? (?:whatsapp message|whatsapp|text message|message|text)"
            + "|text|message|whatsapp)(?: to)? (.+?)(?: saying| that says| that) (.+)$"
            + "|^send (.+?) an? (?:whatsapp message|whatsapp|text message|message|text)(?: saying| that says| that) (.+)$");
    private static final Pattern MUSICA_EN_APP = p("^(?:play|put on) (.+?) on (spotify|youtube music|youtube)$");
    private static final Pattern MUSICA_EN_P = p("^(?:play|put on)(?: me)? (?:some )?(?:music|songs?)(?: (?:by |from )?(.*))?$"
            + "|^(?:play|put on) (.+)$");
    private static final Pattern BUSCAR_EN = p("^(?:search(?: for)?|google|look up|search the web for|search google for)"
            + "(?: on google| on the internet| online)? (.+)$");
    private static final Pattern WEB_EN = p("^(?:open|go to|visit|navigate to)(?: the website| the site| the page)?"
            + " ([a-z0-9-]+(?:\\.[a-z0-9-]+)+(?:/\\S*)?)$");
    private static final Pattern ABRIR_EN = p("^(?:open|launch|start|run)(?: up)?(?: the)? (.+?)(?: app)?$");

    private static final String[] DIAS_EN = {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"};
    private static final String[] MESES_EN = {"January", "February", "March", "April", "May", "June", "July", "August",
            "September", "October", "November", "December"};

    static String ordinalEn(int n) {
        String suf = (n % 100 >= 11 && n % 100 <= 13) ? "th" : n % 10 == 1 ? "st" : n % 10 == 2 ? "nd" : n % 10 == 3 ? "rd" : "th";
        return n + suf;
    }

    private static String sinCortesia(String n) {
        return n.replaceAll("^(?:please|can you|could you|would you|will you)(?: please)? ", "").replaceAll(" please$", "");
    }

    private static Resultado entenderEn(String n, String dicho, LocalDateTime ahora) {
        n = sinCortesia(n);
        Matcher m;
        if (PARAR_EN.matcher(n).matches()) return new Resultado("", new Accion("parar", "", ""));
        if (HORA_EN_P.matcher(n).matches())
            return new Resultado("It's " + horaDichaEn(ahora.getHour(), ahora.getMinute()) + ".", null);
        if (FECHA_EN_P.matcher(n).matches()) {
            return new Resultado("Today is " + DIAS_EN[ahora.getDayOfWeek().getValue() - 1] + ", "
                    + MESES_EN[ahora.getMonthValue() - 1] + " " + ordinalEn(ahora.getDayOfMonth()) + ".", null);
        }
        if ((m = ALARMA_EN_P.matcher(n)).matches()) {
            Object[] h = horaEn(m.group(1) != null ? m.group(1) : m.group(2) != null ? m.group(2) : m.group(3));
            if (h == null) return null;
            int hh = (int) h[0], mm = (int) h[1];
            return new Resultado("Alarm set for " + horaDichaEn(hh, mm) + ".",
                    new Accion("alarma", String.format(Locale.ROOT, "%02d:%02d", hh, mm), (String) h[2]));
        }
        if ((m = TEMPORIZADOR_EN_P.matcher(n)).matches()) {
            String que = m.group(1) != null ? m.group(1) : m.group(2) != null ? m.group(2) : m.group(3) != null ? m.group(3) : m.group(4);
            Object[] d = duracionEn(que);
            if (d == null) return null;
            int s = (int) d[0];
            return new Resultado("Timer set for " + duracionDichaEn(s) + ".",
                    new Accion("temporizador", String.valueOf(s), (String) d[1]));
        }
        if (LINTERNA_ON_EN.matcher(n).matches()) return new Resultado("Flashlight on.", new Accion("linterna", "on", ""));
        if (LINTERNA_OFF_EN.matcher(n).matches()) return new Resultado("Flashlight off.", new Accion("linterna", "off", ""));
        if (SUBIR_EN.matcher(n).matches()) return new Resultado("Turned it up.", new Accion("volumen", "subir", ""));
        if (BAJAR_EN.matcher(n).matches()) return new Resultado("Turned it down.", new Accion("volumen", "bajar", ""));
        if (SILENCIO_EN.matcher(n).matches()) return new Resultado("Silent mode on.", new Accion("volumen", "silencio", ""));
        if ((m = WHATSAPP_EN.matcher(n)).matches()) {
            String quien = m.group(1) != null ? m.group(1) : m.group(3);
            String mensaje = Texto.sinJarvis(original(dicho, m.group(2) != null ? m.group(2) : m.group(4)));
            return new Resultado("I'll get the WhatsApp ready for " + quien + ".", new Accion("whatsapp", quien, mensaje));
        }
        if ((m = LLAMAR_EN.matcher(n)).matches()) return new Resultado("Calling " + m.group(1) + ".", new Accion("llamar", m.group(1), ""));
        if ((m = MUSICA_EN_APP.matcher(n)).matches())
            return new Resultado("Playing " + m.group(1) + " on " + nombreApp(m.group(2)) + ".", new Accion("musica", m.group(1), m.group(2)));
        if ((m = MUSICA_EN_P.matcher(n)).matches()) {
            String que = (m.group(1) != null ? m.group(1) : m.group(2) != null ? m.group(2) : "").trim();
            return new Resultado(que.isEmpty() ? "Playing music." : "Playing " + que + ".", new Accion("musica", que, ""));
        }
        if ((m = BUSCAR_EN.matcher(n)).matches())
            return new Resultado("Searching for it.", new Accion("buscar", original(dicho, m.group(1)), ""));
        if ((m = WEB_EN.matcher(n)).matches()) return new Resultado("Opening " + m.group(1) + ".", new Accion("web", m.group(1), ""));
        if ((m = ABRIR_EN.matcher(n)).matches()) {
            String app = m.group(1).trim();
            if (app.split(" ").length > 4) return null;
            return new Resultado("Opening " + app + ".", new Accion("abrir", app, ""));
        }
        return null;
    }

    private static String nombreApp(String app) {
        switch (app) {
            case "spotify": return "Spotify";
            case "youtube music": return "YouTube Music";
            default: return "YouTube";
        }
    }

    /** El trozo tal y como lo dijo (con mayúsculas y acentos), si se encuentra; si no, el normalizado. */
    static String original(String dicho, String normalizado) {
        String limpio = Texto.sinJarvis(dicho).trim();
        String[] palabras = limpio.split("\\s+");
        for (int i = 0; i < palabras.length; i++) {
            StringBuilder b = new StringBuilder();
            for (int j = i; j < palabras.length; j++) {
                if (b.length() > 0) b.append(' ');
                b.append(palabras[j]);
                String trozo = b.toString();
                if (Texto.normalizar(trozo).equals(normalizado)) return trozo.replaceAll("[.!?¿¡]+$", "");
                trozo = trozo.replaceFirst("^[lLdD]['’]", "");  // «a l'Anna»: Anna
                if (Texto.normalizar(trozo).equals(normalizado)) return trozo.replaceAll("[.!?¿¡]+$", "");
            }
        }
        return normalizado;
    }

    private static final String[] DIAS_ES = {"lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"};
    private static final String[] DIAS_CA = {"dilluns", "dimarts", "dimecres", "dijous", "divendres", "dissabte", "diumenge"};
    private static final String[] MESES_ES = {"enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
            "septiembre", "octubre", "noviembre", "diciembre"};
    private static final String[] MESES_CA = {"de gener", "de febrer", "de març", "d'abril", "de maig", "de juny",
            "de juliol", "d'agost", "de setembre", "d'octubre", "de novembre", "de desembre"};

    static String fecha(LocalDateTime d, boolean ca) {
        int dia = d.getDayOfWeek().getValue() - 1, mes = d.getMonthValue() - 1;
        if (ca) return "Avui és " + DIAS_CA[dia] + ", " + d.getDayOfMonth() + " " + MESES_CA[mes] + ".";
        return "Hoy es " + DIAS_ES[dia] + ", " + d.getDayOfMonth() + " de " + MESES_ES[mes] + ".";
    }
}
