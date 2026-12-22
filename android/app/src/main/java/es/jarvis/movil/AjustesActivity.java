package es.jarvis.movil;

import android.app.Activity;
import android.content.Intent;
import android.content.res.ColorStateList;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.RadioButton;
import android.widget.RadioGroup;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.TextView;

import org.json.JSONObject;

/** Con quién piensa (tu PC, Groq o Gemini), el idioma, la voz y cómo ponerlo de asistente. */
public class AjustesActivity extends Activity {
    private Datos datos;
    private LinearLayout lista;
    private final Handler principal = new Handler(Looper.getMainLooper());
    private EditText codigo, ip, groq, gemini, trato;
    private TextView estadoPc;
    private Actualizar actualizar;

    @Override
    protected void onCreate(Bundle guardado) {
        super.onCreate(guardado);
        datos = new Datos(this);
        En.activo = datos.idioma().equals("en");
        ScrollView desliza = new ScrollView(this);
        desliza.setBackgroundColor(Estilo.FONDO);
        lista = new LinearLayout(this);
        lista.setOrientation(LinearLayout.VERTICAL);
        int m = Estilo.dp(this, 18);
        lista.setPadding(m, m / 2, m, m * 2);
        desliza.addView(lista);

        TextView cabeza = Estilo.texto(this, En.t("Ajustes"), 24, Estilo.TEXTO);
        cabeza.setTypeface(android.graphics.Typeface.DEFAULT_BOLD);
        lista.addView(cabeza);

        // --- Con quién piensa
        lista.addView(Estilo.titulo(this, "Con quién piensa"));
        RadioGroup modos = new RadioGroup(this);
        String[][] opciones = {{"pc", "Mi PC (el Jarvis del ordenador, por la wifi de casa)"},
                {Nube.GROQ, "Groq: gratis y muy rápido (con tu clave)"}, {Nube.GEMINI, "Gemini: gratis (con tu clave)"}};
        for (String[] o : opciones) {
            RadioButton r = radio(o[1]);
            r.setTag(o[0]);
            modos.addView(r);
            if (o[0].equals(datos.modo())) r.setChecked(true);
        }
        modos.setOnCheckedChangeListener((g, id) -> datos.poner("modo", String.valueOf(g.findViewById(id).getTag())));
        lista.addView(modos);

        // --- Mi PC
        lista.addView(Estilo.titulo(this, "Mi PC"));
        lista.addView(ayuda("En el PC: Ajustes → «Jarvis en el móvil» → activa «Dejar que la app de Android use este PC» "
                + "y escribe aquí el código que sale. Así usa tu plan de Claude, tus atajos y tu memoria, y puedes pedirle "
                + "cosas al PC: «pon música en el PC». Va cifrado y solo por tu wifi."));
        codigo = Estilo.campo(this, "Código (p. ej. ABCD-EFGH-JKLM)", false);
        codigo.setText(datos.s("pc_codigo"));
        codigo.setAllCaps(true);
        lista.addView(codigo, separado());
        ip = Estilo.campo(this, "IP del PC (vacío: la busca sola)", false);
        ip.setText(datos.s("pc_ip"));
        lista.addView(ip, separado());
        TextView probar = Estilo.boton(this, "Buscar mi PC y probar", true);
        probar.setOnClickListener(v -> probarPc());
        lista.addView(probar, separado());
        estadoPc = ayuda(datos.s("pc_nombre").isEmpty() ? "" : "Último PC: " + datos.s("pc_nombre") + " (" + datos.s("pc_ip") + ")");
        lista.addView(estadoPc);
        CheckBox reserva = check("Si el PC no contesta (fuera de casa), usar Groq o Gemini", datos.reserva());
        reserva.setOnCheckedChangeListener((b, si) -> datos.p.edit().putBoolean("reserva", si).apply());
        lista.addView(reserva);

        // --- Claves gratis
        lista.addView(Estilo.titulo(this, "IA gratis"));
        lista.addView(ayuda("Las claves se quedan solo en este móvil. Se sacan gratis en un minuto:"));
        lista.addView(enlace("Sacar la clave de Groq (console.groq.com)", "https://console.groq.com/keys"));
        groq = Estilo.campo(this, "Clave de Groq (gsk_…)", true);
        groq.setText(datos.s("clave_groq"));
        lista.addView(groq, separado());
        lista.addView(enlace("Sacar la clave de Gemini (aistudio.google.com)", "https://aistudio.google.com/apikey"));
        gemini = Estilo.campo(this, "Clave de Gemini", true);
        gemini.setText(datos.s("clave_gemini"));
        lista.addView(gemini, separado());

        // --- Idioma y voz
        lista.addView(Estilo.titulo(this, "Idioma y voz"));
        RadioGroup idiomas = new RadioGroup(this);
        String[][] lenguas = {{"es", "Castellano"}, {"ca", "Català"}, {"es-ca", "Los dos (te contesta en el que le hables)"},
                {"en", "English"}};
        for (String[] l : lenguas) {
            RadioButton r = radio(l[1]);
            r.setTag(l[0]);
            idiomas.addView(r);
            if (l[0].equals(datos.idioma())) r.setChecked(true);
        }
        idiomas.setOnCheckedChangeListener((g, id) -> {
            String elegido = String.valueOf(g.findViewById(id).getTag());
            datos.poner("idioma", elegido);
            if (elegido.equals("en") != En.activo) {  // la pantalla, en el idioma nuevo
                guardar();
                En.activo = elegido.equals("en");
                recreate();
            }
        });
        lista.addView(idiomas);
        trato = Estilo.campo(this, "Cómo quieres que te llame (p. ej. señor, o tu nombre)", false);
        trato.setText(datos.s("tratamiento"));
        lista.addView(trato, separado());
        TextView velocidad = ayuda("Velocidad de la voz: " + datos.velocidad() + " %");
        lista.addView(velocidad);
        SeekBar barra = new SeekBar(this);
        barra.setMax(150);
        barra.setProgress(datos.velocidad() - 50);
        barra.setProgressTintList(ColorStateList.valueOf(Estilo.ACENTO));
        barra.setThumbTintList(ColorStateList.valueOf(Estilo.ACENTO));
        barra.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar s, int p, boolean deUsuario) {
                datos.p.edit().putInt("velocidad", p + 50).apply();
                velocidad.setText(En.t("Velocidad de la voz: " + (p + 50) + " %"));
            }
            @Override public void onStartTrackingTouch(SeekBar s) {}
            @Override public void onStopTrackingTouch(SeekBar s) {}
        });
        lista.addView(barra);
        CheckBox seguir = check("Si te pregunta algo, seguir escuchando", datos.seguir());
        seguir.setOnCheckedChangeListener((b, si) -> datos.p.edit().putBoolean("seguir", si).apply());
        lista.addView(seguir);
        lista.addView(enlace("Voces del móvil (instalar la voz en catalán, cambiar de voz…)", "tts"));

        // --- Asistente
        lista.addView(Estilo.titulo(this, "Abrirlo sin buscarlo"));
        lista.addView(ayuda("Ponlo como asistente del móvil y se abre escuchando al mantener pulsado el botón de "
                + "inicio (o el de encendido, según el móvil): Ajustes → Aplicaciones → Aplicaciones predeterminadas → "
                + "Asistente digital → Jarvis. También puedes mantener pulsado el icono de Jarvis → «Hablar»."));
        lista.addView(enlace("Abrir las aplicaciones predeterminadas", "predeterminadas"));

        // --- Actualizaciones
        lista.addView(Estilo.titulo(this, "Actualizaciones"));
        lista.addView(ayuda("Jarvis se actualiza encima, sin borrar la app ni tus ajustes. La primera vez, Android te "
                + "pide permiso. Desde Android 12, después se pone sola al salir; en los de antes, con un toque."));
        CheckBox sola = check("Actualizarse sola", datos.actualizarSolo());
        sola.setOnCheckedChangeListener((b, si) -> datos.p.edit().putBoolean("actualizar_solo", si).apply());
        lista.addView(sola);
        TextView comoVa = ayuda("");
        actualizar = new Actualizar(this, datos, t -> comoVa.setText(En.t(t)));
        TextView buscar = Estilo.boton(this, "Buscar actualizaciones", false);
        buscar.setOnClickListener(v -> {
            comoVa.setText(En.t("Buscando…"));
            actualizar.ahora(true);
        });
        lista.addView(buscar, separado());
        lista.addView(comoVa);

        TextView version = ayuda("Jarvis " + Actualizar.actual(this) + " · github.com/Samuel1111111111/Jarvis");
        version.setPadding(0, Estilo.dp(this, 24), 0, 0);
        lista.addView(version);

        setContentView(desliza);
        Estilo.respetarBarras(this, desliza);
    }

    @Override
    protected void onStart() {
        super.onStart();
        Estilo.pantallas++;
    }

    @Override
    protected void onStop() {
        super.onStop();
        Estilo.pantallas--;
    }

    @Override
    protected void onResume() {
        super.onResume();
        actualizar.seguirTrasElPermiso();
    }

    @Override
    protected void onPause() {
        super.onPause();
        guardar();
    }

    private void guardar() {
        String c = Enlace.limpiarCodigo(codigo.getText().toString());
        if (!c.equals(Enlace.limpiarCodigo(datos.s("pc_codigo")))) datos.poner("pc_nombre", "");
        datos.p.edit()
                .putString("pc_codigo", c)
                .putString("pc_ip", ip.getText().toString().trim())
                .putString("clave_groq", groq.getText().toString().trim())
                .putString("clave_gemini", gemini.getText().toString().trim())
                .putString("tratamiento", trato.getText().toString().trim())
                .apply();
    }

    private void probarPc() {
        guardar();
        String c = datos.s("pc_codigo");
        if (c.length() != 12) {
            estadoPc.setText(En.t("El código tiene 12 letras y números. Míralo en el PC: Ajustes, «Jarvis en el móvil»."));
            return;
        }
        estadoPc.setText(En.t("Buscando tu PC…"));
        String ipEscrita = datos.s("pc_ip");
        new Thread(() -> {
            String texto;
            try {
                String dir = ipEscrita;
                int puerto = Enlace.PUERTO;
                String[] encontrado = Enlace.buscar(2000);
                if (encontrado != null && (dir.isEmpty() || !encontrado[0].equals(dir))) {
                    dir = encontrado[0];
                    puerto = Integer.parseInt(encontrado[1]);
                }
                if (dir.isEmpty()) throw new Enlace.SinPc("No encuentro tu PC en la wifi. ¿Está encendido, con Jarvis "
                        + "abierto y «Jarvis en el móvil» activado? Si sigue sin salir, escribe su IP (sale en esos ajustes del PC).", false);
                Enlace e = new Enlace(c, dir, puerto);
                JSONObject r = e.enviar(new JSONObject().put("tipo", "hola").put("movil", Build.MODEL), 10);
                String nombre = r.optString("nombre", "PC");
                datos.p.edit().putString("pc_ip", dir).putInt("pc_puerto", puerto).putString("pc_nombre", nombre)
                        .putString("modo", "pc").apply();
                String finalDir = dir;
                principal.post(() -> {
                    ip.setText(finalDir);
                    ((RadioButton) lista.findViewWithTag("pc")).setChecked(true);
                });
                texto = "Conectado con " + nombre + " (" + dir + "). Ya puedes preguntarle.";
            } catch (Exception e) {
                texto = e instanceof Enlace.SinPc ? e.getMessage() : "Algo ha fallado con el PC: " + e;
            }
            String t = texto;
            principal.post(() -> estadoPc.setText(En.t(t)));
        }).start();
    }

    // ------------------------------------------------------------------ piezas

    private LinearLayout.LayoutParams separado() {
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, -2);
        p.topMargin = Estilo.dp(this, 8);
        return p;
    }

    private TextView ayuda(String t) {
        TextView v = Estilo.texto(this, En.t(t), 13, Estilo.SUAVE);
        v.setPadding(0, Estilo.dp(this, 6), 0, Estilo.dp(this, 2));
        return v;
    }

    private RadioButton radio(String t) {
        RadioButton r = new RadioButton(this);
        r.setText(En.t(t));
        r.setTextColor(Estilo.TEXTO);
        r.setTextSize(15);
        r.setButtonTintList(ColorStateList.valueOf(Estilo.ACENTO));
        r.setId(android.view.View.generateViewId());
        r.setPadding(r.getPaddingLeft(), Estilo.dp(this, 6), 0, Estilo.dp(this, 6));
        return r;
    }

    private CheckBox check(String t, boolean marcado) {
        CheckBox c = new CheckBox(this);
        c.setText(En.t(t));
        c.setTextColor(Estilo.TEXTO);
        c.setTextSize(15);
        c.setChecked(marcado);
        c.setButtonTintList(ColorStateList.valueOf(Estilo.ACENTO));
        c.setPadding(c.getPaddingLeft(), Estilo.dp(this, 8), 0, Estilo.dp(this, 8));
        return c;
    }

    private TextView enlace(String t, String destino) {
        TextView v = Estilo.texto(this, En.t(t) + "  ↗", 14, Estilo.ACENTO);
        v.setPadding(0, Estilo.dp(this, 10), 0, Estilo.dp(this, 4));
        v.setOnClickListener(x -> {
            Intent i;
            if (destino.equals("tts")) i = new Intent("com.android.settings.TTS_SETTINGS");
            else if (destino.equals("predeterminadas")) i = new Intent(Settings.ACTION_MANAGE_DEFAULT_APPS_SETTINGS);
            else i = new Intent(Intent.ACTION_VIEW, Uri.parse(destino));
            try {
                startActivity(i);
            } catch (Exception e) {
                startActivity(new Intent(Settings.ACTION_SETTINGS));
            }
        });
        return v;
    }
}
