package __PKG__;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.*;
import java.io.IOException;
import java.util.ArrayList;

public class MainActivity extends Activity {
    static final String START = __START__;
    static final String HOST = __HOST__;
    WebView web;
    PermissionRequest webReq;
    GeolocationPermissions.Callback geoCb;
    String geoOrigin;
    ValueCallback<Uri[]> fileCb;

    boolean trusted(Uri u) { return "https".equals(u.getScheme()) && HOST.equals(u.getHost()); }
    boolean has(String p) { return checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED; }
    boolean declared(String p) {
        try {
            String[] all = getPackageManager().getPackageInfo(getPackageName(),
                PackageManager.GET_PERMISSIONS).requestedPermissions;
            if (all != null) for (String s : all) if (s.equals(p)) return true;
        } catch (PackageManager.NameNotFoundException e) { }
        return false;
    }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        web = new WebView(this);
        setContentView(web);
        showSplash();
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setGeolocationEnabled(true);
        s.setAllowFileAccess(false);

        web.setWebViewClient(new WebViewClient() {
            @Override public void onPageFinished(WebView v, String url) { hideSplash(); }
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                if (!"__LOCAL__".equals(u.getHost())) return null;
                String path = u.getPath().substring(1);
                if (path.isEmpty() || path.endsWith("/")) path += "index.html";
                String ext = path.substring(path.lastIndexOf('.') + 1).toLowerCase(java.util.Locale.ROOT);
                String mime = ext.equals("js") || ext.equals("mjs") ? "text/javascript"
                    : MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext);
                try { return new WebResourceResponse(mime, "UTF-8", getAssets().open(path)); }
                catch (IOException e) { return null; }
            }
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                if (trusted(r.getUrl())) return false;
                try { startActivity(new Intent(Intent.ACTION_VIEW, r.getUrl())); } catch (Exception e) { }
                return true;
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override public void onPermissionRequest(PermissionRequest r) {
                if (!trusted(r.getOrigin())) { r.deny(); return; }
                ArrayList<String> need = new ArrayList<>();
                for (String res : r.getResources()) {
                    String p = res.equals(PermissionRequest.RESOURCE_VIDEO_CAPTURE) ? Manifest.permission.CAMERA
                        : res.equals(PermissionRequest.RESOURCE_AUDIO_CAPTURE) ? Manifest.permission.RECORD_AUDIO : null;
                    if (p != null && declared(p) && !has(p)) need.add(p);
                }
                webReq = r;
                if (need.isEmpty()) grantWeb();
                else requestPermissions(need.toArray(new String[0]), 1);
            }
            @Override public void onGeolocationPermissionsShowPrompt(String o, GeolocationPermissions.Callback c) {
                String p = Manifest.permission.ACCESS_FINE_LOCATION;
                if (!trusted(Uri.parse(o)) || !declared(p)) { c.invoke(o, false, false); return; }
                if (has(p) || has(Manifest.permission.ACCESS_COARSE_LOCATION)) { c.invoke(o, true, false); return; }
                geoCb = c; geoOrigin = o;
                requestPermissions(new String[]{p, Manifest.permission.ACCESS_COARSE_LOCATION}, 2);
            }
            @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams fp) {
                if (fileCb != null) fileCb.onReceiveValue(null);
                fileCb = cb;
                try { startActivityForResult(fp.createIntent(), 3); }
                catch (Exception e) { fileCb = null; return false; }
                return true;
            }
        });
        if (declared(Manifest.permission.WAKE_LOCK))
            getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        // Minta semua izin yang dipilih saat pertama dibuka, lalu muat halaman
        ArrayList<String> ask = new ArrayList<>();
        for (String p : new String[]{Manifest.permission.CAMERA, Manifest.permission.RECORD_AUDIO,
                Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION,
                "android.permission.POST_NOTIFICATIONS", "android.permission.READ_MEDIA_IMAGES",
                "android.permission.READ_MEDIA_VIDEO", "android.permission.READ_MEDIA_AUDIO",
                Manifest.permission.READ_EXTERNAL_STORAGE, "android.permission.WRITE_EXTERNAL_STORAGE",
                "android.permission.BLUETOOTH_CONNECT"})
            if (declared(p) && !has(p)) ask.add(p);
        allFiles();
        if (ask.isEmpty()) start();
        else requestPermissions(ask.toArray(new String[0]), 4);
    }

    void grantWeb() {
        ArrayList<String> ok = new ArrayList<>();
        for (String res : webReq.getResources()) {
            if (res.equals(PermissionRequest.RESOURCE_VIDEO_CAPTURE) && has(Manifest.permission.CAMERA)) ok.add(res);
            if (res.equals(PermissionRequest.RESOURCE_AUDIO_CAPTURE) && has(Manifest.permission.RECORD_AUDIO)) ok.add(res);
        }
        if (ok.isEmpty()) webReq.deny(); else webReq.grant(ok.toArray(new String[0]));
        webReq = null;
    }

    @Override public void onRequestPermissionsResult(int code, String[] p, int[] r) {
        if (code == 4) start();
        if (code == 1 && webReq != null) grantWeb();
        if (code == 2 && geoCb != null) {
            geoCb.invoke(geoOrigin, has(Manifest.permission.ACCESS_FINE_LOCATION)
                || has(Manifest.permission.ACCESS_COARSE_LOCATION), false);
            geoCb = null;
        }
    }

    @Override protected void onActivityResult(int code, int result, Intent data) {
        if (code == 3 && fileCb != null) {
            fileCb.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(result, data));
            fileCb = null;
        }
    }

    // Android 11 ke atas: akses semua file diaktifkan pengguna lewat layar Pengaturan
    void allFiles() {
        if (android.os.Build.VERSION.SDK_INT < 30 || !declared("android.permission.MANAGE_EXTERNAL_STORAGE")) return;
        try {
            if ((Boolean) android.os.Environment.class.getMethod("isExternalStorageManager").invoke(null)) return;
            startActivity(new Intent("android.settings.MANAGE_APP_ALL_FILES_ACCESS_PERMISSION",
                    Uri.parse("package:" + getPackageName())));
        } catch (Exception e) { /* perangkat tidak menyediakan layar ini */ }
    }

    android.view.View splash;
    WebView intro; // splash HTML
    long shownAt;

    // Splash layar penuh: foto atau halaman HTML, hanya jika dipilih saat APK dibuat
    void showSplash() {
        if (exists("w2a_splash.html")) {
            intro = new WebView(this);
            WebSettings s = intro.getSettings();
            s.setJavaScriptEnabled(true);
            s.setUseWideViewPort(true);
            s.setLoadWithOverviewMode(true); // halaman lebar 1080 dikecilkan pas ke layar
            intro.setBackgroundColor(0xff000000);
            intro.setVerticalScrollBarEnabled(false);
            intro.setHorizontalScrollBarEnabled(false);
            splash = intro;
        } else {
            try (java.io.InputStream in = getAssets().open("w2a_splash.jpg")) {
                android.widget.ImageView image = new android.widget.ImageView(this);
                android.graphics.Bitmap photo = android.graphics.BitmapFactory.decodeStream(in);
                image.setImageBitmap(photo);
                image.setScaleType(android.widget.ImageView.ScaleType.FIT_CENTER);
                image.setBackgroundColor(photo.getPixel(0, 0) | 0xff000000); // sisi kosong senada foto
                splash = image;
            } catch (IOException e) { return; }
        }
        splash.setClickable(true);
        addContentView(splash, new android.view.ViewGroup.LayoutParams(-1, -1));
    }

    boolean exists(String name) {
        try (java.io.InputStream in = getAssets().open(name)) { return true; }
        catch (IOException e) { return false; }
    }

    void start() {
        shownAt = android.os.SystemClock.uptimeMillis();
        if (intro != null) intro.loadUrl("file:///android_asset/w2a_splash.html");
        web.loadUrl(START);
        if (splash != null) splash.postDelayed(new Runnable() {
            public void run() { fadeSplash(); }
        }, 8000); // batas jika halaman lambat
    }

    // Foto tampil 2,5 detik, HTML 3 detik
    void hideSplash() {
        if (splash == null) return;
        long wait = (intro != null ? 3000 : 2500) - (android.os.SystemClock.uptimeMillis() - shownAt);
        splash.postDelayed(new Runnable() {
            public void run() { fadeSplash(); }
        }, Math.max(0, wait));
    }

    void fadeSplash() {
        if (splash == null) return;
        final android.view.View view = splash;
        splash = null;
        view.animate().alpha(0f).setDuration(350).withEndAction(new Runnable() {
            public void run() {
                ((android.view.ViewGroup) view.getParent()).removeView(view);
                if (view instanceof WebView) ((WebView) view).destroy();
                intro = null;
            }
        });
    }

    @Override public void onBackPressed() {
        if (web.canGoBack()) web.goBack(); else super.onBackPressed();
    }
}
