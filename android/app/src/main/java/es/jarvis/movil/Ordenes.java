package es.jarvis.movil;

import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Lo que el móvil hace solo, al momento y sin gastar IA: la hora, alarmas, temporizadores, la linterna, el volumen,
 * llamar, WhatsApp, música, buscar y abrir apps. En castellano y en catalán.
 * Sin nada de Android: así se puede probar en cualquier ordenador.
 */
final class Ordenes {
    private Ordenes() {}

    /** Algo que hacer en el móvil. tipo: hora, alarma, temporizador, linterna, volumen, llamar, whatsapp, musica,
     *  buscar, abrir, web, parar. */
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
            else if (ajuste.startsWith("menos") || ajuste.startsWith("menys")) { min = 45; h = h == 0 ? 23 : h - 1; }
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
            + " trucada|haz una llamada)(?: a la| a l'| al| a)? (?:la |el |en |na )?(.+)$");
    private static final Pattern WHATSAPP = p("^(?:manda|mandale|envia|enviale|envia-li|escribe|escribele|escriu|"
            + "escriu-li)(?: un| una)? (?:whatsapp|wasap|guasap|mensaje|missatge|mensaje de whatsapp|missatge de whatsapp)"
            + "(?: por whatsapp| per whatsapp)? (?:a |al |a la |a l'|para |per a )(.+?)(?: diciendo(?:le)?| que diga"
            + "| que digui| dient(?:-li)?| que posi| que ponga| con el texto| amb el text|:| que) (.+)$");
    private static final Pattern MUSICA_EN = p("^(?:pon(?:me)?|posa(?:'m)?|reproduce|reprodueix|toca|busca)"
            + " (.+?) (?:en|a|amb|con) (spotify|youtube music|youtube)$");
    private static final Pattern MUSICA = p("^(?:pon(?:me)?|posa(?:'m)?|reproduce|reprodueix|quiero escuchar|"
            + "vull escoltar|escuchar|escoltar) (?:musica|la musica|algo de musica|una mica de musica|cancion(?:es)?"
            + "|canco|cancons|la cancion|la canco|el disco|el disc|l'album|el album)(?: de| d'| del)? ?(.*)$|"
            + "^(?:reproduce|reprodueix) (.+)$");
    private static final Pattern BUSCAR = p("^(?:busca(?:me)?|buscar|cerca(?:'m)?|googlea|consulta)"
            + "(?: en google| a google| en internet| a internet| en la web| a la web)? (.+)$");
    private static final Pattern WEB = p("^(?:abre|abreme|obre|obre'm|ves a|ve a|vete a|entra en|entra a|navega a)"
            + " (?:la web |la pagina |la pagina web |el sitio |la web de |el web )?([a-z0-9-]+(?:\\.[a-z0-9-]+)+(?:/\\S*)?)$");
    private static final Pattern ABRIR = p("^(?:abre(?:me)?|abrir|obre(?:'m)?|inicia|lanza|executa|ejecuta|arranca"
            + "|engega)(?: la app| l'app| la aplicacion| l'aplicacio| el| la| l'|la)? ?(.+)$");

    /** Lo que el móvil puede hacer solo, o null si hay que preguntárselo a la IA. ahora: para probar. */
    static Resultado entender(String dicho, boolean ca, LocalDateTime ahora) {
        String n = Texto.normalizar(Texto.sinJarvis(dicho));
        n = n.replaceAll("^(?:por favor|si us plau|sisplau|porfa) ", "").replaceAll(" (?:por favor|si us plau|sisplau|porfa)$", "");
        if (n.isEmpty() || Texto.esParaElPc(n)) return null;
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
            String que = (m.group(1) != null ? m.group(1) : m.group(2)).trim();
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
                if (Texto.normalizar(b.toString()).equals(normalizado)) return b.toString().replaceAll("[.!?¿¡]+$", "");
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
