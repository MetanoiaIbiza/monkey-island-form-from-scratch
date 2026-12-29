# The Android app

The game from `game/` as an app of its own: it fills the whole screen, needs no internet and keeps the saved game inside the app. It runs on Android 7 and newer. The only permission it asks for is vibration.

So far it has been tested on a computer only: in a browser, with the Java part on simulated versions of Android 7 to 14, and on Android 12 in an emulator (installing, loading, keyboard, back button, saved game). The emulator had no graphics chip, so how fluently the 3D pictures run can only be seen on a phone.

Some phones cannot play it, because Android's web view does not give them the 3D graphics it needs (WebGL 2): those with an Adreno 3xx chip and Android 7 or 8, and, going by the source of web view 162, from early 2027 on also many with a PowerVR chip. The app then says so.

## Build it

You need Python 3, Java 11 or newer, and three small tools. On Ubuntu:

```
sudo apt install default-jdk-headless aapt zipalign apksigner
python3 android/build.py
```

The app is then in `android/out/es-vedra-trial.apk`, signed with a throw-away key (see [The key](#the-key)). The Android SDK is not needed. The first time, the script fetches what is missing (three.js, the two fonts, Google's compiler D8 and the Android classes) and checks each file against a checksum.

## Install it

Copy the APK to the phone and open it there, from the browser or from the app for files ("Files", on Samsung "My Files"). Apps that may not install others, such as many chat apps, often do nothing when the file is tapped in them. With a cable: `adb install android/out/es-vedra.apk`.

What the phone may ask, because the game does not come from a store:

- **"For your security, your phone currently isn't allowed to install unknown apps from this source":** tap Settings, allow it, go back. Android asks this once for each app that opens such files.
- **Samsung says the app was blocked:** on newer Galaxy phones the Auto Blocker is on. Settings > Security and privacy > Auto Blocker: switch it off, install, switch it on again. The same goes for every new version.
- **Google Play Protect recommends a scan:** that is normal for an app it has never seen. Let it scan the app.
- **Xiaomi shows a warning over the whole screen:** tick the box, wait until the button can be pressed.

From 2027 on, phones with Google services are to refuse apps whose developer is not registered with Google, updates too ([details](https://developer.android.com/developer-verification)). Before that happens the name `io.github.metanoiaibiza.esvedra` and the certificate of the key have to be registered, or the phone set to allow such apps.

## The key

Android only installs a new version over an old one if both are signed with the same key. Otherwise the old app has to be removed first, and its saved game with it.

Without a key, the script signs with a throw-away key that it makes once and keeps in `android/out`. That app is for trying things out only. The app for other people is signed with the real key and is then called `es-vedra.apk`:

```
ESVEDRA_KEY=/path/to/key.p12 ESVEDRA_KEY_PASSWORD_FILE=/path/to/password.txt python3 android/build.py
```

The certificate of the real key stands in `build.py` (`SIGNER`), and the script stops when it is given another one. The key and its password are not in this repository and must never get here. Keep them in two safe places: if they are lost, nobody can make an update of the installed app any more.

For an app of your own, make your own key and put its certificate into `SIGNER` (the script tells you what it is). Everybody who has the app can read the name in the certificate, so choose a neutral one:

```
openssl rand -hex 16 > password.txt
keytool -genkeypair -keystore key.p12 -storetype PKCS12 -storepass:file password.txt -alias esvedra -keyalg RSA -keysize 4096 -validity 36500 -dname "CN=The Rock of Es Vedra"
```

Before you hand out a new version, raise `VERSION` and `CODE` at the top of `build.py`: Android refuses a version with a lower code than the installed one.

## How it works

| File | What it does |
|---|---|
| `app/java/.../Play.java` | The only screen: a web view that shows the game. Full screen, keyboard, back button, and what happens when Android closes the page to save memory |
| `app/java/.../Pack.java` | Answers every request of the page with a file from inside the app. Everything else is refused, and the page gets rules that forbid other addresses |
| `app/java/.../Keep.java` | The saved game. The web view writes its own storage to the phone only about once a minute, so the app keeps a copy that is written at once |
| `app/web/app.js` | Added to the page: fills the page's storage from the saved game, answers the back button, keeps the name field in sight above the keyboard, and shows all credits and licences in the settings |
| `film/` | The intro film once more, smaller than for the web page, see [film/README.md](film/README.md) |
| `voice/` | The spoken sentences once more as Opus, smaller than the mp3 files of the web page. `voice/make.py` makes them; run it again when `game/assets/voice` changes |
| `app/AndroidManifest.xml`, `app/res/` | Name, icon, messages in English, German and Spanish, and what goes into the phone's backup (only the saved game) |
| `icon.py` | Makes the icon and the start picture from the intro film. Needs `ffmpeg`, Pillow and numpy |
| `build.py` | Copies the game without the files that only computers load, puts three.js and the fonts beside it, changes a few lines of the page for the app and builds the APK |

The game does not know that it runs in an app. If a line of `game/` that `build.py` changes looks different one day, the script stops and says which one.

The app is kept below 30 MB, so that it can be sent as a file.

The page lives at `https://appassets.androidplatform.net/game/index.html`, an address reserved for files inside apps. It must stay the same.

## Test it

```
android/test/run.sh                                           # the page out of the finished app, in a test browser without internet
CHROME=/path/to/chrome LIMIT=420 PATIENCE=300 android/test/run.sh       # the same in an older browser (slower): phones with Android 7 stay at version 119, those with Android 8 and 9 at 138
APK=$PWD/android/out/es-vedra-trial.apk tests/run.sh story-en       # the tests of the game, played out of the app (after android/test/run.sh)
android/test/unit.sh                                          # the Java part on simulated versions of Android, needs Gradle
```

All but the last need what [tests/README.md](../tests/README.md) lists.

`python3 android/build.py --test` makes a second app, "Es Vedrà TEST", that can be installed beside the real one. With a cable, its page can be looked into from Chrome on a computer (`chrome://inspect`).
