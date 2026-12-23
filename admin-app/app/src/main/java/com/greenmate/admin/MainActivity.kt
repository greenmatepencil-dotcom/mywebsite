package com.greenmate.admin

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.hardware.biometrics.BiometricPrompt
import android.hardware.biometrics.BiometricManager
import android.os.Build
import android.os.CancellationSignal
import android.widget.EditText
import android.widget.TextView
import android.webkit.JavascriptInterface
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest
import android.content.ContentProvider
import android.content.ContentValues
import android.content.Intent
import android.content.UriMatcher
import android.content.pm.ProviderInfo
import android.database.Cursor
import android.graphics.Bitmap
import android.net.Uri
import android.os.Bundle
import android.os.ParcelFileDescriptor
import android.provider.MediaStore
import android.view.View
import android.webkit.*
import android.widget.Button
import android.widget.ProgressBar
import java.io.File
import java.io.FileNotFoundException

class CameraProvider : ContentProvider() {
    private val matcher = UriMatcher(UriMatcher.NO_MATCH)
    override fun onCreate(): Boolean { matcher.addURI("com.greenmate.admin.fileprovider", "camera/*", 1); return true }
    private fun fileFor(uri: Uri): File {
        val dir = File(context!!.cacheDir, "camera")
        return File(dir, uri.lastPathSegment ?: "")
    }
    override fun getType(uri: Uri): String? = "image/jpeg"
    override fun query(uri: Uri, p: Array<out String>?, s: String?, a: Array<out String>?, o: String?): Cursor? = null
    override fun insert(uri: Uri, v: ContentValues?): Uri? = null
    override fun delete(uri: Uri, s: String?, a: Array<out String>?): Int = 0
    override fun update(uri: Uri, v: ContentValues?, s: String?, a: Array<out String>?): Int = 0
    @Throws(FileNotFoundException::class)
    override fun openFile(uri: Uri, mode: String): ParcelFileDescriptor {
        val f = fileFor(uri); if (!f.exists()) f.createNewFile()
        return ParcelFileDescriptor.open(f, ParcelFileDescriptor.MODE_READ_WRITE)
    }
}

class NativeBridge(initialToken: String, private val prefs: android.content.SharedPreferences, private val onExit: () -> Unit) {
    private var token: String = initialToken.ifEmpty { prefs.getString("token", "") ?: "" }
    @JavascriptInterface
    fun exitApp() { onExit() }
    @JavascriptInterface
    fun hasToken(): Boolean = token.isNotEmpty()
    @JavascriptInterface
    fun setToken(t: String): Boolean {
        token = t.trim()
        prefs.edit().putString("token", token).apply()
        return token.isNotEmpty()
    }
    @JavascriptInterface
    fun fetch(method: String, url: String, body: String?): String {
        return try {
            val c = URL(url).openConnection() as HttpURLConnection
            c.requestMethod = method; c.connectTimeout = 30000; c.readTimeout = 30000
            c.setRequestProperty("Authorization", "Bearer $token")
            c.setRequestProperty("Accept", "application/vnd.github+json")
            c.setRequestProperty("Content-Type", "application/json")
            c.setRequestProperty("User-Agent", "GreenMateAdminApp")
            if (!body.isNullOrEmpty() && method.uppercase() !in listOf("GET", "DELETE")) {
                c.doOutput = true; c.outputStream.use { it.write(body.toByteArray()) }
            }
            val status = c.responseCode
            val stream = if (status in 200..299) c.inputStream else c.errorStream
            val text = stream?.let { BufferedReader(InputStreamReader(it)).readText() } ?: ""
            JSONObject().put("status", status).put("body", text).toString()
        } catch (e: Exception) {
            JSONObject().put("status", 0).put("body", e.message ?: "network error").toString()
        }
    }
}

class MainActivity : Activity() {
    private lateinit var web: WebView
    private lateinit var progress: ProgressBar
    private var fileCallback: ValueCallback<Array<Uri>>? = null
    private var cameraUri: Uri? = null
    private val REQ_CHOOSER = 1001

    companion object {
        const val ADMIN_URL = "https://www.greenmatepencil.in/admin/index.html"
        const val TOKEN = ""
    }
    private var unlocked = false
    private fun pinHash(pin: String): String {
        val d = MessageDigest.getInstance("SHA-256").digest(("gm" + pin).toByteArray())
        return d.joinToString("") { "%02x".format(it) }
    }
    private fun unlock() {
        if (unlocked) return; unlocked = true
        getSharedPreferences("gm_lock", Context.MODE_PRIVATE).edit().putLong("last_unlock", System.currentTimeMillis()).apply()
        findViewById<View>(R.id.lockBox).visibility = View.GONE
        findViewById<View>(R.id.splash).visibility = View.VISIBLE
        web.loadUrl(ADMIN_URL + "#tok=" + TOKEN)
    }
    private fun promptAuth() {
        // remember unlock for 5 minutes
        val prefs = getSharedPreferences("gm_lock", Context.MODE_PRIVATE)
        if (System.currentTimeMillis() - prefs.getLong("last_unlock", 0) < 5 * 60 * 1000L) { unlock(); return }
        // BiometricManager = API 29+, Authenticators = API 30+; guard each level to avoid crash on older phones
        if (Build.VERSION.SDK_INT >= 29) {
            try {
                val bm = getSystemService(BiometricManager::class.java)
                val builder = BiometricPrompt.Builder(this).setTitle("GreenMate Admin unlock")
                    .setSubtitle("Fingerprint / Face / Phone PIN")
                if (Build.VERSION.SDK_INT >= 30) {
                    val can = bm?.canAuthenticate(BiometricManager.Authenticators.BIOMETRIC_WEAK or BiometricManager.Authenticators.DEVICE_CREDENTIAL)
                    if (can != BiometricManager.BIOMETRIC_SUCCESS) return deviceCredentialFallback()
                    builder.setAllowedAuthenticators(BiometricManager.Authenticators.BIOMETRIC_WEAK or BiometricManager.Authenticators.DEVICE_CREDENTIAL)
                } else {
                    @Suppress("DEPRECATION") val can = bm?.canAuthenticate()
                    if (can != BiometricManager.BIOMETRIC_SUCCESS) return deviceCredentialFallback()
                    @Suppress("DEPRECATION") builder.setDeviceCredentialAllowed(true)
                }
                builder.build().authenticate(CancellationSignal(), mainExecutor, object : BiometricPrompt.AuthenticationCallback() {
                    override fun onAuthenticationSucceeded(r: BiometricPrompt.AuthenticationResult?) { unlock() }
                    override fun onAuthenticationError(code: Int, msg: CharSequence?) {
                        if (code != 13) finish() // 13 = ERROR_NEGATIVE_BUTTON (user cancel)
                    }
                })
                return
            } catch (_: Throwable) { }
        }
        deviceCredentialFallback()
    }
    private fun deviceCredentialFallback() {
        try {
            val km = getSystemService(android.app.KeyguardManager::class.java)
            if (km != null && km.isDeviceSecure) {
                val intent = km.createConfirmDeviceCredentialIntent("GreenMate Admin unlock", "Phone PIN/pattern vachu unlock pannunga")
                if (intent != null) { @Suppress("DEPRECATION") startActivityForResult(intent, 2002); return }
            }
        } catch (_: Throwable) {}
        unlock()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        web = findViewById(R.id.web); progress = findViewById(R.id.progress)
        val errorBox = findViewById<View>(R.id.errorBox)
        findViewById<Button>(R.id.retryBtn).setOnClickListener { errorBox.visibility = View.GONE; web.reload() }
        web.settings.apply {
            javaScriptEnabled = true; domStorageEnabled = true
            builtInZoomControls = true; displayZoomControls = false
            mediaPlaybackRequiresUserGesture = false; allowFileAccess = false
        }
        web.webViewClient = object : WebViewClient() {
            override fun onPageStarted(v: WebView?, url: String?, favicon: Bitmap?) { progress.visibility = View.VISIBLE }
            override fun onPageFinished(v: WebView?, url: String?) {
                progress.visibility = View.GONE; errorBox.visibility = View.GONE; findViewById<View>(R.id.splash).visibility = View.GONE
                // token comes via #tok= hash on unlock loadUrl
            }
            override fun onReceivedError(v: WebView?, req: WebResourceRequest?, e: WebResourceError?) {
                if (req?.isForMainFrame == true) { progress.visibility = View.GONE; findViewById<View>(R.id.splash).visibility = View.GONE; errorBox.visibility = View.VISIBLE }
            }
        }
        web.webChromeClient = object : WebChromeClient() {
            override fun onProgressChanged(v: WebView?, p: Int) { progress.progress = p; progress.visibility = if (p == 100) View.GONE else View.VISIBLE }
            override fun onShowFileChooser(wv: WebView?, cb: ValueCallback<Array<Uri>>?, params: FileChooserParams?): Boolean {
                fileCallback?.onReceiveValue(null); fileCallback = cb
                val intent = Intent(Intent.ACTION_GET_CONTENT).apply {
                    type = "image/*"; putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true); addCategory(Intent.CATEGORY_OPENABLE)
                }
                try {
                    val dir = File(cacheDir, "camera").apply { mkdirs() }
                    val f = File.createTempFile("photo_", ".jpg", dir)
                    cameraUri = Uri.parse("content://com.greenmate.admin.fileprovider/camera/" + f.name)
                    val cam = Intent(MediaStore.ACTION_IMAGE_CAPTURE).apply {
                        putExtra(MediaStore.EXTRA_OUTPUT, cameraUri)
                        addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION)
                    }
                    intent.putExtra(Intent.EXTRA_INITIAL_INTENTS, arrayOf(cam))
                } catch (_: Exception) { }
                @Suppress("DEPRECATION") startActivityForResult(intent, REQ_CHOOSER)
                return true
            }
        }
        web.addJavascriptInterface(NativeBridge(TOKEN, getSharedPreferences("gm_auth", Context.MODE_PRIVATE)) { runOnUiThread { finish() } }, "GMNative")
        // Push content below the phone status bar so header icons never collide
        findViewById<View>(android.R.id.content).setOnApplyWindowInsetsListener { v, insets ->
            @Suppress("DEPRECATION") val top = insets.systemWindowInsetTop
            v.setPadding(0, top, 0, 0)
            insets
        }
        findViewById<View>(R.id.splash).visibility = View.VISIBLE
        if (savedInstanceState != null && savedInstanceState.containsKey("WebViewState")) { unlocked = true; web.restoreState(savedInstanceState) }
        else promptAuth()
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == 2002) { if (resultCode == RESULT_OK) unlock() else finish(); return }
        if (requestCode != REQ_CHOOSER) return
        val cb = fileCallback ?: return
        var uris: Array<Uri>? = null
        if (resultCode == RESULT_OK) {
            uris = when {
                data?.clipData != null -> Array(data.clipData!!.itemCount) { data.clipData!!.getItemAt(it).uri }
                data?.data != null -> arrayOf(data.data!!)
                cameraUri != null -> arrayOf(cameraUri!!)
                else -> null
            }
        }
        cb.onReceiveValue(uris); fileCallback = null; cameraUri = null
    }

    override fun onSaveInstanceState(outState: Bundle) { super.onSaveInstanceState(outState); web.saveState(outState) }
    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (web.canGoBack()) web.goBack()
        else AlertDialog.Builder(this).setTitle("GreenMate Admin")
            .setMessage("App close panava?").setPositiveButton("Yes") { _, _ -> finish() }
            .setNegativeButton("No", null).show()
    }
    override fun onDestroy() { web.destroy(); super.onDestroy() }
}
