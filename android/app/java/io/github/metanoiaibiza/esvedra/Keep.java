package io.github.metanoiaibiza.esvedra;

import android.content.Context;
import android.content.SharedPreferences;
import android.webkit.JavascriptInterface;

import org.json.JSONObject;

/**
 * The saved game, in a small file of the app. The web view writes its own storage to the phone only about once a minute: an app that is swiped away before that would lose the last steps.
 * web/app.js calls it for everything the game saves. The values are plain ASCII there, because the file is XML.
 */
public final class Keep {
    static final String NAME = "AppKeep", FILE = "game";      // res/xml/backup*.xml name the file as well

    private final SharedPreferences file;
    volatile boolean playing;      // the game is running, not the title screen: the page says so
    private boolean again;

    /** again: Android has closed the page in the middle of the game, this is the next one */
    Keep(Context c, boolean again) {
        file = c.getSharedPreferences(FILE, Context.MODE_PRIVATE);
        this.again = playing = again;
    }

    /** Is the game to go on where it was, without the film and the title? Yes only once: if the page loads itself anew, it starts like any other time. */
    @JavascriptInterface
    public synchronized boolean again() {
        boolean yes = again;
        again = false;
        return yes;
    }

    @JavascriptInterface
    public void playing(boolean yes) {
        playing = yes;
    }

    @JavascriptInterface
    public String all() {
        return new JSONObject(file.getAll()).toString();
    }

    @JavascriptInterface
    public void put(String name, String value) {
        file.edit().putString(name, value).apply();
    }

    @JavascriptInterface
    public void drop(String name) {
        file.edit().remove(name).apply();
    }
}
