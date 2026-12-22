package es.jarvis.movil;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.SocketTimeoutException;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Base64;
import java.util.Locale;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/**
 * Hablar con Jarvis del PC por la wifi de casa (ver movil.py en el PC: es el mismo protocolo).
 * El código de 12 letras no viaja nunca: con él salen una clave para cifrar y otra para firmar.
 */
final class Enlace {
    static final int PUERTO = 47823;
    static final String LETRAS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";

    static final String HORA_MALA = "La hora del móvil y la del PC no coinciden. Pon las dos en automático.";

    final byte[] cifrar, firmar;
    String ip;
    int puerto;

    Enlace(String codigo, String ip, int puerto) {
        byte[][] k = claves(codigo);
        cifrar = k[0];
        firmar = k[1];
        this.ip = ip;
        this.puerto = puerto > 0 ? puerto : PUERTO;
    }

    static String limpiarCodigo(String codigo) {
        StringBuilder b = new StringBuilder();
        for (char c : (codigo == null ? "" : codigo).toUpperCase(Locale.ROOT).toCharArray())
            if (LETRAS.indexOf(c) >= 0) b.append(c);
        return b.toString();
    }

    static byte[][] claves(String codigo) {
        try {
            byte[] base = MessageDigest.getInstance("SHA-256")
                    .digest(("jarvis-movil-1:" + limpiarCodigo(codigo)).getBytes(StandardCharsets.UTF_8));
            return new byte[][]{hmac(base, "cifrar".getBytes(StandardCharsets.UTF_8)),
                    hmac(base, "firmar".getBytes(StandardCharsets.UTF_8))};
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }

    static byte[] hmac(byte[] clave, byte[] datos) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(clave, "HmacSHA256"));
            return mac.doFinal(datos);
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }

    static byte[] flujo(byte[] clave, byte[] nonce, int largo) {
        byte[] salida = new byte[largo];
        int hecho = 0;
        for (int i = 0; hecho < largo; i++) {
            byte[] entrada = new byte[nonce.length + 4];
            System.arraycopy(nonce, 0, entrada, 0, nonce.length);
            entrada[nonce.length] = (byte) (i >>> 24);
            entrada[nonce.length + 1] = (byte) (i >>> 16);
            entrada[nonce.length + 2] = (byte) (i >>> 8);
            entrada[nonce.length + 3] = (byte) i;
            byte[] bloque = hmac(clave, entrada);
            int n = Math.min(bloque.length, largo - hecho);
            System.arraycopy(bloque, 0, salida, hecho, n);
            hecho += n;
        }
        return salida;
    }

    static String hex(byte[] b) {
        StringBuilder s = new StringBuilder();
        for (byte x : b) s.append(String.format(Locale.ROOT, "%02x", x & 0xff));
        return s.toString();
    }

    static byte[] deHex(String s) {
        if (s.length() % 2 != 0) throw new IllegalArgumentException("hex");
        byte[] b = new byte[s.length() / 2];
        for (int i = 0; i < b.length; i++) b[i] = (byte) Integer.parseInt(s.substring(2 * i, 2 * i + 2), 16);
        return b;
    }

    static String firma(byte[] clave, String... partes) {
        return hex(hmac(clave, String.join("|", partes).getBytes(StandardCharsets.UTF_8)));
    }

    private static final SecureRandom AZAR = new SecureRandom();

    JSONObject sellar(JSONObject datos) throws Exception {
        byte[] nonce = new byte[16];
        AZAR.nextBytes(nonce);
        byte[] texto = datos.toString().getBytes(StandardCharsets.UTF_8);
        byte[] f = flujo(cifrar, nonce, texto.length);
        for (int i = 0; i < texto.length; i++) texto[i] ^= f[i];
        String c = Base64.getEncoder().encodeToString(texto);
        String t = String.valueOf(System.currentTimeMillis()), n = hex(nonce);
        return new JSONObject().put("v", 1).put("t", t).put("n", n).put("c", c).put("m", firma(firmar, "v1", t, n, c));
    }

    /** Abre la respuesta del PC a la pregunta con ese nonce. Falla si no viene del PC con nuestro código. */
    JSONObject abrir(JSONObject sobre, String enRespuestaA) throws Exception {
        String t = sobre.getString("t"), n = sobre.getString("n"), c = sobre.getString("c"), m = sobre.getString("m");
        String esperada = firma(firmar, "v1r", enRespuestaA, t, n, c);
        if (!MessageDigest.isEqual(esperada.getBytes(StandardCharsets.UTF_8), m.getBytes(StandardCharsets.UTF_8)))
            throw new SinPc("La respuesta no viene de tu PC.", false);
        if (Math.abs(Long.parseLong(t) - System.currentTimeMillis()) > 120_000)
            throw new SinPc(HORA_MALA, false);
        byte[] cifrado = Base64.getDecoder().decode(c);
        byte[] f = flujo(cifrar, deHex(n), cifrado.length);
        for (int i = 0; i < cifrado.length; i++) cifrado[i] ^= f[i];
        return new JSONObject(new String(cifrado, StandardCharsets.UTF_8));
    }

    /** Error con un texto que se puede decir en voz alta. */
    static final class SinPc extends IOException {
        final boolean codigoMalo;

        SinPc(String texto, boolean codigoMalo) {
            super(texto);
            this.codigoMalo = codigoMalo;
        }
    }

    JSONObject enviar(JSONObject datos, int segundos) throws Exception {
        if (ip == null || ip.isEmpty()) throw new SinPc("No sé dónde está tu PC.", false);
        JSONObject sobre = sellar(datos);
        HttpURLConnection con = (HttpURLConnection) new URL("http://" + ip + ":" + puerto + "/jarvis").openConnection();
        con.setConnectTimeout(2500);
        con.setReadTimeout(segundos * 1000);
        con.setRequestMethod("POST");
        con.setDoOutput(true);
        con.setRequestProperty("Content-Type", "application/json");
        byte[] cuerpo = sobre.toString().getBytes(StandardCharsets.UTF_8);
        con.setFixedLengthStreamingMode(cuerpo.length);
        try {
            try (OutputStream o = con.getOutputStream()) {
                o.write(cuerpo);
            }
            int codigo = con.getResponseCode();
            if (codigo == 403 && con.getErrorStream() != null && leer(con.getErrorStream()).contains("\"hora\""))
                throw new SinPc(HORA_MALA, false);
            if (codigo == 403) throw new SinPc("El código no coincide con el del PC. Míralo en Ajustes, «Jarvis en el móvil».", true);
            if (codigo == 429) throw new SinPc("El PC ha visto demasiados intentos con un código malo. Espera un minuto.", false);
            if (codigo != 200) throw new SinPc("El PC ha contestado con un error (" + codigo + ").", false);
            return abrir(new JSONObject(leer(con.getInputStream())), sobre.getString("n"));
        } catch (SocketTimeoutException e) {
            throw new SinPc("Tu PC tarda demasiado en contestar.", false);
        } catch (SinPc e) {
            throw e;
        } catch (IOException e) {
            throw new SinPc("No encuentro tu PC. ¿Está encendido, con Jarvis abierto y en la misma wifi?", false);
        } finally {
            con.disconnect();
        }
    }

    static String leer(InputStream entrada) throws IOException {
        ByteArrayOutputStream b = new ByteArrayOutputStream();
        byte[] trozo = new byte[8192];
        int n;
        while ((n = entrada.read(trozo)) > 0) {
            b.write(trozo, 0, n);
            if (b.size() > 1_000_000) throw new IOException("demasiado grande");
        }
        return b.toString("UTF-8");
    }

    /** {ip, puerto, nombre} del primer Jarvis que conteste en la wifi, o null. */
    static String[] buscar(int milisegundos) {
        try (DatagramSocket s = new DatagramSocket()) {
            s.setBroadcast(true);
            s.setSoTimeout(milisegundos);
            byte[] pregunta = "jarvis-busca".getBytes(StandardCharsets.UTF_8);
            s.send(new DatagramPacket(pregunta, pregunta.length, InetAddress.getByName("255.255.255.255"), PUERTO));
            byte[] buf = new byte[256];
            DatagramPacket r = new DatagramPacket(buf, buf.length);
            s.receive(r);
            String texto = new String(r.getData(), 0, r.getLength(), StandardCharsets.UTF_8);
            if (!texto.startsWith("jarvis-aqui ")) return null;
            String[] partes = texto.split(" ", 3);
            return new String[]{r.getAddress().getHostAddress(), partes[1], partes.length > 2 ? partes[2] : "PC"};
        } catch (Exception e) {
            return null;
        }
    }
}
