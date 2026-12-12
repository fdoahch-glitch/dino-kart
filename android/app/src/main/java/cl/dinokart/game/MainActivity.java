package cl.dinokart.game;

import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.webkit.JavascriptInterface;
import androidx.activity.EdgeToEdge;
import androidx.core.content.FileProvider;
import com.getcapacitor.BridgeActivity;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;

public class MainActivity extends BridgeActivity {
    private static final String RELEASE_PAGE =
            "https://github.com/fdoahch-glitch/dino-kart/releases/latest";
    private static final String ASSET_PREFIX =
            "https://github.com/fdoahch-glitch/dino-kart/releases/download/";
    private volatile boolean downloading = false;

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

    private void download(String address) {
        try {
            File dir = new File(getCacheDir(), "update");
            if (!dir.exists() && !dir.mkdirs()) throw new Exception("sin carpeta");
            File apk = new File(dir, "Dino-Kart-Chile.apk");
            if (apk.exists()) apk.delete();
            HttpURLConnection conn = (HttpURLConnection) new URL(address).openConnection();
            conn.setInstanceFollowRedirects(true);
            conn.setConnectTimeout(15000);
            conn.setReadTimeout(30000);
            conn.setRequestProperty("User-Agent", "DinoKart");
            if (conn.getResponseCode() != 200) throw new Exception("HTTP " + conn.getResponseCode());
            long total = conn.getContentLengthLong();
            long got = 0;
            int last = -1;
            InputStream in = conn.getInputStream();
            FileOutputStream out = new FileOutputStream(apk);
            byte[] buf = new byte[65536];
            int n;
            while ((n = in.read(buf)) > 0) {
                out.write(buf, 0, n);
                got += n;
                if (total > 0) {
                    int pct = (int) (got * 100 / total);
                    if (pct != last) {
                        last = pct;
                        notifyJs("progress", pct);
                    }
                }
            }
            out.close();
            in.close();
            if (total > 0 && got != total) throw new Exception("descarga incompleta");
            notifyJs("installing", 100);
            installApk(apk);
        } catch (Exception error) {
            notifyJs("error", 0);
        } finally {
            downloading = false;
        }
    }

    private final class UpdateBridge {
        @JavascriptInterface
        public String getVersion() {
            return BuildConfig.VERSION_NAME;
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
            if (address == null || !address.startsWith(ASSET_PREFIX) || downloading) return;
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
