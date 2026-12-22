package es.jarvis.movil;

import android.app.Activity;
import android.content.Context;
import android.graphics.Insets;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.text.InputType;
import android.util.TypedValue;
import android.view.View;
import android.view.WindowInsets;
import android.widget.EditText;
import android.widget.TextView;

/** Los colores y medidas de la app (los del Jarvis del PC, tema azul). */
final class Estilo {
    static int pantallas = 0;  // cuántas pantallas de Jarvis se ven (0: has salido)

    private Estilo() {}

    static final int FONDO = 0xFF04080D, PANEL = 0xFF0A1622, LINEA = 0x334FD1FF, ACENTO = 0xFF4FD1FF,
            TEXTO = 0xFFE6F4FF, SUAVE = 0xFF8AA4B8, TU = 0xFF0F2A3D;

    static int dp(Context c, float v) {
        return Math.round(TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, c.getResources().getDisplayMetrics()));
    }

    static GradientDrawable caja(Context c, int fondo, int borde, float radio) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(fondo);
        g.setCornerRadius(dp(c, radio));
        if (borde != 0) g.setStroke(dp(c, 1), borde);
        return g;
    }

    static TextView texto(Context c, String t, float sp, int color) {
        TextView v = new TextView(c);
        v.setText(t);
        v.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        v.setTextColor(color);
        return v;
    }

    static TextView titulo(Context c, String t) {
        TextView v = texto(c, En.t(t).toUpperCase(), 12, ACENTO);
        v.setLetterSpacing(0.18f);
        v.setTypeface(Typeface.DEFAULT_BOLD);
        v.setPadding(0, dp(c, 22), 0, dp(c, 6));
        return v;
    }

    static EditText campo(Context c, String pista, boolean secreto) {
        EditText e = new EditText(c);
        e.setHint(En.t(pista));
        e.setTextColor(TEXTO);
        e.setHintTextColor(SUAVE);
        e.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        e.setSingleLine(true);
        e.setBackground(caja(c, PANEL, LINEA, 10));
        e.setPadding(dp(c, 12), dp(c, 10), dp(c, 12), dp(c, 10));
        if (secreto) e.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        return e;
    }

    static TextView boton(Context c, String t, boolean principal) {
        TextView b = texto(c, En.t(t), 15, principal ? FONDO : ACENTO);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        b.setBackground(caja(c, principal ? ACENTO : 0x00000000, principal ? 0 : ACENTO, 22));
        b.setPadding(dp(c, 18), dp(c, 10), dp(c, 18), dp(c, 10));
        b.setClickable(true);
        b.setFocusable(true);
        return b;
    }

    /** Android 15 dibuja la app detrás de las barras del sistema: margen para que no se tape nada. */
    @SuppressWarnings("deprecation")
    static void respetarBarras(Activity a, View raiz) {
        final int izq = raiz.getPaddingLeft(), arriba = raiz.getPaddingTop(), der = raiz.getPaddingRight(),
                abajo = raiz.getPaddingBottom();
        raiz.setOnApplyWindowInsetsListener((v, insets) -> {
            int l, t, r, b;
            if (Build.VERSION.SDK_INT >= 30) {
                Insets i = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.ime()
                        | WindowInsets.Type.displayCutout());
                l = i.left; t = i.top; r = i.right; b = i.bottom;
            } else {
                l = insets.getSystemWindowInsetLeft(); t = insets.getSystemWindowInsetTop();
                r = insets.getSystemWindowInsetRight(); b = insets.getSystemWindowInsetBottom();
            }
            v.setPadding(izq + l, arriba + t, der + r, abajo + b);
            return insets;
        });
        a.getWindow().setStatusBarColor(FONDO);
        a.getWindow().setNavigationBarColor(FONDO);
    }
}
