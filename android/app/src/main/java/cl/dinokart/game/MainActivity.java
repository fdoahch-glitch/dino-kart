package cl.dinokart.game;

import android.content.ActivityNotFoundException;
import android.content.ContentValues;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.Settings;
import android.provider.MediaStore;
import android.view.Display;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import androidx.activity.EdgeToEdge;
import androidx.core.content.FileProvider;
import com.getcapacitor.BridgeActivity;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;

public class MainActivity extends BridgeActivity {
    private static final String RELEASE_PAGE =
            "https://github.com/fdoahch-glitch/dino-kart/releases/latest";
    private volatile boolean downloading = false;
    private SalaServer sala;
    private Faro faro;

    private synchronized Faro faro() {
        if (faro == null) faro = new Faro(this);
        return faro;
    }

    @Override
    public void onStop() {
        if (faro != null) faro.dejarDeBuscar();
        super.onStop();
    }

    @Override
    public void onDestroy() {
        if (faro != null) faro.cerrar();
        if (sala != null) sala.cerrar();
        sala = null;
        super.onDestroy();
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        getBridge().getWebView().addJavascriptInterface(new UpdateBridge(), "DinoKartNative");
    }

    private void notifyJs(final String state, final int pct) {
        runOnUiThread(new Runnable() {
            @Override
            public void run() {
                getBridge().getWebView().evaluateJavascript(
                        "window.__dkUpd&&window.__dkUpd('" + state + "'," + pct + ")", null);
            }
        });
    }

    private void installApk(File apk) {
        Uri uri = FileProvider.getUriForFile(this, getPackageName() + ".fileprovider", apk);
        Intent intent = new Intent(Intent.ACTION_VIEW);
        intent.setDataAndType(uri, "application/vnd.android.package-archive");
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
        startActivity(intent);
    }

    private static String readSums(String base) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(base + "SHA256SUMS.txt").openConnection();
        c.setConnectTimeout(15000);
        c.setReadTimeout(30000);
        c.setRequestProperty("User-Agent", "DinoKart");
        if (c.getResponseCode() != 200) throw new Exception("HTTP " + c.getResponseCode());
        try (InputStream in = c.getInputStream()) {
            java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream();
            byte[] b = new byte[4096];
            int n;
            while ((n = in.read(b)) > 0) {
                bo.write(b, 0, n);
                if (bo.size() > 65536) throw new Exception("lista de hashes demasiado grande");
            }
            return bo.toString("UTF-8");
        } finally {
            c.disconnect();
        }
    }

    private void download(String address) {
        File apk = null;
        try {
            File dir = new File(getCacheDir(), "update");
            if (!dir.exists() && !dir.mkdirs()) throw new Exception("sin carpeta");
            apk = new File(dir, "Dino-Kart-Chile.apk");
            if (apk.exists()) apk.delete();
            // Integridad: el hash esperado sale de SHA256SUMS.txt del mismo release.
            // (La autenticidad la exige Android: el APK debe venir firmado con la misma clave que la app instalada.)
            String base = address.substring(0, address.lastIndexOf('/') + 1);
            String name = address.substring(address.lastIndexOf('/') + 1);
            String expected = null;
            for (String line : readSums(base).split("\\r?\\n")) {
                line = line.trim();
                if (line.endsWith("  " + name) && line.length() > 66) {
                    expected = line.substring(0, 64).toLowerCase(java.util.Locale.ROOT);
                }
            }
            if (expected == null || !expected.matches("[0-9a-f]{64}")) throw new Exception("hash no publicado");
            java.security.MessageDigest md = java.security.MessageDigest.getInstance("SHA-256");
            HttpURLConnection conn = (HttpURLConnection) new URL(address).openConnection();
            conn.setInstanceFollowRedirects(true);
            conn.setConnectTimeout(15000);
            conn.setReadTimeout(30000);
            conn.setRequestProperty("User-Agent", "DinoKart");
            if (conn.getResponseCode() != 200) throw new Exception("HTTP " + conn.getResponseCode());
            long total = conn.getContentLengthLong();
            long got = 0;
            int last = -1;
            try (InputStream in = conn.getInputStream(); FileOutputStream out = new FileOutputStream(apk)) {
                byte[] buf = new byte[65536];
                int n;
                while ((n = in.read(buf)) > 0) {
                    out.write(buf, 0, n);
                    md.update(buf, 0, n);
                    got += n;
                    if (total > 0) {
                        int pct = (int) (got * 100 / total);
                        if (pct != last) {
                            last = pct;
                            notifyJs("progress", pct);
                        }
                    }
                }
            } finally {
                conn.disconnect();
            }
            if (total > 0 && got != total) throw new Exception("descarga incompleta");
            StringBuilder hex = new StringBuilder();
            for (byte x : md.digest()) hex.append(String.format("%02x", x));
            if (!hex.toString().equals(expected)) throw new Exception("el hash no coincide");
            notifyJs("installing", 100);
            installApk(apk);
        } catch (Exception error) {
            if (apk != null && apk.exists()) apk.delete();
            notifyJs("error", 0);
        } finally {
            downloading = false;
        }
    }

    private final class UpdateBridge {
        /** "Abrir sala en este aparato": los demás celulares de la red Wi-Fi entran a esta dirección. */
        @JavascriptInterface
        public String host() {
            try {
                if (sala == null) sala = new SalaServer(8080);
                faro().dejarDeBuscar();
                faro().anunciar(sala);
                return new org.json.JSONObject()
                        .put("ok", true)
                        .put("ips", new org.json.JSONArray(SalaServer.direcciones()))
                        .toString();
            } catch (Exception e) {
                android.util.Log.w("DinoKart", "No se pudo abrir la sala", e);
                return "{\"ok\":false}";
            }
        }

        /** Salas que se ven en la Wi-Fi; la primera llamada empieza a buscarlas. */
        @JavascriptInterface
        public String salas() {
            faro().buscar();
            return faro().salas();
        }

        @JavascriptInterface
        public void dejarDeBuscar() {
            faro().dejarDeBuscar();
        }

        /** Menú "compartir" de Android: texto y, si viene, una foto o video del juego. */
        @JavascriptInterface
        public void share(String text, String base64, String mime, String name) {
            try {
                Intent send = new Intent(Intent.ACTION_SEND);
                send.putExtra(Intent.EXTRA_TEXT, text);
                send.setType("text/plain");
                if (base64 != null && !base64.isEmpty() && base64.length() < 40_000_000
                        && name != null && name.matches("dino-kart\\.(jpg|mp4|webm)")) {
                    File dir = new File(getCacheDir(), "share");
                    if (!dir.exists() && !dir.mkdirs()) return;
                    File file = new File(dir, name);
                    try (OutputStream out = new FileOutputStream(file)) {
                        out.write(android.util.Base64.decode(base64, android.util.Base64.DEFAULT));
                    }
                    Uri uri = FileProvider.getUriForFile(
                            MainActivity.this, getPackageName() + ".fileprovider", file);
                    send.putExtra(Intent.EXTRA_STREAM, uri);
                    send.setClipData(android.content.ClipData.newRawUri("", uri));
                    send.setType(mime);
                    send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                }
                startActivity(Intent.createChooser(send, "Compartir"));
            } catch (Exception e) {
                android.util.Log.w("DinoKart", "No se pudo compartir", e);
            }
        }

        @JavascriptInterface
        public String saveDiagnostic(String filename, String content) {
            if (filename == null || !filename.matches("^DinoKart-Diagnostico-[0-9TZ_\\-]+\\.json$")
                    || content == null || content.length() > 30000000) {
                return "ERROR:datos de diagnóstico no válidos";
            }
            Uri uri = null;
            try {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    ContentValues values = new ContentValues();
                    values.put(MediaStore.Downloads.DISPLAY_NAME, filename);
                    values.put(MediaStore.Downloads.MIME_TYPE, "application/json");
                    values.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
                    values.put(MediaStore.Downloads.IS_PENDING, 1);
                    uri = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
                    if (uri == null) throw new Exception("no se pudo crear el archivo");
                    try (OutputStream out = getContentResolver().openOutputStream(uri)) {
                        if (out == null) throw new Exception("no se pudo abrir el archivo");
                        out.write(content.getBytes("UTF-8"));
                        out.flush();
                    }
                    ContentValues ready = new ContentValues();
                    ready.put(MediaStore.Downloads.IS_PENDING, 0);
                    getContentResolver().update(uri, ready, null, null);
                    return "OK:" + uri.toString();
                }
                File dir = getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
                if (dir == null || (!dir.exists() && !dir.mkdirs())) throw new Exception("sin carpeta de destino");
                File output = new File(dir, filename);
                try (FileOutputStream out = new FileOutputStream(output)) {
                    out.write(content.getBytes("UTF-8"));
                    out.flush();
                }
                return "OK:" + output.getAbsolutePath();
            } catch (Exception error) {
                if (uri != null) {
                    try { getContentResolver().delete(uri, null, null); } catch (Exception ignored) {}
                }
                return "ERROR:" + String.valueOf(error.getMessage());
            }
        }

        @JavascriptInterface
        public String saveDiagnosticImage(String filename, String base64) {
            if (filename == null || !filename.matches("^DinoKart-Captura-[A-Za-z0-9_-]+-p[0-9A-Za-z_-]+-[0-9]+\\.jpg$")
                    || base64 == null || base64.length() > 5000000) return "ERROR:imagen de diagnóstico no válida";
            Uri uri = null;
            try {
                byte[] bytes = android.util.Base64.decode(base64, android.util.Base64.DEFAULT);
                if (bytes.length == 0 || bytes.length > 3500000) throw new Exception("imagen fuera de tamaño");
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    ContentValues values = new ContentValues();
                    values.put(MediaStore.Images.Media.DISPLAY_NAME, filename);
                    values.put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg");
                    values.put(MediaStore.Images.Media.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/DinoKart-Diagnostico");
                    values.put(MediaStore.Images.Media.IS_PENDING, 1);
                    uri = getContentResolver().insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values);
                    if (uri == null) throw new Exception("no se pudo crear la imagen");
                    try (OutputStream out = getContentResolver().openOutputStream(uri)) { if (out == null) throw new Exception("no se pudo abrir la imagen"); out.write(bytes); out.flush(); }
                    ContentValues ready = new ContentValues(); ready.put(MediaStore.Images.Media.IS_PENDING, 0);
                    getContentResolver().update(uri, ready, null, null);
                    return "OK:" + uri.toString();
                }
                File dir = new File(getExternalFilesDir(Environment.DIRECTORY_PICTURES), "DinoKart-Diagnostico");
                if (!dir.exists() && !dir.mkdirs()) throw new Exception("sin carpeta de destino");
                File output = new File(dir, filename);
                try (FileOutputStream out = new FileOutputStream(output)) { out.write(bytes); out.flush(); }
                return "OK:" + output.getAbsolutePath();
            } catch (Exception error) {
                if (uri != null) { try { getContentResolver().delete(uri, null, null); } catch (Exception ignored) {} }
                return "ERROR:" + String.valueOf(error.getMessage());
            }
        }

        @JavascriptInterface
        public String getVersion() {
            return BuildConfig.VERSION_NAME;
        }

        /**
         * "Desbloquear FPS": pide a la pantalla su modo más rápido (90, 120 Hz...) o vuelve al del sistema.
         * Devuelve los Hz máximos de la pantalla.
         */
        @JavascriptInterface
        public int fpsPantalla(final boolean libre) {
            Display display = getWindowManager().getDefaultDisplay();
            Display.Mode actual = display.getMode();
            Display.Mode mejor = actual;
            for (Display.Mode m : display.getSupportedModes()) {
                if (m.getPhysicalWidth() == actual.getPhysicalWidth()
                        && m.getPhysicalHeight() == actual.getPhysicalHeight()
                        && m.getRefreshRate() > mejor.getRefreshRate()) {
                    mejor = m;
                }
            }
            final int modo = libre ? mejor.getModeId() : 0;
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    WindowManager.LayoutParams params = getWindow().getAttributes();
                    params.preferredDisplayModeId = modo;
                    getWindow().setAttributes(params);
                }
            });
            return Math.round(mejor.getRefreshRate());
        }

        @JavascriptInterface
        public String assetExt() {
            return ".apk";
        }

        @JavascriptInterface
        public boolean openLatestRelease() {
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(RELEASE_PAGE)));
                return true;
            } catch (ActivityNotFoundException error) {
                return false;
            }
        }

        @JavascriptInterface
        public void downloadAndInstall(final String address) {
            if (address == null || !address.matches("^https://github\\.com/fdoahch-glitch/dino-kart/releases/download/v[0-9.]+/[A-Za-z0-9._-]+\\.apk$") || downloading) return;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
                    && !getPackageManager().canRequestPackageInstalls()) {
                try {
                    startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                            Uri.parse("package:" + getPackageName())));
                } catch (ActivityNotFoundException error) {
                    // sin pantalla de permisos: se avisa igual
                }
                notifyJs("perm", 0);
                return;
            }
            downloading = true;
            notifyJs("progress", 0);
            new Thread(new Runnable() {
                @Override
                public void run() {
                    download(address);
                }
            }).start();
        }
    }
}
