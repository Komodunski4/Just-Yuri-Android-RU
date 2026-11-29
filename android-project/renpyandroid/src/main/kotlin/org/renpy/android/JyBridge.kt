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
import java.io.File
import java.util.concurrent.Executors

/**
 * Central Kotlin <-> Python (PyJNIus) helper for Just Yuri Android RU port:
 * - Standard game/characters/saves/backups/submods directories
 * - System keyboard toggle (supports native Cyrillic/English IME)
 * - Automatic external save backup & restore in Documents/JustYuri_RU
 */
object JyBridge {

    const val JY_BASE_DIR_NAME = "justyuri-edition"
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
        if (!isExternalSaveBackupEnabled(context) || !hasExternalStorageAccess(context)) {
            return@synchronized false
        }
        val localSaves = getSavesDir(context)
        val localPersistent = File(localSaves, "persistent")
        if (localPersistent.exists() && localPersistent.length() > 0L) {
            return@synchronized false
        }
        val extBase = getExternalBackupBaseDir()
        val extSaves = File(extBase, "saves")
        val extPersistent = File(extSaves, "persistent")
        if (!extPersistent.exists() || extPersistent.length() <= 0L) {
            return@synchronized false
        }
        return@synchronized try {
            if (!localSaves.exists()) localSaves.mkdirs()
            extSaves.listFiles()?.forEach { src ->
                if (src.isFile && !src.name.endsWith(".tmp") && src.length() > 0L) {
                    src.copyTo(File(localSaves, src.name), overwrite = true)
                }
            }
            val extChars = File(extBase, "characters")
            if (extChars.exists()) {
                val localChars = getCharactersDir(context)
                if (!localChars.exists()) localChars.mkdirs()
                extChars.listFiles()?.forEach { f ->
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
}
