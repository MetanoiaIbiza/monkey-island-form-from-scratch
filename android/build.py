#!/usr/bin/env python3
"""Builds the Android app out of the game in game/.

  python3 android/build.py                 android/out/es-vedra.apk
  python3 android/build.py --test          a second app beside the real one that lets a computer look into the page (android/out/es-vedra-test.apk)
  python3 android/build.py --web           only the files of the page (android/out/assets/game), to look at them in a browser

Needs Java 11 or newer and the tools aapt2, zipalign and apksigner (Ubuntu: apt install aapt zipalign apksigner, or the build tools of the Android SDK in the PATH).
Everything else is fetched once, checked against the checksums below and kept in android/out/downloads.

The key. Android only installs a new version over the old one if both are signed with the same key, and only then the saved games stay. It is not part of this repository.
  ESVEDRA_KEY=/path/to/key.p12 ESVEDRA_KEY_PASSWORD_FILE=/path/to/password.txt python3 android/build.py
Without them the app is signed with a throw-away key made for this folder: good for trying things out, but not over an app signed with the real one."""
import argparse, hashlib, os, re, secrets, shutil, subprocess, sys, tarfile, urllib.request, zipfile

VERSION, CODE = '2026.12.25', 2026122501      # both have to grow with every app that is given to somebody: year, month, day, and which one of that day

HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.join(HERE, '..', 'game'); APP = os.path.join(HERE, 'app'); OUT = os.path.join(HERE, 'out'); ASSETS = os.path.join(OUT, 'assets'); WEB = os.path.join(ASSETS, 'game')
NPM = 'https://registry.npmjs.org/'
GET = {      # file: (address, sha256)
    'three.tgz': (NPM + 'three/-/three-0.170.0.tgz', '4a608a355dcaba72e0e5383cdc814303f5b6060b43c238cdf6932dceb699238d'),
    'nunito.tgz': (NPM + '@fontsource-variable/nunito/-/nunito-6.0.0.tgz', 'cea91f362afa2988e4f4498559a43f4729e0bc54658f549a3b5e452f7ad0a2ea'),
    'pirata-one.tgz': (NPM + '@fontsource/pirata-one/-/pirata-one-6.0.0.tgz', 'f4829301e6817f162742a177fa2ec3220b8f92dc9f54bf1cf234905e3f6d406f'),
    'd8.jar': ('https://storage.googleapis.com/r8-releases/raw/8.13.17/r8lib.jar', 'd31fd0dc751d48740009cdd9a485126acb1d0d14c59b9f05579479940f4adf74'),      # Google's compiler from Java to Android
    'android-34.jar': ('https://repo1.maven.org/maven2/org/robolectric/android-all/14-robolectric-10818077/android-all-14-robolectric-10818077.jar', '6be2218c6a53fe3c57bc22ebdc723edcb7270a8a6f187545708aa5c0ed813977'),      # what Android 14 offers to apps
}
CDN = 'https://cdn.jsdelivr.net/npm/three@0.170.0/'
THREE = ['build/three.module.js', 'examples/jsm/libs/meshopt_decoder.module.js', 'examples/jsm/loaders/GLTFLoader.js', 'examples/jsm/utils/BufferGeometryUtils.js', 'examples/jsm/utils/SkeletonUtils.js']
KINDS = {'html', 'js', 'css', 'txt', 'json', 'webp', 'mp3', 'mp4', 'webm', 'woff2'}      # as in Pack.java
PACKED = {'webp', 'mp3', 'mp4', 'webm', 'woff2', 'arsc'}      # small already: they go into the app as they are

FONTS = 'https://fonts.googleapis.com/css2?family=Pirata+One&family=Nunito:wght@400;600;700;800&display=swap'
PAGE = [      # (what stands in game/index.html, what stands there in the app)
    ('<link rel="preconnect" href="https://fonts.googleapis.com">\n', ''),
    (f'<link href="{FONTS}" rel="stylesheet" media="print" onload="this.media=\'all\'">\n', '<link href="vendor/fonts/fonts.css" rel="stylesheet">\n<script src="app.js"></script>\n'),
    (f'<noscript><link href="{FONTS}" rel="stylesheet"></noscript>\n', ''),
    (f'"three":"{CDN}build/three.module.js","three/addons/":"{CDN}examples/jsm/"', '"three":"./vendor/three/build/three.module.js","three/addons/":"./vendor/three/examples/jsm/"'),
    ('net=navigator.connection||{}', 'net={}'),      # the film lies in the app: how fast the line is does not matter
    ("/*PREF*/['webm','mp4']/*END*/", "/*PREF*/['mp4']/*END*/"),      # every Android phone plays H.264 in its chip, so the second kind stays at home
    ('No se pudo cargar la isla. Revisa la conexión y prueba de nuevo.', 'No se pudo cargar la isla. Cierra la aplicación y vuelve a abrirla.'),
    ('The island could not be loaded. Check your connection and try again.', 'The island could not be loaded. Close the app and open it again.'),
    ('Este navegador es demasiado antiguo para el juego. Actualízalo, por favor.', 'Actualiza «Android System WebView» en Play Store: es demasiado antiguo para el juego.'),
    ('This browser is too old for the game. Please update it.', 'Please update “Android System WebView” in the Play Store: it is too old for the game.'),
]


def run(*a, **k):
    r = subprocess.run([str(x) for x in a], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **k); out = '\n'.join(l for l in r.stdout.splitlines() if not l.startswith('Picked up '))
    if r.returncode: sys.exit(f'{a[0]} failed:\n{out}')
    return out


def read(p):
    with open(p, encoding='utf-8') as f: return f.read()


def write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f: f.write(s)


def fetch(name):
    url, want = GET[name]; p = os.path.join(OUT, 'downloads', name); os.makedirs(os.path.dirname(p), exist_ok=True)
    if not os.path.exists(p):
        print('fetching', url); urllib.request.urlretrieve(url, p + '.part'); os.replace(p + '.part', p)
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    if h.hexdigest() != want: sys.exit(f'{p} is not the file it should be (sha256 {h.hexdigest()}). Remove it and try again.')
    return p


def package(name):
    """The files of a package from npm: name in the package -> content."""
    with tarfile.open(fetch(name)) as t: return {m.name.split('/', 1)[1]: t.extractfile(m).read() for m in t if m.isfile()}


# ---- the page ----

def web():
    """The game as it lies in game/, with everything it loads from other places put beside it."""
    shutil.rmtree(ASSETS, ignore_errors=True)
    # left out: the film for browsers that cannot stream (the web view can), and its pieces in the second kind
    shutil.copytree(GAME, WEB, ignore=lambda d, names: [n for n in names if n.startswith('.') or re.fullmatch(r'intro_[pol]\.mp4|intro_[pol]_\d\.webm', n)])
    page = read(os.path.join(WEB, 'index.html')); version = re.findall(r'Version \d{4}-\d\d-\d\d / \d+', page)
    if len(version) != 1: sys.exit('index.html: the line with the version was not found')
    for a, b in PAGE + [(version[0], f'{version[0]}, Android app {VERSION}')]:
        if page.count(a) != 1: sys.exit(f'index.html has changed, this is there {page.count(a)} times instead of once:\n{a}')
        page = page.replace(a, b)
    write(os.path.join(WEB, 'index.html'), page); shutil.copy(os.path.join(APP, 'web', 'app.js'), WEB)
    three = package('three.tgz')
    for n in THREE + ['LICENSE']: write(os.path.join(WEB, 'vendor/three', n if n != 'LICENSE' else 'LICENSE.txt'), three[n].decode())
    css = ''
    for name, family, title in (('pirata-one.tgz', "'Pirata One'", 'pirata-one'), ('nunito.tgz', "'Nunito Variable'", 'nunito')):
        p = package(name); faces = re.findall(r'@font-face \{.*?\}', p['index.css'].decode(), re.S)
        if not faces or not all(f'font-family: {family};' in f for f in faces): sys.exit(f'{name}: the list of fonts looks different')
        for f in faces:
            file = re.search(r'url\(\./files/([\w.-]+\.woff2)\)', f)[1]; os.makedirs(os.path.join(WEB, 'vendor/fonts'), exist_ok=True)
            with open(os.path.join(WEB, 'vendor/fonts', file), 'wb') as o: o.write(p['files/' + file])
            css += re.sub(r'src: .*?;', f"src: url({file}) format('woff2');", f).replace(' Variable', '') + '\n'
        write(os.path.join(WEB, f'vendor/fonts/{title}-OFL.txt'), p['LICENSE'].decode())
    write(os.path.join(WEB, 'vendor/fonts/fonts.css'), css)
    credits = read(os.path.join(WEB, 'CREDITS.txt')); a = 'Pirata One and Nunito (SIL Open Font License), loaded from Google Fonts'
    if credits.count(a) != 1: sys.exit('CREDITS.txt has changed: the line about the fonts was not found')
    write(os.path.join(WEB, 'CREDITS.txt'), credits.replace(a, 'Pirata One and Nunito (SIL Open Font License, licence texts in vendor/fonts)').replace('https://github.com/mrdoob/three.js\n', 'https://github.com/mrdoob/three.js (licence text in vendor/three)\n'))
    check_web()


def files(top):
    return sorted(os.path.relpath(os.path.join(d, f), top) for d, _, fs in os.walk(top) for f in fs)


def check_web():
    """Nothing may be missing, and nothing may point out of the app."""
    have = set(files(WEB)); bad = [f for f in have if f.rsplit('.', 1)[-1] not in KINDS]
    if bad: sys.exit(f'Pack.java does not know these kinds of files: {bad}')
    for f in have:
        if not f.endswith(('.js', '.html', '.css')) or f.startswith('vendor/three/'): continue
        s = read(os.path.join(WEB, f))
        for m in re.findall(r"(?:from|import)\s*\(?\s*['\"]([^'\"]+)['\"]", s):
            if m.startswith('three'): to = 'vendor/three/' + ('build/three.module.js' if m == 'three' else 'examples/jsm/' + m[13:])
            elif m.startswith('.'): to = os.path.normpath(os.path.join(os.path.dirname(f), m))
            else: continue
            if to not in have: sys.exit(f'{f} loads {m}, but the app has no {to}')
        out = [u for u in re.findall(r'(?:https?:)?//[a-z0-9-]+(?:\.[a-z0-9-]+)+[^\s\'"`)]*', s) if 'www.w3.org' not in u]
        if out: sys.exit(f'{f} points out of the app: {out}')


# ---- the app ----

def build(test):
    for tool in ('java', 'javac', 'aapt2', 'zipalign', 'apksigner'):
        if not shutil.which(tool): sys.exit(f'{tool} is missing. Ubuntu: apt install default-jdk-headless aapt zipalign apksigner')
    work = os.path.join(OUT, 'work'); shutil.rmtree(work, ignore_errors=True); os.makedirs(os.path.join(work, 'classes')); android = fetch('android-34.jar'); d8 = fetch('d8.jar')
    manifest = read(os.path.join(APP, 'AndroidManifest.xml')); extra = []
    if test: manifest = manifest.replace('<application\n', '<application\n        android:debuggable="true"\n', 1); extra = ['--rename-manifest-package', 'io.github.metanoiaibiza.esvedra.test']
    # with another name the test app lies beside the real one and leaves its saved game alone. The class of the screen keeps its full name
    manifest = manifest.replace('android:name=".Play"', 'android:name="io.github.metanoiaibiza.esvedra.Play"'); write(os.path.join(work, 'AndroidManifest.xml'), manifest)
    run('aapt2', 'compile', '--dir', os.path.join(APP, 'res'), '-o', os.path.join(work, 'res.zip'))
    run('aapt2', 'link', '-I', android, '--manifest', os.path.join(work, 'AndroidManifest.xml'), '--java', os.path.join(work, 'gen'), '--version-code', CODE, '--version-name', VERSION + ('-test' if test else ''),
        *extra, '-o', os.path.join(work, 'base.apk'), os.path.join(work, 'res.zip'))
    sources = [os.path.join(d, f) for top in (os.path.join(APP, 'java'), os.path.join(work, 'gen')) for d, _, fs in os.walk(top) for f in fs if f.endswith('.java')]
    said = run('javac', '-nowarn', '-Xlint:-options', '--release', '8', '-encoding', 'UTF-8', '-classpath', android, '-d', os.path.join(work, 'classes'), *sources, cwd=work)
    if said: print(said)
    java = os.path.dirname(os.path.dirname(os.path.realpath(shutil.which('javac'))))      # the basic classes of Java itself
    said = run('java', '-cp', d8, 'com.android.tools.r8.D8', '--release', '--min-api', '24', '--lib', java, '--lib', android, '--output', work, *(os.path.join(work, 'classes', c) for c in files(os.path.join(work, 'classes'))))
    if said: print(said)
    # one file out of all of them, always in the same order and with the same date: the same game gives the same app
    raw = os.path.join(work, 'raw.apk')
    with zipfile.ZipFile(raw, 'w') as z, zipfile.ZipFile(os.path.join(work, 'base.apk')) as base:
        def add(name, data):
            i = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)); i.external_attr = 0o644 << 16; i.compress_type = zipfile.ZIP_STORED if name.rsplit('.', 1)[-1] in PACKED else zipfile.ZIP_DEFLATED; z.writestr(i, data, compresslevel=9)
        for n in sorted(base.namelist(), key=lambda n: (n != 'AndroidManifest.xml', n)): add(n, base.read(n))
        with open(os.path.join(work, 'classes.dex'), 'rb') as f: add('classes.dex', f.read())
        for n in files(ASSETS):
            with open(os.path.join(ASSETS, n), 'rb') as f: add('assets/' + n.replace(os.sep, '/'), f.read())
    run('zipalign', '-p', '-f', '4', raw, os.path.join(work, 'aligned.apk'))
    key, word = os.environ.get('ESVEDRA_KEY'), os.environ.get('ESVEDRA_KEY_PASSWORD_FILE'); own = bool(key)
    if not own:
        key, word = os.path.join(OUT, 'throw-away.p12'), os.path.join(OUT, 'throw-away.txt')
        if not os.path.exists(key):
            write(word, secrets.token_hex(12)); run('keytool', '-genkeypair', '-keystore', key, '-storetype', 'PKCS12', '-storepass:file', word, '-alias', 'esvedra', '-keyalg', 'RSA', '-keysize', '2048', '-validity', '10000', '-dname', 'CN=Throw-away key')
    elif not word: sys.exit('ESVEDRA_KEY_PASSWORD_FILE is missing')
    done = os.path.join(OUT, 'es-vedra-test.apk' if test else 'es-vedra.apk')
    run('apksigner', 'sign', '--ks', key, '--ks-type', 'PKCS12', '--ks-pass', 'file:' + word, '--ks-key-alias', 'esvedra', '--min-sdk-version', '24', '--v1-signing-enabled', 'false', '--v2-signing-enabled', 'true', '--v3-signing-enabled', 'true',
        '--v4-signing-enabled', 'false', '--out', done, os.path.join(work, 'aligned.apk'))
    run('zipalign', '-c', '-p', '4', done); print(run('apksigner', 'verify', '--verbose', '--print-certs', '--min-sdk-version', '24', done))
    print(f'{os.path.relpath(done)}  {os.path.getsize(done) / 1e6:.1f} MB, version {VERSION} ({CODE}), ' + ('signed with the given key' if own else 'signed with a throw-away key'))


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('--test', action='store_true'); a.add_argument('--web', action='store_true'); a = a.parse_args(); web()
    if a.web: print(f'{len(files(WEB))} files, {sum(os.path.getsize(os.path.join(WEB, f)) for f in files(WEB)) / 1e6:.1f} MB in {os.path.relpath(WEB)}')
    else: build(a.test)
