package org.renpy.android

import android.Manifest
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.Settings
import android.widget.Toast
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import org.libsdl.app.SDLActivity
import java.io.ByteArrayInputStream
import java.io.File
import java.util.concurrent.Executors
import java.util.zip.ZipInputStream

/**
 * Central Kotlin <-> Python (PyJNIus) helper for Just Yuri Android RU port:
 * - Standard game/characters/saves/backups/submods directories
 * - System keyboard toggle (supports native Cyrillic/English IME)
 * - Automatic external save backup & restore in Documents/JustYuri_RU
 */
object JyBridge {

    const val JY_BASE_DIR_NAME = "justyuri-edition"
    const val REQUEST_CODE_IMPORT_SAVES = 4209
    private const val EXT_BACKUP_PREF_KEY = "jy_ext_save_backup_enabled"
    private const val EXT_BACKUP_DIR_NAME = "JustYuri_RU"

    private val extBackupExecutor = Executors.newSingleThreadExecutor()
    private val extBackupLock = Any()

    @JvmStatic
    fun getBaseDir(context: Context): File = File(context.filesDir, JY_BASE_DIR_NAME)

    @JvmStatic
    fun getGameDir(context: Context): File = File(getBaseDir(context), "game")

    @JvmStatic
    fun getCharactersDir(context: Context): File = File(getBaseDir(context), "characters")

    @JvmStatic
    fun getSavesDir(context: Context): File = File(getBaseDir(context), "saves")

    @JvmStatic
    fun getBackupsDir(context: Context): File = File(getSavesDir(context), "backups")

    @JvmStatic
    fun ensureStandardDirectories(context: Context) {
        listOf(
            getBaseDir(context),
            getGameDir(context),
            getCharactersDir(context),
            getSavesDir(context),
            getBackupsDir(context),
            File(getBaseDir(context), "log")
        ).forEach { dir ->
            if (!dir.exists()) dir.mkdirs()
        }
    }

    @JvmStatic
    fun toggleKeyboard() {
        val activity = PythonSDLActivity.mActivity ?: return
        activity.runOnUiThread {
            try {
                SDLActivity.showTextInput(0, 0, 1280, 120)
            } catch (_: Exception) {
            }
        }
    }

    @JvmStatic
    fun showToastMessage(text: String) {
        val activity = PythonSDLActivity.mActivity ?: return
        activity.runOnUiThread {
            Toast.makeText(activity, text, Toast.LENGTH_SHORT).show()
        }
    }

    @JvmStatic
    fun getExternalBackupBaseDir(): File {
        val docs = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOCUMENTS)
        return File(docs, EXT_BACKUP_DIR_NAME)
    }

    @JvmStatic
    fun hasExternalStorageAccess(context: Context): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            Environment.isExternalStorageManager()
        } else {
            ContextCompat.checkSelfPermission(
                context,
                Manifest.permission.WRITE_EXTERNAL_STORAGE
            ) == PackageManager.PERMISSION_GRANTED
        }
    }

    @JvmStatic
    fun buildExternalStoragePermissionIntent(context: Context): Intent? {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            return Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION).apply {
                data = Uri.parse("package:${context.packageName}")
            }
        }
        return null
    }

    @JvmStatic
    fun requestExternalStorageAccess(activity: Activity) {
        activity.runOnUiThread {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                try {
                    activity.startActivity(
                        Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION).apply {
                            data = Uri.parse("package:${activity.packageName}")
                        }
                    )
                } catch (_: Exception) {
                    try {
                        activity.startActivity(Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION))
                    } catch (_: Exception) {
                    }
                }
            } else {
                ActivityCompat.requestPermissions(
                    activity,
                    arrayOf(
                        Manifest.permission.WRITE_EXTERNAL_STORAGE,
                        Manifest.permission.READ_EXTERNAL_STORAGE
                    ),
                    4202
                )
            }
        }
    }

    @JvmStatic
    fun isExternalSaveBackupEnabled(context: Context): Boolean {
        return context.getSharedPreferences("app_prefs", Context.MODE_PRIVATE)
            .getBoolean(EXT_BACKUP_PREF_KEY, true)
    }

    @JvmStatic
    fun setExternalSaveBackupEnabled(context: Context, enabled: Boolean) {
        context.getSharedPreferences("app_prefs", Context.MODE_PRIVATE)
            .edit()
            .putBoolean(EXT_BACKUP_PREF_KEY, enabled)
            .apply()
        if (enabled) {
            if (hasExternalStorageAccess(context)) {
                syncSavesToExternalAsync(context)
            } else if (context is Activity) {
                requestExternalStorageAccess(context)
            }
        }
    }

    @JvmStatic
    fun isExtBackupEnabledForGame(): Boolean {
        val ctx = PythonSDLActivity.mActivity ?: return true
        return isExternalSaveBackupEnabled(ctx)
    }

    @JvmStatic
    fun toggleExtBackupForGame(): Boolean {
        val activity = PythonSDLActivity.mActivity ?: return true
        val next = !isExternalSaveBackupEnabled(activity)
        setExternalSaveBackupEnabled(activity, next)
        return next
    }

    @JvmStatic
    fun syncSavesToExternalAsync(context: Context) {
        val appCtx = context.applicationContext
        extBackupExecutor.execute {
            syncSavesToExternal(appCtx)
        }
    }

    @JvmStatic
    fun syncSavesToExternal(context: Context): Boolean = synchronized(extBackupLock) {
        if (!isExternalSaveBackupEnabled(context) || !hasExternalStorageAccess(context)) {
            return@synchronized false
        }
        val localSaves = getSavesDir(context)
        val localPersistent = File(localSaves, "persistent")
        if (!localPersistent.exists() || localPersistent.length() <= 0L) {
            return@synchronized false
        }
        return@synchronized try {
            val extBase = getExternalBackupBaseDir()
            val extSaves = File(extBase, "saves")
            if (!extSaves.exists()) extSaves.mkdirs()

            localSaves.listFiles()?.forEach { src ->
                if (src.isFile && src.length() > 0L) {
                    val dst = File(extSaves, src.name)
                    val tmp = File(extSaves, "${src.name}.tmp")
                    src.copyTo(tmp, overwrite = true)
                    if (!tmp.renameTo(dst)) {
                        src.copyTo(dst, overwrite = true)
                        tmp.delete()
                    }
                }
            }

            val charsDir = getCharactersDir(context)
            val extChars = File(extBase, "characters")
            listOf("yuri.chr", "monika.chr", "natsuki.chr", "sayori.chr").forEach { chrName ->
                val f = File(charsDir, chrName)
                if (f.exists() && f.isFile && f.length() > 0L) {
                    if (!extChars.exists()) extChars.mkdirs()
                    f.copyTo(File(extChars, chrName), overwrite = true)
                }
            }
            true
        } catch (_: Exception) {
            false
        }
    }

    @JvmStatic
    fun restoreSavesFromExternalIfNeeded(context: Context): Boolean = synchronized(extBackupLock) {
        val localSaves = getSavesDir(context)
        val localPersistent = File(localSaves, "persistent")
        if (localPersistent.exists() && localPersistent.length() > 0L) {
            return@synchronized false
        }

        val extDir = Environment.getExternalStorageDirectory()
        val docsDir = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOCUMENTS)
        val candidateSavesDirs = mutableListOf<File>()

        if (isExternalSaveBackupEnabled(context) && hasExternalStorageAccess(context)) {
            candidateSavesDirs.add(File(File(docsDir, EXT_BACKUP_DIR_NAME), "saves"))
        }
        candidateSavesDirs.add(File(File(docsDir, "JustYuri"), "saves"))
        candidateSavesDirs.add(File(File(extDir, "JustYuri_RU"), "saves"))
        candidateSavesDirs.add(File(File(extDir, "JustYuri"), "saves"))
        candidateSavesDirs.add(File(extDir, "Android/data/com.z.jy.portby.tdclub/files/saves"))
        candidateSavesDirs.add(File(extDir, "Android/data/com.justyuri.androidport/files/saves"))
        context.getExternalFilesDir(null)?.let {
            candidateSavesDirs.add(File(it, "saves"))
        }
        candidateSavesDirs.add(File(context.filesDir, "saves"))

        val matchedSaves = candidateSavesDirs.firstOrNull { dir ->
            val p = File(dir, "persistent")
            dir.exists() && dir.canRead() && p.exists() && p.canRead() && p.length() > 0L
        } ?: return@synchronized false

        return@synchronized try {
            if (!localSaves.exists()) localSaves.mkdirs()
            matchedSaves.listFiles()?.forEach { src ->
                if (src.isFile && !src.name.endsWith(".tmp") && src.name != "persistent.corrupt" && src.length() > 0L) {
                    src.copyTo(File(localSaves, src.name), overwrite = true)
                }
            }
            val matchedBase = matchedSaves.parentFile
            val candidateChars = matchedBase?.let { File(it, "characters") }
            if (candidateChars != null && candidateChars.exists() && candidateChars.canRead()) {
                val localChars = getCharactersDir(context)
                if (!localChars.exists()) localChars.mkdirs()
                candidateChars.listFiles()?.forEach { f ->
                    if (f.isFile && f.length() > 0L) {
                        f.copyTo(File(localChars, f.name), overwrite = true)
                    }
                }
            }
            true
        } catch (_: Exception) {
            false
        }
    }

    @JvmStatic
    fun launchImportSavesPicker() {
        val activity = PythonSDLActivity.mActivity ?: return
        activity.runOnUiThread {
            try {
                val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                    addCategory(Intent.CATEGORY_OPENABLE)
                    type = "*/*"
                    addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                }
                activity.startActivityForResult(intent, REQUEST_CODE_IMPORT_SAVES)
            } catch (_: Exception) {
                showToastMessage("Не удалось открыть выбор файла")
            }
        }
    }

    @JvmStatic
    fun handleImportSavesResult(activity: Activity, uri: Uri?) {
        if (uri == null) return
        extBackupExecutor.execute {
            val ok = importSavesFromUri(activity, uri)
            activity.runOnUiThread {
                if (ok) {
                    Toast.makeText(
                        activity,
                        "Сохранения импортированы! Перезапуск...",
                        Toast.LENGTH_LONG
                    ).show()
                    val intent = Intent(activity, JyBootActivity::class.java).apply {
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK)
                    }
                    activity.startActivity(intent)
                    activity.finish()
                    Runtime.getRuntime().exit(0)
                } else {
                    Toast.makeText(
                        activity,
                        "Выбранный файл не похож на persistent или ZIP-бэкап Just Yuri",
                        Toast.LENGTH_LONG
                    ).show()
                }
            }
        }
    }

    @JvmStatic
    fun importSavesFromUri(context: Context, uri: Uri): Boolean = synchronized(extBackupLock) {
        return@synchronized try {
            val rawBytes = context.contentResolver.openInputStream(uri)?.use { it.readBytes() }
                ?: return@synchronized false
            if (rawBytes.size < 4) return@synchronized false

            val localSaves = getSavesDir(context)
            if (!localSaves.exists()) localSaves.mkdirs()
            val localChars = getCharactersDir(context)
            if (!localChars.exists()) localChars.mkdirs()

            File(localSaves, "persistent.migrated").delete()
            File(localSaves, "persistent.corrupt").delete()

            val isZip = rawBytes[0] == 0x50.toByte() && rawBytes[1] == 0x4B.toByte()
            var importedPersistent = false

            if (isZip) {
                ZipInputStream(ByteArrayInputStream(rawBytes)).use { zis ->
                    var entry = zis.nextEntry
                    while (entry != null) {
                        if (!entry.isDirectory) {
                            val name = entry.name.replace('\\', '/')
                            val baseName = File(name).name
                            when {
                                baseName == "persistent" -> {
                                    File(localSaves, "persistent").outputStream().use { zis.copyTo(it) }
                                    importedPersistent = true
                                }
                                name.contains("/saves/") || baseName.endsWith(".save") -> {
                                    if (baseName != "persistent.migrated" && baseName != "persistent.corrupt") {
                                        File(localSaves, baseName).outputStream().use { zis.copyTo(it) }
                                    }
                                }
                                baseName.endsWith(".chr") || baseName.endsWith(".gift") -> {
                                    File(localChars, baseName).outputStream().use { zis.copyTo(it) }
                                }
                            }
                        }
                        zis.closeEntry()
                        entry = zis.nextEntry
                    }
                }
            } else {
                // Direct persistent file selected (zlib stream typically starts with 0x78)
                File(localSaves, "persistent").writeBytes(rawBytes)
                importedPersistent = true
            }

            if (importedPersistent) {
                syncSavesToExternal(context)
            }
            importedPersistent
        } catch (_: Exception) {
            false
        }
    }
}
