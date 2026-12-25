package io.github.metanoiaibiza.esvedra;

import static org.junit.Assert.*;
import static org.robolectric.Shadows.shadowOf;

import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.ActivityInfo;
import android.content.res.Configuration;
import android.graphics.Insets;
import android.graphics.drawable.Drawable;
import android.net.Uri;
import android.os.Build;
import android.os.Looper;
import android.view.*;
import android.webkit.*;
import android.widget.FrameLayout;
import java.io.*;
import java.lang.reflect.Field;
import java.util.*;
import org.junit.*;
import org.junit.runner.RunWith;
import org.robolectric.*;
import org.robolectric.android.controller.ActivityController;
import org.robolectric.annotation.*;
import org.robolectric.shadows.*;

/** Needs the finished app (python3 android/build.py): android/test/unit.sh */
@RunWith(RobolectricTestRunner.class)
@LooperMode(LooperMode.Mode.PAUSED)
@Config(sdk = Config.ALL_SDKS)
public class PlayTest {
  static Object get(Object o, String n) throws Exception { Field f = Play.class.getDeclaredField(n); f.setAccessible(true); return f.get(o); }
  static void idle() { shadowOf(Looper.getMainLooper()).idle(); }

  @Test public void starts() throws Exception {
    ActivityController<Play> c = Robolectric.buildActivity(Play.class).setup(); idle(); Play p = c.get(); WebView w = (WebView) get(p, "web");
    assertNotNull("web view", w); assertEquals("https://appassets.androidplatform.net/game/index.html", shadowOf(w).getLastLoadedUrl());
    WebSettings s = w.getSettings(); assertTrue(s.getJavaScriptEnabled()); assertTrue(s.getDomStorageEnabled()); assertFalse(s.getMediaPlaybackRequiresUserGesture()); assertFalse(s.getAllowFileAccess()); assertFalse(s.getAllowContentAccess()); assertEquals(100, s.getTextZoom());
    assertTrue("screen stays on", (p.getWindow().getAttributes().flags & WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON) != 0);
    shadowOf(Looper.getMainLooper()).idleFor(java.time.Duration.ofMinutes(6)); assertEquals("and goes off by itself", 0, p.getWindow().getAttributes().flags & WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    p.onUserInteraction(); assertTrue((p.getWindow().getAttributes().flags & WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON) != 0);
    c.pause(); c.stop(); idle(); assertTrue(shadowOf(w).wasOnPauseCalled()); c.start(); c.resume(); idle(); assertTrue(shadowOf(w).wasOnResumeCalled()); assertSame("the page goes on", w, get(p, "web"));
    c.windowFocusChanged(true); Configuration k = new Configuration(p.getResources().getConfiguration()); k.orientation = Configuration.ORIENTATION_LANDSCAPE; p.onConfigurationChanged(k); idle();
    c.pause().stop().destroy(); idle(); assertTrue(shadowOf(w).wasDestroyCalled());
  }

  /** the client that serves the files, asked the way the web view does it */
  @Test public void files() throws Exception {
    Play p = Robolectric.buildActivity(Play.class).setup().get(); WebView w = (WebView) get(p, "web"); WebViewClient v = shadowOf(w).getWebViewClient();
    WebResourceResponse r = v.shouldInterceptRequest(w, ask("https://appassets.androidplatform.net/game/index.html?x=1", "GET")); assertEquals(200, r.getStatusCode()); assertEquals("text/html", r.getMimeType()); assertEquals("utf-8", r.getEncoding()); assertTrue(r.getResponseHeaders().get("Content-Security-Policy").contains("default-src 'none'"));
    String t = new String(all(r.getData()), "UTF-8"); assertTrue(t.contains("vendor/three/build/three.module.js")); assertFalse(t.contains("googleapis"));
    r = v.shouldInterceptRequest(w, ask("https://appassets.androidplatform.net/game/media/intro_p_0.mp4", "GET")); assertEquals("video/mp4", r.getMimeType()); assertNull(r.getEncoding()); assertTrue(all(r.getData()).length > 500000);
    for (String u : new String[] {"https://appassets.androidplatform.net/game/none.js", "https://appassets.androidplatform.net/", "https://appassets.androidplatform.net/game/", "https://appassets.androidplatform.net/game/../classes.dex", "https://appassets.androidplatform.net/game/%2e%2e/x.js", "https://appassets.androidplatform.net/favicon.ico"}) assertEquals(u, 404, v.shouldInterceptRequest(w, ask(u, "GET")).getStatusCode());
    for (String u : new String[] {"https://example.org/x.js", "http://appassets.androidplatform.net/game/index.html"}) assertEquals(u, 403, v.shouldInterceptRequest(w, ask(u, "GET")).getStatusCode());
    assertEquals(405, v.shouldInterceptRequest(w, ask("https://appassets.androidplatform.net/game/index.html", "POST")).getStatusCode()); assertNull(v.shouldInterceptRequest(w, ask("blob:https://appassets.androidplatform.net/1", "GET")));
    assertTrue(v.shouldOverrideUrlLoading(w, ask("https://example.org/", "GET"))); assertTrue(v.shouldOverrideUrlLoading(w, ask("intent://x", "GET"))); assertFalse(v.shouldOverrideUrlLoading(w, ask("https://appassets.androidplatform.net/game/index.html", "GET")));
    assertNotNull(shadowOf(w).getWebChromeClient().getDefaultVideoPoster());
  }

  @Test public void back() throws Exception {
    ActivityController<Play> c = Robolectric.buildActivity(Play.class).setup(); Play p = c.get(); WebView w = (WebView) get(p, "web"); ShadowActivity s = shadowOf(p);
    press(p); idle(); String js = shadowOf(w).getLastEvaluatedJavascript(); assertTrue(js, js.contains("appBack")); assertFalse("waits for the page", s.isTaskMovedToBack());
    shadowOf(w).getLastEvaluatedJavascriptCallback().onReceiveValue("\"stay\""); shadowOf(Looper.getMainLooper()).idleFor(java.time.Duration.ofSeconds(3)); assertFalse("stays", s.isTaskMovedToBack());
    press(p); idle(); shadowOf(w).getLastEvaluatedJavascriptCallback().onReceiveValue("\"leave\""); idle(); assertTrue("leaves", s.isTaskMovedToBack()); assertFalse(p.isFinishing());
    Play q = Robolectric.buildActivity(Play.class).setup().get(); press(q); shadowOf(Looper.getMainLooper()).idleFor(java.time.Duration.ofSeconds(3)); assertTrue("a page that does not answer holds nobody", shadowOf(q).isTaskMovedToBack());
  }
  void press(Play p) { if (Build.VERSION.SDK_INT >= 33) { try { java.lang.reflect.Method m = Play.class.getDeclaredMethod("back"); m.setAccessible(true); m.invoke(p); } catch (Exception e) { throw new RuntimeException(e); } } else p.onBackPressed(); }

  @Test @Config(minSdk = 26) public void pageGone() throws Exception {
    ActivityController<Play> c = Robolectric.buildActivity(Play.class).setup(); Play p = c.get(); WebView w = (WebView) get(p, "web"); RenderProcessGoneDetail d = new RenderProcessGoneDetail() { public boolean didCrash() { return false; } public int rendererPriorityAtExit() { return 0; } };
    c.pause().stop(); assertTrue(shadowOf(w).getWebViewClient().onRenderProcessGone(w, d)); assertNull("stays closed in the background", get(p, "web")); c.start().resume(); idle(); WebView w2 = (WebView) get(p, "web"); assertNotNull("and opens on return", w2); assertNotSame(w, w2); assertEquals(1, ((ViewGroup) w2.getParent()).getChildCount());
    for (int i = 0; i < 3; i++) { WebView x = (WebView) get(p, "web"); if (x == null) break; assertTrue(shadowOf(x).getWebViewClient().onRenderProcessGone(x, d)); idle(); }
    assertNull("not again and again", get(p, "web")); AlertDialog a = ShadowAlertDialog.getLatestAlertDialog(); assertNotNull("but a message", a); assertTrue(a.isShowing()); a.getButton(AlertDialog.BUTTON_POSITIVE).performClick(); idle(); assertNotNull("try again", get(p, "web"));
  }

  @Test @Config(minSdk = 30) public void keyboard() throws Exception {
    Play p = Robolectric.buildActivity(Play.class).setup().get(); FrameLayout r = (FrameLayout) get(p, "root");
    WindowInsets in = new WindowInsets.Builder().setInsets(WindowInsets.Type.ime(), Insets.of(0, 0, 0, 800)).setVisible(WindowInsets.Type.ime(), true).setInsets(WindowInsets.Type.displayCutout(), Insets.of(0, 90, 0, 0)).build();
    r.dispatchApplyWindowInsets(in); assertEquals(800, r.getPaddingBottom()); in = new WindowInsets.Builder().setInsets(WindowInsets.Type.ime(), Insets.NONE).setVisible(WindowInsets.Type.ime(), false).build(); r.dispatchApplyWindowInsets(in); idle(); assertEquals(0, r.getPaddingBottom());
  }

  @Test public void looks() throws Exception {
    Play p = Robolectric.buildActivity(Play.class).setup().get(); assertEquals("The Rock of Es Vedrà", p.getApplicationInfo().loadLabel(p.getPackageManager()).toString()); ActivityInfo i = p.getPackageManager().getActivityInfo(p.getComponentName(), 0); assertEquals("Es Vedrà", i.loadLabel(p.getPackageManager()).toString());
    Drawable d = p.getDrawable(R.mipmap.icon); assertNotNull(d); if (Build.VERSION.SDK_INT >= 26) assertEquals("AdaptiveIconDrawable", d.getClass().getSimpleName()); assertNotNull(p.getDrawable(R.drawable.start)); assertNotNull(p.getDrawable(R.drawable.icon_outline));
    if (Build.VERSION.SDK_INT >= 28) assertEquals("the picture goes round the hole for the camera", Build.VERSION.SDK_INT >= 31 ? 3 : 1, p.getWindow().getAttributes().layoutInDisplayCutoutMode); assertEquals(ActivityInfo.SCREEN_ORIENTATION_FULL_USER, i.screenOrientation); assertEquals(ActivityInfo.LAUNCH_SINGLE_TASK, i.launchMode);
  }

  /** the saved game is on the phone at once, and still there when the app starts again */
  @Test public void keeps() throws Exception {
    ActivityController<Play> c = Robolectric.buildActivity(Play.class).setup(); Keep k = (Keep) shadowOf((WebView) get(c.get(), "web")).getJavascriptInterface("AppKeep"); assertEquals("{}", k.all());
    k.put("esvedra-3d-v1", "%7B%22v%22%3A1%7D"); k.put("other", "1"); k.put("esvedra-3d-v1", "%7B%22v%22%3A2%7D"); k.drop("other"); c.pause().stop(); idle(); shadowOf(Looper.getMainLooper()).idleFor(java.time.Duration.ofSeconds(1));
    File f = new File(c.get().getApplicationInfo().dataDir, "shared_prefs/game.xml"); String t = ""; for (int i = 0; i < 100 && !(t.contains("%7B%22v%22%3A2%7D") && !t.contains("other")); i++) { Thread.sleep(20); if (f.exists()) t = new String(java.nio.file.Files.readAllBytes(f.toPath()), "UTF-8"); } assertTrue(t, t.contains("%7B%22v%22%3A2%7D") && !t.contains("other"));      // another thread writes it
    c.destroy(); assertEquals("{\"esvedra-3d-v1\":\"%7B%22v%22%3A2%7D\"}", ((Keep) shadowOf((WebView) get(Robolectric.buildActivity(Play.class).setup().get(), "web")).getJavascriptInterface("AppKeep")).all());
  }

  static byte[] all(InputStream in) throws IOException { ByteArrayOutputStream o = new ByteArrayOutputStream(); byte[] b = new byte[65536]; for (int n; (n = in.read(b)) > 0; ) o.write(b, 0, n); return o.toByteArray(); }
  static WebResourceRequest ask(String u, String m) { return new WebResourceRequest() { public Uri getUrl() { return Uri.parse(u); } public boolean isForMainFrame() { return false; } public boolean isRedirect() { return false; } public boolean hasGesture() { return false; } public String getMethod() { return m; } public Map<String, String> getRequestHeaders() { return new HashMap<>(); } }; }
}
