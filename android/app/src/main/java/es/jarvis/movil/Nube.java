package es.jarvis.movil;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;

/**
 * Una IA gratis con tu clave (Groq o Gemini), para cuando no hay PC (o fuera de casa). Las dos hablan como la API
 * de OpenAI. Contesta en JSON: lo que dice y, si hace falta, una acción del móvil.
 */
final class Nube {
    static final String GROQ = "groq", GEMINI = "gemini";

    final String motor, clave;
    String modelo;
    private final List<JSONObject> historia = new ArrayList<>();
    private long ultimoUso = 0;

    Nube(String motor, String clave, String modelo) {
        this.motor = motor;
        this.clave = clave == null ? "" : clave.trim();
        this.modelo = modelo == null ? "" : modelo;
    }

    String nombre() { return GEMINI.equals(motor) ? "Gemini" : "Groq"; }

    private String base() {
        return GEMINI.equals(motor) ? "https://generativelanguage.googleapis.com/v1beta/openai/"
                : "https://api.groq.com/openai/v1/";
    }

    static class Fallo extends IOException {
        Fallo(String texto) { super(texto); }
    }

    private String pedir(String ruta, JSONObject cuerpo) throws IOException {
        HttpURLConnection con = (HttpURLConnection) new URL(base() + ruta).openConnection();
        con.setConnectTimeout(8000);
        con.setReadTimeout(60000);
        con.setRequestProperty("Authorization", "Bearer " + clave);
        con.setRequestProperty("Content-Type", "application/json");
        try {
            if (cuerpo != null) {
                con.setRequestMethod("POST");
                con.setDoOutput(true);
                try (OutputStream o = con.getOutputStream()) {
                    o.write(cuerpo.toString().getBytes(StandardCharsets.UTF_8));
                }
            }
            int codigo = con.getResponseCode();
            if (codigo >= 400) {
                InputStream e = con.getErrorStream();
                String detalle = e == null ? "" : Enlace.leer(e);
                if (codigo == 401 || codigo == 403 || (codigo == 400 && detalle.contains("API key")))
                    throw new Fallo("La clave de " + nombre() + " no vale. Revísala en Ajustes.");
                if (codigo == 429) throw new Fallo("Se ha acabado el uso gratis de " + nombre() + " por ahora. Prueba en un rato.");
                if (codigo == 404 || detalle.contains("model")) throw new ModeloMalo();
                throw new Fallo(nombre() + " ha dado un error (" + codigo + ").");
            }
            return Enlace.leer(con.getInputStream());
        } catch (Fallo e) {
            throw e;
        } catch (IOException e) {
            throw new Fallo("No llego a " + nombre() + ". ¿Tienes internet?");
        } finally {
            con.disconnect();
        }
    }

    private static final class ModeloMalo extends Fallo {
        ModeloMalo() { super("modelo"); }
    }

    /** Uno rápido y bueno, como en el PC (cerebros.modelo_recomendado). */
    String elegirModelo() throws Exception {
        JSONArray datos = new JSONObject(pedir("models", null)).getJSONArray("data");
        List<String> ids = new ArrayList<>();
        String[] descartar = {"embed", "audio", "realtime", "tts", "transcribe", "whisper", "image", "imagen", "veo",
                "live", "guard", "orpheus", "playai", "compound", "safeguard", "moderation", "search"};
        fuera:
        for (int i = 0; i < datos.length(); i++) {
            String id = datos.getJSONObject(i).getString("id").replaceFirst("^models/", "");
            for (String d : descartar) if (id.toLowerCase(Locale.ROOT).contains(d)) continue fuera;
            if (GEMINI.equals(motor) && !id.contains("gemini")) continue;
            ids.add(id);
        }
        Collections.sort(ids, Collections.reverseOrder());
        List<String> estables = new ArrayList<>();
        for (String id : ids) if (!id.contains("preview") && !id.contains("exp") && !id.contains("lite")) estables.add(id);
        if (estables.isEmpty()) estables = ids;
        String[] preferidos = GEMINI.equals(motor) ? new String[]{"flash"}
                : new String[]{"gpt-oss-120b", "kimi-k2", "llama-4-maverick", "llama-3.3-70b", "qwen3"};
        for (String p : preferidos) for (String id : estables) if (id.contains(p)) return id;
        if (estables.isEmpty()) throw new Fallo(nombre() + " no tiene modelos disponibles.");
        return estables.get(0);
    }

    static String instrucciones(boolean ca, String tratamiento) {
        String ahora = LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm, EEEE", En.activo ? Locale.UK : new Locale("es", "ES")));
        String texto = "Eres JARVIS, el asistente de voz del móvil Android del usuario. Fecha y hora del móvil: " + ahora + ".\n"
                + "Responde SIEMPRE con un objeto JSON: {\"respuesta\": lo que dirás en voz alta, \"accion\": null o "
                + "{\"tipo\": ..., \"valor\": ...}}.\n"
                + "Tipos de acción: abrir_app (nombre de la app), abrir_web (URL completa), buscar (texto), "
                + "alarma (\"HH:MM|para qué\"), temporizador (segundos), llamar (nombre del contacto o número), "
                + "whatsapp (\"nombre|mensaje\"), musica (qué poner, o \"qué|spotify\"), linterna (on u off).\n"
                + "Normas para \"respuesta\": muy breve (una o dos frases), sin markdown, listas, emojis ni URLs; en el "
                + "idioma del usuario (" + (ca ? "ahora habla en catalán: contesta en catalán"
                        : En.activo ? "habla inglés: contesta SIEMPRE en inglés, natural, de mayordomo británico"
                        : "normalmente castellano; si habla en catalán, en catalán")
                + "). Si haces una acción, confírmalo corto. No inventes datos de actualidad: si no lo sabes, ofrece "
                + "buscarlo con la acción buscar. El reconocimiento de voz se equivoca: interpreta lo que quiso decir.";
        if (tratamiento != null && !tratamiento.trim().isEmpty())
            texto += "\nLlámale «" + (En.activo && tratamiento.trim().equalsIgnoreCase("señor") ? "sir" : tratamiento.trim()) + "» de vez en cuando (no en cada frase), con el tono de Jarvis: "
                    + "educado, tranquilo y con un humor seco.";
        return texto;
    }

    /** {respuesta, accion (JSONObject o null)}. */
    Object[] preguntar(String orden, boolean ca, String tratamiento) throws Exception {
        if (clave.isEmpty()) throw new Fallo("Falta la clave de " + nombre() + ". Ponla en Ajustes.");
        if (System.currentTimeMillis() - ultimoUso > 10 * 60_000) historia.clear();  // otro rato, otra conversación
        ultimoUso = System.currentTimeMillis();
        if (modelo.isEmpty()) modelo = elegirModelo();
        JSONArray mensajes = new JSONArray().put(new JSONObject().put("role", "system").put("content", instrucciones(ca, tratamiento)));
        for (JSONObject m : historia) mensajes.put(m);
        JSONObject pregunta = new JSONObject().put("role", "user").put("content", orden);
        mensajes.put(pregunta);
        String texto;
        try {
            texto = llamar(mensajes);
        } catch (ModeloMalo e) {  // el modelo ya no existe: se elige otro
            modelo = elegirModelo();
            texto = llamar(mensajes);
        }
        historia.add(pregunta);
        historia.add(new JSONObject().put("role", "assistant").put("content", texto));
        while (historia.size() > 12) historia.remove(0);
        return leerRespuesta(texto);
    }

    private String llamar(JSONArray mensajes) throws Exception {
        JSONObject cuerpo = new JSONObject().put("model", modelo).put("messages", mensajes).put("temperature", 0.4);
        JSONObject r = new JSONObject(pedir("chat/completions", cuerpo));
        return r.getJSONArray("choices").getJSONObject(0).getJSONObject("message").optString("content", "");
    }

    /** El JSON que devuelve la IA (aunque venga con ```json o con texto alrededor). */
    static Object[] leerRespuesta(String texto) {
        String t = texto == null ? "" : texto.trim();
        int a = t.indexOf('{'), b = t.lastIndexOf('}');
        if (a >= 0 && b > a) {
            try {
                JSONObject j = new JSONObject(t.substring(a, b + 1));
                Object accion = j.opt("accion");
                return new Object[]{j.optString("respuesta", "").trim(), accion instanceof JSONObject ? accion : null};
            } catch (Exception ignorado) {
                // no era JSON: se dice tal cual
            }
        }
        return new Object[]{t.replaceAll("[*#`_]+", "").trim(), null};
    }
}
