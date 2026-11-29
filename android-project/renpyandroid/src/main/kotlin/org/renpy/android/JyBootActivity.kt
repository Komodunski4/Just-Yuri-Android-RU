package org.renpy.android

import android.Manifest
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.graphics.Typeface
import android.os.Build
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.io.FileOutputStream
import java.io.InputStream
import java.util.Locale
import java.util.zip.ZipInputStream

/**
 * Clean standalone boot & asset unpacker for Just Yuri (Beta 1.10.4) [RU].
 */
class JyBootActivity : BaseActivity() {

    companion object {
        const val JY_BUNDLE_VERSION = "1.10.4-ru-v10"
        private const val BUNDLE_STAMP_FILE = ".jy_bundle_version"
        private val REQUIRED_DDLC_RPAS = listOf("audio.rpa", "images.rpa", "fonts.rpa")
    }

    private lateinit var titleView: TextView
    private lateinit var statusView: TextView
    private lateinit var progressBar: ProgressBar
    private lateinit var retryButton: Button

    private val scope = CoroutineScope(Dispatchers.Main + Job())

    private val notificationPermLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { _ ->
        requestExternalBackupPermissionOrLaunch()
    }

    private val manageStorageLauncher = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { _ ->
        restoreBackupAndProceed()
    }

    private val legacyStoragePermLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { _ ->
        restoreBackupAndProceed()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val prefs = getSharedPreferences("app_prefs", Context.MODE_PRIVATE)
        if (!prefs.contains("language")) {
            val sysLang = Locale.getDefault().language
            prefs.edit().putString("language", if (sysLang == "ru") "Русский" else "English").apply()
        }

        if (isReadyToLaunchImmediately()) {
            proceedToGame()
            return
        }

        buildSetupUi()
        startSetupSequence()
    }

    private fun isReadyToLaunchImmediately(): Boolean {
        val baseDir = JyBridge.getBaseDir(this)
        val gameDir = JyBridge.getGameDir(this)
        val stampFile = File(baseDir, BUNDLE_STAMP_FILE)
        if (!stampFile.exists() || stampFile.readText().trim() != JY_BUNDLE_VERSION) {
            return false
        }
        return REQUIRED_DDLC_RPAS.all { File(gameDir, it).exists() } &&
            File(gameDir, "0-just_yuri.rpy").exists()
    }

    private fun buildSetupUi() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setBackgroundColor(Color.parseColor("#16111D"))
            val pad = (32 * resources.displayMetrics.density).toInt()
            setPadding(pad, pad, pad, pad)
        }

        titleView = TextView(this).apply {
            text = "Just Yuri (Beta 1.10.4)"
            setTextColor(Color.parseColor("#D8B8FF"))
            textSize = 24f
            typeface = Typeface.DEFAULT_BOLD
            gravity = Gravity.CENTER
        }

        statusView = TextView(this).apply {
            text = "Подготовка файлов игры..."
            setTextColor(Color.parseColor("#ECE6F5"))
            textSize = 15f
            gravity = Gravity.CENTER
            val tp = (16 * resources.displayMetrics.density).toInt()
            setPadding(0, tp, 0, tp)
        }

        progressBar = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply {
            isIndeterminate = true
            layoutParams = LinearLayout.LayoutParams(
                (300 * resources.displayMetrics.density).toInt(),
                LinearLayout.LayoutParams.WRAP_CONTENT
            )
        }

        retryButton = Button(this).apply {
            text = "Повторить"
            visibility = View.GONE
            setOnClickListener { startSetupSequence() }
        }

        root.addView(titleView)
        root.addView(statusView)
        root.addView(progressBar)
        root.addView(retryButton)
        setContentView(root)
    }

    private fun startSetupSequence() {
        retryButton.visibility = View.GONE
        progressBar.visibility = View.VISIBLE
        statusView.text = "Распаковка ресурсов игры и русского перевода..."

        scope.launch {
            val result = withContext(Dispatchers.IO) {
                unpackBundledAssets()
            }
            if (result.isSuccess) {
                statusView.text = "Запуск..."
                onContentReady()
            } else {
                progressBar.visibility = View.GONE
                retryButton.visibility = View.VISIBLE
                statusView.text = "Ошибка распаковки: ${result.exceptionOrNull()?.message ?: "unknown"}"
            }
        }
    }

    private fun unpackBundledAssets(): Result<Unit> = runCatching {
        val baseDir = JyBridge.getBaseDir(this)
        val gameDir = JyBridge.getGameDir(this)
        JyBridge.ensureStandardDirectories(this)

        val stampFile = File(baseDir, BUNDLE_STAMP_FILE)
        val prevVersion = if (stampFile.exists()) stampFile.readText().trim() else ""
        val needBundleUpdate = prevVersion != JY_BUNDLE_VERSION ||
            !File(gameDir, "0-just_yuri.rpy").exists()

        // 1. Unpack embedded DDLC base RPAs (excluding DDLC scripts.rpa)
        val missingDdlc = REQUIRED_DDLC_RPAS.any { !File(gameDir, it).exists() }
        if (missingDdlc) {
            assets.open("ddlc_rpas.zip").use { stream ->
                unzipStreamIntoDir(stream, gameDir) { entryName ->
                    File(entryName).name != "scripts.rpa"
                }
            }
        }

        // 2. Unpack Just Yuri scripts, assets & Russian translation bundle
        if (needBundleUpdate) {
            // Preserve saves/, clear stale compiled bytecode on update
            deleteCompiledScripts(gameDir)
            assets.open("jy_bundle.zip").use { stream ->
                unzipStreamIntoDir(stream, baseDir)
            }
            stampFile.writeText(JY_BUNDLE_VERSION)
        }
    }

    private fun deleteCompiledScripts(dir: File) {
        if (!dir.exists()) return
        dir.listFiles()?.forEach { child ->
            if (child.isDirectory) {
                if (child.name != "saves") {
                    deleteCompiledScripts(child)
                }
            } else if (child.name.endsWith(".rpyc") || child.name.endsWith(".rpymc")) {
                child.delete()
            }
        }
    }

    private fun unzipStreamIntoDir(
        inputStream: InputStream,
        targetDir: File,
        filter: (String) -> Boolean = { true }
    ) {
        val buf = ByteArray(256 * 1024)
        ZipInputStream(inputStream).use { zis ->
            var entry = zis.nextEntry
            while (entry != null) {
                val entryName = entry.name.replace('\\', '/')
                if (!entry.isDirectory && filter(entryName)) {
                    val outFile = File(targetDir, entryName)
                    val canonicalBase = targetDir.canonicalPath
                    val canonicalOut = outFile.canonicalPath
                    if (!canonicalOut.startsWith(canonicalBase + File.separator) && canonicalOut != canonicalBase) {
                        throw SecurityException("Zip slip detected: $entryName")
                    }
                    outFile.parentFile?.mkdirs()
                    FileOutputStream(outFile).use { fos ->
                        while (true) {
                            val read = zis.read(buf)
                            if (read <= 0) break
                            fos.write(buf, 0, read)
                        }
                    }
                }
                zis.closeEntry()
                entry = zis.nextEntry
            }
        }
    }

    private fun onContentReady() {
        val prefs = getSharedPreferences("app_prefs", Context.MODE_PRIVATE)
        val askedNotif = prefs.getBoolean("asked_notif_perm", false)
        if (!askedNotif && Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            val granted = ContextCompat.checkSelfPermission(
                this,
                Manifest.permission.POST_NOTIFICATIONS
            ) == PackageManager.PERMISSION_GRANTED
            if (!granted) {
                prefs.edit().putBoolean("asked_notif_perm", true).apply()
                notificationPermLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
                return
            }
        }
        requestExternalBackupPermissionOrLaunch()
    }

    private fun requestExternalBackupPermissionOrLaunch() {
        val prefs = getSharedPreferences("app_prefs", Context.MODE_PRIVATE)
        if (!JyBridge.isExternalSaveBackupEnabled(this) || JyBridge.hasExternalStorageAccess(this)) {
            restoreBackupAndProceed()
            return
        }
        if (prefs.getBoolean("asked_ext_backup_perm", false)) {
            restoreBackupAndProceed()
            return
        }
        prefs.edit().putBoolean("asked_ext_backup_perm", true).apply()

        AlertDialog.Builder(this)
            .setTitle("Авто-бэкап сохранений")
            .setMessage("Разрешить доступ к памяти, чтобы автоматически сохранять прогресс с Юри в Documents/JustYuri_RU? Это защитит сохранения при переустановке или обновлении порта.")
            .setPositiveButton("Разрешить") { _, _ ->
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                    val intent = JyBridge.buildExternalStoragePermissionIntent(this)
                    if (intent != null) {
                        try {
                            manageStorageLauncher.launch(intent)
                        } catch (_: Exception) {
                            restoreBackupAndProceed()
                        }
                    } else {
                        restoreBackupAndProceed()
                    }
                } else {
                    legacyStoragePermLauncher.launch(
                        arrayOf(
                            Manifest.permission.WRITE_EXTERNAL_STORAGE,
                            Manifest.permission.READ_EXTERNAL_STORAGE
                        )
                    )
                }
            }
            .setNegativeButton("Позже") { _, _ ->
                restoreBackupAndProceed()
            }
            .setCancelable(false)
            .show()
    }

    private fun restoreBackupAndProceed() {
        scope.launch {
            withContext(Dispatchers.IO) {
                JyBridge.restoreSavesFromExternalIfNeeded(this@JyBootActivity)
            }
            proceedToGame()
        }
    }

    private fun proceedToGame() {
        val baseDir = JyBridge.getBaseDir(this)
        val intent = Intent(this, PythonSDLActivity::class.java).apply {
            putExtra("game_path", baseDir.absolutePath)
            putExtra("enable_keyboard", false)
        }
        startActivity(intent)
        finish()
    }
}
