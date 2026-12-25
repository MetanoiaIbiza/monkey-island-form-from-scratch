#!/bin/bash
# Tests the page inside the finished app: android/test/run.sh [app.apk] [cases]      (first python3 android/build.py; without a name it takes the app built last)
# It needs what tests/ needs (see tests/README.md) and Java.
HERE=$(cd "$(dirname "$0")" && pwd); APK=$(realpath "${1:-$(ls -t "$HERE"/../out/es-vedra.apk "$HERE"/../out/es-vedra-trial.apk 2> /dev/null | head -1)}") || exit 1; cd "$HERE"; O=../out/test; mkdir -p $O; PORT=${PORT:-$((8900 + RANDOM % 90))}; export PORT
unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS; LIMIT=${LIMIT:-170}; export LIMIT; javac -nowarn -d $O Serve.java ../app/java/io/github/metanoiaibiza/esvedra/Pack.java || exit 1
[ -f $O/name.p12 ] || keytool -genkeypair -keystore $O/name.p12 -storetype PKCS12 -storepass testtest -alias name -keyalg RSA -keysize 2048 -validity 3650 -dname "CN=appassets.androidplatform.net" 2> /dev/null
java -cp $O io.github.metanoiaibiza.esvedra.Serve "$APK" $PORT $O/name.p12 > $O/serve.log 2>&1 & SRV=$!; trap "kill $SRV 2>/dev/null" EXIT; for i in $(seq 50); do grep -q ready $O/serve.log && break; sleep .1; done
[ $# -gt 1 ] && shift && LIST="$*" || LIST="start:en start:es again:en again:es kept:en kept:es files:en nofilm:en old:en old:es keyboard:en:412x915x560 keyboard:es:360x640x330 keyboard:es:915x412x190 gone:en gone:es loading:en nogl:en"; pids=()
for t in $LIST; do ../../tests/slot timeout -k 5 $((LIMIT + 5)) node app.js ${t//:/ } > $O/${t//:/_}.txt 2>&1 & pids+=($!); done; wait "${pids[@]}"
r=0; for t in $LIST; do f=$O/${t//:/_}.txt; grep -q PASSED $f && ! grep -qE "FAILED|: 0 ok" $f || r=1; grep -E "FAIL|PASSED|BROWSER|Error" $f | cut -c1-600; done; grep RANGE $O/serve.log && r=1; exit $r
