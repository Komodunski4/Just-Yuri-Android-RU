init python:
    if renpy.android:
        from jnius import autoclass
        TetrisManager = autoclass('org.renpy.android.TetrisManager')
        JyBridge = autoclass('org.renpy.android.JyBridge')
        PythonSDLActivity = autoclass('org.renpy.android.PythonSDLActivity')

        def show_tetris_controls():
            TetrisManager.showTetrisOverlay()

        def hide_tetris_controls():
            TetrisManager.hideTetrisOverlay()

        def jy_toggle_keyboard():
            JyBridge.toggleKeyboard()

        def jy_is_ext_backup_enabled():
            try:
                return bool(JyBridge.isExtBackupEnabledForGame())
            except Exception:
                return True

        def jy_toggle_ext_backup():
            try:
                enabled = bool(JyBridge.toggleExtBackupForGame())
                JyBridge.showToastMessage("Авто-бэкап включён (Documents/JustYuri_RU)" if enabled else "Авто-бэкап отключён")
            except Exception:
                pass
    else:
        def show_tetris_controls():
            pass

        def hide_tetris_controls():
            pass

        def jy_toggle_keyboard():
            pass

        def jy_is_ext_backup_enabled():
            return False

        def jy_toggle_ext_backup():
            pass

    def get_android_stockfish_path():
        """
        Returns the path to the executable stockfish binary on Android.
        """
        if not renpy.android:
            return None

        try:
            from jnius import autoclass
            _act = autoclass('org.renpy.android.PythonSDLActivity').mActivity
            native_lib_dir = _act.getApplicationInfo().nativeLibraryDir
            stockfish_so = os.path.join(native_lib_dir, "libstockfish.so")
            if os.path.exists(stockfish_so):
                return stockfish_so
            return None
        except Exception:
            try:
                private_files = os.environ.get("ANDROID_PRIVATE")
                lib_dir = os.path.normpath(os.path.join(private_files, "..", "lib"))
                stockfish_so = os.path.join(lib_dir, "libstockfish.so")
                if os.path.exists(stockfish_so):
                    return stockfish_so
            except Exception:
                pass
            return None

screen jy_android_kb_btn():
    if renpy.android:
        zorder 120
        button:
            xpos 1218
            ypos 14
            xysize (48, 36)
            background "#2A183ECC"
            hover_background "#4A2E6EEE"
            action Function(jy_toggle_keyboard)
            text "⌨" size 20 color "#FFFFFF" align (0.5, 0.5) font "DejaVuSans.ttf"

init 999 python:
    if renpy.android and "jy_android_kb_btn" not in config.overlay_screens:
        config.overlay_screens.append("jy_android_kb_btn")
