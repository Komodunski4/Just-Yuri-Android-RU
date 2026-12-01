default persistent.jy_show_karma_hud = True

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

        def jy_backup_now():
            try:
                JyBridge.syncSavesToExternalAsync(PythonSDLActivity.mActivity)
                JyBridge.showToastMessage("Бэкап сохраняется в Documents/JustYuri_RU")
            except Exception:
                pass

        def jy_import_saves():
            try:
                JyBridge.launchImportSavesPicker()
            except Exception:
                pass

        def jy_toast(msg):
            try:
                JyBridge.showToastMessage(msg)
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

        def jy_backup_now():
            pass

        def jy_import_saves():
            pass

        def jy_toast(msg):
            pass

    JY_GIFTS_MENU = [
        ("Чёрные розы", "blackroses.gift"),
        ("Красные розы", "redroses.gift"),
        ("Белые розы", "whiteroses.gift"),
        ("Диффузор для масел", "diffuser.gift"),
        ("Сандаловое масло", "sandalwoodoil.gift"),
        ("Лавандовое масло", "lavenderoil.gift"),
        ("Масло «Сладкий сон»", "sweetdreamoil.gift"),
        ("Шоколад Hershey's", "hershey.gift"),
        ("Лавандовый шоколад", "lavenderchocolate.gift"),
        ("Мятный шоколад", "mintchocolate.gift"),
        ("Оригами журавлик", "craneorigami.gift"),
        ("Оригами роза", "roseorigami.gift"),
        ("Оригами кролик", "bunnyorigami.gift"),
        ("Плюшевый енот", "raccoonplushie.gift"),
        ("Сборник ужасов", "horrorbookset.gift"),
        ("Высокогорный чай", "highmountaintea.gift"),
        ("Императорский чай", "imperialtea.gift"),
        ("Чай тяньчи", "tienchitea.gift"),
    ]

    jy_last_gift_status = ""
    jy_port_tab = "gifts"

    def jy_give_gift(filename, title_ru):
        global jy_last_gift_status
        try:
            chars_dir = os.path.join(config.basedir, "characters")
            if not os.path.isdir(chars_dir):
                os.makedirs(chars_dir)
            fpath = os.path.join(chars_dir, filename)
            with open(fpath, "wb") as f:
                f.write(b"gift")
            jy_last_gift_status = "Подарок «%s» готов! Открой «Поговорить» → «Подарить» или перезайди." % title_ru
            jy_toast("Подарок «%s» положен в characters/" % title_ru)
        except Exception as e:
            jy_last_gift_status = "Ошибка: %s" % str(e)

    def jy_get_hud_stats():
        try:
            k_pts = int(persistent.karma_points or 0)
        except Exception:
            k_pts = 0
        try:
            s_pts = int(persistent.sanity_points or 0)
        except Exception:
            s_pts = 0
        try:
            k_lvl = int(karma_lvl())
        except Exception:
            k_lvl = 1
        try:
            s_lvl = int(sanity_lvl())
        except Exception:
            s_lvl = 1
        k_lvl = max(1, min(5, k_lvl))
        s_lvl = max(1, min(5, s_lvl))
        love = bool(getattr(persistent, "lovecheck", False))
        return k_lvl, k_pts, s_lvl, s_pts, love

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
    if renpy.android and not renpy.get_screen("startTetris"):
        zorder 120
        button:
            xpos 1100
            ypos 14
            xysize (110, 36)
            background "#2A183ECC"
            hover_background "#4A2E6EEE"
            action Show("jy_port_menu")
            text "⚙ Порт" size 17 color "#FFFFFF" align (0.5, 0.5) font "DejaVuSans.ttf"
        button:
            xpos 1218
            ypos 14
            xysize (48, 36)
            background "#2A183ECC"
            hover_background "#4A2E6EEE"
            action Function(jy_toggle_keyboard)
            text "⌨" size 20 color "#FFFFFF" align (0.5, 0.5) font "DejaVuSans.ttf"

screen jy_karma_hud():
    if persistent.jy_show_karma_hud and not main_menu and getattr(persistent, "first_run", False) and not renpy.get_screen("startTetris") and not renpy.get_screen("chess"):
        zorder 110
        $ _k_lvl, _k_pts, _s_lvl, _s_pts, _love = jy_get_hud_stats()
        frame:
            xpos 1266
            ypos 706
            xanchor 1.0
            yanchor 1.0
            padding (10, 7)
            background "#1A0D28CC"
            vbox:
                spacing 4
                hbox:
                    spacing 8
                    text ("♥" if _love else "♡") size 16 color ("#FF7AC6" if _love else "#B8A6D9") font "DejaVuSans.ttf" yalign 0.5
                    text ("Карма %d/5" % _k_lvl) size 15 color "#F3E8FF" font "DejaVuSans.ttf" yalign 0.5
                    text ("(%d)" % _k_pts) size 13 color "#C4B5FD" font "DejaVuSans.ttf" yalign 0.5
                fixed:
                    xysize (180, 8)
                    add "#3B1D5E"
                    frame:
                        xysize (int(180 * _k_lvl / 5), 8)
                        background "#A855F7"
                text ("Рассудок: %d/5 (%d)" % (_s_lvl, _s_pts)) size 13 color "#D8B4FE" font "DejaVuSans.ttf"

screen jy_port_menu():
    modal True
    zorder 220

    add Solid("#000000AA")

    frame:
        align (0.5, 0.5)
        xsize 920
        ysize 600
        padding (24, 20)
        background "#1B0F2AF2"

        vbox:
            spacing 14

            hbox:
                xfill True
                text "Меню порта — Just Yuri [[RU]" size 26 color "#F5E8FF" font "DejaVuSans.ttf" yalign 0.5
                textbutton "✕ Закрыть":
                    align (1.0, 0.5)
                    background "#3D2060"
                    hover_background "#5B328E"
                    padding (14, 6)
                    text_font "DejaVuSans.ttf"
                    text_size 18
                    text_color "#FFFFFF"
                    action Hide("jy_port_menu")

            hbox:
                spacing 12
                textbutton "🎁 Подарки Юри":
                    background ("#6D28D9" if jy_port_tab == "gifts" else "#2D1847")
                    hover_background "#7C3AED"
                    padding (16, 8)
                    text_font "DejaVuSans.ttf"
                    text_size 18
                    text_color "#FFFFFF"
                    action SetVariable("jy_port_tab", "gifts")
                textbutton "⚙ Настройки и статус":
                    background ("#6D28D9" if jy_port_tab == "settings" else "#2D1847")
                    hover_background "#7C3AED"
                    padding (16, 8)
                    text_font "DejaVuSans.ttf"
                    text_size 18
                    text_color "#FFFFFF"
                    action SetVariable("jy_port_tab", "settings")

            if jy_port_tab == "gifts":
                text "Нажми на подарок — файл создастся в characters/ (как на ПК):" size 16 color "#D8B4FE" font "DejaVuSans.ttf"
                if jy_last_gift_status:
                    text jy_last_gift_status size 16 color "#86EFAC" font "DejaVuSans.ttf"

                viewport:
                    scrollbars "vertical"
                    mousewheel True
                    draggable True
                    xfill True
                    ysize 380
                    grid 3 6:
                        spacing 10
                        xfill True
                        for _g_title, _g_file in JY_GIFTS_MENU:
                            textbutton _g_title:
                                xsize 275
                                ysize 52
                                background "#2E1A47"
                                hover_background "#5B21B6"
                                text_font "DejaVuSans.ttf"
                                text_size 16
                                text_color "#F3E8FF"
                                text_align (0.5, 0.5)
                                action Function(jy_give_gift, _g_file, _g_title)

            else:
                $ _k_lvl, _k_pts, _s_lvl, _s_pts, _love = jy_get_hud_stats()
                vbox:
                    spacing 12
                    frame:
                        xfill True
                        padding (14, 12)
                        background "#26143D"
                        vbox:
                            spacing 6
                            text ("Статус Юри: Карма %d/5 (%d очков) | Рассудок %d/5 (%d очков)" % (_k_lvl, _k_pts, _s_lvl, _s_pts)) size 17 color "#F3E8FF" font "DejaVuSans.ttf"
                            text ("Романтический статус (lovecheck): %s" % ("Да ♥" if _love else "Пока нет")) size 16 color ("#FF7AC6" if _love else "#C4B5FD") font "DejaVuSans.ttf"

                    hbox:
                        spacing 12
                        textbutton ("Шкала кармы в углу: " + ("ВКЛ" if persistent.jy_show_karma_hud else "ВЫКЛ")):
                            xsize 410
                            ysize 48
                            background "#2E1A47"
                            hover_background "#5B21B6"
                            text_font "DejaVuSans.ttf"
                            text_size 17
                            text_color "#FFFFFF"
                            action ToggleField(persistent, "jy_show_karma_hud")

                        textbutton ("Авто-бэкап в Documents: " + ("ВКЛ" if jy_is_ext_backup_enabled() else "ВЫКЛ")):
                            xsize 410
                            ysize 48
                            background "#2E1A47"
                            hover_background "#5B21B6"
                            text_font "DejaVuSans.ttf"
                            text_size 17
                            text_color "#FFFFFF"
                            action Function(jy_toggle_ext_backup)

                    hbox:
                        spacing 12
                        textbutton "Сделать бэкап сейчас":
                            xsize 410
                            ysize 48
                            background "#2E1A47"
                            hover_background "#5B21B6"
                            text_font "DejaVuSans.ttf"
                            text_size 17
                            text_color "#FFFFFF"
                            action Function(jy_backup_now)

                        textbutton "Открыть / скрыть клавиатуру":
                            xsize 410
                            ysize 48
                            background "#2E1A47"
                            hover_background "#5B21B6"
                            text_font "DejaVuSans.ttf"
                            text_size 17
                            text_color "#FFFFFF"
                            action Function(jy_toggle_keyboard)

                    hbox:
                        spacing 12
                        textbutton "Импорт сохранений (прошлый порт / ZIP)":
                            xsize 832
                            ysize 46
                            background "#3B1E66"
                            hover_background "#6D28D9"
                            text_font "DejaVuSans.ttf"
                            text_size 17
                            text_color "#FFFFFF"
                            action Function(jy_import_saves)

                    hbox:
                        spacing 12
                        textbutton "Язык: Русский":
                            xsize 410
                            ysize 48
                            background ("#6D28D9" if jy_is_ru() else "#2E1A47")
                            hover_background "#7C3AED"
                            text_font "DejaVuSans.ttf"
                            text_size 17
                            text_color "#FFFFFF"
                            action Function(jy_switch_language, "russian")

                        textbutton "Language: English":
                            xsize 410
                            ysize 48
                            background ("#6D28D9" if not jy_is_ru() else "#2E1A47")
                            hover_background "#7C3AED"
                            text_font "DejaVuSans.ttf"
                            text_size 17
                            text_color "#FFFFFF"
                            action Function(jy_switch_language, "english")

init 999 python:
    import time as _jy_time

    if renpy.android and "jy_android_kb_btn" not in config.overlay_screens:
        config.overlay_screens.append("jy_android_kb_btn")
    if "jy_karma_hud" not in config.overlay_screens:
        config.overlay_screens.append("jy_karma_hud")

    _jy_last_persist_flush = 0.0
    _jy_last_ext_sync = 0.0

    def _jy_periodic_persist_cb():
        global _jy_last_persist_flush, _jy_last_ext_sync
        now = _jy_time.monotonic()
        if now - _jy_last_persist_flush >= 5.0:
            _jy_last_persist_flush = now
            try:
                renpy.persistent.update(False)
            except Exception:
                pass
        if renpy.android and (now - _jy_last_ext_sync >= 15.0):
            _jy_last_ext_sync = now
            try:
                JyBridge.syncSavesToExternalAsync(PythonSDLActivity.mActivity)
            except Exception:
                pass

    if _jy_periodic_persist_cb not in config.periodic_callbacks:
        config.periodic_callbacks.append(_jy_periodic_persist_cb)
