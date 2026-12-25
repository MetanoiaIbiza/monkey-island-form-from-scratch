package io.github.metanoiaibiza.esvedra;

import android.annotation.TargetApi;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageInfo;
import android.content.res.Configuration;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.Insets;
import android.graphics.Rect;
import android.media.AudioManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.window.OnBackInvokedDispatcher;

import java.util.Arrays;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** The whole app: one screen with a web view that shows the game. Its files come from inside the app (Pack.java); the app has no permission to use the internet. */
public final class Play extends Activity {
    private static final int NIGHT = 0xff06131c;      // the colour behind the game before the first picture
    private static final int OLDEST = 89;      // the first web view that understands the way the game loads its scripts (import maps)
    private static final long AWAKE = 5 * 60_000;

    private FrameLayout root;
    private WebView web;
    private Keep keep;
    private boolean front, told, keyboard, again;
    private long opened;
    private int crashes, asked;
    private final Runnable sleepy = () -> getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        setVolumeControlStream(AudioManager.STREAM_MUSIC);
        root = new FrameLayout(this);
        root.setBackgroundColor(NIGHT);
        setContentView(root);
        if (Build.VERSION.SDK_INT >= 30) getWindow().setDecorFitsSystemWindows(false);
        root.setOnApplyWindowInsetsListener((v, in) -> insets(in));
        if (Build.VERSION.SDK_INT >= 29) root.addOnLayoutChangeListener((v, l, t, r, b, ol, ot, or, ob) -> edges(r - l, b - t));
        if (Build.VERSION.SDK_INT >= 33) onBack();
        full();
    }

    // ---- the web view ----

    private void open() {
        opened = SystemClock.elapsedRealtime();
        try {
            web = new WebView(this);
        } catch (RuntimeException e) {      // switched off, or being updated at this very moment
            web = null;
            tell(R.string.no_web_view, true);
            return;
        }
        WebSettings s = web.getSettings();
        Matcher m = Pattern.compile("Chrome/(\\d+)").matcher(String.valueOf(s.getUserAgentString()));
        if (m.find() && Integer.parseInt(m.group(1)) < OLDEST) {
            drop();
            tell(R.string.old_web_view, true);
            return;
        }
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);      // the saved game, for as long as the app runs
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setGeolocationEnabled(false);
        s.setCacheMode(WebSettings.LOAD_NO_CACHE);
        s.setUseWideViewPort(true);
        s.setSupportZoom(false);
        s.setTextZoom(100);
        web.setBackgroundColor(NIGHT);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setVerticalScrollBarEnabled(false);
        web.setHorizontalScrollBarEnabled(false);
        web.setHapticFeedbackEnabled(false);
        // a long touch belongs to the game (the stick); only in a text field it may select and paste
        web.setOnLongClickListener(v -> ((WebView) v).getHitTestResult().getType() != WebView.HitTestResult.EDIT_TEXT_TYPE);
        keep = new Keep(this, again);
        again = false;
        web.addJavascriptInterface(keep, Keep.NAME);      // and for good
        web.setWebViewClient(Build.VERSION.SDK_INT >= 26 ? new Watcher() : new Client());
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public Bitmap getDefaultVideoPoster() {      // otherwise a grey play sign flashes up before the film
                return Bitmap.createBitmap(1, 1, Bitmap.Config.ARGB_8888);
            }
        });
        if ((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0) WebView.setWebContentsDebuggingEnabled(true);      // only in the build for tests
        root.addView(web, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        web.requestFocus();
        web.loadUrl(Pack.START);
    }

    private void drop() {
        WebView old = web;
        web = null;
        if (old == null) return;
        root.removeView(old);
        old.destroy();
    }

    private class Client extends WebViewClient {
        @Override
        public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
            Uri u = r.getUrl();
            if (!"https".equals(u.getScheme()) && !"http".equals(u.getScheme())) return null;      // pictures and scripts the page made itself (blob:, data:)
            Pack.Answer a = Pack.answer(r.getMethod(), u.getScheme(), u.getHost(), u.getPath(), path -> getAssets().open(path));
            return new WebResourceResponse(a.type, a.charset, a.status, a.reason, a.headers, a.body);
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            return !Pack.START.equals(r.getUrl().toString());      // the game never leaves its page
        }
    }

    @TargetApi(26)
    private final class Watcher extends Client {
        /** Android has closed the page, mostly to free memory while another app was in front. Without this answer it would close the app as well. */
        @Override
        public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
            if (v != web) return true;
            boolean soon = SystemClock.elapsedRealtime() - opened < 60_000;
            crashes = front && soon ? crashes + 1 : 1;
            again = keep.playing && crashes < 3;      // then the next page goes on in the middle of the game
            drop();
            if (!front) return true;      // onResume opens it again
            if (crashes > 2) tell(R.string.crashed, false);
            else open();
            return true;
        }
    }

    // ---- the screen ----

    /** The game fills the whole screen. The bars of the phone come back for a moment with a swipe from the edge. */
    @SuppressWarnings("deprecation")
    private void full() {
        Window w = getWindow();
        if (Build.VERSION.SDK_INT >= 30) {
            WindowInsetsController c = w.getDecorView().getWindowInsetsController();
            if (c == null) return;
            c.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
            c.hide(WindowInsets.Type.systemBars());
        } else {
            // without LAYOUT_STABLE: with it Android 9 and 10 go on reporting the size of the hidden bars, and the page keeps clear of them
            w.getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                    | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
        }
    }

    /**
     * While the keyboard is open (the names of the two heroes) the game takes the room above it. Everything else, such as the hole for the camera, the page handles itself.
     * The web view must not hear of the bottom edge a second time, or the page keeps clear of a keyboard that no longer covers it.
     */
    @SuppressWarnings("deprecation")
    private WindowInsets insets(WindowInsets in) {
        int up;
        WindowInsets rest = in;
        if (Build.VERSION.SDK_INT >= 30) {
            up = in.isVisible(WindowInsets.Type.ime()) ? in.getInsets(WindowInsets.Type.ime()).bottom : 0;
            WindowInsets.Builder b = new WindowInsets.Builder(in).setInsets(WindowInsets.Type.ime(), Insets.NONE);
            if (up > 0) {      // from Android 12 on the bar with the buttons is there as long as the keyboard, and lies in the room that is taken off below
                Insets n = in.getInsets(WindowInsets.Type.navigationBars());
                b.setInsets(WindowInsets.Type.navigationBars(), Insets.of(n.left, n.top, n.right, 0));
            }
            rest = b.build();
        } else {
            up = in.getSystemWindowInsetBottom();
            if (up < 120 * getResources().getDisplayMetrics().density) up = 0;      // no keyboard, only the bar with the buttons
            else rest = in.replaceSystemWindowInsets(in.getSystemWindowInsetLeft(), in.getSystemWindowInsetTop(), in.getSystemWindowInsetRight(), 0);
        }
        root.setPadding(0, 0, 0, up);
        if (keyboard && up == 0) root.post(this::full);      // older phones keep their bars after the keyboard has gone
        keyboard = up > 0;
        return rest;
    }

    /** The stick lies at the left edge, and the view is turned at the right one: a swipe there is not the gesture for "back". It still is in the upper part. */
    @TargetApi(29)
    private void edges(int width, int height) {
        int w = Math.round(56 * getResources().getDisplayMetrics().density), top = height * 2 / 5;
        root.setSystemGestureExclusionRects(Arrays.asList(new Rect(0, top, w, height), new Rect(width - w, top, width, height)));
    }

    /** The screen stays on while somebody plays: until five minutes after the last touch. */
    private void awake() {
        // only when it is missing: Android works out the whole window anew each time, even if nothing changes
        if ((getWindow().getAttributes().flags & WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON) == 0) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        root.removeCallbacks(sleepy);
        root.postDelayed(sleepy, AWAKE);
    }

    @Override
    public void onUserInteraction() {
        super.onUserInteraction();
        awake();
    }

    @Override
    public void onWindowFocusChanged(boolean has) {
        super.onWindowFocusChanged(has);
        if (has) full();
    }

    @Override
    public void onConfigurationChanged(Configuration c) {      // turned: the page only changes its size, the game goes on
        super.onConfigurationChanged(c);
        full();
    }

    // ---- back ----

    @TargetApi(33)
    private void onBack() {
        getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::back);
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {      // up to Android 12
        back();
    }

    /** web/app.js decides: in the game it opens the pause or closes what is open, on the title screen the app steps into the background. */
    private void back() {
        if (web == null) {
            moveTaskToBack(true);
            return;
        }
        final int mine = ++asked;
        final Runnable leave = () -> {
            if (mine == asked) {
                asked++;
                moveTaskToBack(true);
            }
        };
        root.postDelayed(leave, 1500);      // a page that does not answer must not hold anybody
        web.evaluateJavascript("window.appBack ? appBack() : 'leave'", r -> {
            root.removeCallbacks(leave);
            if (r == null || r.contains("leave")) leave.run();
        });
    }

    // ---- coming and going ----

    @Override
    protected void onStart() {
        super.onStart();
        if (web != null) web.onResume();
    }

    @Override
    protected void onResume() {
        super.onResume();
        front = true;
        if (web == null) {
            if (!told) open();
        } else web.onResume();
        full();
        awake();
    }

    @Override
    protected void onPause() {
        front = false;
        if (web != null && !isInMultiWindowMode()) web.onPause();      // the page saves and falls silent; beside another app it plays on
        super.onPause();
    }

    @Override
    protected void onStop() {
        if (web != null) web.onPause();
        super.onStop();
    }

    @Override
    protected void onDestroy() {
        root.removeCallbacks(sleepy);
        drop();
        super.onDestroy();
    }

    // ---- messages ----

    private void tell(int text, boolean store) {
        told = true;
        AlertDialog.Builder b = new AlertDialog.Builder(this).setMessage(text).setCancelable(false)
                .setPositiveButton(R.string.again, (d, i) -> {
                    told = false;
                    crashes = 0;
                    open();
                })
                .setNegativeButton(R.string.close, (d, i) -> finish());
        if (store) b.setNeutralButton(R.string.store, (d, i) -> {
            told = false;      // on the way back from the store the app tries again
            store();
        });
        b.show();
    }

    private void store() {
        String name = "com.google.android.webview";
        if (Build.VERSION.SDK_INT >= 26) {
            PackageInfo p = WebView.getCurrentWebViewPackage();
            if (p != null) name = p.packageName;
        }
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=" + name)));
        } catch (ActivityNotFoundException e) {      // a phone without the Play Store
            tell(R.string.old_web_view, false);
        }
    }
}
