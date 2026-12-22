package es.jarvis.movil;

import android.Manifest;
import android.app.SearchManager;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.database.Cursor;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraManager;
import android.media.AudioManager;
import android.net.Uri;
import android.os.BatteryManager;
import android.provider.AlarmClock;
import android.provider.ContactsContract;
import android.provider.MediaStore;
import android.provider.Settings;
import android.view.KeyEvent;

import java.util.List;
import java.util.Locale;

/** Hace en el móvil lo que entiende Ordenes (o lo que pide la IA). */
final class Acciones {
    private final Context c;

    Acciones(Context contexto) { c = contexto; }

    /** ¿Hace falta el permiso de contactos para esto? */
    static boolean necesitaContactos(Ordenes.Accion a) {
        return ("llamar".equals(a.tipo) && !a.valor.matches("[+0-9 ]{3,}")) || "whatsapp".equals(a.tipo);
    }

    /** null si ha ido bien; si no, lo que hay que decir. */
    String hacer(Ordenes.Accion a, boolean ca) {
        try {
            switch (a.tipo) {
                case "alarma": return alarma(a, ca);
                case "temporizador": return temporizador(a, ca);
                case "linterna": return linterna("on".equals(a.valor), ca);
                case "volumen": return volumen(a.valor);
                case "bateria": return bateria(ca);
                case "multimedia": return multimedia(a.valor);
                case "camara":
                    abrir(new Intent(a.valor.equals("video") ? MediaStore.INTENT_ACTION_VIDEO_CAMERA
                            : MediaStore.INTENT_ACTION_STILL_IMAGE_CAMERA));
                    return null;
                case "mapa": return mapa(a.valor);
                case "ajuste": return ajuste(a.valor);
                case "llamar": return llamar(a.valor, ca);
                case "whatsapp": return whatsapp(a.valor, a.extra, ca);
                case "musica": return musica(a.valor, a.extra);
                case "buscar": return buscar(a.valor);
                case "web": return abrirUrl(a.valor.startsWith("http") ? a.valor : "https://" + a.valor);
                case "abrir": return abrirApp(a.valor, ca);
                default: return null;
            }
        } catch (ActivityNotFoundException e) {
            return ca ? "No tinc cap app per fer això." : "No tengo ninguna app para hacer eso.";
        } catch (SecurityException e) {
            return ca ? "Em falta un permís per fer això." : "Me falta un permiso para hacer eso.";
        } catch (RuntimeException e) {  // la IA ha mandado una hora o un número que no lo es, el móvil no deja…
            return ca ? "No he pogut fer això." : "No he podido hacer eso.";
        }
    }

    /** Lo que pide la IA ({"tipo": ..., "valor": ...}) como una Accion. */
    static Ordenes.Accion deIa(org.json.JSONObject j) {
        String tipo = j.optString("tipo"), valor = j.optString("valor");
        switch (tipo) {
            case "abrir_app": return new Ordenes.Accion("abrir", valor, "");
            case "abrir_web": return new Ordenes.Accion("web", valor, "");
            case "alarma": {
                String[] p = valor.split("\\|", 2);
                return new Ordenes.Accion("alarma", p[0].trim(), p.length > 1 ? p[1].trim() : "");
            }
            case "whatsapp": {
                String[] p = valor.split("\\|", 2);
                return new Ordenes.Accion("whatsapp", p[0].trim(), p.length > 1 ? p[1].trim() : "");
            }
            case "musica": {
                String[] p = valor.split("\\|", 2);
                return new Ordenes.Accion("musica", p[0].trim(), p.length > 1 ? p[1].trim().toLowerCase(Locale.ROOT) : "");
            }
            case "temporizador": case "llamar": case "buscar": case "linterna":
                return new Ordenes.Accion(tipo, valor, "");
            default: return null;
        }
    }

    private void abrir(Intent i) {
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        c.startActivity(i);
    }

    private String alarma(Ordenes.Accion a, boolean ca) {
        String[] hm = a.valor.split(":");
        int hora = Integer.parseInt(hm[0].trim()), minuto = hm.length > 1 ? Integer.parseInt(hm[1].trim()) : 0;
        if (hora < 0 || hora > 23 || minuto < 0 || minuto > 59) throw new IllegalArgumentException(a.valor);
        Intent i = new Intent(AlarmClock.ACTION_SET_ALARM)
                .putExtra(AlarmClock.EXTRA_HOUR, hora)
                .putExtra(AlarmClock.EXTRA_MINUTES, minuto)
                .putExtra(AlarmClock.EXTRA_SKIP_UI, true);
        if (!a.extra.isEmpty()) i.putExtra(AlarmClock.EXTRA_MESSAGE, a.extra);
        abrir(i);
        return null;
    }

    private String temporizador(Ordenes.Accion a, boolean ca) {
        Intent i = new Intent(AlarmClock.ACTION_SET_TIMER)
                .putExtra(AlarmClock.EXTRA_LENGTH, Integer.parseInt(a.valor.trim()))
                .putExtra(AlarmClock.EXTRA_SKIP_UI, true);
        if (!a.extra.isEmpty()) i.putExtra(AlarmClock.EXTRA_MESSAGE, a.extra);
        abrir(i);
        return null;
    }

    private String linterna(boolean encender, boolean ca) {
        CameraManager cm = (CameraManager) c.getSystemService(Context.CAMERA_SERVICE);
        try {
            for (String id : cm.getCameraIdList()) {
                Boolean flash = cm.getCameraCharacteristics(id).get(CameraCharacteristics.FLASH_INFO_AVAILABLE);
                if (Boolean.TRUE.equals(flash)) {
                    cm.setTorchMode(id, encender);
                    return null;
                }
            }
        } catch (Exception e) {
            return ca ? "No puc fer servir la llanterna ara." : "No puedo usar la linterna ahora.";
        }
        return ca ? "Aquest mòbil no té llanterna." : "Este móvil no tiene linterna.";
    }

    private String volumen(String que) {
        AudioManager am = (AudioManager) c.getSystemService(Context.AUDIO_SERVICE);
        if (que.matches("\\d+")) {
            int tope = am.getStreamMaxVolume(AudioManager.STREAM_MUSIC);
            am.setStreamVolume(AudioManager.STREAM_MUSIC, Math.round(tope * Integer.parseInt(que) / 100f), AudioManager.FLAG_SHOW_UI);
            return null;
        }
        int direccion = "subir".equals(que) ? AudioManager.ADJUST_RAISE
                : "bajar".equals(que) ? AudioManager.ADJUST_LOWER : AudioManager.ADJUST_MUTE;
        for (int i = 0; i < ("silencio".equals(que) ? 1 : 2); i++)
            am.adjustStreamVolume(AudioManager.STREAM_MUSIC, direccion, AudioManager.FLAG_SHOW_UI);
        return null;
    }

    private String bateria(boolean ca) {
        Intent b = c.registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        int nivel = b == null ? -1 : b.getIntExtra(BatteryManager.EXTRA_LEVEL, -1), de = b == null ? 100 : b.getIntExtra(BatteryManager.EXTRA_SCALE, 100);
        if (nivel < 0 || de <= 0) return ca ? "No ho puc mirar." : "No lo puedo mirar.";
        boolean cargando = b.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0) != 0;
        int p = Math.round(nivel * 100f / de);
        if (ca) return "Et queda un " + p + " %" + (cargando ? " i s'està carregant." : ".");
        if (En.activo) return "You have " + p + "% left" + (cargando ? " and it's charging." : ".");
        return "Te queda un " + p + " %" + (cargando ? " y se está cargando." : ".");
    }

    /** Como los botones de unos auriculares: vale para Spotify, YouTube Music y las demás. */
    private String multimedia(String que) {
        AudioManager am = (AudioManager) c.getSystemService(Context.AUDIO_SERVICE);
        int tecla = que.equals("siguiente") ? KeyEvent.KEYCODE_MEDIA_NEXT : que.equals("anterior") ? KeyEvent.KEYCODE_MEDIA_PREVIOUS
                : que.equals("pausa") ? KeyEvent.KEYCODE_MEDIA_PAUSE : KeyEvent.KEYCODE_MEDIA_PLAY;
        am.dispatchMediaKeyEvent(new KeyEvent(KeyEvent.ACTION_DOWN, tecla));
        am.dispatchMediaKeyEvent(new KeyEvent(KeyEvent.ACTION_UP, tecla));
        return null;
    }

    private String mapa(String donde) {
        try {
            abrir(new Intent(Intent.ACTION_VIEW, Uri.parse("google.navigation:q=" + Uri.encode(donde))));
            return null;
        } catch (ActivityNotFoundException e) {
            return abrirUrl("https://www.google.com/maps/dir/?api=1&destination=" + Uri.encode(donde));
        }
    }

    /** Android no deja que una app cambie esto: se abre donde se cambia. */
    private String ajuste(String que) {
        String donde = que.startsWith("wi") ? Settings.ACTION_WIFI_SETTINGS : que.equals("bluetooth") ? Settings.ACTION_BLUETOOTH_SETTINGS
                : que.matches("gps|ubicaci.*|location") ? Settings.ACTION_LOCATION_SOURCE_SETTINGS
                : que.matches("mod[oe] avio.*|airplane mode") ? Settings.ACTION_AIRPLANE_MODE_SETTINGS : Settings.ACTION_WIRELESS_SETTINGS;
        abrir(new Intent(donde));
        return null;
    }

    /** {nombre, número} del contacto que más se parece, o null. */
    String[] contacto(String nombre) {
        if (c.checkSelfPermission(Manifest.permission.READ_CONTACTS) != PackageManager.PERMISSION_GRANTED) return null;
        String buscado = Texto.normalizar(nombre);
        String[] mejor = null;
        int nivel = 0;
        try (Cursor cur = c.getContentResolver().query(ContactsContract.CommonDataKinds.Phone.CONTENT_URI,
                new String[]{ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME, ContactsContract.CommonDataKinds.Phone.NUMBER},
                null, null, null)) {
            if (cur == null) return null;
            while (cur.moveToNext()) {
                String n = cur.getString(0), numero = cur.getString(1);
                if (n == null || numero == null) continue;
                String nn = Texto.normalizar(n);
                int este = nn.equals(buscado) ? 3 : nn.startsWith(buscado + " ") ? 2
                        : (" " + nn + " ").contains(" " + buscado + " ") ? 1 : 0;
                if (este > nivel) {
                    nivel = este;
                    mejor = new String[]{n, numero};
                }
            }
        }
        return mejor;
    }

    private String llamar(String quien, boolean ca) {
        String numero = quien.matches("[+0-9 ]{3,}") ? quien.replace(" ", "") : null;
        if (numero == null) {
            String[] encontrado = contacto(quien);
            if (encontrado == null)
                return ca ? "No trobo «" + quien + "» als contactes." : "No encuentro a «" + quien + "» en tus contactos.";
            numero = encontrado[1];
        }
        abrir(new Intent(Intent.ACTION_DIAL, Uri.parse("tel:" + Uri.encode(numero))));  // tú le das a llamar
        return null;
    }

    private String whatsapp(String quien, String mensaje, boolean ca) {
        String[] encontrado = contacto(quien);
        if (encontrado != null) {
            String numero = encontrado[1].replaceAll("[^+0-9]", "");
            if (numero.startsWith("+")) numero = numero.substring(1);
            else if (numero.startsWith("00")) numero = numero.substring(2);
            else if (numero.length() == 9) numero = "34" + numero;  // sin prefijo: de España
            return abrirUrl("https://wa.me/" + numero + "?text=" + Uri.encode(mensaje));
        }
        Intent i = new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, mensaje)
                .setPackage("com.whatsapp");
        abrir(i);  // sin contacto: eliges tú a quién
        return null;
    }

    private String musica(String que, String app) {
        if (app.startsWith("youtube") && !app.equals("youtube music")) {
            return abrirUrl("https://www.youtube.com/results?search_query=" + Uri.encode(que));
        }
        Intent i = new Intent(MediaStore.INTENT_ACTION_MEDIA_PLAY_FROM_SEARCH)
                .putExtra(SearchManager.QUERY, que)
                .putExtra(MediaStore.EXTRA_MEDIA_FOCUS, "vnd.android.cursor.item/*");
        if (app.equals("spotify")) i.setPackage("com.spotify.music");
        else if (app.equals("youtube music")) i.setPackage("com.google.android.apps.youtube.music");
        try {
            abrir(i);
        } catch (ActivityNotFoundException e) {
            if (app.equals("spotify")) return abrirUrl("https://open.spotify.com/search/" + Uri.encode(que));
            return abrirUrl("https://music.youtube.com/search?q=" + Uri.encode(que));
        }
        return null;
    }

    private String buscar(String que) {
        try {
            abrir(new Intent(Intent.ACTION_WEB_SEARCH).putExtra(SearchManager.QUERY, que));
            return null;
        } catch (ActivityNotFoundException e) {
            return abrirUrl("https://www.google.com/search?q=" + Uri.encode(que));
        }
    }

    private String abrirUrl(String url) {
        abrir(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
        return null;
    }

    /** Las apps se llaman según el idioma del móvil: «càmera», «cámara» y «camera» son la misma. */
    private static final String[][] MISMA_APP = {
            {"camara", "camera", "camera"}, {"telefono", "telefon", "phone"}, {"mensajes", "missatges", "messages"},
            {"reloj", "rellotge", "clock"}, {"calendario", "calendari", "calendar"}, {"contactos", "contactes", "contacts"},
            {"galeria", "galeria", "gallery"}, {"fotos", "fotos", "photos"}, {"correo", "correu", "gmail"},
            {"mapas", "mapes", "maps"}, {"tienda", "botiga", "play store"}, {"notas", "notes", "keep"},
            {"archivos", "fitxers", "files"}, {"calculadora", "calculadora", "calculator"}, {"musica", "musica", "music"},
            {"grabadora", "gravadora", "recorder"}, {"navegador", "navegador", "chrome"}};

    private static String[] otrosNombres(String buscado) {
        for (String[] grupo : MISMA_APP)
            for (String n : grupo) if (n.equals(buscado)) return grupo;
        return new String[]{buscado};
    }

    private String abrirApp(String nombre, boolean ca) {
        String buscado = Texto.normalizar(nombre);
        if (buscado.isEmpty()) return ca ? "No sé quina app vols." : "No sé qué app quieres.";
        if (buscado.matches("ajustes|settings|configuracion|configuracio|ajustos|preferencias")) {
            abrir(new Intent(Settings.ACTION_SETTINGS));
            return null;
        }
        PackageManager pm = c.getPackageManager();
        List<ResolveInfo> apps = pm.queryIntentActivities(
                new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER), 0);
        String[] nombres = otrosNombres(buscado);
        ResolveInfo mejor = null;
        int nivel = 0;
        for (ResolveInfo r : apps) {
            String etiqueta = Texto.normalizar(String.valueOf(r.loadLabel(pm)));
            for (String b : nombres) {
                int este = etiqueta.equals(b) ? 3 : etiqueta.startsWith(b) ? 2
                        : (etiqueta.contains(b) || b.contains(etiqueta)) && etiqueta.length() > 2 ? 1 : 0;
                if (este > nivel) {
                    nivel = este;
                    mejor = r;
                }
            }
        }
        if (mejor != null) {
            Intent i = pm.getLaunchIntentForPackage(mejor.activityInfo.packageName);
            if (i != null) {
                abrir(i);
                return null;
            }
        }
        if (buscado.contains(".")) return abrirUrl("https://" + buscado.replace(" ", ""));
        return ca ? "No trobo cap app que es digui «" + nombre + "»." : "No encuentro ninguna app que se llame «" + nombre + "».";
    }
}
