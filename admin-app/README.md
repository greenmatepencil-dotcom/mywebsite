# GreenMate Admin App (Android)

Admin panel-a (`admin/`) full-screen WebView-a open pannum Android app.

## Features
- Fingerprint / Face / Phone PIN unlock (5 min remember)
- Native GitHub bridge (WebView fetch problem illa)
- Gallery + camera photo upload
- Same admin panel: products, price fix, history, CSV

## Build
Requirements: JDK 17, Android SDK (platform 35, build-tools 35).

```bash
# Normal machine (Gradle):
./gradlew :app:assembleDebug

# This repo's server (manual build, aapt2 + kotlinc + d8 + apksigner):
bash build-apk-manual-v2.sh
```

APK output: `GreenMate-Admin-v1.0.apk`.

## Token note
The personal APK has the GitHub token embedded (`MainActivity.kt`, `TOKEN` constant) so it opens without login.
**Never share that APK.** This source copy has the token removed.
For a new phone: set your own token in `TOKEN`, build, install.

## Install on a new phone
1. Download/clone this repo
2. Set `TOKEN` in `app/src/main/java/com/greenmate/admin/MainActivity.kt`
3. Build APK (above) and install
   - or open https://www.greenmatepencil.in/admin/ in Chrome and login with the token
