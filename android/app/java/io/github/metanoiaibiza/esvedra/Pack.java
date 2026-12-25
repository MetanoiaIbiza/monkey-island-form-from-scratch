package io.github.metanoiaibiza.esvedra;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/**
 * Hands the files of the game to the page. They lie inside the app, nothing comes from the internet.
 * No Android classes in here: the tests on a computer (android/test) use this very class to serve the game out of the finished app.
 */
final class Pack {
    /** This name is reserved for files inside apps and belongs to no website. The saved game hangs on the address, so it must never change. */
    static final String HOST = "appassets.androidplatform.net", ROOT = "/game/", START = "https://" + HOST + ROOT + "index.html";

    /** The page may only use what lies in the app. 'unsafe-eval' is for the small decoder of the figures (WebAssembly) in web views before version 97. */
    static final String RULES = "default-src 'none'; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; media-src 'self' blob:; "
            + "connect-src 'self' blob:; worker-src 'self' blob:; base-uri 'none'; form-action 'none'";

    interface Source {
        InputStream open(String path) throws IOException;
    }

    static final class Answer {
        final int status;
        final String reason, type, charset;
        final Map<String, String> headers = new HashMap<>();
        final InputStream body;

        Answer(int status, String reason, String type, InputStream body) {
            this.status = status;
            this.reason = reason;
            this.type = type;
            this.charset = type.startsWith("text/") || type.equals("application/json") ? "utf-8" : null;
            this.body = body;
            headers.put("Cache-Control", "no-store");
            headers.put("X-Content-Type-Options", "nosniff");
            if (type.equals("text/html")) headers.put("Content-Security-Policy", RULES);
        }
    }

    /** The answer to one request. path is the part of the address after the host, without the question mark and what follows it. */
    static Answer answer(String method, String scheme, String host, String path, Source files) {
        if (!"https".equals(scheme) || !HOST.equals(host)) return none(403, "Forbidden");
        if (!"GET".equals(method)) return none(405, "Method Not Allowed");
        if (path == null || !path.startsWith(ROOT) || path.contains("..") || path.contains("//")) return none(404, "Not Found");
        String file = path.substring(1), type = type(file);
        if (type == null) return none(404, "Not Found");
        try {
            return new Answer(200, "OK", type, files.open(file));
        } catch (IOException e) {
            return none(404, "Not Found");
        }
    }

    private static Answer none(int status, String reason) {
        return new Answer(status, reason, "text/plain", new ByteArrayInputStream(new byte[0]));
    }

    private static String type(String file) {
        switch (file.substring(file.lastIndexOf('.') + 1).toLowerCase(Locale.ROOT)) {
            case "html": return "text/html";
            case "js": return "text/javascript";
            case "css": return "text/css";
            case "txt": return "text/plain";
            case "json": return "application/json";
            case "webp": return "image/webp";
            case "mp3": return "audio/mpeg";
            case "mp4": return "video/mp4";
            case "webm": return "video/webm";
            case "woff2": return "font/woff2";
            default: return null;      // the build script refuses a game with other kinds of files
        }
    }

    private Pack() { }
}
