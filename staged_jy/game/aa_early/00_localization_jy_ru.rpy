# Russian font mapping & localization helpers for Just Yuri (Beta 1.10.4) [RU]

init -900 python:
    JY_RU_FONT_MAP = {
        "gui/font/Aller_Rg.ttf": "tl/russian/fonts/DejaVuSans.ttf",
        "gui/font/RifficFree-Bold.ttf": "tl/russian/fonts/v_CCBellyLaugh.ttf",
        "gui/font/Halogen.ttf": "tl/russian/fonts/PTM55F.ttf",
        "gui/font/F25_Bank_Printer.ttf": "tl/russian/fonts/consola.ttf",
        "gui/font/lhandw.ttf": "tl/russian/fonts/Katherine_Plus.ttf",
        "gui/font/lhandw.TTF": "tl/russian/fonts/Katherine_Plus.ttf",
        "gui/font/y1.ttf": "tl/russian/fonts/MarckScript.ttf",
        "gui/font/y2.ttf": "tl/russian/fonts/ShlapakScript.otf",
        "gui/font/y3.ttf": "tl/russian/fonts/Vivaldi.ttf",
        "gui/font/n1.ttf": "tl/russian/fonts/Rotonda.ttf",
        "gui/font/s1.ttf": "tl/russian/fonts/Caveat.ttf",
        "gui/font/m1.ttf": "tl/russian/fonts/StudioScriptC.otf",
        "gui/font/Vera.ttf": "tl/russian/fonts/DejaVuSans.ttf",
        "gui/font/VerilySerifMono.otf": "tl/russian/fonts/consola.ttf",
        "gui/font/Amienne.ttf": "tl/russian/fonts/ScriptC.ttf",
    }

    def jy_is_ru():
        return (getattr(persistent, "language", None) == "russian") or (renpy.game.preferences.language == "russian")

    def jy_ru_pick(ru_val, en_val):
        return ru_val if jy_is_ru() else en_val

    def jy_tr(text):
        try:
            return renpy.translate_string(text)
        except Exception:
            return text

    def jy_apply_ru_fonts():
        is_ru = jy_is_ru()
        if is_ru:
            for src_font, dst_font in JY_RU_FONT_MAP.items():
                config.font_replacement_map[(src_font, False, False)] = (dst_font, False, False)
                config.font_replacement_map[(src_font, True, False)] = (dst_font, True, False)
                config.font_replacement_map[(src_font, False, True)] = (dst_font, False, True)
                config.font_replacement_map[(src_font, True, True)] = (dst_font, True, True)
        else:
            for src_font in JY_RU_FONT_MAP.keys():
                for b in (False, True):
                    for i in (False, True):
                        config.font_replacement_map.pop((src_font, b, i), None)

        try:
            layout.QUIT = jy_tr("Are you sure you want to quit?")
            layout.MAIN_MENU = jy_tr("Are you sure you want to return to the main menu?\nThis will lose unsaved progress.")
            layout.ARE_YOU_SURE = jy_tr("Are you sure?")
            layout.DELETE_SAVE = jy_tr("Are you sure you want to delete this save?")
            layout.OVERWRITE_SAVE = jy_tr("Are you sure you want to overwrite your save?")
            layout.LOADING = jy_tr("Loading will lose unsaved progress.\nAre you sure you want to do this?")
        except Exception:
            pass

    def jy_switch_language(lang):
        if lang == "russian":
            persistent.language = "russian"
            renpy.change_language("russian")
        elif lang is None or lang == "english":
            persistent.language = "english"
            renpy.change_language(None)
        else:
            persistent.language = lang
            renpy.change_language(lang)
        jy_apply_ru_fonts()
        renpy.restart_interaction()

init -998 python:
    config.default_language = "russian"
    if persistent.language is None or persistent.language == "":
        persistent.language = "russian"
    if persistent.language == "russian":
        renpy.game.preferences.language = "russian"
    elif persistent.language == "english":
        renpy.game.preferences.language = None

init 1200 python:
    jy_apply_ru_fonts()
