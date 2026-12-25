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

    Keep(Context c) {
        file = c.getSharedPreferences(FILE, Context.MODE_PRIVATE);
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
