package es.jarvis.movil;

import java.text.Normalizer;
import java.util.Locale;
import java.util.regex.Pattern;

/** Comparar lo que dices sin mayúsculas, acentos ni signos, y saber si hablas en catalán. */
final class Texto {
    private Texto() {}

    private static final Pattern MARCAS = Pattern.compile("\\p{M}+");
    private static final Pattern SIGNOS = Pattern.compile("[¿?¡!,;:\"«»()\\[\\]…]+");
    private static final Pattern ESPACIOS = Pattern.compile("\\s+");

    static String normalizar(String texto) {
        if (texto == null) return "";
        String n = texto.toLowerCase(Locale.ROOT).replace('’', '\'').replace('´', '\'').replace("l·l", "ll")
                .replace("l.l", "ll");
        n = MARCAS.matcher(Normalizer.normalize(n, Normalizer.Form.NFD)).replaceAll("");
        n = SIGNOS.matcher(n).replaceAll(" ");
        n = ESPACIOS.matcher(n).replaceAll(" ").trim();
        while (n.endsWith(".")) n = n.substring(0, n.length() - 1).trim();
        return n;
    }

    private static final Pattern JARVIS = Pattern.compile(
            "^\\s*(?:hey |oye |ei |eh )?(?:jarvis|yarvis|harvis|jarbis)\\b[\\s,.:;!¡]*", Pattern.CASE_INSENSITIVE);

    /** Quita «Jarvis» del principio («Jarvis, pon una alarma…»). */
    static String sinJarvis(String texto) {
        return JARVIS.matcher(texto == null ? "" : texto).replaceFirst("").trim();
    }

    private static final String[] CATALAN = {"quina", "quin", "avui", "dema", "si us plau", "sisplau", "posa", "posa'm",
            "obre", "truca", "puja", "abaixa", "llanterna", "encen", "aixo", "tinc", "vull", "fes", "digues", "digue'm",
            "els", "amb", "perque", "com estas", "bon dia", "gracies", "aquest", "aquesta", "molt", "pots", "ets",
            "som", "hores", "minuts", "segons", "desperta'm", "avisa'm", "cerca", "busca'm", "missatge", "dient",
            "l'hora", "d'aqui", "cancons", "canco", "musica de", "temporitzador", "volum", "l'ordinador", "ordinador",
            "nit", "tarda", "mati", "una mica", "mes", "res", "gens", "doncs", "pero", "on", "qui es", "que es"};
    private static final String[] CASTELLANO = {"que", "hoy", "manana", "por favor", "pon", "ponme", "abre", "llama",
            "sube", "baja", "linterna", "enciende", "esto", "tengo", "quiero", "haz", "dime", "los", "las", "con",
            "porque", "como estas", "buenos dias", "gracias", "este", "esta", "mucho", "puedes", "eres", "somos",
            "horas", "minutos", "segundos", "despiertame", "avisame", "buscame", "mensaje", "diciendo", "canciones",
            "cancion", "temporizador", "volumen", "ordenador", "noche", "tarde", "un poco", "mas", "nada", "pues",
            "donde", "quien", "el", "y"};

    /** ¿Lo ha dicho en catalán? (por las palabras que usa). */
    static boolean esCatalan(String texto) {
        String n = " " + normalizar(texto) + " ";
        int ca = 0, es = 0;
        for (String p : CATALAN) if (n.contains(" " + p + " ")) ca++;
        for (String p : CASTELLANO) if (n.contains(" " + p + " ")) es++;
        if (n.contains("l'") || n.contains("d'") || n.contains("'m ") || n.contains("'ns ")) ca++;
        return ca > es;
    }

    /** «…en el PC», «…a l'ordinador»: es para el ordenador, no para el móvil. */
    static boolean esParaElPc(String texto) {
        String n = " " + normalizar(texto) + " ";
        for (String p : new String[]{" en el pc ", " en mi pc ", " del pc ", " al pc ", " el pc ", " en el ordenador ",
                " del ordenador ", " al ordenador ", " en el portatil ", " a l'ordinador ", " de l'ordinador ",
                " al meu pc ", " a l'ordinador ", " l'ordinador ", " el meu pc ", " en la tele del pc ",
                " on the pc ", " on my pc ", " on the computer ", " on my computer ", " on the laptop ", " on my laptop "}) {
            if (n.contains(p)) return true;
        }
        return false;
    }
}
