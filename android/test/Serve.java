package io.github.metanoiaibiza.esvedra;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import com.sun.net.httpserver.HttpsConfigurator;
import com.sun.net.httpserver.HttpsServer;

import java.io.FileInputStream;
import java.io.FileNotFoundException;
import java.io.IOException;
import java.io.InputStream;
import java.net.InetSocketAddress;
import java.security.KeyStore;
import java.util.concurrent.Executors;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;
import javax.net.ssl.KeyManagerFactory;
import javax.net.ssl.SSLContext;

/**
 * For tests on a computer: serves the game out of the finished app, with the very class that does it on the phone (Pack).
 *   Serve app.apk 8800                  http://localhost:8800/ is the page, as the tests in tests/ want it
 *   Serve app.apk 8801 name.p12         https under the real name, for a browser that is told to look for it here (app.js)
 */
public final class Serve {
    public static void main(String[] a) throws Exception {
        ZipFile apk = new ZipFile(a[0]);
        InetSocketAddress at = new InetSocketAddress("127.0.0.1", Integer.parseInt(a[1]));
        boolean named = a.length > 2;
        HttpServer s = named ? HttpsServer.create(at, 0) : HttpServer.create(at, 0);
        if (named) {
            KeyStore k = KeyStore.getInstance("PKCS12");
            try (InputStream in = new FileInputStream(a[2])) { k.load(in, "testtest".toCharArray()); }
            KeyManagerFactory f = KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm());
            f.init(k, "testtest".toCharArray());
            SSLContext c = SSLContext.getInstance("TLS");
            c.init(f.getKeyManagers(), null, null);
            ((HttpsServer) s).setHttpsConfigurator(new HttpsConfigurator(c));
        }
        s.createContext("/", x -> {
            try (HttpExchange e = x) { answer(e, apk, named); }
        });
        s.setExecutor(Executors.newFixedThreadPool(12));
        s.start();
        System.out.println("ready");
    }

    private static void answer(HttpExchange x, ZipFile apk, boolean named) throws IOException {
        String path = x.getRequestURI().getPath(), host = named ? x.getRequestHeaders().getFirst("Host") : Pack.HOST;
        if (!named) path = Pack.ROOT + (path.equals("/") ? "index.html" : path.substring(1));
        Pack.Answer r = Pack.answer(x.getRequestMethod(), "https", host, path, file -> {
            ZipEntry e = apk.getEntry("assets/" + file);
            if (e == null || e.isDirectory()) throw new FileNotFoundException(file);
            return apk.getInputStream(e);
        });
        r.headers.forEach((k, v) -> x.getResponseHeaders().set(k, v));
        x.getResponseHeaders().set("Content-Type", r.type + (r.charset == null ? "" : "; charset=" + r.charset));
        if (x.getRequestHeaders().containsKey("Range")) System.out.println("RANGE " + path);      // Pack does not answer requests for parts: nothing in the app may ask for them
        x.sendResponseHeaders(r.status, 0);
        try (InputStream in = r.body) { in.transferTo(x.getResponseBody()); }
        catch (IOException gone) { /* the page has lost interest */ }
    }
}
