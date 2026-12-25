# The Android app

The game from `game/` as an app of its own: it fills the whole screen, needs no internet and keeps the saved game inside the app. It runs on Android 7 and newer. The only permission it asks for is vibration.

So far it has been tested on a computer only: in a browser, and with the Java part on simulated versions of Android.

## Build it

You need Python 3, Java 11 or newer, and three small tools. On Ubuntu:

```
sudo apt install default-jdk-headless aapt zipalign apksigner
python3 android/build.py
```

The app is then in `android/out/es-vedra.apk`. The Android SDK is not needed. The first time, the script fetches what is missing (three.js, the two fonts, Google's compiler D8 and the Android classes) and checks each file against a checksum.

## Install it

Copy the APK to the phone and open it there. Android asks whether the app that opens it may install apps: allow it. Or with a cable: `adb install android/out/es-vedra.apk`.

## The key

Android only installs a new version over an old one if both are signed with the same key. Otherwise the old app has to be removed first, and its saved game with it.

Without a key of your own, the script signs with a throw-away key that it makes once and keeps in `android/out`. To use your own:

```
ESVEDRA_KEY=/path/to/key.p12 ESVEDRA_KEY_PASSWORD_FILE=/path/to/password.txt python3 android/build.py
```

The entry in the key file has to be called `esvedra`. Keep the key and its password out of this repository. `.gitignore` leaves out `*.p12`, `*.jks` and `*.keystore`.

Before you hand out a new version, raise `VERSION` and `CODE` at the top of `build.py`: Android refuses a version with a lower code than the installed one.

## How it works

| File | What it does |
|---|---|
| `app/java/.../Play.java` | The only screen: a web view that shows the game. Full screen, keyboard, back button, and what happens when Android closes the page to save memory |
| `app/java/.../Pack.java` | Answers every request of the page with a file from inside the app. Everything else is refused, and the page gets rules that forbid other addresses |
| `app/java/.../Keep.java` | The saved game. The web view writes its own storage to the phone only about once a minute, so the app keeps a copy that is written at once |
| `app/web/app.js` | Added to the page: fills the page's storage from the saved game, answers the back button, and keeps the name field in sight above the keyboard |
| `app/AndroidManifest.xml`, `app/res/` | Name, icon, messages in English, German and Spanish, and what goes into the phone's backup (only the saved game) |
| `icon.py` | Makes the icon and the start picture from the intro film. Needs `ffmpeg`, Pillow and numpy |
| `build.py` | Copies the game, puts three.js and the fonts beside it, changes a few lines of `index.html` for the app and builds the APK |

The game does not know that it runs in an app. If a line of `game/index.html` that `build.py` changes looks different one day, the script stops and says which one.

The page lives at `https://appassets.androidplatform.net/game/index.html`, an address reserved for files inside apps. It must stay the same.

## Test it

```
android/test/run.sh                                           # the page out of the finished app, in a test browser without internet
APK=$PWD/android/out/es-vedra.apk tests/run.sh story-en       # the tests of the game, played out of the app (after android/test/run.sh)
android/test/unit.sh                                          # the Java part on simulated versions of Android, needs Gradle
```

The first two need what [tests/README.md](../tests/README.md) lists.

`python3 android/build.py --test` makes a second app that can be installed beside the real one. With a cable, its page can be looked into from Chrome on a computer (`chrome://inspect`).
