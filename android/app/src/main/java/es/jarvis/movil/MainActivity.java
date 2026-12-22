package es.jarvis.movil;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.net.HttpURLConnection;
import java.net.URL;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class MainActivity extends Activity {
    static final String ESCUCHAR = "es.jarvis.movil.ESCUCHAR";
    private static final int PERMISO_MICRO = 1, PERMISO_CONTACTOS = 2;

    private Datos datos;
    private Acciones acciones;
    private Orbe orbe;
    private TextView estadoTexto, ayuda, aviso;
    private LinearLayout chat;
    private ScrollView desliza;
    private EditText escribir;
    private SpeechRecognizer oido;
    private TextToSpeech voz;
    private boolean vozLista = false, escuchando = false, pensando = false;
    private final Handler principal = new Handler(Looper.getMainLooper());
    private final ExecutorService trabajo = Executors.newSingleThreadExecutor();
    private Nube nubeGroq, nubeGemini;
    private Ordenes.Resultado pendiente;  // espera al permiso de contactos
    private boolean pendienteCa;
    private String hablando = "";  // la frase que suena ahora (las de antes avisan tarde de que se han cortado)
    private int estado = Orbe.ESPERANDO;

    @Override
    protected void onCreate(Bundle guardado) {
        super.onCreate(guardado);
        datos = new Datos(this);
        En.activo = datos.idioma().equals("en");
        acciones = new Acciones(this);
        montar();
        voz = new TextToSpeech(this, estado -> {
            vozLista = estado == TextToSpeech.SUCCESS;
            if (vozLista) voz.setOnUtteranceProgressListener(new AlHablar());
        });
        if (!datos.hayPc() && !datos.hayNube()) {
            mensaje(false, "Hola. Ya puedo poner alarmas, temporizadores, llamar, abrir apps, poner música o encender "
                    + "la linterna. Para todo lo demás, conéctame a tu PC (en el PC: Ajustes, «Jarvis en el móvil») "
                    + "o pon una clave gratis de Groq o Gemini. Toca ⚙ arriba.");
        }
        comprobarVersion();
        if (pideEscuchar(getIntent())) principal.postDelayed(this::escuchar, 300);
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        if (pideEscuchar(intent)) escuchar();
    }

    private static boolean pideEscuchar(Intent i) {
        if (i == null || i.getAction() == null) return false;
        String a = i.getAction();
        return a.equals(Intent.ACTION_ASSIST) || a.equals(Intent.ACTION_VOICE_COMMAND) || a.equals(ESCUCHAR);
    }

    @Override
    protected void onResume() {
        super.onResume();
        boolean ingles = datos.idioma().equals("en");
        if (ingles != En.activo) {  // ha cambiado el idioma en Ajustes: se vuelve a montar la pantalla
            En.activo = ingles;
            recreate();
            return;
        }
        estadoTexto.setText(En.t(queCerebro()));
    }

    @Override
    protected void onDestroy() {
        if (oido != null) oido.destroy();
        if (voz != null) voz.shutdown();
        trabajo.shutdownNow();
        super.onDestroy();
    }

    // ------------------------------------------------------------------ pantalla

    private void montar() {
        LinearLayout raiz = new LinearLayout(this);
        raiz.setOrientation(LinearLayout.VERTICAL);
        raiz.setBackgroundColor(Estilo.FONDO);
        int m = Estilo.dp(this, 16);
        raiz.setPadding(m, m / 2, m, m / 2);

        LinearLayout cabeza = new LinearLayout(this);
        cabeza.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout titulos = new LinearLayout(this);
        titulos.setOrientation(LinearLayout.VERTICAL);
        TextView nombre = Estilo.texto(this, "J A R V I S", 22, Estilo.ACENTO);
        nombre.setTypeface(android.graphics.Typeface.DEFAULT_BOLD);
        estadoTexto = Estilo.texto(this, "", 12, Estilo.SUAVE);
        titulos.addView(nombre);
        titulos.addView(estadoTexto);
        cabeza.addView(titulos, new LinearLayout.LayoutParams(0, -2, 1));
        TextView ajustes = Estilo.texto(this, "⚙", 26, Estilo.ACENTO);
        ajustes.setPadding(m, m / 2, 0, m / 2);
        ajustes.setContentDescription(En.t("Ajustes"));
        ajustes.setOnClickListener(v -> startActivity(new Intent(this, AjustesActivity.class)));
        cabeza.addView(ajustes);
        raiz.addView(cabeza);

        aviso = Estilo.texto(this, "", 14, Estilo.FONDO);
        aviso.setBackground(Estilo.caja(this, Estilo.ACENTO, 0, 10));
        aviso.setPadding(m, m / 2, m, m / 2);
        aviso.setVisibility(View.GONE);
        LinearLayout.LayoutParams pa = new LinearLayout.LayoutParams(-1, -2);
        pa.topMargin = m / 2;
        raiz.addView(aviso, pa);

        desliza = new ScrollView(this);
        chat = new LinearLayout(this);
        chat.setOrientation(LinearLayout.VERTICAL);
        chat.setPadding(0, m / 2, 0, m / 2);
        desliza.addView(chat);
        raiz.addView(desliza, new LinearLayout.LayoutParams(-1, 0, 1));

        orbe = new Orbe(this);
        orbe.setOnClickListener(v -> {
            if (escuchando) parar();
            else if (estado == Orbe.HABLANDO) callar();
            else escuchar();
        });
        raiz.addView(orbe, new LinearLayout.LayoutParams(-1, Estilo.dp(this, 210)));
        ayuda = Estilo.texto(this, En.t("Toca la bola y habla"), 13, Estilo.SUAVE);
        ayuda.setGravity(Gravity.CENTER);
        raiz.addView(ayuda, new LinearLayout.LayoutParams(-1, -2));

        LinearLayout fila = new LinearLayout(this);
        fila.setGravity(Gravity.CENTER_VERTICAL);
        fila.setPadding(0, m / 2, 0, 0);
        escribir = Estilo.campo(this, En.t("O escríbele…"), false);
        escribir.setImeOptions(EditorInfo.IME_ACTION_SEND);
        escribir.setOnEditorActionListener((v, accion, e) -> {
            if (accion == EditorInfo.IME_ACTION_SEND || (e != null && e.getKeyCode() == KeyEvent.KEYCODE_ENTER)) {
                enviarEscrito();
                return true;
            }
            return false;
        });
        fila.addView(escribir, new LinearLayout.LayoutParams(0, -2, 1));
        TextView enviar = Estilo.texto(this, "➤", 24, Estilo.ACENTO);
        enviar.setPadding(m, 0, m / 2, 0);
        enviar.setContentDescription(En.activo ? "Send" : "Enviar");
        enviar.setOnClickListener(v -> enviarEscrito());
        fila.addView(enviar);
        raiz.addView(fila);

        setContentView(raiz);
        Estilo.respetarBarras(this, raiz);
    }

    private void enviarEscrito() {
        String t = escribir.getText().toString().trim();
        if (t.isEmpty()) return;
        escribir.setText("");
        if (escuchando) parar();
        callar();
        atender(t);
    }

    private void mensaje(boolean tuyo, String texto) {
        if (texto == null || texto.trim().isEmpty()) return;
        if (!tuyo) texto = En.t(texto);
        TextView v = Estilo.texto(this, texto, 16, Estilo.TEXTO);
        int m = Estilo.dp(this, 12);
        v.setPadding(m, m * 2 / 3, m, m * 2 / 3);
        v.setBackground(tuyo ? Estilo.caja(this, Estilo.TU, 0, 14) : Estilo.caja(this, Estilo.PANEL, Estilo.LINEA, 14));
        v.setTextIsSelectable(true);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-2, -2);
        p.gravity = tuyo ? Gravity.END : Gravity.START;
        p.topMargin = m / 2;
        if (tuyo) p.leftMargin = m * 4; else p.rightMargin = m * 4;
        chat.addView(v, p);
        while (chat.getChildCount() > 60) chat.removeViewAt(0);
        desliza.post(() -> desliza.fullScroll(View.FOCUS_DOWN));
    }

    private void ponerEstado(int e, String texto) {
        estado = e;
        orbe.ponerEstado(e);
        ayuda.setText(En.t(texto));
    }

    private String queCerebro() {
        String modo = datos.modo();
        if (modo.equals("pc") && datos.hayPc()) {
            String n = datos.s("pc_nombre");
            return "Con tu PC" + (n.isEmpty() ? "" : " · " + n) + (datos.reserva() && datos.hayNube() ? " (si no, IA gratis)" : "");
        }
        if (modo.equals(Nube.GROQ) && !datos.s("clave_groq").isEmpty()) return "Con Groq (gratis)";
        if (modo.equals(Nube.GEMINI) && !datos.s("clave_gemini").isEmpty()) return "Con Gemini (gratis)";
        return "Sin IA: solo órdenes del móvil";
    }

    // ------------------------------------------------------------------ oír

    private String idiomaOido() {
        String idioma = datos.idioma();
        return idioma.equals("ca") ? "ca-ES" : idioma.equals("en") ? "en-US" : "es-ES";
    }

    void escuchar() {
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, PERMISO_MICRO);
            return;
        }
        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            mensaje(false, "Este móvil no tiene reconocimiento de voz. Instala o activa «Google» (o «Speech Services by Google»), o escríbeme abajo.");
            return;
        }
        callar();
        if (oido == null) {
            oido = SpeechRecognizer.createSpeechRecognizer(this);
            oido.setRecognitionListener(new AlOir());
        }
        Intent i = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE, idiomaOido())
                .putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
                .putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
        if (datos.idioma().equals("es-ca") && Build.VERSION.SDK_INT >= 33) {
            ArrayList<String> dos = new ArrayList<>();
            dos.add("es-ES");
            dos.add("ca-ES");
            i.putExtra(RecognizerIntent.EXTRA_ENABLE_LANGUAGE_DETECTION, true)
                    .putStringArrayListExtra(RecognizerIntent.EXTRA_LANGUAGE_DETECTION_ALLOWED_LANGUAGES, dos);
        }
        escuchando = true;
        ponerEstado(Orbe.ESCUCHANDO, "Te escucho…");
        oido.startListening(i);
    }

    private void parar() {
        if (oido != null) oido.cancel();
        escuchando = false;
        ponerEstado(Orbe.ESPERANDO, "Toca la bola y habla");
    }

    private final class AlOir implements RecognitionListener {
        @Override public void onReadyForSpeech(Bundle b) {}
        @Override public void onBeginningOfSpeech() {}
        @Override public void onRmsChanged(float rms) { orbe.ponerNivel((rms + 2f) / 12f); }
        @Override public void onBufferReceived(byte[] b) {}
        @Override public void onEndOfSpeech() { ponerEstado(Orbe.PENSANDO, "…"); }

        @Override public void onError(int error) {
            escuchando = false;
            ponerEstado(Orbe.ESPERANDO, "Toca la bola y habla");
            if (error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS)
                mensaje(false, "Me falta el permiso del micrófono.");
            else if (error == SpeechRecognizer.ERROR_NETWORK || error == SpeechRecognizer.ERROR_NETWORK_TIMEOUT)
                mensaje(false, "Sin internet no te entiendo de voz. Escríbeme abajo.");
            else if (error == SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED || error == SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE)
                mensaje(false, "Este móvil no reconoce ese idioma. Cámbialo en Ajustes.");
        }

        @Override public void onResults(Bundle b) {
            escuchando = false;
            ArrayList<String> r = b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
            if (r == null || r.isEmpty() || r.get(0).trim().isEmpty()) {
                ponerEstado(Orbe.ESPERANDO, "Toca la bola y habla");
                return;
            }
            atender(r.get(0));
        }

        @Override public void onPartialResults(Bundle b) {
            ArrayList<String> r = b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
            if (r != null && !r.isEmpty() && !r.get(0).isEmpty()) ayuda.setText(r.get(0));
        }

        @Override public void onEvent(int tipo, Bundle b) {}
    }

    @Override
    public void onRequestPermissionsResult(int codigo, String[] permisos, int[] resultados) {
        boolean si = resultados.length > 0 && resultados[0] == PackageManager.PERMISSION_GRANTED;
        if (codigo == PERMISO_MICRO) {
            if (si) escuchar();
            else mensaje(false, "Sin el micrófono no te oigo, pero puedes escribirme abajo.");
        } else if (codigo == PERMISO_CONTACTOS && pendiente != null) {
            Ordenes.Resultado r = pendiente;
            pendiente = null;
            if (si || r.accion.tipo.equals("whatsapp")) ejecutar(r, pendienteCa);  // sin permiso, en WhatsApp eliges tú a quién
            else decir(pendienteCa ? "Sense el permís dels contactes no sé a quin número trucar."
                    : "Sin el permiso de los contactos no sé a qué número llamar.", pendienteCa);
        }
    }

    // ------------------------------------------------------------------ entender y contestar

    private boolean enCatalan(String texto) {
        String idioma = datos.idioma();
        return idioma.equals("ca") || (idioma.equals("es-ca") && Texto.esCatalan(texto));  // en inglés: false
    }

    void atender(String dicho) {
        String orden = Texto.sinJarvis(dicho);
        mensaje(true, dicho.trim());
        boolean ca = enCatalan(orden);
        if (orden.isEmpty()) {
            decir(ca ? "Digues." : "¿Sí?", ca);
            return;
        }
        Ordenes.Resultado r = Ordenes.entender(orden, ca, LocalDateTime.now());
        if (r != null) {
            hacer(r, ca);
            return;
        }
        if (pensando) {
            decir(ca ? "Un moment, encara estic amb l'anterior." : "Un momento, aún estoy con lo anterior.", ca);
            return;
        }
        pensando = true;
        ponerEstado(Orbe.PENSANDO, ca ? "Pensant…" : "Pensando…");  // En.t lo pasa al inglés
        trabajo.execute(() -> {
            Object[] respuesta = pensar(orden, ca);
            principal.post(() -> {
                pensando = false;
                String texto = (String) respuesta[0];
                JSONObject accion = (JSONObject) respuesta[1];
                Ordenes.Accion a = accion == null ? null : Acciones.deIa(accion);
                if (a != null) hacer(new Ordenes.Resultado(texto, a), ca);
                else decir(texto, ca);
            });
        });
    }

    /** Lo que el móvil hace solo (o lo que ha pedido la IA). */
    private void hacer(Ordenes.Resultado r, boolean ca) {
        if (r.accion != null && r.accion.tipo.equals("parar")) {
            callar();
            ponerEstado(Orbe.ESPERANDO, "Toca la bola y habla");
            return;
        }
        if (r.accion != null && Acciones.necesitaContactos(r.accion)
                && checkSelfPermission(Manifest.permission.READ_CONTACTS) != PackageManager.PERMISSION_GRANTED
                && pendiente == null) {
            pendiente = r;
            pendienteCa = ca;
            requestPermissions(new String[]{Manifest.permission.READ_CONTACTS}, PERMISO_CONTACTOS);
            return;
        }
        ejecutar(r, ca);
    }

    private void ejecutar(Ordenes.Resultado r, boolean ca) {
        String error = r.accion == null ? null : acciones.hacer(r.accion, ca);
        decir(error != null ? error : r.texto, ca);
    }

    /** {texto, acción o null}: al PC por la wifi, o a Groq/Gemini. En un hilo aparte. */
    private Object[] pensar(String orden, boolean ca) {
        String modo = datos.modo();
        String error = null;
        if (modo.equals("pc") && datos.hayPc()) {
            try {
                return new Object[]{preguntarPc(orden, ca), null};
            } catch (Enlace.SinPc e) {
                error = e.getMessage();
                if (e.codigoMalo || !datos.reserva() || !datos.hayNube()) return new Object[]{error, null};
            } catch (Exception e) {
                return new Object[]{"Algo ha fallado con el PC: " + e, null};
            }
        }
        Nube nube = nube(modo);
        if (nube == null) {
            if (error != null) return new Object[]{error, null};
            return new Object[]{ca ? "Per a això necessito una IA: connecta'm al teu PC o posa una clau de Groq o Gemini a Ajustes."
                    : "Para eso necesito una IA: conéctame a tu PC o pon una clave de Groq o Gemini en Ajustes.", null};
        }
        try {
            Object[] r = nube.preguntar(orden, ca, datos.s("tratamiento"));
            datos.poner("modelo_" + nube.motor, nube.modelo);
            return r;
        } catch (Nube.Fallo e) {
            return new Object[]{e.getMessage(), null};
        } catch (Exception e) {
            return new Object[]{"No he entendido lo que ha contestado " + nube.nombre() + ". Prueba otra vez.", null};
        }
    }

    private Nube nube(String modo) {
        String motor = modo.equals(Nube.GEMINI) || (!modo.equals(Nube.GROQ) && datos.s("clave_groq").isEmpty())
                ? Nube.GEMINI : Nube.GROQ;
        if (datos.s("clave_" + motor).isEmpty()) return null;
        String clave = datos.s("clave_" + motor);
        if (motor.equals(Nube.GROQ)) {  // nueva si has cambiado la clave en Ajustes (si no, sigue la conversación)
            if (nubeGroq == null || !nubeGroq.clave.equals(clave)) nubeGroq = new Nube(motor, clave, datos.s("modelo_groq"));
            return nubeGroq;
        }
        if (nubeGemini == null || !nubeGemini.clave.equals(clave)) nubeGemini = new Nube(motor, clave, datos.s("modelo_gemini"));
        return nubeGemini;
    }

    private String preguntarPc(String orden, boolean ca) throws Exception {
        Enlace e = new Enlace(datos.s("pc_codigo"), datos.s("pc_ip"), datos.p.getInt("pc_puerto", Enlace.PUERTO));
        JSONObject pregunta = new JSONObject().put("tipo", "orden").put("orden", orden).put("lengua", ca ? "ca" : En.activo ? "en" : "es")
                .put("movil", Build.MODEL);
        JSONObject r;
        try {
            r = e.enviar(pregunta, 180);
        } catch (Enlace.SinPc fallo) {
            if (fallo.codigoMalo || fallo.getMessage().startsWith("Tu PC tarda")) throw fallo;
            String[] encontrado = Enlace.buscar(1500);  // quizá el PC ha cambiado de IP
            if (encontrado == null || encontrado[0].equals(e.ip)) throw fallo;
            datos.poner("pc_ip", encontrado[0]);
            datos.poner("pc_nombre", encontrado[2]);
            e.ip = encontrado[0];
            e.puerto = Integer.parseInt(encontrado[1]);
            r = e.enviar(pregunta, 180);
        }
        return r.optString("respuesta", ca ? "Fet." : "Hecho.");
    }

    // ------------------------------------------------------------------ hablar

    private void decir(String texto, boolean ca) {
        if (texto == null || texto.trim().isEmpty()) {
            ponerEstado(Orbe.ESPERANDO, "Toca la bola y habla");
            return;
        }
        texto = En.t(texto);
        mensaje(false, texto);
        if (!vozLista) {
            ponerEstado(Orbe.ESPERANDO, "Toca la bola y habla");
            return;
        }
        Locale lengua = ca ? new Locale("ca", "ES") : En.activo ? Locale.UK : new Locale("es", "ES");
        int r = voz.setLanguage(lengua);
        if (r == TextToSpeech.LANG_MISSING_DATA || r == TextToSpeech.LANG_NOT_SUPPORTED)
            voz.setLanguage(En.activo ? Locale.US : new Locale("es", "ES"));
        voz.setSpeechRate(datos.velocidad() / 100f);
        ponerEstado(Orbe.HABLANDO, "Toca para que calle");
        String dicho = texto.replace("«", "").replace("»", "");
        int tope = TextToSpeech.getMaxSpeechInputLength() - 1;
        if (dicho.length() > tope) dicho = dicho.substring(0, tope);  // con más, no diría nada
        hablando = (texto.trim().endsWith("?") ? "pregunta-" : "frase-") + System.nanoTime();
        if (voz.speak(dicho, TextToSpeech.QUEUE_FLUSH, new Bundle(), hablando) != TextToSpeech.SUCCESS)
            ponerEstado(Orbe.ESPERANDO, "Toca la bola y habla");
    }

    private void callar() {
        if (voz != null && vozLista && voz.isSpeaking()) voz.stop();
        if (estado == Orbe.HABLANDO) ponerEstado(Orbe.ESPERANDO, "Toca la bola y habla");
    }

    private final class AlHablar extends UtteranceProgressListener {
        @Override public void onStart(String id) {}

        @Override public void onDone(String id) { acabar(id, true); }

        @Override public void onStop(String id, boolean interrumpido) { acabar(id, false); }

        @Override @SuppressWarnings("deprecation") public void onError(String id) { acabar(id, false); }

        private void acabar(String id, boolean entera) {
            principal.post(() -> {
                if (estado != Orbe.HABLANDO || !hablando.equals(id)) return;  // ya está diciendo otra cosa
                ponerEstado(Orbe.ESPERANDO, "Toca la bola y habla");
                if (entera && id.startsWith("pregunta-") && datos.seguir()) escuchar();  // te ha preguntado algo
            });
        }
    }

    // ------------------------------------------------------------------ versión nueva

    private void comprobarVersion() {
        long ultima = datos.p.getLong("ultima_comprobacion", 0);
        if (System.currentTimeMillis() - ultima < 12 * 3600_000L) {
            mostrarVersionNueva(datos.s("version_nueva"), datos.s("enlace_nueva"));
            return;
        }
        new Thread(() -> {  // aparte: que no haga esperar a tu primera pregunta
            try {
                HttpURLConnection con = (HttpURLConnection) new URL(
                        "https://api.github.com/repos/Samuel1111111111/Jarvis/releases/latest").openConnection();
                con.setConnectTimeout(5000);
                con.setReadTimeout(8000);
                con.setRequestProperty("Accept", "application/vnd.github+json");
                JSONObject r = new JSONObject(Enlace.leer(con.getInputStream()));
                con.disconnect();
                String version = r.optString("tag_name").replaceFirst("^v", "");
                String enlace = r.optString("html_url");
                JSONArray archivos = r.optJSONArray("assets");
                for (int i = 0; archivos != null && i < archivos.length(); i++) {
                    JSONObject a = archivos.getJSONObject(i);
                    if (a.optString("name").endsWith(".apk")) enlace = a.optString("browser_download_url", enlace);
                }
                datos.p.edit().putLong("ultima_comprobacion", System.currentTimeMillis())
                        .putString("version_nueva", version).putString("enlace_nueva", enlace).apply();
                principal.post(() -> mostrarVersionNueva(version, datos.s("enlace_nueva")));
            } catch (Exception ignorado) {
                // sin internet: ya se mirará
            }
        }).start();
    }

    private void mostrarVersionNueva(String version, String enlace) {
        String actual;
        try {
            actual = getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
        } catch (Exception e) {
            return;
        }
        if (version == null || version.isEmpty() || enlace.isEmpty() || !esMasNueva(version, actual)) return;
        aviso.setText(En.t("Hay una versión nueva de Jarvis (" + version + "). Toca aquí para descargarla."));
        aviso.setVisibility(View.VISIBLE);
        aviso.setOnClickListener(v -> startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(enlace))));
    }

    static boolean esMasNueva(String nueva, String actual) {
        String[] a = nueva.split("\\."), b = (actual == null ? "0" : actual).split("\\.");
        for (int i = 0; i < Math.max(a.length, b.length); i++) {
            int x = i < a.length ? entero(a[i]) : 0, y = i < b.length ? entero(b[i]) : 0;
            if (x != y) return x > y;
        }
        return false;
    }

    private static int entero(String s) {
        try {
            return Integer.parseInt(s.replaceAll("\\D", ""));
        } catch (NumberFormatException e) {
            return 0;
        }
    }
}
