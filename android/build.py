#!/usr/bin/env python3
"""Builds the Android app out of the game in game/.

  python3 android/build.py                 android/out/es-vedra-trial.apk, or es-vedra.apk when it is signed with the real key
  python3 android/build.py --test          a second app beside the real one that lets a computer look into the page (android/out/es-vedra-test.apk)
  python3 android/build.py --web           only the files of the page (android/out/assets/game), to look at them in a browser
  python3 android/build.py --check         only looks whether the game still fits the app: nothing is fetched, nothing stays behind. tests/game/n_app.js runs it

Needs Java 11 or newer and the tools aapt2, zipalign and apksigner (Ubuntu: apt install aapt zipalign apksigner, or the build tools of the Android SDK in the PATH).
Everything else is fetched once, checked against the checksums below and kept in android/out/downloads.

The key. Android only installs a new version over the old one if both are signed with the same key, and only then the saved games stay. It is not part of this repository.
  ESVEDRA_KEY=/path/to/key.p12 ESVEDRA_KEY_PASSWORD_FILE=/path/to/password.txt python3 android/build.py
Without them the app is signed with a throw-away key made for this folder: good for trying things out, but phones refuse it as an update of the real one."""
import json, argparse, glob, hashlib, os, re, secrets, shutil, subprocess, sys, tarfile, tempfile, urllib.request, zipfile

VERSION, CODE = '2026.12.30.1', 2026123001      # both have to grow with every app that is given to somebody: year, month, day, and which one of that day

# The certificate (SHA-256) of the app that has been handed out. A build with another key stops: phones would refuse it as an update. For an app of your own put your certificate here, or None
SIGNER = '363f235785c7abd377181bc8ee80d6e7b221b6fa8582bca89be7a5ef005f917c'

HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.join(HERE, '..', 'game'); APP = os.path.join(HERE, 'app'); OUT = os.path.join(HERE, 'out'); ASSETS = os.path.join(OUT, 'assets'); WEB = os.path.join(ASSETS, 'game')
NPM = 'https://registry.npmjs.org/'
GET = {      # file: (address, sha256)
    'three.tgz': (NPM + 'three/-/three-0.170.0.tgz', '4a608a355dcaba72e0e5383cdc814303f5b6060b43c238cdf6932dceb699238d'),
    'd8.jar': ('https://storage.googleapis.com/r8-releases/raw/8.13.17/r8lib.jar', 'd31fd0dc751d48740009cdd9a485126acb1d0d14c59b9f05579479940f4adf74'),      # Google's compiler from Java to Android
    'android-34.jar': ('https://repo1.maven.org/maven2/org/robolectric/android-all/14-robolectric-10818077/android-all-14-robolectric-10818077.jar', '6be2218c6a53fe3c57bc22ebdc723edcb7270a8a6f187545708aa5c0ed813977'),      # what Android 14 offers to apps
}
CDN = 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js'      # as in game/lib/three.js
KINDS = {'html', 'js', 'css', 'txt', 'json', 'webp', 'mp3', 'mp4', 'webm', 'woff2'}      # as in Pack.java
PACKED = {'webm', 'woff2', 'arsc'}      # these go into the app as they are: packing makes them no smaller, and Android wants the last one unpacked

# What a phone never asks for stays at home: models the game does not load at all any more. The fuller figures and pictures for computers are left out too, their names stand in main.js and game/gfx/ (see phone())
OLD = ['vedra', 'vedra_m', 'tower', 'tower_m', 'rocks', 'finds', 'happy']

PAGE = [      # (what stands in game/index.html, what stands there in the app)
    ('grenze_400.woff2" as="font" type="font/woff2" crossorigin>\n', 'grenze_400.woff2" as="font" type="font/woff2" crossorigin>\n<script src="app.js"></script>\n'),      # before the first script of the page
    ('net=navigator.connection||{}', 'net={}'),      # the film lies in the app: how fast the line is does not matter
    ("/*PREF*/['webm','mp4']/*END*/", "/*PREF*/['webm']/*END*/"),      # the film as VP9 only: every Android phone has to play that (film/README.md)
    ("I.ext=list[0]||'mp4';", "I.ext=list[0]||'webm';if(I.way==='film'&&(!MS||!list.length))I.way='still';"),      # a phone that cannot play it gets the still picture at once: the whole film as one file (intro.js, 2.) is not in the app
    ("shape:r<.62?'p':r<1.45?'o':'l'", "shape:r<1?'p':'l'"),      # and only upright and wide. Tablets and folding phones, whose screens are nearly square, show the middle of one of them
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

def swap(name, pairs):
    """Changes lines of a file of the game. Every one of them has to be there exactly once, or the game has changed and somebody has to look."""
    p = os.path.join(WEB, name); s = read(p)
    for a, b in pairs:
        if s.count(a) != 1: sys.exit(f'{name} has changed, this is there {s.count(a)} times instead of once:\n{a}')
        s = s.replace(a, b)
    write(p, s)


def phone():
    """The files in assets/ that only computers load, by the names in main.js: figures with a lighter one beside them (_m) and the big ones of pictures that come in two sizes."""
    s = read(os.path.join(GAME, 'main.js')); a = re.findall(r"LITE && \[([\w', ]+)\]\.includes\(n\) \? n \+ '_m' : n", s); b = re.findall(r"if \(LITE\) gltfLoader\.manager\.setURLModifier\(u => u\.replace\(/\(([\w|]+)\)\\\.webp\$/, '\$1_m\.webp'\)\)", s)
    if len(a) != 1 or len(b) != 1: sys.exit('main.js has changed: the lighter files for phones were not found')
    figures, pictures = re.findall(r"'(\w+)'", a[0]), b[0].split('|'); there = set(os.listdir(os.path.join(GAME, 'assets'))); gone = [f'{n}.gltf.json' for n in figures + OLD] + [f'{n}.webp' for n in pictures] + ['happy_0.webp']
    need = [f'{n}_m.gltf.json' for n in figures] + [f'{n}_m.webp' for n in pictures]; miss = [n for n in need + gone if n not in there]
    if miss: sys.exit(f'not in game/assets: {miss}')
    twice = {n for n in there if '.' in n and re.sub(r'(\.\w+)$', r'_m\1', n) in there}      # all other pictures that come in two sizes: the island (game/gfx/), the engravings (plates.js) and the skins of the lighter figures ask for the small one (_m)
    return set(gone) | twice


def film():
    """The pieces of the film for the app (film/intro_<shape>_<number>.webm) and the list of their sizes in intro.js."""
    old = re.findall(r'/\*FILM\*/.*?/\*END\*/', read(os.path.join(WEB, 'intro.js')))
    if len(old) != 1: sys.exit('intro.js has changed: the list of the pieces was not found')
    rows = []
    for g in 'pl':
        n = sorted(glob.glob(os.path.join(HERE, 'film', f'intro_{g}_?.webm')))
        if len(n) != 4: sys.exit(f'android/film: the film intro_{g} is not complete')
        for f in n: shutil.copy(f, os.path.join(WEB, 'media'))
        rows.append(g + ':{webm:[' + ','.join(f'[{4 * i}.0,{os.path.getsize(f)}]' for i, f in enumerate(n)) + ']}')      # they begin at 0, 4, 8 and 12 seconds
    swap('intro.js', [(old[0], '/*FILM*/{' + ','.join(rows) + '}/*END*/'), ("return r < .62 ? 'p' : r < 1.45 ? 'o' : 'l';", "return r < 1 ? 'p' : 'l';")])
    # the title over the film: on a nearly square screen above the head of the player (upright film) or to the right of it (wide film). The page has a third film for these
    css = read(os.path.join(WEB, 'media', 'title.css')); square = re.findall(r'@media \(min-aspect-ratio:31/50\)\{\.ttl-b\{.*?\}\}', css)
    if len(square) != 1: sys.exit('title.css has changed: the place of the title on square screens was not found')
    swap('media/title.css', [(square[0], '@media (min-aspect-ratio:31/50){.ttl-b{--w:min(var(--cw)*.78,var(--ch) - var(--cw)*.2524 - 24px);--y:max(var(--top),var(--ch)*.25 - var(--cw)*.0631)}}\n'
        '@media (min-aspect-ratio:1/1){.ttl-b{--fw:max(var(--cw),var(--ch)*1.7778);--fh:max(var(--ch),var(--cw)*.5625);--w:calc(var(--ch)*.5);--x:calc(var(--cw)*.5 + var(--ch)*.14);--y:var(--top);'
        '--sx:calc(var(--cw)*.5 + var(--fw)*.169 - var(--x));--sy:calc(var(--ch)*.5 + var(--fh)*.042 - var(--y))}}')])


def voices():
    """The spoken sentences in the smaller form of the app (voice/, see voice/make.py). They have to be the same sentences as in game/assets/voice."""
    mine, old = os.path.join(HERE, 'voice'), os.path.join(WEB, 'assets/voice'); blind = lambda x: None if isinstance(x, list) and len(x) == 3 and all(isinstance(n, (int, float)) for n in x) else [blind(y) for y in x] if isinstance(x, list) else {k: blind(y) for k, y in x.items()} if isinstance(x, dict) else x      # without the places in the files
    if blind(json.loads(read(os.path.join(mine, 'index.json')))) != blind(json.loads(read(os.path.join(old, 'index.json')))): sys.exit('android/voice is older than game/assets/voice: run android/voice/make.py')
    if not os.path.exists(os.path.join(mine, 'timing.json')): sys.exit('android/voice/timing.json is missing (when is which word heard, and the mouths): run android/voice/make.py')
    shutil.rmtree(old); shutil.copytree(mine, old, ignore=lambda d, names: [n for n in names if not n.endswith(('.webm', '.json'))]); swap('voice.js', [("fetch(base + k + '.mp3', { cache })", "fetch(base + k + '.webm', { cache })")])


def web(three=None):
    """The game as it lies in game/, with everything it loads from other places put beside it. three: the main file of three.js, fetched if it is not given."""
    shutil.rmtree(ASSETS, ignore_errors=True); gone = phone()
    shutil.copytree(GAME, WEB, ignore=lambda d, names: [n for n in names if n.startswith('.') or n in gone or re.fullmatch(r'intro_[pol](_\d)?\.(mp4|webm)|intro_o\.webp', n)]); film(); voices()
    swap('intro.js', [("const phone = matchMedia('(pointer:coarse)').matches || innerWidth < 700;", 'const phone = true;')])      # the figure that is asked for early has to be the one that lies in the app
    swap('gfx/core.js', [("export const MOBILE = matchMedia('(pointer:coarse)').matches || innerWidth < 700;", 'export const MOBILE = true;'),      # also on a tablet with a mouse: only the lighter files lie in the app
        ('export const RICH = !LITE || (', 'export const RICH = false && (')])      # and at "Max" too: the full pictures stay at home, asking for them would leave ground and figures bare
    page = read(os.path.join(WEB, 'index.html')); version = re.findall(r'Version \d{4}-\d\d-\d\d / \d+', page)
    if len(version) != 1: sys.exit('index.html: the line with the version was not found')
    swap('index.html', PAGE + [(version[0], f'{version[0]}, Android app {VERSION}')]); shutil.copy(os.path.join(APP, 'web', 'app.js'), WEB)
    write(os.path.join(WEB, 'lib/three/three.module.js'), three or package('three.tgz')['build/three.module.js'].decode()); swap('lib/three.js', [(CDN, './three/three.module.js')])      # its helper files and licences lie there already
    check_web()


def check():
    """Every place in the game that the app changes has to be there still, and every lighter picture has to lie in the app. Done in a folder that is thrown away."""
    global OUT, ASSETS, WEB
    with tempfile.TemporaryDirectory() as t:
        OUT, ASSETS, WEB = t, os.path.join(t, 'assets'), os.path.join(t, 'assets', 'game'); web('export {};'); there = files(WEB); asked = set()
        for f in there:
            if f.endswith('.js') and not f.startswith('lib/'): asked |= set(re.findall(r"LITE \? '(\w+_m)' : '\w+'", read(os.path.join(WEB, f))))      # load(LITE ? 'gx_crowns_m' : 'gx_crowns')
        miss = [n for n in sorted(asked) if f'assets/{n}.webp' not in there]
        if miss: sys.exit(f'the app has no picture for {miss}')
        print(f'the game fits the app: {len(there)} files, {len(phone())} of game/assets stay at home, {len(asked)} lighter pictures looked for')


def files(top):
    return sorted(os.path.relpath(os.path.join(d, f), top) for d, _, fs in os.walk(top) for f in fs)


def check_web():
    """Nothing may be missing, and nothing may point out of the app."""
    have = set(files(WEB)); bad = [f for f in have if f.rsplit('.', 1)[-1] not in KINDS]
    if bad: sys.exit(f'Pack.java does not know these kinds of files: {bad}')
    for f in have:
        if not f.endswith(('.js', '.html', '.css')) or f.startswith('lib/three/'): continue
        s = read(os.path.join(WEB, f))
        for m in re.findall(r"(?:from|import)\s*\(?\s*['\"]([^'\"]+)['\"]", s):
            if m.startswith('.'): to = os.path.normpath(os.path.join(os.path.dirname(f), m))
            else: continue
            if to not in have: sys.exit(f'{f} loads {m}, but the app has no {to}')
        out = [u for u in re.findall(r'(?:https?:)?//[a-z0-9-]+(?:\.[a-z0-9-]+)+[^\s\'"`)]*', s) if 'www.w3.org' not in u]
        if out: sys.exit(f'{f} points out of the app: {out}')


# ---- the app ----

def build(test):
    for tool in ('java', 'javac', 'aapt2', 'zipalign', 'apksigner'):
        if not shutil.which(tool): sys.exit(f'{tool} is missing. Ubuntu: apt install default-jdk-headless aapt zipalign apksigner')
    # the key first: a slip of the pen must not end in an app that looks like the real one
    key, word = os.environ.get('ESVEDRA_KEY'), os.environ.get('ESVEDRA_KEY_PASSWORD_FILE'); own = bool(key) and not test; odd = [k for k in os.environ if k.startswith('ESVEDRA') and k not in ('ESVEDRA_KEY', 'ESVEDRA_KEY_PASSWORD_FILE')]
    if odd: sys.exit(f'{odd[0]} means nothing here. The names are ESVEDRA_KEY and ESVEDRA_KEY_PASSWORD_FILE')
    if bool(key) != bool(word): sys.exit('ESVEDRA_KEY and ESVEDRA_KEY_PASSWORD_FILE belong together, one of them is missing')
    for f in (key, word):
        if f and not os.path.isfile(f): sys.exit(f'{f} is not there')
    done = os.path.join(OUT, 'es-vedra-test.apk' if test else 'es-vedra.apk' if own else 'es-vedra-trial.apk')
    if os.path.exists(done): os.remove(done)      # nothing old stays behind if something goes wrong below
    work = os.path.join(OUT, 'work'); shutil.rmtree(work, ignore_errors=True); os.makedirs(os.path.join(work, 'classes')); android = fetch('android-34.jar'); d8 = fetch('d8.jar')
    manifest = read(os.path.join(APP, 'AndroidManifest.xml')); extra = []
    if test: manifest = manifest.replace('<application\n', '<application\n        android:debuggable="true"\n', 1).replace('"@string/name"', '"Es Vedrà TEST"').replace('"@string/short_name"', '"Es Vedrà TEST"'); extra = ['--rename-manifest-package', 'io.github.metanoiaibiza.esvedra.test']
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
    if not own:
        key, word = os.path.join(OUT, 'throw-away.p12'), os.path.join(OUT, 'throw-away.txt')
        if not os.path.exists(key):
            write(word, secrets.token_hex(12)); run('keytool', '-genkeypair', '-keystore', key, '-storetype', 'PKCS12', '-storepass:file', word, '-alias', 'esvedra', '-keyalg', 'RSA', '-keysize', '2048', '-validity', '10000', '-dname', 'CN=Throw-away key')
    ready = os.path.join(work, 'signed.apk')
    run('apksigner', 'sign', '--ks', key, '--ks-type', 'PKCS12', '--ks-pass', 'file:' + word, '--ks-key-alias', 'esvedra', '--min-sdk-version', '24', '--v1-signing-enabled', 'false', '--v2-signing-enabled', 'true', '--v3-signing-enabled', 'true',
        '--v4-signing-enabled', 'false', '--out', ready, os.path.join(work, 'aligned.apk'))
    run('zipalign', '-c', '-p', '4', ready); said = run('apksigner', 'verify', '--verbose', '--print-certs', '--min-sdk-version', '24', ready); print(said); who = re.search(r'certificate SHA-256 digest: (\w+)', said)[1]
    if own and SIGNER and who != SIGNER: sys.exit(f'This is not the key of the app that has been handed out (SIGNER in build.py), so phones would refuse this one as an update. Its certificate: {who}')
    os.replace(ready, done)
    print(f'{os.path.relpath(done)}  {os.path.getsize(done) / 1e6:.1f} MB, version {VERSION} ({CODE}), ' + ('signed with the real key' if own else 'signed with a throw-away key: only for trying out, phones refuse it as an update of the real app'))


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('--test', action='store_true'); a.add_argument('--web', action='store_true'); a.add_argument('--check', action='store_true'); a = a.parse_args(); check() if a.check else web()
    if a.check: pass
    elif a.web: print(f'{len(files(WEB))} files, {sum(os.path.getsize(os.path.join(WEB, f)) for f in files(WEB)) / 1e6:.1f} MB in {os.path.relpath(WEB)}')
    else: build(a.test)
