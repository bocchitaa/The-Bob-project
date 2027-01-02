#!/bin/bash
# Builds Bob.apk without Android Studio: only Google's build tools, one platform and a JDK.
# SDK: the folder with android-36 (platform) and android-16 (build tools). KEYS: a folder outside the repository.
set -e
cd "$(dirname "$0")"
SDK=${SDK:?the folder of the Android SDK parts}; KEYS=${KEYS:?a folder for your signing key, not in here}
export JAVA_HOME=${JAVA_HOME:?the folder of a JDK}; J="$JAVA_HOME/bin"; T="$SDK/android-16"; A="$SDK/android-36/android.jar"
ZXING=${ZXING:?core.jar of com.google.zxing:core from Maven Central, it reads QR codes}
OUT=${OUT:?a folder for the result}; rm -rf "$OUT/classes" "$OUT/gen" "$OUT/dex"; mkdir -p "$OUT/classes" "$OUT/gen" "$OUT/dex" "$KEYS"
"$T/aapt2" compile --dir res -o "$OUT/res.zip"
"$T/aapt2" link -o "$OUT/raw.apk" -I "$A" --manifest AndroidManifest.xml --java "$OUT/gen" -A assets "$OUT/res.zip"
"$J/javac" -encoding UTF-8 --release 17 -Xlint:all,-deprecation,-options,-serial,-this-escape -cp "$A;$ZXING" -d "$OUT/classes" "$OUT"/gen/bob/phone/*.java src/bob/phone/*.java
"$J/java" -cp "$T/lib/d8.jar" com.android.tools.r8.D8 --release --min-api 29 --lib "$A" --output "$OUT/dex" "$OUT"/classes/bob/phone/*.class "$ZXING"
(cd "$OUT/dex" && "$J/jar" uf ../raw.apk classes.dex)
"$T/zipalign" -f -p 4 "$OUT/raw.apk" "$OUT/aligned.apk"
if [ ! -f "$KEYS/bob.jks" ]; then
  head -c 24 /dev/urandom | base64 | tr -d '\n' > "$KEYS/password.txt"
  "$J/keytool" -genkeypair -keystore "$KEYS/bob.jks" -storepass:file "$KEYS/password.txt" -alias bob -keyalg RSA -keysize 3072 -validity 12000 -dname "CN=Bob" 2>/dev/null
fi
"$J/java" -jar "$T/lib/apksigner.jar" sign --ks "$KEYS/bob.jks" --ks-pass "file:$KEYS/password.txt" --out "$OUT/Bob.apk" "$OUT/aligned.apk"
"$J/java" -jar "$T/lib/apksigner.jar" verify --print-certs "$OUT/Bob.apk" | head -1
ls -l "$OUT/Bob.apk"
