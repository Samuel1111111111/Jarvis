package es.jarvis.movil;

import android.content.Context;
import android.content.SharedPreferences;

/** Los ajustes del móvil (se quedan solo en el móvil; no se copian a ninguna nube: allowBackup="false"). */
final class Datos {
    final SharedPreferences p;

    Datos(Context c) { p = c.getSharedPreferences("jarvis", Context.MODE_PRIVATE); }

    String s(String clave) { return p.getString(clave, ""); }

    String modo() { return p.getString("modo", "pc"); }  // pc, groq o gemini

    boolean reserva() { return p.getBoolean("reserva", true); }  // sin PC, usar Groq/Gemini si hay clave

    /** es, ca, es-ca o en. Sin elegir: el del móvil (en inglés si el móvil está en inglés). */
    String idioma() {
        return p.getString("idioma", java.util.Locale.getDefault().getLanguage().equals("en") ? "en" : "es");
    }

    int velocidad() { return p.getInt("velocidad", 100); }

    boolean seguir() { return p.getBoolean("seguir", true); }  // si te pregunta algo, sigue escuchando

    boolean actualizarSolo() { return p.getBoolean("actualizar_solo", true); }

    boolean hayPc() { return Enlace.limpiarCodigo(s("pc_codigo")).length() == 12; }

    boolean hayNube() { return !s("clave_groq").isEmpty() || !s("clave_gemini").isEmpty(); }

    void poner(String clave, String valor) { p.edit().putString(clave, valor).apply(); }
}
