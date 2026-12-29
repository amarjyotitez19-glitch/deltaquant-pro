#!/usr/bin/env python3
"""
DeltaQuant Pro — Automated Capacitor 6 Android Setup:
- Native Exact-Payload Async HttpURLConnection Bridge (zero CORS, exact HMAC-SHA256 body match)
- Native Screen Wake-Lock Keep-Alive (FLAG_KEEP_SCREEN_ON) for active algo windows
- True Edge-to-Edge Transparent Top Status Bar & Bottom Navigation Bar
- Adaptive + Monochrome DeltaQuant Pro Launcher Icon Pack + versionCode Bump
"""
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile


def run(cmd):
    print(f"\n>>> {cmd}")
    subprocess.run(cmd, shell=True, check=True)


def verify_apk():
    apk = "android/app/build/outputs/apk/debug/app-debug.apk"
    if not os.path.exists(apk):
        raise SystemExit(f"ERROR: APK not found at {apk}")
    with zipfile.ZipFile(apk, "r") as zf:
        names = zf.namelist()
        ic_files = sorted([n for n in names if "ic_launcher" in n])
        print(f"Found {len(ic_files)} launcher icon entries inside APK:")
        for n in ic_files:
            print(f"  {n} ({zf.getinfo(n).file_size} B)")
        assert any("ic_launcher_foreground" in n for n in ic_files), "Missing adaptive foreground icon!"
        assert any("ic_launcher_background" in n for n in ic_files), "Missing adaptive background icon!"
        assert any("mipmap-anydpi-v26/ic_launcher.xml" in n for n in ic_files), "Missing adaptive XML!"
        assert "res/layout/capacitor_bridge_layout_main.xml" in names, "Missing edge-to-edge layout!"
    print("DeltaQuant Pro APK verification PASSED!")


def prepare_web_assets():
    os.makedirs("www", exist_ok=True)
    for fn in ("index.html", "app.html", "version.json"):
        shutil.copy2(fn, os.path.join("www", fn))
    if os.path.exists("icon-512.png"):
        shutil.copy2("icon-512.png", "www/icon-512.png")
    elif os.path.exists("assets/icons/icon-512.png"):
        shutil.copy2("assets/icons/icon-512.png", "www/icon-512.png")

    repo = os.environ.get("GH_REPO", "").strip()
    if repo:
        for fname in ("www/index.html", "www/app.html"):
            with open(fname, "r", encoding="utf-8") as f:
                txt = f.read()
            txt = txt.replace("__GITHUB_REPO__", repo)
            with open(fname, "w", encoding="utf-8") as f:
                f.write(txt)
        print("Configured OTA repo:", repo)


def init_capacitor():
    run("npm init -y")
    run("npm install @capacitor/core@6 @capacitor/cli@6 @capacitor/android@6 @capacitor/app@6")
    cfg = {
        "appId": "com.deltaquant.pro",
        "appName": "DeltaQuant Pro",
        "webDir": "www",
        "plugins": {"CapacitorHttp": {"enabled": False}},
        "android": {"allowMixedContent": True},
    }
    with open("capacitor.config.json", "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    run("npx cap add android")
    run("npx cap copy android")


def bump_gradle_version():
    ver_name = "2.0.0"
    if os.path.exists("version.json"):
        try:
            ver_name = json.load(open("version.json", encoding="utf-8")).get("version", ver_name)
        except Exception:
            pass
    ver_code = 200 + int(os.environ.get("RUN_NUM", "1"))
    gradle_path = "android/app/build.gradle"
    with open(gradle_path, "r", encoding="utf-8") as f:
        txt = f.read()
    txt = re.sub(r"versionCode\s+\d+", f"versionCode {ver_code}", txt)
    txt = re.sub(r'versionName\s+"[^"]+"', f'versionName "{ver_name}"', txt)
    with open(gradle_path, "w", encoding="utf-8") as f:
        f.write(txt)
    print(f"Set Android versionCode={ver_code}, versionName={ver_name}")


def install_icon_pack():
    res_dir = "android/app/src/main/res"
    for p in glob.glob(os.path.join(res_dir, "mipmap-*")):
        shutil.rmtree(p, ignore_errors=True)
    for stale in (
        "drawable/ic_launcher_background.xml",
        "drawable-v24/ic_launcher_foreground.xml",
        "values/ic_launcher_background.xml",
    ):
        fp = os.path.join(res_dir, stale)
        if os.path.exists(fp):
            os.remove(fp)

    if (
        os.path.exists("assets/icons/mipmap-xxxhdpi/ic_launcher.png")
        and os.path.exists("assets/icons/mipmap-anydpi-v26/ic_launcher.xml")
    ):
        print("Installing pre-built DeltaQuant Pro icon pack from assets/icons/...")
        for src in glob.glob("assets/icons/mipmap-*"):
            shutil.copytree(src, os.path.join(res_dir, os.path.basename(src)))
        return

    print("Generating DeltaQuant Pro adaptive + monochrome icon pack in CI...")
    try:
        from PIL import Image, ImageDraw, ImageFilter
    except ImportError:
        run("sudo apt-get update -qq && sudo apt-get install -y -qq python3-pil")
        from PIL import Image, ImageDraw, ImageFilter

    DENSITIES = {"mdpi": (48, 108), "hdpi": (72, 162), "xhdpi": (96, 216), "xxhdpi": (144, 324), "xxxhdpi": (192, 432)}

    def make_bg(size):
        img = Image.new("RGBA", (size, size), (0, 0, 0, 255))
        px = img.load()
        for y in range(size):
            ny = y / (size - 1)
            for x in range(size):
                nx = x / (size - 1)
                g1 = max(0.0, 1.0 - math.hypot(nx - 0.18, ny - 0.18) * 1.55) ** 2
                g2 = max(0.0, 1.0 - math.hypot(nx - 0.84, ny - 0.82) * 1.45) ** 2
                px[x, y] = (
                    min(255, int(7 + 10 * nx + 14 * g1 + 28 * g2)),
                    min(255, int(14 + 28 * (1.0 - ny) + 178 * g1 + 98 * g2)),
                    min(255, int(26 + 44 * nx + 132 * g1 + 195 * g2)),
                    255,
                )
        return img

    def make_fg(size, safe_scale=0.60, mono=False):
        c = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        bs = int(size * safe_scale)
        x0 = (size - bs) // 2
        y0 = (size - bs) // 2
        x1, y1 = x0 + bs, y0 + bs
        rad = int(bs * 0.27)
        if not mono:
            sh = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            ImageDraw.Draw(sh).rounded_rectangle([x0, y0 + 8, x1, y1 + 8], radius=rad, fill=(2, 6, 18, 130))
            c = Image.alpha_composite(c, sh.filter(ImageFilter.GaussianBlur(12)))
            tl = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            td = ImageDraw.Draw(tl)
            td.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=(255, 255, 255, 28), outline=(120, 255, 214, 150), width=4)
            td.rounded_rectangle([x0 + 4, y0 + 4, x1 - 4, y0 + int(bs * 0.42)], radius=int(rad * 0.84), fill=(255, 255, 255, 22))
            c = Image.alpha_composite(c, tl)
        cx = size / 2.0
        top_y, bot_y, hw = y0 + bs * 0.17, y1 - bs * 0.19, bs * 0.34
        outer = [(cx, top_y), (cx + hw, bot_y), (cx - hw, bot_y)]
        inner = [(cx, top_y + bs * 0.17), (cx + hw * 0.62, bot_y - bs * 0.105), (cx - hw * 0.62, bot_y - bs * 0.105)]
        dl = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        dd = ImageDraw.Draw(dl)
        dd.polygon(outer, fill=(255, 255, 255, 255))
        dd.polygon(inner, fill=(0, 0, 0, 0))
        c = Image.alpha_composite(c, dl)
        bars = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bars)
        bw, gap = max(2, int(bs * 0.058)), max(2, int(bs * 0.036))
        by = (bot_y - bs * 0.105) - bs * 0.025
        hs = [bs * 0.11, bs * 0.18, bs * 0.25]
        cols = [(255, 255, 255, 255)] * 3 if mono else [(56, 189, 248, 255), (52, 211, 153, 255), (167, 243, 208, 255)]
        sx = cx - (3 * bw + 2 * gap) / 2.0
        for idx, h in enumerate(hs):
            bx0 = int(sx + idx * (bw + gap))
            bd.rounded_rectangle([bx0, int(by - h), bx0 + bw, int(by)], radius=max(1, bw // 3), fill=cols[idx])
        return Image.alpha_composite(c, bars)

    bg_master = make_bg(512)
    fg_master = make_fg(512, 0.60, mono=False)
    mono_master = make_fg(512, 0.58, mono=True)
    comp = Image.alpha_composite(bg_master, make_fg(512, 0.76, mono=False))
    m_sq = Image.new("L", (512, 512), 0)
    ImageDraw.Draw(m_sq).rounded_rectangle([0, 0, 511, 511], radius=115, fill=255)
    sq_master = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    sq_master.paste(comp, (0, 0), m_sq)
    m_rd = Image.new("L", (512, 512), 0)
    ImageDraw.Draw(m_rd).ellipse([0, 0, 511, 511], fill=255)
    rd_master = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    rd_master.paste(sq_master, (0, 0), m_rd)

    for d, (lpx, apx) in DENSITIES.items():
        mdir = os.path.join(res_dir, f"mipmap-{d}")
        os.makedirs(mdir, exist_ok=True)
        sq_master.resize((lpx, lpx), Image.Resampling.LANCZOS).save(os.path.join(mdir, "ic_launcher.png"), optimize=True)
        rd_master.resize((lpx, lpx), Image.Resampling.LANCZOS).save(os.path.join(mdir, "ic_launcher_round.png"), optimize=True)
        fg_master.resize((apx, apx), Image.Resampling.LANCZOS).save(os.path.join(mdir, "ic_launcher_foreground.png"), optimize=True)
        bg_master.resize((apx, apx), Image.Resampling.LANCZOS).save(os.path.join(mdir, "ic_launcher_background.png"), optimize=True)
        mono_master.resize((apx, apx), Image.Resampling.LANCZOS).save(os.path.join(mdir, "ic_launcher_monochrome.png"), optimize=True)

    any_dir = os.path.join(res_dir, "mipmap-anydpi-v26")
    os.makedirs(any_dir, exist_ok=True)
    axml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <background android:drawable="@mipmap/ic_launcher_background" />\n'
        '    <foreground android:drawable="@mipmap/ic_launcher_foreground" />\n'
        '    <monochrome android:drawable="@mipmap/ic_launcher_monochrome" />\n'
        '</adaptive-icon>\n'
    )
    for fn in ("ic_launcher.xml", "ic_launcher_round.xml"):
        with open(os.path.join(any_dir, fn), "w", encoding="utf-8") as f:
            f.write(axml)
    print("Generated DeltaQuant Pro icon pack successfully.")


def configure_native_android():
    mf_path = "android/app/src/main/AndroidManifest.xml"
    ET.register_namespace("android", "http://schemas.android.com/apk/res/android")
    tree = ET.parse(mf_path)
    root = tree.getroot()
    ns = "{http://schemas.android.com/apk/res/android}"

    existing = {el.get(ns + "name") for el in root.findall("uses-permission")}
    for perm in ("android.permission.INTERNET", "android.permission.ACCESS_NETWORK_STATE", "android.permission.WAKE_LOCK"):
        if perm not in existing:
            root.append(ET.Element("uses-permission", {ns + "name": perm}))

    app = root.find("application")
    if app is not None:
        app.set(ns + "usesCleartextTraffic", "true")
        app.set(ns + "hardwareAccelerated", "true")
        app.set(ns + "icon", "@mipmap/ic_launcher")
        app.set(ns + "roundIcon", "@mipmap/ic_launcher_round")

    ET.indent(tree, space="    ")
    tree.write(mf_path, encoding="utf-8", xml_declaration=True)

    os.makedirs("android/app/src/main/res/layout", exist_ok=True)
    with open("android/app/src/main/res/layout/capacitor_bridge_layout_main.xml", "w", encoding="utf-8") as f:
        f.write(
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<androidx.coordinatorlayout.widget.CoordinatorLayout xmlns:android="http://schemas.android.com/apk/res/android"\n'
            '    android:layout_width="match_parent"\n'
            '    android:layout_height="match_parent"\n'
            '    android:fitsSystemWindows="false">\n'
            '    <WebView\n'
            '        android:id="@+id/webview"\n'
            '        android:layout_width="match_parent"\n'
            '        android:layout_height="match_parent" />\n'
            '</androidx.coordinatorlayout.widget.CoordinatorLayout>\n'
        )

    java_path = "android/app/src/main/java/com/deltaquant/pro/MainActivity.java"
    os.makedirs(os.path.dirname(java_path), exist_ok=True)
    with open(java_path, "w", encoding="utf-8") as f:
        f.write(r"""package com.deltaquant.pro;

import android.content.res.Configuration;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;

import androidx.coordinatorlayout.widget.CoordinatorLayout;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.core.view.WindowInsetsControllerCompat;

import com.getcapacitor.BridgeActivity;

import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Iterator;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class MainActivity extends BridgeActivity {
    private int safeTopDp = 28;
    private int safeBottomDp = 16;
    private boolean imeVisible = false;
    private boolean currentLightBars = false;
    private final ExecutorService httpPool = Executors.newCachedThreadPool();

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        boolean nightMode = (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
        currentLightBars = !nightMode;
        configureTransparentEdgeToEdge();
        setupEdgeToEdgeAndBridge();
    }

    @Override
    public void onResume() {
        super.onResume();
        configureTransparentEdgeToEdge();
        stripFitsSystemWindows(findViewById(android.R.id.content));
        pushInsetsToWebView();
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) {
            configureTransparentEdgeToEdge();
        }
    }

    @Override
    public void onDestroy() {
        httpPool.shutdownNow();
        super.onDestroy();
    }

    private void configureTransparentEdgeToEdge() {
        Window window = getWindow();
        WindowCompat.setDecorFitsSystemWindows(window, false);
        window.clearFlags(
                WindowManager.LayoutParams.FLAG_TRANSLUCENT_STATUS
                        | WindowManager.LayoutParams.FLAG_TRANSLUCENT_NAVIGATION
        );
        window.addFlags(WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
        window.setStatusBarColor(Color.TRANSPARENT);
        window.setNavigationBarColor(Color.TRANSPARENT);

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            WindowManager.LayoutParams lp = window.getAttributes();
            lp.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            window.setAttributes(lp);
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            window.setStatusBarContrastEnforced(false);
            window.setNavigationBarContrastEnforced(false);
        }
        applySystemBarIcons(currentLightBars);
    }

    private void applySystemBarIcons(boolean isLightBackground) {
        currentLightBars = isLightBackground;
        Window window = getWindow();
        View decor = window.getDecorView();
        WindowInsetsControllerCompat ctrl = WindowCompat.getInsetsController(window, decor);
        if (ctrl != null) {
            ctrl.setAppearanceLightStatusBars(isLightBackground);
            ctrl.setAppearanceLightNavigationBars(isLightBackground);
        }
    }

    private void stripFitsSystemWindows(View view) {
        if (view == null) return;
        view.setFitsSystemWindows(false);
        view.setPadding(0, 0, 0, 0);
        if (view instanceof CoordinatorLayout) {
            ((CoordinatorLayout) view).setStatusBarBackground(null);
        }
        if (view instanceof ViewGroup) {
            ViewGroup vg = (ViewGroup) view;
            for (int i = 0; i < vg.getChildCount(); i++) {
                stripFitsSystemWindows(vg.getChildAt(i));
            }
        }
    }

    private void pushInsetsToWebView() {
        if (getBridge() == null || getBridge().getWebView() == null) return;
        final WebView wv = getBridge().getWebView();
        final String js = "try{"
                + "document.documentElement.style.setProperty('--native-safe-top','" + safeTopDp + "px');"
                + "document.documentElement.style.setProperty('--native-safe-bottom','" + safeBottomDp + "px');"
                + "if(window.__onNativeInsets){window.__onNativeInsets(" + safeTopDp + "," + safeBottomDp + "," + (imeVisible ? "true" : "false") + ");}"
                + "}catch(e){}";
        wv.post(() -> wv.evaluateJavascript(js, null));
    }

    private void setupEdgeToEdgeAndBridge() {
        View contentRoot = findViewById(android.R.id.content);
        stripFitsSystemWindows(contentRoot);

        if (getBridge() != null && getBridge().getWebView() != null) {
            WebView wv = getBridge().getWebView();
            wv.setBackgroundColor(Color.TRANSPARENT);
            wv.setOverScrollMode(View.OVER_SCROLL_ALWAYS);
            wv.setVerticalScrollBarEnabled(false);
            wv.setHorizontalScrollBarEnabled(false);
            wv.addJavascriptInterface(new DeltaNativeBridge(), "DeltaNative");
            wv.postDelayed(this::pushInsetsToWebView, 350);
            wv.postDelayed(this::pushInsetsToWebView, 900);
        }

        if (contentRoot != null) {
            ViewCompat.setOnApplyWindowInsetsListener(contentRoot, (v, windowInsets) -> {
                float density = getResources().getDisplayMetrics().density;
                if (density <= 0f) density = 1f;
                Insets bars = windowInsets.getInsets(
                        WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout()
                );
                Insets ime = windowInsets.getInsets(WindowInsetsCompat.Type.ime());
                safeTopDp = Math.round(bars.top / density);
                safeBottomDp = Math.round(bars.bottom / density);
                imeVisible = windowInsets.isVisible(WindowInsetsCompat.Type.ime());

                stripFitsSystemWindows(v);
                v.setPadding(0, 0, 0, imeVisible ? ime.bottom : 0);
                pushInsetsToWebView();
                return WindowInsetsCompat.CONSUMED;
            });
            ViewCompat.requestApplyInsets(contentRoot);
        }
    }

    private void deliverHttpResult(final String reqId, final JSONObject payload) {
        if (getBridge() == null || getBridge().getWebView() == null) return;
        final WebView wv = getBridge().getWebView();
        final String js = "try{if(window.__deltaHttpResolve){window.__deltaHttpResolve("
                + JSONObject.quote(reqId) + "," + payload.toString() + ");}}catch(e){}";
        wv.post(() -> wv.evaluateJavascript(js, null));
    }

    public class DeltaNativeBridge {
        @JavascriptInterface
        public String getInsets() {
            return "{\"top\":" + safeTopDp
                    + ",\"bottom\":" + safeBottomDp
                    + ",\"ime\":" + (imeVisible ? "true" : "false")
                    + ",\"edgeToEdge\":true,\"httpBridge\":true}";
        }

        @JavascriptInterface
        public void requestInsets() {
            runOnUiThread(() -> {
                View root = findViewById(android.R.id.content);
                if (root != null) ViewCompat.requestApplyInsets(root);
                pushInsetsToWebView();
            });
        }

        @JavascriptInterface
        public void setSystemBarTheme(final boolean isLightBackground) {
            runOnUiThread(() -> {
                applySystemBarIcons(isLightBackground);
                configureTransparentEdgeToEdge();
            });
        }

        @JavascriptInterface
        public void setKeepScreenOn(final boolean keepOn) {
            runOnUiThread(() -> {
                if (keepOn) {
                    getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                } else {
                    getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                }
            });
        }

        @JavascriptInterface
        public void httpRequestAsync(final String reqId, final String method, final String urlStr, final String headersJson, final String bodyStr, final int timeoutMs) {
            httpPool.execute(() -> {
                JSONObject out = new JSONObject();
                HttpURLConnection conn = null;
                try {
                    URL url = new URL(urlStr);
                    conn = (HttpURLConnection) url.openConnection();
                    conn.setRequestMethod(method);
                    conn.setConnectTimeout(timeoutMs > 0 ? timeoutMs : 10000);
                    conn.setReadTimeout(timeoutMs > 0 ? timeoutMs : 10000);
                    conn.setUseCaches(false);

                    if (headersJson != null && !headersJson.isEmpty()) {
                        JSONObject hdrs = new JSONObject(headersJson);
                        Iterator<String> keys = hdrs.keys();
                        while (keys.hasNext()) {
                            String k = keys.next();
                            conn.setRequestProperty(k, hdrs.optString(k, ""));
                        }
                    }

                    if (bodyStr != null && !bodyStr.isEmpty() && ("POST".equalsIgnoreCase(method) || "PUT".equalsIgnoreCase(method) || "DELETE".equalsIgnoreCase(method))) {
                        byte[] bytes = bodyStr.getBytes(StandardCharsets.UTF_8);
                        conn.setDoOutput(true);
                        conn.setFixedLengthStreamingMode(bytes.length);
                        try (OutputStream os = conn.getOutputStream()) {
                            os.write(bytes);
                        }
                    }

                    int code = conn.getResponseCode();
                    InputStream is = (code >= 200 && code < 400) ? conn.getInputStream() : conn.getErrorStream();
                    StringBuilder sb = new StringBuilder();
                    if (is != null) {
                        try (BufferedReader br = new BufferedReader(new InputStreamReader(is, StandardCharsets.UTF_8))) {
                            String line;
                            while ((line = br.readLine()) != null) {
                                sb.append(line).append('\n');
                            }
                        }
                    }
                    out.put("status", code);
                    out.put("body", sb.toString().trim());
                    out.put("error", "");
                } catch (Exception ex) {
                    try {
                        out.put("status", 0);
                        out.put("body", "");
                        out.put("error", ex.getMessage() != null ? ex.getMessage() : ex.toString());
                    } catch (Exception ignored) {}
                } finally {
                    if (conn != null) conn.disconnect();
                }
                deliverHttpResult(reqId, out);
            });
        }
    }
}
""")

    styles = {
        "values": """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="AppTheme" parent="Theme.AppCompat.DayNight.NoActionBar">
        <item name="colorPrimary">@color/colorPrimary</item>
        <item name="colorPrimaryDark">@color/colorPrimaryDark</item>
        <item name="colorAccent">@color/colorAccent</item>
    </style>
    <style name="AppTheme.Base" parent="AppTheme">
        <item name="windowActionBar">false</item>
        <item name="windowNoTitle">true</item>
        <item name="android:windowBackground">#050810</item>
        <item name="android:statusBarColor">@android:color/transparent</item>
        <item name="android:navigationBarColor">@android:color/transparent</item>
        <item name="android:windowDrawsSystemBarBackgrounds">true</item>
        <item name="android:windowTranslucentStatus">false</item>
        <item name="android:windowTranslucentNavigation">false</item>
    </style>
    <style name="AppTheme.NoActionBar" parent="AppTheme.Base" />
    <style name="AppTheme.NoActionBarLaunch" parent="AppTheme.NoActionBar" />
</resources>
""",
        "values-night": """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="AppTheme.Base" parent="AppTheme">
        <item name="windowActionBar">false</item>
        <item name="windowNoTitle">true</item>
        <item name="android:windowBackground">#050810</item>
        <item name="android:statusBarColor">@android:color/transparent</item>
        <item name="android:navigationBarColor">@android:color/transparent</item>
        <item name="android:windowDrawsSystemBarBackgrounds">true</item>
        <item name="android:windowTranslucentStatus">false</item>
        <item name="android:windowTranslucentNavigation">false</item>
    </style>
</resources>
""",
        "values-v23": """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="AppTheme.NoActionBar" parent="AppTheme.Base">
        <item name="android:windowLightStatusBar">true</item>
    </style>
    <style name="AppTheme.NoActionBarLaunch" parent="AppTheme.NoActionBar" />
</resources>
""",
        "values-night-v23": """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="AppTheme.NoActionBar" parent="AppTheme.Base">
        <item name="android:windowLightStatusBar">false</item>
    </style>
    <style name="AppTheme.NoActionBarLaunch" parent="AppTheme.NoActionBar" />
</resources>
""",
        "values-v28": """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="AppTheme.NoActionBar" parent="AppTheme.Base">
        <item name="android:windowLightStatusBar">true</item>
        <item name="android:windowLayoutInDisplayCutoutMode">shortEdges</item>
    </style>
    <style name="AppTheme.NoActionBarLaunch" parent="AppTheme.NoActionBar" />
</resources>
""",
        "values-night-v28": """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="AppTheme.NoActionBar" parent="AppTheme.Base">
        <item name="android:windowLightStatusBar">false</item>
        <item name="android:windowLayoutInDisplayCutoutMode">shortEdges</item>
    </style>
    <style name="AppTheme.NoActionBarLaunch" parent="AppTheme.NoActionBar" />
</resources>
""",
        "values-v29": """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="AppTheme.NoActionBar" parent="AppTheme.Base">
        <item name="android:windowLightStatusBar">true</item>
        <item name="android:windowLightNavigationBar">true</item>
        <item name="android:enforceStatusBarContrast">false</item>
        <item name="android:enforceNavigationBarContrast">false</item>
        <item name="android:windowLayoutInDisplayCutoutMode">shortEdges</item>
    </style>
    <style name="AppTheme.NoActionBarLaunch" parent="AppTheme.NoActionBar" />
</resources>
""",
        "values-night-v29": """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="AppTheme.NoActionBar" parent="AppTheme.Base">
        <item name="android:windowLightStatusBar">false</item>
        <item name="android:windowLightNavigationBar">false</item>
        <item name="android:enforceStatusBarContrast">false</item>
        <item name="android:enforceNavigationBarContrast">false</item>
        <item name="android:windowLayoutInDisplayCutoutMode">shortEdges</item>
    </style>
    <style name="AppTheme.NoActionBarLaunch" parent="AppTheme.NoActionBar" />
</resources>
""",
    }
    for folder, xml_txt in styles.items():
        d = os.path.join("android/app/src/main/res", folder)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "styles.xml"), "w", encoding="utf-8") as f:
            f.write(xml_txt)
    print("Configured DeltaQuant Pro native Android bridge & edge-to-edge bars cleanly.")


if __name__ == "__main__":
    if "--verify" in sys.argv:
        verify_apk()
    else:
        prepare_web_assets()
        init_capacitor()
        bump_gradle_version()
        install_icon_pack()
        configure_native_android()
