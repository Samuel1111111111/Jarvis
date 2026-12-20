package es.jarvis.movil;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RadialGradient;
import android.graphics.RectF;
import android.graphics.Shader;
import android.view.View;

/** La bola de Jarvis: anillos que giran y un núcleo que late con tu voz o con la suya. Se toca para hablar. */
final class Orbe extends View {
    static final int ESPERANDO = 0, ESCUCHANDO = 1, PENSANDO = 2, HABLANDO = 3;
    private static final int[] COLORES = {0xFF4FD1FF, 0xFF4CFFA0, 0xFFFFB547, 0xFF8BE3FF};

    private int estado = ESPERANDO;
    private float nivel = 0f, nivelVisto = 0f;
    private final Paint linea = new Paint(Paint.ANTI_ALIAS_FLAG), relleno = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF caja = new RectF();
    private final long inicio = System.currentTimeMillis();

    Orbe(Context c) {
        super(c);
        linea.setStyle(Paint.Style.STROKE);
        linea.setStrokeCap(Paint.Cap.ROUND);
        setContentDescription(En.t("Hablar con Jarvis"));
    }

    void ponerEstado(int e) {
        estado = e;
        if (e != ESCUCHANDO && e != HABLANDO) nivel = 0f;
        invalidate();
    }

    /** 0..1: lo fuerte que suena (tu voz al escuchar). */
    void ponerNivel(float n) { nivel = Math.max(0f, Math.min(1f, n)); }

    @Override
    protected void onDraw(Canvas canvas) {
        float w = getWidth(), h = getHeight(), cx = w / 2f, cy = h / 2f;
        float r = Math.min(w, h) / 2f * 0.92f;
        float t = (System.currentTimeMillis() - inicio) / 1000f;
        int color = COLORES[estado];
        float velocidad = estado == PENSANDO ? 3f : estado == ESPERANDO ? 0.6f : 1.4f;
        if (estado == HABLANDO) nivel = 0.35f + 0.25f * (float) Math.abs(Math.sin(t * 7.3)) * (float) Math.abs(Math.sin(t * 2.1));
        nivelVisto += (nivel - nivelVisto) * 0.25f;

        // Núcleo que brilla
        float rn = r * (0.34f + 0.12f * nivelVisto + 0.015f * (float) Math.sin(t * 2));
        relleno.setShader(new RadialGradient(cx, cy, rn * 1.9f,
                new int[]{conAlfa(Color.WHITE, 230), conAlfa(color, 200), conAlfa(color, 40), Color.TRANSPARENT},
                new float[]{0f, 0.28f, 0.62f, 1f}, Shader.TileMode.CLAMP));
        canvas.drawCircle(cx, cy, rn * 1.9f, relleno);

        // Anillos que giran (cada uno a su ritmo)
        float[][] anillos = {{0.62f, 4f, 1f, 3}, {0.78f, 2.5f, -0.7f, 5}, {0.93f, 1.5f, 0.45f, 8}};
        for (float[] a : anillos) {
            float ra = r * a[0];
            linea.setStrokeWidth(dp(a[1] * 0.9f));
            linea.setColor(conAlfa(color, estado == ESPERANDO ? 150 : 220));
            caja.set(cx - ra, cy - ra, cx + ra, cy + ra);
            int trozos = (int) a[3];
            float giro = (t * 40f * velocidad * a[2]) % 360f;
            float hueco = 360f / trozos;
            for (int i = 0; i < trozos; i++)
                canvas.drawArc(caja, giro + i * hueco, hueco * 0.62f, false, linea);
        }
        // Marcas finas alrededor
        linea.setStrokeWidth(dp(1));
        linea.setColor(conAlfa(color, 90));
        for (int i = 0; i < 60; i++) {
            double ang = Math.toRadians(i * 6 - t * 6 * velocidad);
            float r1 = r * 0.98f, r2 = r * (i % 5 == 0 ? 1.04f : 1.01f);
            canvas.drawLine(cx + (float) Math.cos(ang) * r1, cy + (float) Math.sin(ang) * r1,
                    cx + (float) Math.cos(ang) * r2, cy + (float) Math.sin(ang) * r2, linea);
        }
        if (isShown()) postInvalidateOnAnimation();
    }

    private float dp(float v) { return v * getResources().getDisplayMetrics().density; }

    private static int conAlfa(int color, int alfa) { return (color & 0x00FFFFFF) | (alfa << 24); }
}
