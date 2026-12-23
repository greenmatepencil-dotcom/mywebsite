#!/bin/bash
set -e
cd "/root/site optimization/GreenMateAdminApp"
SDK=/opt/android-sdk; BT=$SDK/build-tools/35.0.0; M=/tmp/opencode/manual-apk; CACHE=/root/.gradle/caches
D=$(echo ~/.gradle/wrapper/dists/gradle-8.7-bin/*/gradle-8.7/lib)
STDLIB=$(find $CACHE/modules-2 -name 'kotlin-stdlib-1.9.24.jar' | head -1)
sed 's/<manifest /<manifest package="com.greenmate.admin" /' app/src/main/AndroidManifest.xml > $M/AndroidManifest.xml
timeout 400 $BT/aapt2 link -o $M/base.apk -I $SDK/platforms/android-35/android.jar --manifest $M/AndroidManifest.xml --min-sdk-version 26 --target-sdk-version 35 --version-code 1 --version-name 1.0 --auto-add-overlay $M/res-compiled/res.zip
rm -rf $M/classes2 && mkdir -p $M/classes2
javac -cp $SDK/platforms/android-35/android.jar -d $M/classes2 $M/gen/com/greenmate/admin/R.java
java -cp "$D/kotlin-compiler-embeddable-1.9.22.jar:$D/trove4j-1.0.20200330.jar:$D/kotlin-stdlib-1.9.22.jar:$D/annotations-24.0.1.jar" \
  org.jetbrains.kotlin.cli.jvm.K2JVMCompiler -no-stdlib -no-reflect \
  -classpath "$SDK/platforms/android-35/android.jar:$M/classes2:$STDLIB" \
  -d $M/classes2 app/src/main/java/com/greenmate/admin/MainActivity.kt
find $M/classes2 -name '*.class' | head
(cd $M/classes2 && jar cf $M/app-classes.jar .)
rm -rf $M/dexout2 && mkdir -p $M/dexout2
$BT/d8 --output $M/dexout2 --lib $SDK/platforms/android-35/android.jar $M/app-classes.jar $STDLIB
cp $M/base.apk $M/unsigned.apk
(cd $M/dexout2 && jar uf $M/unsigned.apk classes.dex)
$BT/zipalign -f 4 $M/unsigned.apk $M/aligned.apk
$BT/apksigner sign --ks $M/debug.keystore --ks-pass pass:android --key-pass pass:android --out "/root/site optimization/GreenMateAdminApp/GreenMate-Admin-v1.0.apk" $M/aligned.apk
$BT/apksigner verify "/root/site optimization/GreenMateAdminApp/GreenMate-Admin-v1.0.apk" && echo SIGN_OK
$BT/aapt dump badging "/root/site optimization/GreenMateAdminApp/GreenMate-Admin-v1.0.apk" 2>/dev/null | head -3
ls -la "/root/site optimization/GreenMateAdminApp/GreenMate-Admin-v1.0.apk"
