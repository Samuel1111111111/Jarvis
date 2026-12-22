package es.jarvis.movil;

import android.app.Activity;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.content.pm.PackageInstaller;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.security.MessageDigest;
import java.util.function.Consumer;

/**
 * La app se actualiza a sí misma, encima de la que hay (sin borrarla ni perder los ajustes).
 * Mira en GitHub si hay versión nueva, la descarga, comprueba que es la publicada (su SHA-256) y se la da a Android.
 * Android pide una vez permiso para que Jarvis instale; desde Android 12, las siguientes se ponen solas al salir de
 * la app. Android comprueba además que la firma es la misma que la de la app que ya tienes.
 */
final class Actualizar {
    static final String DESCARGAS = "https://github.com/Samuel1111111111/Jarvis/releases/download/";
    private static final String ULTIMA = "https://api.github.com/repos/Samuel1111111111/Jarvis/releases/latest";
    private static final int TOPE = 100_000_000;

    static final class Nueva {
        final String version, enlace, sha256;

        Nueva(String version, String enlace, String sha256) {
            this.version = version;
            this.enlace = enlace;
            this.sha256 = sha256;
        }

        /** Solo vale lo publicado en el repositorio. La huella puede faltar (ver buscar): la firma la mira Android. */
        boolean vale() {
            return version.matches("\\d+(\\.\\d+){1,3}") && enlace.startsWith(DESCARGAS) && sha256.matches("(?:[0-9a-f]{64})?");
        }

        boolean es(File f) throws Exception { return sha256.isEmpty() || huella(f).equals(sha256); }
    }

    private final Activity a;
    private final Datos datos;
    private final Consumer<String> avisar;  // para decir cómo va, en el hilo de la pantalla
    private final Handler principal = new Handler(Looper.getMainLooper());
    private static volatile boolean ocupado = false;

    Actualizar(Activity actividad, Datos datos, Consumer<String> avisar) {
        a = actividad;
        this.datos = datos;
        this.avisar = avisar;
    }

    // ------------------------------------------------------------------ sin Android: se prueba en cualquier PC

    /** Lo que contesta GitHub, o null si esa versión no trae la app. */
    static Nueva deGithub(JSONObject r) {
        String version = r.optString("tag_name").replaceFirst("^v", "");
        JSONArray archivos = r.optJSONArray("assets");
        for (int i = 0; archivos != null && i < archivos.length(); i++) {
            JSONObject f = archivos.optJSONObject(i);
            if (f != null && f.optString("name").equals("Jarvis-Android.apk")) {
                Nueva n = new Nueva(version, f.optString("browser_download_url"),
                        f.optString("digest").replaceFirst("^sha256:", "").toLowerCase(java.util.Locale.ROOT));
                return n.vale() ? n : null;
            }
        }
        return null;
    }

    static Nueva buscar() throws Exception {
        try {
            return porLaApi();
        } catch (IOException e) {  // GitHub deja pocas preguntas por hora a cada IP, y con datos la compartes con otros
            return porLaWeb();
        }
    }

    /** La página de la última versión lleva a /releases/tag/vX.Y.Z: con eso se sabe cuál es y dónde está. */
    static Nueva porLaWeb() throws Exception {
        HttpURLConnection con = (HttpURLConnection) new URL(DESCARGAS.replace("download/", "latest")).openConnection();
        try {
            con.setConnectTimeout(8000);
            con.setReadTimeout(10000);
            con.setInstanceFollowRedirects(false);
            String lleva = con.getHeaderField("Location");
            int i = lleva == null ? -1 : lleva.lastIndexOf("/tag/v");
            if (i < 0) throw new IOException("GitHub no dice cuál es la última versión");
            String version = lleva.substring(i + 6);
            Nueva n = new Nueva(version, DESCARGAS + "v" + version + "/Jarvis-Android.apk", "");
            return n.vale() ? n : null;
        } finally {
            con.disconnect();
        }
    }

    private static Nueva porLaApi() throws Exception {
        HttpURLConnection con = (HttpURLConnection) new URL(ULTIMA).openConnection();
        try {
            con.setConnectTimeout(8000);
            con.setReadTimeout(10000);
            con.setRequestProperty("Accept", "application/vnd.github+json");
            return deGithub(new JSONObject(Enlace.leer(con.getInputStream())));
        } finally {
            con.disconnect();
        }
    }

    /** La descarga en esa carpeta (si ya estaba, no la repite). Falla si no es exactamente la publicada. */
    static File descargar(File carpeta, Nueva n) throws Exception {
        File apk = new File(carpeta, "Jarvis-" + n.version + ".apk");
        if (apk.exists() && n.es(apk)) return apk;
        File[] viejos = carpeta.listFiles();
        if (viejos != null) for (File v : viejos) v.delete();
        carpeta.mkdirs();
        File medio = new File(carpeta, "descargando");
        HttpURLConnection con = (HttpURLConnection) new URL(n.enlace).openConnection();
        try (InputStream de = abrirDescarga(con); OutputStream en = new FileOutputStream(medio)) {
            copiar(de, en);
        } finally {
            con.disconnect();
        }
        if (!n.es(medio)) {
            medio.delete();
            throw new IOException("la descarga no ha llegado bien");
        }
        if (!medio.renameTo(apk)) throw new IOException("no se puede guardar");
        return apk;
    }

    private static InputStream abrirDescarga(HttpURLConnection con) throws IOException {
        con.setConnectTimeout(8000);
        con.setReadTimeout(30000);
        return con.getInputStream();
    }

    private static void copiar(InputStream de, OutputStream en) throws IOException {
        byte[] b = new byte[65536];
        long total = 0;
        for (int n = de.read(b); n >= 0; n = de.read(b)) {
            if ((total += n) > TOPE) throw new IOException("demasiado grande");
            en.write(b, 0, n);
        }
    }

    static String huella(File f) throws Exception {
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        try (InputStream de = new FileInputStream(f)) {
            byte[] b = new byte[65536];
            for (int n = de.read(b); n >= 0; n = de.read(b)) md.update(b, 0, n);
        }
        return Enlace.hex(md.digest());
    }

    static boolean esMasNueva(String nueva, String actual) {
        String[] x = nueva.split("\\."), y = (actual == null ? "0" : actual).split("\\.");
        for (int i = 0; i < Math.max(x.length, y.length); i++) {
            int n = i < x.length ? entero(x[i]) : 0, v = i < y.length ? entero(y[i]) : 0;
            if (n != v) return n > v;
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

    // ------------------------------------------------------------------ en el móvil

    static String actual(Context c) {
        try {
            String v = c.getPackageManager().getPackageInfo(c.getPackageName(), 0).versionName;
            return v == null ? "" : v;
        } catch (Exception e) {
            return "";
        }
    }

    /** La versión nueva que se conoce y aún no está puesta, o null. */
    Nueva pendiente() {
        Nueva n = new Nueva(datos.s("version_nueva"), datos.s("enlace_nueva"), datos.s("sha_nueva"));
        return n.vale() && esMasNueva(n.version, actual(a)) ? n : null;
    }

    private void apuntar(Nueva n) {
        datos.p.edit().putLong("ultima_comprobacion", System.currentTimeMillis())
                .putString("version_nueva", n == null ? "" : n.version).putString("enlace_nueva", n == null ? "" : n.enlace)
                .putString("sha_nueva", n == null ? "" : n.sha256).apply();
    }

    /** Mira si hay versión nueva (cada 6 horas) y, si se puede poner sola, la deja descargada. Luego avisa. */
    void comprobar(Runnable luego) {
        boolean toca = System.currentTimeMillis() - datos.p.getLong("ultima_comprobacion", 0) > 6 * 3600_000L;
        if (ocupado) return;
        ocupado = true;
        new Thread(() -> {
            try {
                if (toca) apuntar(buscar());
                Nueva n = pendiente();
                if (n != null && sePoneSola()) descargar(carpeta(), n);
            } catch (Exception e) {  // sin internet: ya se mirará
                Log.w("Jarvis", "buscar versión", e);
            } finally {
                ocupado = false;
            }
            principal.post(luego);
        }).start();
    }

    private File carpeta() { return new File(a.getCacheDir(), "actualizacion"); }

    private boolean tienePermiso() { return a.getPackageManager().canRequestPackageInstalls(); }

    /** ¿Se puede instalar sin preguntarte? Desde Android 12, con el permiso dado y si no lo has quitado en Ajustes. */
    boolean sePoneSola() { return Build.VERSION.SDK_INT >= 31 && datos.actualizarSolo() && tienePermiso(); }

    /** Sola no ha podido (Android no deja dos seguidas, no hay sitio…): queda el aviso y lo intenta otro día. */
    static void apuntarFallo(Datos datos, String version) {
        datos.p.edit().putString("actualizacion_fallida", version).putLong("fallida_cuando", System.currentTimeMillis()).apply();
    }

    boolean haFallado(Nueva n) {
        return n.version.equals(datos.s("actualizacion_fallida"))
                && System.currentTimeMillis() - datos.p.getLong("fallida_cuando", 0) < 24 * 3600_000L;
    }

    /** Al salir de la app: la pone sin que te enteres. */
    void ponerSiEstaLista() {
        Nueva n = pendiente();
        if (n == null || ocupado || !sePoneSola() || haFallado(n)) return;
        File apk = new File(carpeta(), "Jarvis-" + n.version + ".apk");
        if (!apk.exists()) return;
        ocupado = true;
        new Thread(() -> {
            try {
                if (n.es(apk)) instalar(apk, n, false);
            } catch (Exception e) {
                Log.w("Jarvis", "actualizar sola", e);
                apuntarFallo(datos, n.version);
            } finally {
                ocupado = false;
            }
        }).start();
    }

    /** Lo has pedido tú («actualízate», el aviso o el botón): busca, pide el permiso si falta, descarga e instala. */
    void ahora(boolean buscarAntes) {
        if (ocupado) {
            avisar.accept("Ya estoy con la actualización.");
            return;
        }
        ocupado = true;
        new Thread(() -> {
            String decir = null;
            Nueva n = null;
            try {
                if (buscarAntes || pendiente() == null) apuntar(buscar());
                n = pendiente();
                if (n == null) {
                    decir = "Ya tienes la última versión (" + actual(a) + ").";
                } else if (!tienePermiso()) {
                    datos.p.edit().putLong("quiere_actualizar", System.currentTimeMillis()).commit();  // Android puede cerrar la app
                    decir = "Para actualizarme sin borrar nada, Android me pide un permiso: activa «Permitir de esta fuente» y vuelve.";
                    principal.post(this::pedirPermiso);
                } else {
                    datos.p.edit().remove("quiere_actualizar").commit();
                    String version = n.version;
                    principal.post(() -> avisar.accept("Me actualizo a la " + version + ". Me cierro un momento: vuelve a abrirme enseguida."));
                    instalar(descargar(carpeta(), n), n, true);
                }
            } catch (Exception e) {
                Log.w("Jarvis", "actualizar", e);
                decir = "No he podido actualizarme. ¿Tienes internet?";
            } finally {
                ocupado = false;
            }
            String texto = decir;
            if (texto != null) principal.post(() -> avisar.accept(texto));
        }).start();
    }

    private void pedirPermiso() {
        try {
            a.startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + a.getPackageName())));
        } catch (Exception e) {
            enNavegador(a);
        }
    }

    /** Al volver de dar el permiso, sigue con lo que estaba (aunque Android haya cerrado la app por el camino). */
    void seguirTrasElPermiso() {
        long cuando = datos.p.getLong("quiere_actualizar", 0);
        if (cuando == 0) return;
        if (System.currentTimeMillis() - cuando > 10 * 60_000L) datos.p.edit().remove("quiere_actualizar").apply();
        else if (tienePermiso()) ahora(false);
    }

    /** Si Android no deja de ninguna forma, se descarga con el navegador y se instala encima igual. */
    static void enNavegador(Context c) {
        c.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(DESCARGAS.replace("download/", "latest")))
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
    }

    private void instalar(File apk, Nueva n, boolean aMano) throws Exception {
        PackageInfo info = a.getPackageManager().getPackageArchiveInfo(apk.getPath(), 0);
        if (info == null || !a.getPackageName().equals(info.packageName)) throw new IOException("no es la app de Jarvis");
        PackageInstaller instalador = a.getPackageManager().getPackageInstaller();
        PackageInstaller.SessionParams p = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
        p.setAppPackageName(a.getPackageName());
        p.setSize(apk.length());
        if (Build.VERSION.SDK_INT >= 31) p.setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED);
        int id = instalador.createSession(p);
        try (PackageInstaller.Session s = instalador.openSession(id)) {
            try (InputStream de = new FileInputStream(apk); OutputStream en = s.openWrite("jarvis.apk", 0, apk.length())) {
                copiar(de, en);
                s.fsync(en);
            }
            Intent i = new Intent(a, AlInstalar.class).putExtra(AlInstalar.VERSION, n.version).putExtra(AlInstalar.A_MANO, aMano);
            int modo = PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0);
            s.commit(PendingIntent.getBroadcast(a, id, i, modo).getIntentSender());
        } catch (Exception e) {
            try {
                instalador.abandonSession(id);
            } catch (Exception ignorado) {
                // ya estaba cerrada
            }
            throw e;
        }
    }
}
