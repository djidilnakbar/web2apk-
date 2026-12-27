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
    static final boolean BACKGROUND = __BACKGROUND__, AWAKE = __AWAKE__;
    static MainActivity current; // dipakai tombol "Hentikan" di notifikasi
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
        current = this;
        // Jika izin latar belakang aktif, halaman tetap dianggap terlihat agar skripnya terus berjalan
        web = new WebView(this) {
            @Override protected void onWindowVisibilityChanged(int v) {
                super.onWindowVisibilityChanged(BACKGROUND ? android.view.View.VISIBLE : v);
            }
        };
        if (BACKGROUND && android.os.Build.VERSION.SDK_INT >= 26)
            web.setRendererPriorityPolicy(WebView.RENDERER_PRIORITY_IMPORTANT, false);
        web.setBackgroundColor(BG);
        setContentView(web);
        showSplash();
        if (splash == null) holdIcon(false); // tanpa splash pilihan: layar ikon ditahan
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setGeolocationEnabled(true);
        s.setAllowFileAccess(false);

        web.setWebViewClient(new WebViewClient() {
            @Override public void onPageFinished(WebView v, String url) { pageReady(); }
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
        if (AWAKE)
            getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        // Halaman baru dimuat setelah semua izin yang dipilih diberikan
        ArrayList<String> ask = missing();
        if (ask.isEmpty() && !needAllFiles()) start();
        else if (ask.isEmpty()) showGate(false);
        else requestPermissions(ask.toArray(new String[0]), 4);
    }

    // Izin terpilih yang belum diberikan, hanya yang memang ada di versi Android ini
    ArrayList<String> missing() {
        int v = android.os.Build.VERSION.SDK_INT;
        String[][] all = {{"CAMERA", "24", "99"}, {"RECORD_AUDIO", "24", "99"},
            {"ACCESS_FINE_LOCATION", "24", "99"}, {"ACCESS_COARSE_LOCATION", "24", "99"},
            {"POST_NOTIFICATIONS", "33", "99"}, {"READ_MEDIA_IMAGES", "33", "99"},
            {"READ_MEDIA_VIDEO", "33", "99"}, {"READ_MEDIA_AUDIO", "33", "99"},
            {"READ_EXTERNAL_STORAGE", "24", "32"}, {"WRITE_EXTERNAL_STORAGE", "24", "29"},
            {"BLUETOOTH_CONNECT", "31", "99"}};
        ArrayList<String> out = new ArrayList<>();
        for (String[] e : all) {
            String p = "android.permission." + e[0];
            if (v >= Integer.parseInt(e[1]) && v <= Integer.parseInt(e[2]) && declared(p) && !has(p)) out.add(p);
        }
        // Lokasi perkiraan sudah cukup
        if (has(Manifest.permission.ACCESS_COARSE_LOCATION)) out.remove(Manifest.permission.ACCESS_FINE_LOCATION);
        return out;
    }

    boolean needAllFiles() {
        if (android.os.Build.VERSION.SDK_INT < 30 || !declared("android.permission.MANAGE_EXTERNAL_STORAGE")) return false;
        try {
            return !(Boolean) android.os.Environment.class.getMethod("isExternalStorageManager").invoke(null);
        } catch (Exception e) { return false; }
    }

    String label(String p) {
        if (p.endsWith("CAMERA")) return "Kamera";
        if (p.endsWith("RECORD_AUDIO")) return "Mikrofon";
        if (p.endsWith("LOCATION")) return "Lokasi";
        if (p.endsWith("NOTIFICATIONS")) return "Notifikasi";
        if (p.contains("READ_MEDIA")) return "Foto dan media";
        if (p.endsWith("STORAGE")) return "Penyimpanan";
        return "Perangkat sekitar";
    }

    android.view.View gate;

    int dp(int n) { return Math.round(n * getResources().getDisplayMetrics().density); }

    android.widget.TextView text(String value, int sp, int color) {
        android.widget.TextView t = new android.widget.TextView(this);
        t.setText(value);
        t.setTextSize(sp);
        t.setTextColor(color);
        t.setGravity(android.view.Gravity.CENTER);
        t.setPadding(0, dp(8), 0, dp(8));
        return t;
    }

    android.widget.TextView button(String value, int color, int fill, android.view.View.OnClickListener click) {
        android.widget.TextView t = text(value, 16, color);
        t.setPadding(dp(16), dp(14), dp(16), dp(14));
        android.graphics.drawable.GradientDrawable shape = new android.graphics.drawable.GradientDrawable();
        shape.setColor(fill);
        shape.setCornerRadius(dp(14));
        t.setBackground(shape);
        t.setClickable(true);
        t.setFocusable(true);
        t.setOnClickListener(click);
        return t;
    }

    void showGate(final boolean toSettings) {
        releaseIcon();
        hideGate();
        int ink = barFlags() != 0 ? 0xff161616 : 0xffffffff;
        final boolean files = missing().isEmpty();
        java.util.LinkedHashSet<String> names = new java.util.LinkedHashSet<>();
        for (String p : missing()) names.add(label(p));
        if (needAllFiles()) names.add("Akses semua file");

        android.widget.LinearLayout box = new android.widget.LinearLayout(this);
        box.setOrientation(android.widget.LinearLayout.VERTICAL);
        box.setGravity(android.view.Gravity.CENTER);
        box.setPadding(dp(32), dp(32), dp(32), dp(32));
        box.setBackgroundColor(BG);
        box.setClickable(true);
        android.widget.ImageView icon = new android.widget.ImageView(this);
        icon.setImageDrawable(getApplicationInfo().loadIcon(getPackageManager()));
        box.addView(icon, dp(88), dp(88));
        box.addView(text("Izin diperlukan", 22, ink));
        box.addView(text("Izinkan akses berikut untuk melanjutkan.", 14, ink));
        box.addView(text(android.text.TextUtils.join("\n", names), 16, ink));
        android.widget.LinearLayout.LayoutParams wide = new android.widget.LinearLayout.LayoutParams(-1, -2);
        wide.topMargin = dp(20);
        final boolean settings = toSettings || files;
        box.addView(button(settings ? "Buka Pengaturan" : "Izinkan akses", 0xff17130a, 0xffd8b56a,
            new android.view.View.OnClickListener() {
                public void onClick(android.view.View view) {
                    if (files) openSettings("android.settings.MANAGE_APP_ALL_FILES_ACCESS_PERMISSION");
                    else if (toSettings) openSettings("android.settings.APPLICATION_DETAILS_SETTINGS");
                    else requestPermissions(missing().toArray(new String[0]), 4);
                }
            }), wide);
        box.addView(button("Keluar", ink, 0x00000000, new android.view.View.OnClickListener() {
            public void onClick(android.view.View view) { finish(); }
        }), new android.widget.LinearLayout.LayoutParams(-1, -2));

        android.widget.ScrollView page = new android.widget.ScrollView(this);
        page.setFillViewport(true);
        page.setBackgroundColor(BG);
        page.addView(box, new android.widget.FrameLayout.LayoutParams(-1, -1));
        addContentView(page, new android.view.ViewGroup.LayoutParams(-1, -1));
        gate = page;
    }

    void openSettings(String action) {
        try { startActivity(new Intent(action, Uri.parse("package:" + getPackageName()))); }
        catch (Exception e) { /* perangkat tidak menyediakan layar ini */ }
    }

    void hideGate() {
        if (gate == null) return;
        ((android.view.ViewGroup) gate.getParent()).removeView(gate);
        gate = null;
    }

    void openApp() {
        hideGate();
        if (splash == null) holdIcon(true); // tanpa layar polos selagi website dimuat
        start();
    }

    @Override protected void onResume() {
        super.onResume();
        if (gate != null && missing().isEmpty() && !needAllFiles()) openApp(); // kembali dari Pengaturan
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
        if (code == 4) {
            boolean blocked = false; // ditolak permanen: hanya bisa diaktifkan lewat Pengaturan
            for (String name : missing()) if (!shouldShowRequestPermissionRationale(name)) blocked = true;
            if (!missing().isEmpty() || needAllFiles()) showGate(blocked);
            else if (gate != null) openApp();
            else start();
        }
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

    // Splash layar penuh tampil 2-3 detik (sesuai kesiapan website), sudah termasuk efek memudar
    static final int SPLASH_MIN_MS = 2000, SPLASH_MAX_MS = 3000, FADE_MS = 300;
    long splashStart;
    boolean fading;
    android.view.View splash, loadingBar;
    WebView intro; // splash HTML
    boolean started, splashReady, counting, pageDone;
    Integer appOrientation; // orientasi aplikasi, dikembalikan setelah splash foto

    // Foto atau halaman HTML, hanya jika dipilih saat APK dibuat
    void showSplash() {
        if (exists("w2a_splash.html")) {
            intro = new WebView(this);
            WebSettings s = intro.getSettings();
            s.setJavaScriptEnabled(true);
            s.setUseWideViewPort(true);
            s.setLoadWithOverviewMode(true); // halaman lebar 1080 dikecilkan pas ke layar
            intro.setBackgroundColor(BG);
            intro.setVerticalScrollBarEnabled(false);
            intro.setHorizontalScrollBarEnabled(false);
            intro.setWebViewClient(new WebViewClient() {
                @Override public void onPageFinished(WebView v, String url) { readySplash(); }
            });
            splash = intro;
        } else {
            try (java.io.InputStream in = getAssets().open("w2a_splash.jpg")) {
                android.graphics.Bitmap photo = android.graphics.BitmapFactory.decodeStream(in);
                if (photo == null) return;
                android.widget.ImageView image = new android.widget.ImageView(this);
                image.setImageBitmap(photo);
                // Seluruh foto mengisi seluruh layar: tanpa potong, tanpa zoom, tanpa ruang kosong
                image.setScaleType(android.widget.ImageView.ScaleType.FIT_XY);
                // Foto 1080 x 1920 selalu ditampilkan tegak
                appOrientation = getRequestedOrientation();
                setRequestedOrientation(android.content.pm.ActivityInfo.SCREEN_ORIENTATION_PORTRAIT);
                splash = image;
                splashReady = true;
            } catch (IOException e) { return; }
        }
        splash.setClickable(true);
        fullScreen(true);
        addContentView(splash, new android.view.ViewGroup.LayoutParams(-1, -1));
    }

    boolean exists(String name) {
        try (java.io.InputStream in = getAssets().open(name)) { return true; }
        catch (IOException e) { return false; }
    }

    // Bilah status dan navigasi disembunyikan selama splash
    void fullScreen(boolean on) {
        if (android.os.Build.VERSION.SDK_INT >= 28) {
            android.view.WindowManager.LayoutParams lp = getWindow().getAttributes();
            lp.layoutInDisplayCutoutMode = on ? 1 : 0; // pakai juga area poni kamera
            getWindow().setAttributes(lp);
        }
        getWindow().getDecorView().setSystemUiVisibility(on
            ? android.view.View.SYSTEM_UI_FLAG_FULLSCREEN
                | android.view.View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | android.view.View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                | android.view.View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | android.view.View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | android.view.View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
            : barFlags());
    }

    // Warna latar mengikuti splash; latar terang memakai ikon bilah yang gelap
    static final int BG = __BG__;

    int barFlags() {
        boolean light = 0.299 * ((BG >> 16) & 255) + 0.587 * ((BG >> 8) & 255) + 0.114 * (BG & 255) > 150;
        return light ? 0x2000 | 0x10 : 0; // LIGHT_STATUS_BAR | LIGHT_NAVIGATION_BAR
    }

    void start() {
        if (started) return;
        started = true;
        if (BACKGROUND) keepRunning();
        web.loadUrl(START); // website dimuat di belakang splash
        if (holding) web.postDelayed(new Runnable() {
            public void run() { releaseIcon(); }
        }, HOLD_MAX_MS); // jaringan sangat lambat: jangan tertahan selamanya
        if (intro == null) { countSplash(); return; }
        intro.loadUrl("file:///android_asset/w2a_splash.html");
        intro.postDelayed(new Runnable() {
            public void run() { readySplash(); }
        }, 1500); // cadangan jika halaman splash tidak melapor selesai
    }

    void readySplash() {
        splashReady = true;
        countSplash();
    }

    // Hitungan baru berjalan saat splash benar-benar terlihat, bukan di balik dialog izin
    void countSplash() {
        if (splash == null || counting || !started || !splashReady || !hasWindowFocus()) return;
        counting = true;
        splash.postDelayed(new Runnable() {
            public void run() { fadeSplash(); }
        }, SPLASH_MAX_MS - FADE_MS); // batas paling lama
        splashStart = android.os.SystemClock.uptimeMillis();
        splash.postDelayed(new Runnable() {
            public void run() { if (pageDone) fadeSplash(); }
        }, SPLASH_MIN_MS - FADE_MS); // website sudah siap: langsung masuk
    }

    @Override public void onWindowFocusChanged(boolean focus) {
        super.onWindowFocusChanged(focus);
        if (focus) countSplash();
    }

    void fadeSplash() {
        if (splash == null || fading) return;
        fading = true;
        final android.view.View view = splash;
        if (!pageDone) showLoading(); // website lambat: garis pemuatan tipis, bukan layar kosong
        view.animate().alpha(0f).setDuration(FADE_MS)
            .setInterpolator(new android.view.animation.AccelerateDecelerateInterpolator());
        // Dilepas lewat pewaktu sendiri: durasi tetap terjaga walau animasi perangkat dimatikan
        view.postDelayed(new Runnable() {
            public void run() {
                ((android.view.ViewGroup) view.getParent()).removeView(view);
                if (view instanceof WebView) ((WebView) view).destroy();
                splash = null;
                intro = null;
                fullScreen(false);
                if (appOrientation != null) setRequestedOrientation(appOrientation);
            }
        }, FADE_MS);
    }

    static final int HOLD_MAX_MS = 10000, PAINT_MS = 300;
    boolean holding;
    android.view.View iconCover; // pengganti layar ikon untuk Android 11 ke bawah

    // Layar ikon tetap tampil sampai website siap, tanpa jeda layar polos
    void holdIcon(boolean useCover) {
        holding = true;
        if (!useCover && android.os.Build.VERSION.SDK_INT >= 31) {
            // Android 12+: layar ikon bawaan sistem tidak dilepas selama belum ada gambar pertama
            final android.view.View root = findViewById(android.R.id.content);
            root.getViewTreeObserver().addOnPreDrawListener(new android.view.ViewTreeObserver.OnPreDrawListener() {
                @Override public boolean onPreDraw() {
                    if (holding) return false;
                    root.getViewTreeObserver().removeOnPreDrawListener(this);
                    return true;
                }
            });
            return;
        }
        android.widget.FrameLayout cover = new android.widget.FrameLayout(this);
        cover.setBackgroundColor(BG);
        cover.setClickable(true);
        android.widget.ImageView icon = new android.widget.ImageView(this);
        icon.setImageDrawable(getApplicationInfo().loadIcon(getPackageManager()));
        int size = Math.round(160 * getResources().getDisplayMetrics().density);
        cover.addView(icon, new android.widget.FrameLayout.LayoutParams(size, size, android.view.Gravity.CENTER));
        addContentView(cover, new android.view.ViewGroup.LayoutParams(-1, -1));
        iconCover = cover;
    }

    void releaseIcon() {
        if (!holding) return;
        holding = false;
        if (iconCover != null) {
            ((android.view.ViewGroup) iconCover.getParent()).removeView(iconCover);
            iconCover = null;
        } else findViewById(android.R.id.content).invalidate();
    }

    void showLoading() {
        android.widget.ProgressBar bar = new android.widget.ProgressBar(this, null,
                android.R.attr.progressBarStyleHorizontal);
        bar.setIndeterminate(true);
        int height = Math.round(4 * getResources().getDisplayMetrics().density);
        addContentView(bar, new android.view.ViewGroup.LayoutParams(-1, height));
        loadingBar = bar;
    }

    void pageReady() {
        pageDone = true;
        if (holding) web.postDelayed(new Runnable() {
            public void run() { releaseIcon(); }
        }, PAINT_MS); // beri waktu halaman tergambar
        if (counting && android.os.SystemClock.uptimeMillis() - splashStart >= SPLASH_MIN_MS - FADE_MS) fadeSplash();
        if (loadingBar != null) loadingBar.setVisibility(android.view.View.GONE);
    }

    @Override public void onBackPressed() {
        if (holding || gate != null) { super.onBackPressed(); return; }
        if (splash != null) return; // tombol kembali diabaikan selama splash
        if (web.canGoBack()) web.goBack();
        else if (BACKGROUND) moveTaskToBack(true); // diperkecil, bukan ditutup
        else super.onBackPressed();
    }

    // Layanan latar depan + pengecualian hemat baterai
    void keepRunning() {
        Intent service = new Intent(this, KeepAlive.class);
        try {
            if (android.os.Build.VERSION.SDK_INT >= 26) startForegroundService(service);
            else startService(service);
            android.os.PowerManager power = (android.os.PowerManager) getSystemService(POWER_SERVICE);
            if (!power.isIgnoringBatteryOptimizations(getPackageName()))
                startActivity(new Intent(android.provider.Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS,
                        Uri.parse("package:" + getPackageName())));
        } catch (Exception e) { /* perangkat membatasi layanan atau layar pengaturan */ }
    }

    @Override protected void onDestroy() {
        if (current == this) {
            current = null;
            if (BACKGROUND) stopService(new Intent(this, KeepAlive.class));
        }
        super.onDestroy();
    }

    public static class KeepAlive extends android.app.Service {
        static final String STOP = "w2a.STOP", CHANNEL = "w2a_background";
        android.os.PowerManager.WakeLock lock;

        @Override public android.os.IBinder onBind(Intent i) { return null; }

        @Override public int onStartCommand(Intent i, int flags, int id) {
            if (i != null && STOP.equals(i.getAction())) {
                if (current != null) current.finishAndRemoveTask();
                stopSelf();
                return START_NOT_STICKY;
            }
            android.app.Notification.Builder n;
            if (android.os.Build.VERSION.SDK_INT >= 26) {
                getSystemService(android.app.NotificationManager.class).createNotificationChannel(
                    new android.app.NotificationChannel(CHANNEL, "Berjalan di latar belakang",
                        android.app.NotificationManager.IMPORTANCE_LOW));
                n = new android.app.Notification.Builder(this, CHANNEL);
            } else n = new android.app.Notification.Builder(this);
            int immutable = android.app.PendingIntent.FLAG_IMMUTABLE;
            n.setSmallIcon(android.R.drawable.stat_notify_sync_noanim)
                .setContentTitle(getApplicationInfo().loadLabel(getPackageManager()))
                .setContentText("Aktif di latar belakang")
                .setOngoing(true)
                .setShowWhen(false)
                .setContentIntent(android.app.PendingIntent.getActivity(this, 0,
                    getPackageManager().getLaunchIntentForPackage(getPackageName()), immutable))
                .addAction(new android.app.Notification.Action.Builder((android.graphics.drawable.Icon) null,
                    "Hentikan", android.app.PendingIntent.getService(this, 1,
                        new Intent(this, KeepAlive.class).setAction(STOP), immutable)).build());
            if (android.os.Build.VERSION.SDK_INT >= 34)
                startForeground(1, n.build(), android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE);
            else startForeground(1, n.build());
            if (lock == null) { // CPU tetap bekerja saat layar mati
                lock = ((android.os.PowerManager) getSystemService(POWER_SERVICE))
                    .newWakeLock(android.os.PowerManager.PARTIAL_WAKE_LOCK, "w2a:background");
                lock.acquire();
            }
            return START_NOT_STICKY;
        }

        @Override public void onTaskRemoved(Intent root) { stopSelf(); }

        @Override public void onDestroy() {
            if (lock != null && lock.isHeld()) lock.release();
            super.onDestroy();
        }
    }
}
