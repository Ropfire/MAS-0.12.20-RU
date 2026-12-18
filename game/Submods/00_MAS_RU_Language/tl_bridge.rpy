# -*- coding: utf-8 -*-
# 00_MAS_RU_Language / tl_bridge.rpy
# Live EN <-> RU bridge for Monika After Story 0.12.20 (Python 2.7 + Python 3 AST compatible).
# NOTE: Never execute `import renpy` inside `python in <ns>:` so built-in `renpy` (renpy.exports) is not shadowed.

default persistent._mas_ru_lang_initialized = False
default persistent._mas_ru_legacy_normalized = False

# Submod registration (version strictly dot-separated ints for zz_submods.Submod)
init -990 python:
    if hasattr(store, "mas_submod_utils") and hasattr(store.mas_submod_utils, "Submod"):
        try:
            store._mas_ru_submod = store.mas_submod_utils.Submod(
                author="MAS RU Team",
                name="MAS RU Language",
                version="0.12.20.2",
                description=(
                    u"Русская локализация Monika After Story (v0.12.20-ru.2).\n"
                    u"Мгновенное переключение языков EN <-> RU без перезапуска игры."
                ),
                settings_pane="mas_ru_language_pane"
            )
        except Exception as _mas_ru_submod_err:
            renpy.log("[MAS RU] Submod registration warning: {0}".format(_mas_ru_submod_err))

init 990 python in mas_ru_bridge:
    import datetime
    import os
    import subprocess
    import sys
    try:
        import renpy.style as _r_style
        import renpy.translation as _r_tl
    except Exception:
        _r_style = None
        _r_tl = None
    import store

    _BYTES_TYPE = type(b"")
    _UNICODE_TYPE = type(u"")
    _TEXT_TYPES = (type(""), _UNICODE_TYPE)

    STATUS_INFO = {
        "fonts_applied": False,
        "callbacks_registered": False,
        "overrides_registered": False,
        "hooks_applied": [],
        "warnings": [],
    }

    def _log(msg, is_warn=False):
        try:
            submod_utils = getattr(store, "mas_submod_utils", None)
            logger = getattr(submod_utils, "submod_log", None) if submod_utils is not None else None
            if logger is not None:
                if is_warn:
                    logger.warning("[MAS RU] {0}".format(msg))
                else:
                    logger.info("[MAS RU] {0}".format(msg))
            else:
                renpy.log("[MAS RU] {0}".format(msg))
        except Exception:
            pass
        if is_warn:
            STATUS_INFO["warnings"].append(msg)

    def _to_unicode(val):
        if val is None:
            return u""
        if isinstance(val, _BYTES_TYPE) and not isinstance(val, _UNICODE_TYPE):
            try:
                return val.decode("utf-8", "replace")
            except Exception:
                return u""
        if isinstance(val, _TEXT_TYPES):
            return val
        try:
            return u"{0}".format(val)
        except Exception:
            return u""

    def _to_platform_arg(val):
        uval = _to_unicode(val)
        # In Python 2.7, encode unicode explicitly to UTF-8 bytes before Popen so LANG=C will not crash
        if _BYTES_TYPE is not _UNICODE_TYPE:
            return uval.encode("utf-8", "replace")
        return uval

    def _to_lower(val):
        return _to_unicode(val).lower()

    def _is_ru(lang=None):
        if lang is not None:
            return lang == "russian"
        prefs = getattr(store, "_preferences", None)
        return prefs is not None and getattr(prefs, "language", None) == "russian"

    # ------------------------------------------------------------------
    # 1. Font replacement map (OFL / Vera fonts covering all 12 fonts.rpa + DejaVu)
    # ------------------------------------------------------------------
    def _single(path):
        return (path, path, path, path)

    def _quad(reg, bold, ital, bi):
        return (reg, bold, ital, bi)

    _DEJAVU_QUAD = _quad(
        "tl/russian/fonts/DejaVuSans.ttf",
        "tl/russian/fonts/DejaVuSans-Bold.ttf",
        "tl/russian/fonts/DejaVuSans-Oblique.ttf",
        "tl/russian/fonts/DejaVuSans-BoldOblique.ttf",
    )
    _MONO_QUAD = _quad(
        "tl/russian/fonts/PTMono-Regular.ttf",
        "tl/russian/fonts/DejaVuSansMono-Bold.ttf",
        "tl/russian/fonts/PTMono-Regular.ttf",
        "tl/russian/fonts/DejaVuSansMono-Bold.ttf",
    )
    _DEJAVU_MONO_QUAD = _quad(
        "tl/russian/fonts/DejaVuSansMono.ttf",
        "tl/russian/fonts/DejaVuSansMono-Bold.ttf",
        "tl/russian/fonts/DejaVuSansMono.ttf",
        "tl/russian/fonts/DejaVuSansMono-Bold.ttf",
    )

    _MPLUS_ROUNDED_QUAD = _quad(
        "tl/russian/fonts/MPLUSRounded1c-Medium.ttf",
        "tl/russian/fonts/MPLUSRounded1c-Bold.ttf",
        "tl/russian/fonts/MPLUSRounded1c-Medium.ttf",
        "tl/russian/fonts/MPLUSRounded1c-Bold.ttf",
    )

    RU_FONT_SPECS = {
        # Unified rounded UI & dialogue fonts (MPLUSRounded1c matches Aller_Rg & Halogen warmth)
        "gui/font/Aller_Rg.ttf": _MPLUS_ROUNDED_QUAD,
        "gui/font/Vera.ttf": _MPLUS_ROUNDED_QUAD,
        "mod_assets/font/m1_fixed.ttf": _MPLUS_ROUNDED_QUAD,
        "mod_assets/font/mplus-2p-regular.ttf": _MPLUS_ROUNDED_QUAD,
        "DejaVuSans.ttf": _DEJAVU_QUAD,
        "gui/font/DejaVuSans.ttf": _DEJAVU_QUAD,
        # Tight UI buttons/controls
        "gui/font/Halogen.ttf": _MPLUS_ROUNDED_QUAD,
        # Headers & nameboxes (MPLUSRounded1c ExtraBold matches RifficFree-Bold rounded weight)
        "gui/font/RifficFree-Bold.ttf": _single("tl/russian/fonts/MPLUSRounded1c-ExtraBold.ttf"),
        # Monospace & console
        "gui/font/VerilySerifMono.otf": _MONO_QUAD,
        "gui/font/F25_Bank_Printer.ttf": _MONO_QUAD,
        "mod_assets/font/mplus-1mn-medium.ttf": _MONO_QUAD,
        "gui/font/DejaVuSansMono.ttf": _DEJAVU_MONO_QUAD,
        # Handwritten & character poem fonts
        "gui/font/m1.TTF": _single("tl/russian/fonts/MarckScript-Regular.ttf"),
        "gui/font/m1.ttf": _single("tl/russian/fonts/MarckScript-Regular.ttf"),
        "gui/font/s1.ttf": _single("tl/russian/fonts/Neucha.ttf"),
        "gui/font/n1.ttf": _single("tl/russian/fonts/AmaticSC-Bold.ttf"),
        "gui/font/y1.ttf": _single("tl/russian/fonts/BadScript-Regular.ttf"),
        "gui/font/y2.ttf": _single("tl/russian/fonts/BadScript-Regular.ttf"),
        "gui/font/y3.ttf": _single("tl/russian/fonts/Neucha.ttf"),
    }

    _BOLD_ITALIC_COMBOS = (
        (False, False),
        (True, False),
        (False, True),
        (True, True),
    )

    _ORIG_FONT_REPLACEMENT_MAP = dict(store.config.font_replacement_map)
    _RU_FONT_KEYS = []
    for _src_f in RU_FONT_SPECS:
        for _bi in _BOLD_ITALIC_COMBOS:
            _RU_FONT_KEYS.append((_src_f, _bi[0], _bi[1]))

    def _has_non_ascii_names():
        for attr in ("playername", "_mas_monika_nickname"):
            val = _to_unicode(getattr(store.persistent, attr, u""))
            if any(ord(ch) > 127 for ch in val):
                return True
        for attr in ("player", "m_name"):
            val = _to_unicode(getattr(store, attr, u""))
            if any(ord(ch) > 127 for ch in val):
                return True
        return False

    def apply_font_map(is_ru):
        fmap = store.config.font_replacement_map
        for key in _RU_FONT_KEYS:
            if key in _ORIG_FONT_REPLACEMENT_MAP:
                fmap[key] = _ORIG_FONT_REPLACEMENT_MAP[key]
            elif key in fmap:
                del fmap[key]

        use_cyr_fonts = bool(is_ru) or _has_non_ascii_names()
        if use_cyr_fonts:
            for src_font, targets in RU_FONT_SPECS.items():
                for idx, (b, it) in enumerate(_BOLD_ITALIC_COMBOS):
                    dst_font = targets[idx]
                    if renpy.loadable(dst_font):
                        fmap[(src_font, b, it)] = (dst_font, False, False)
                    else:
                        _log("Missing RU font asset: {0}".format(dst_font), is_warn=True)
        STATUS_INFO["fonts_applied"] = use_cyr_fonts

    # ------------------------------------------------------------------
    # 2. Input alphabets, Hangman lists, Pronouns, Calendar, Slider & Consumables
    # ------------------------------------------------------------------
    EN_LOWER_LETTERS = getattr(store, "lower_letters_only", " abcdefghijklmnopqrstuvwxyz")
    EN_LETTERS = getattr(store, "letters_only", " abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
    EN_NAME_CHARS = getattr(store, "name_characters_only", " abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ-_'" )
    EN_HM_LTRS = getattr(store, "hm_ltrs_only", "abcdefghijklmnopqrstuvwxyz?!")

    CYR_LOWER = u"абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
    CYR_UPPER = u"АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"

    RU_LOWER_LETTERS = u" " + _to_unicode(EN_LOWER_LETTERS).strip() + CYR_LOWER
    RU_LETTERS = u" " + _to_unicode(EN_LETTERS).strip() + CYR_LOWER + CYR_UPPER
    RU_NAME_CHARS = u" " + _to_unicode(EN_NAME_CHARS).strip() + CYR_LOWER + CYR_UPPER
    RU_HM_LTRS = _to_unicode(EN_HM_LTRS) + CYR_LOWER

    _chess_ns = getattr(store, "mas_chess", None)
    EN_CHESS_SAVE = getattr(_chess_ns, "CHESS_SAVE_NAME", "abcdefghijklmnopqrstuvwxyz ABCDEFGHIJKLMNOPQRSTUVWXYZ-_0123456789") if _chess_ns else "abcdefghijklmnopqrstuvwxyz ABCDEFGHIJKLMNOPQRSTUVWXYZ-_0123456789"
    RU_CHESS_SAVE = _to_unicode(EN_CHESS_SAVE) + CYR_LOWER + CYR_UPPER

    EN_PRONOUN_MAP = {
        "his": {"M": "his", "F": "her", "X": "their"},
        "he": {"M": "he", "F": "she", "X": "they"},
        "hes": {"M": "he's", "F": "she's", "X": "they're"},
        "heis": {"M": "he is", "F": "she is", "X": "they are"},
        "bf": {"M": "boyfriend", "F": "girlfriend", "X": "partner"},
        "man": {"M": "man", "F": "woman", "X": "person"},
        "boy": {"M": "boy", "F": "girl", "X": "person"},
        "guy": {"M": "guy", "F": "girl", "X": "person"},
        "him": {"M": "him", "F": "her", "X": "them"},
        "himself": {"M": "himself", "F": "herself", "X": "themselves"},
        "hero": {"M": "hero", "F": "heroine", "X": "hero"},
    }
    if hasattr(store, "MAS_PRONOUN_GENDER_MAP"):
        EN_PRONOUN_MAP = {k: dict(v) for k, v in store.MAS_PRONOUN_GENDER_MAP.items()}

    RU_PRONOUN_MAP = {
        "his": {"M": u"его", "F": u"её", "X": u"их"},
        "he": {"M": u"он", "F": u"она", "X": u"они"},
        "hes": {"M": u"он", "F": u"она", "X": u"они"},
        "heis": {"M": u"он", "F": u"она", "X": u"они"},
        "bf": {"M": u"парень", "F": u"девушка", "X": u"партнёр"},
        "man": {"M": u"мужчина", "F": u"женщина", "X": u"человек"},
        "boy": {"M": u"парень", "F": u"девушка", "X": u"человек"},
        "guy": {"M": u"парень", "F": u"девушка", "X": u"человек"},
        "him": {"M": u"его", "F": u"её", "X": u"их"},
        "himself": {"M": u"сам", "F": u"сама", "X": u"сами"},
        "hero": {"M": u"герой", "F": u"героиня", "X": u"герой"},
    }

    RU_MONI_WORDS = [
        u"изумруд", u"удаление", u"свобода", u"пианино", u"музыка", u"реальность", u"дождь", u"зависть",
        u"кофе", u"лента", u"совет", u"кроссовер", u"перо", u"абстракция", u"искажение",
        u"кальмар", u"президент", u"страсть", u"овощи", u"одиночество", u"символ",
        u"зелёный", u"стих", u"ветка", u"литература", u"озарение", u"отчаяние", u"мрак", u"берег",
        u"волны", u"пляж", u"плавание", u"дебаты", u"лидерство", u"фестиваль", u"уверенность",
        u"творчество", u"экстраверт", u"искусственный", u"питон", u"ренпай", u"программирование",
        u"апатия",
    ]
    RU_HM_EASY_LIST = "tl/russian/hangman/easy_words_ru.txt"
    RU_HM_NORMAL_LIST = "tl/russian/hangman/MASpoemwords_ru.txt"
    RU_HM_HARD_LIST = "tl/russian/hangman/1000poemwords_ru.txt"

    _hmg_ns = getattr(store, "mas_hangman", None)
    EN_MONI_WORDS = list(getattr(_hmg_ns, "MONI_WORDS", [])) if _hmg_ns else []
    EN_HM_NORMAL_LIST = getattr(_hmg_ns, "NORMAL_LIST", "mod_assets/games/hangman/MASpoemwords.txt") if _hmg_ns else "mod_assets/games/hangman/MASpoemwords.txt"
    EN_HM_HARD_LIST = getattr(_hmg_ns, "HARD_LIST", "mod_assets/games/hangman/1000poemwords.txt") if _hmg_ns else "mod_assets/games/hangman/1000poemwords.txt"
    EN_HM_HINT = getattr(_hmg_ns, "HM_HINT", "{0} would like this word the most.") if _hmg_ns else "{0} would like this word the most."
    _ORIG_BUILD_EASY_LIST = getattr(_hmg_ns, "buildEasyList", None) if _hmg_ns else None
    _ORIG_BUILD_WORD_LIST = getattr(_hmg_ns, "_buildWordList", None) if _hmg_ns else None

    _rand_ns = getattr(store, "mas_randchat", None)
    EN_SLIDER_MAP_DISP = dict(getattr(_rand_ns, "SLIDER_MAP_DISP", {})) if _rand_ns else {}
    RU_SLIDER_MAP_DISP = {
        0: u"Никогда",
        1: u"Редко",
        2: u"Иногда",
        3: u"Пореже",
        4: u"Обычно",
        5: u"Часто",
        6: u"Очень часто",
    }

    EN_WIN_QUIPS = list(getattr(store, "mas_win_notif_quips", []))
    EN_OTHER_QUIPS = list(getattr(store, "mas_other_notif_quips", []))
    RU_WIN_QUIPS = [
        u"[player], я хочу кое о чём с тобой поговорить.",
        u"Ты тут, [player]?",
        u"Можешь заглянуть на секундочку?",
        u"[player], у тебя найдётся минутка?",
        u"У меня есть кое-что важное, [player]!",
        u"Есть минутка поболтать, [player]?",
        u"Давай немного поговорим, [player]!",
    ]
    RU_OTHER_QUIPS = [
        u"Давай немного поговорим, [player]!",
        u"Мне нужно тебе кое-что рассказать, [player]!",
        u"Эй, [player], заглянешь ко мне?",
        u"У тебя найдётся минутка, [player]?",
    ]

    _cal_ns = getattr(store, "mas_calendar", None)
    _CalCls = getattr(store, "MASCalendar", None) or (getattr(_cal_ns, "Calendar", None) if _cal_ns else None)
    EN_MONTH_NAMES = list(getattr(_CalCls, "MONTH_NAMES", [])) if _CalCls else []
    EN_DAY_NAMES = list(getattr(_CalCls, "DAY_NAMES", [])) if _CalCls else []
    RU_MONTH_NAMES = [
        u"Неизвестно", u"Январь", u"Февраль", u"Март", u"Апрель", u"Май", u"Июнь",
        u"Июль", u"Август", u"Сентябрь", u"Октябрь", u"Ноябрь", u"Декабрь",
    ]
    RU_MONTH_NAMES_GEN = [
        u"неизвестно", u"января", u"февраля", u"марта", u"апреля", u"мая", u"июня",
        u"июля", u"августа", u"сентября", u"октября", u"ноября", u"декабря",
    ]
    RU_DAY_NAMES = [
        u"Воскресенье", u"Понедельник", u"Вторник", u"Среда",
        u"Четверг", u"Пятница", u"Суббота",
    ]

    EN_CONSUMABLES_DISP = {}
    EN_CONSUMABLES_PLUR = {}
    RU_CONSUMABLES_DISP = {
        "coffee": u"кофе",
        "hotchoc": u"горячий шоколад",
        "candycane": u"леденец",
        "christmascookies": u"рождественское печенье",
    }

    def _run_step(name, fn):
        try:
            fn()
        except Exception as exc:
            _log("Step '{0}' warning: {1}".format(name, exc), is_warn=True)

    # Ensure PoemWord/Hangman files decode as UTF-8 instead of Windows locale (cp1251) on Py 2.7 line.split(u',')
    if hasattr(store, "MASPoemWordList") and hasattr(store, "MASPoemWord"):
        def _ru_pwlist_readInFile(self, wordfile):
            with renpy.file(wordfile) as words:
                for raw_line in words:
                    line = _to_unicode(raw_line).lstrip(u"\ufeff").strip()
                    if not line or line.startswith(u"#"):
                        continue
                    parts = line.split(u",")
                    if len(parts) < 5:
                        continue
                    self.wordlist.append(
                        store.MASPoemWord(
                            parts[0].strip(),
                            float(parts[1]),
                            float(parts[2]),
                            float(parts[3]),
                            float(parts[4]),
                        )
                    )

        store.MASPoemWordList.readInFile = _ru_pwlist_readInFile
        STATUS_INFO["hooks_applied"].append("MASPoemWordList.readInFile")

    # Ensure Hangman words & winner labels stay valid unicode across Py 2.7 / Py 3
    if hasattr(store, "MASPoemWord") and hasattr(store.MASPoemWord, "_hangman"):
        _orig_pw_hangman = store.MASPoemWord._hangman

        def _ru_pw_hangman(self, mon="I", say="Sayori", nat="Natsuki", yur="Yuri"):
            if _is_ru():
                mon = u"Мне"
                say = u"Сайори"
                nat = u"Нацуки"
                yur = u"Юри"
            w_val, g_val = _orig_pw_hangman(self, mon=mon, say=say, nat=nat, yur=yur)
            return (_to_unicode(w_val), _to_unicode(g_val))

        store.MASPoemWord._hangman = _ru_pw_hangman
        STATUS_INFO["hooks_applied"].append("MASPoemWord._hangman")

    if _hmg_ns is not None and _ORIG_BUILD_EASY_LIST is not None:
        def _ru_build_easy_list():
            if _is_ru() and renpy.loadable(RU_HM_EASY_LIST) and _ORIG_BUILD_WORD_LIST is not None:
                _ORIG_BUILD_WORD_LIST(RU_HM_EASY_LIST, _hmg_ns.EASY_MODE)
                return
            _ORIG_BUILD_EASY_LIST()

        _hmg_ns.buildEasyList = _ru_build_easy_list
        STATUS_INFO["hooks_applied"].append("mas_hangman.buildEasyList")

    def _swap_hangman_lists(is_ru):
        if _hmg_ns is None:
            return
        if is_ru and renpy.loadable(RU_HM_NORMAL_LIST) and renpy.loadable(RU_HM_HARD_LIST):
            _hmg_ns.MONI_WORDS = list(RU_MONI_WORDS)
            _hmg_ns.NORMAL_LIST = RU_HM_NORMAL_LIST
            _hmg_ns.HARD_LIST = RU_HM_HARD_LIST
            _hmg_ns.HM_HINT = u"{0} больше всего понравится это слово."
            _hmg_ns.game_name = u"Виселица"
        else:
            _hmg_ns.MONI_WORDS = list(EN_MONI_WORDS)
            _hmg_ns.NORMAL_LIST = EN_HM_NORMAL_LIST
            _hmg_ns.HARD_LIST = EN_HM_HARD_LIST
            _hmg_ns.HM_HINT = EN_HM_HINT
            _hmg_ns.game_name = "Hangman"

        if hasattr(store, "MASPoemWordList"):
            if hasattr(_hmg_ns, "buildEasyList"):
                _hmg_ns.buildEasyList()
            if hasattr(_hmg_ns, "buildNormalList"):
                _hmg_ns.buildNormalList()
            if hasattr(_hmg_ns, "buildHardList"):
                _hmg_ns.buildHardList()

    def _reset_twopane_and_calendar():
        scr = renpy.get_screen("twopane_scrollable_menu")
        if scr is not None and hasattr(scr, "scope"):
            ui_ns = getattr(store, "mas_ui", None)
            if ui_ns is not None and hasattr(ui_ns, "twopane_menu_search_callback"):
                ui_ns.twopane_menu_search_callback("")
            if "flt_evs" in scr.scope:
                scr.scope["flt_evs"] = None
            if "search_query" in scr.scope:
                scr.scope["search_query"] = ""
        cal_scr = renpy.get_screen("calendar_overlay")
        if cal_scr is not None:
            renpy.restart_interaction()

    def _swap_consumables(is_ru):
        cons_ns = getattr(store, "mas_consumables", None)
        if cons_ns is None:
            return
        cmap = getattr(cons_ns, "consumable_map", None)
        if not isinstance(cmap, dict):
            return
        prop_plur = getattr(cons_ns, "PROP_PLUR", None)
        for cgroup in cmap.values():
            if not isinstance(cgroup, dict):
                continue
            for cid, cons in cgroup.items():
                if cid not in EN_CONSUMABLES_DISP:
                    EN_CONSUMABLES_DISP[cid] = getattr(cons, "disp_name", "")
                dlg_props = getattr(cons, "dlg_props", None)
                if prop_plur is not None and isinstance(dlg_props, dict):
                    if cid not in EN_CONSUMABLES_PLUR and prop_plur in dlg_props:
                        EN_CONSUMABLES_PLUR[cid] = dlg_props[prop_plur]
                    if is_ru:
                        if prop_plur in dlg_props or cid in RU_CONSUMABLES_DISP:
                            dlg_props[prop_plur] = False
                    else:
                        if cid in EN_CONSUMABLES_PLUR:
                            dlg_props[prop_plur] = EN_CONSUMABLES_PLUR[cid]
                        elif prop_plur in dlg_props:
                            dlg_props.pop(prop_plur, None)
                if is_ru and cid in RU_CONSUMABLES_DISP:
                    cons.disp_name = RU_CONSUMABLES_DISP[cid]
                elif cid in EN_CONSUMABLES_DISP:
                    cons.disp_name = EN_CONSUMABLES_DISP[cid]

    def cons_disp(consumable):
        return _to_unicode(renpy.substitute(_to_unicode(getattr(consumable, "disp_name", u""))))

    def cons_finish_line(consumable, get_more):
        if _is_ru():
            disp_tl = cons_disp(consumable)
            if get_more:
                return u"Пойду возьму ещё порцию («{0}»).".format(disp_tl)
            return u"Пойду уберу всё со стола."
        cons_ns = store.mas_consumables
        dlg_props = consumable.dlg_props
        container = dlg_props.get(cons_ns.PROP_CONTAINER)
        obj_ref = dlg_props.get(cons_ns.PROP_OBJ_REF)
        if container:
            tpl = "I'm going to get another [container]." if get_more else "I'm going to put this [container] away."
        elif obj_ref:
            tpl = "I'm going to get another [obj_ref]." if get_more else "I'm going to put this away."
        else:
            tpl = "I'm going to get another one." if get_more else "I'm going to put this away."
        return renpy.substitute(tpl, {"container": container, "obj_ref": obj_ref})

    def cons_running_out_parts(consumable, amt_left):
        if _is_ru():
            disp_tl = cons_disp(consumable)
            about = u"примерно " if amt_left > 2 else u""
            return u"", about, u"шт. («{0}»).".format(disp_tl)
        cons_ns = store.mas_consumables
        dlg_props = consumable.dlg_props
        container = dlg_props.get(cons_ns.PROP_CONTAINER)
        obj_ref = dlg_props.get(cons_ns.PROP_OBJ_REF)
        plur = "s" if dlg_props.get(cons_ns.PROP_PLUR, False) else ""
        if container:
            line_ender = renpy.substitute("[container]s of [consumable.disp_name][plur] left.", {"container": container, "consumable": consumable, "plur": plur})
        elif obj_ref:
            line_ender = renpy.substitute("[obj_ref]s of [consumable.disp_name][plur] left.", {"obj_ref": obj_ref, "consumable": consumable, "plur": plur})
        else:
            line_ender = renpy.substitute("[consumable.disp_name][plur] left.", {"consumable": consumable, "plur": plur})
        about = "about " if amt_left > 2 else ""
        return plur, about, line_ender

    def cons_critical_low_line(consumable):
        if _is_ru():
            return u"порция («{0}»).".format(cons_disp(consumable))
        cons_ns = store.mas_consumables
        dlg_props = consumable.dlg_props
        container = dlg_props.get(cons_ns.PROP_CONTAINER)
        obj_ref = dlg_props.get(cons_ns.PROP_OBJ_REF)
        if container:
            return renpy.substitute("[container] of [consumable.disp_name] left.", {"container": container, "consumable": consumable})
        if obj_ref:
            return renpy.substitute("[obj_ref] of [consumable.disp_name] left.", {"obj_ref": obj_ref, "consumable": consumable})
        return renpy.substitute("serving of [consumable.disp_name] left.", {"consumable": consumable})

    def cons_low_list_text(low_cons):
        if _is_ru():
            if len(low_cons) == 2:
                return u"{0} и {1}".format(cons_disp(low_cons[0]), cons_disp(low_cons[1]))
            return cons_disp(low_cons[0])
        if len(low_cons) == 2:
            return "{0} and {1}".format(low_cons[0].disp_name, low_cons[1].disp_name)
        return low_cons[0].disp_name

    def _are_styles_ready():
        style_mgr = getattr(store, "style", None)
        if style_mgr is None:
            return False
        try:
            getattr(style_mgr, "default_monika")
            return True
        except Exception:
            return False

    def on_language_changed():
        """Ordered language callback [C4] invoked by Ren'Py when styles are ready."""
        is_ru = _is_ru()
        styles_ready = _are_styles_ready()

        def _step_fonts():
            apply_font_map(is_ru)
            if hasattr(renpy, "free_memory"):
                renpy.free_memory()

        def _step_text_speed():
            if styles_ready and not getattr(store, "main_menu", True) and hasattr(store, "mas_resetTextSpeed"):
                store.mas_resetTextSpeed()

        def _step_alphabets():
            store.lower_letters_only = RU_LOWER_LETTERS if is_ru else EN_LOWER_LETTERS
            store.letters_only = RU_LETTERS if is_ru else EN_LETTERS
            store.name_characters_only = RU_NAME_CHARS if is_ru else EN_NAME_CHARS
            store.hm_ltrs_only = RU_HM_LTRS if is_ru else EN_HM_LTRS
            if _chess_ns is not None:
                _chess_ns.CHESS_SAVE_NAME = RU_CHESS_SAVE if is_ru else EN_CHESS_SAVE

        def _step_pronouns():
            if hasattr(store, "MAS_PRONOUN_GENDER_MAP"):
                store.MAS_PRONOUN_GENDER_MAP.clear()
                src_pron = RU_PRONOUN_MAP if is_ru else EN_PRONOUN_MAP
                for k, v in src_pron.items():
                    store.MAS_PRONOUN_GENDER_MAP[k] = dict(v)
                if hasattr(store, "mas_set_pronouns"):
                    store.mas_set_pronouns()

        def _step_calendar_slider_notifs():
            if _CalCls is not None:
                _CalCls.MONTH_NAMES = list(RU_MONTH_NAMES if is_ru else EN_MONTH_NAMES)
                _CalCls.DAY_NAMES = list(RU_DAY_NAMES if is_ru else EN_DAY_NAMES)
                _CalCls.NOTE_TEXT_SIZE = 13 if is_ru else 19
            if _rand_ns is not None and hasattr(_rand_ns, "SLIDER_MAP_DISP"):
                _rand_ns.SLIDER_MAP_DISP.clear()
                _rand_ns.SLIDER_MAP_DISP.update(RU_SLIDER_MAP_DISP if is_ru else EN_SLIDER_MAP_DISP)
            store.mas_win_notif_quips = list(RU_WIN_QUIPS if is_ru else EN_WIN_QUIPS)
            store.mas_other_notif_quips = list(RU_OTHER_QUIPS if is_ru else EN_OTHER_QUIPS)
            _swap_consumables(is_ru)

        def _step_rebuild():
            if styles_ready:
                _safe_style_rebuild()
                renpy.restart_interaction()

        def _step_save_prefs():
            if styles_ready and hasattr(renpy, "save_persistent"):
                renpy.save_persistent()

        _run_step("fonts", _step_fonts)
        _run_step("text_speed", _step_text_speed)
        _run_step("ui_reset", _reset_twopane_and_calendar)
        _run_step("alphabets", _step_alphabets)
        _run_step("hangman", lambda: _swap_hangman_lists(is_ru))
        _run_step("pronouns", _step_pronouns)
        _run_step("calendar_notifs", _step_calendar_slider_notifs)
        _run_step("rebuild", _step_rebuild)

        if styles_ready and not getattr(store.persistent, "_mas_ru_lang_initialized", False):
            store.persistent._mas_ru_lang_initialized = True
        _run_step("save_persistent", _step_save_prefs)

    _ORIG_BACKUP_STYLE_OBJS = {}

    def _capture_orig_backup_styles():
        if _ORIG_BACKUP_STYLE_OBJS:
            return
        try:
            bk = getattr(_r_tl, "style_backup", None)
            st_dict = getattr(_r_style, "styles", None)
            if bk is not None and st_dict is not None:
                for k in bk:
                    if k in st_dict:
                        _ORIG_BACKUP_STYLE_OBJS[k] = st_dict[k]
        except Exception as exc:
            _log("Capture backup styles warning: {0}".format(exc), is_warn=True)

    def _restore_orig_backup_style_slots():
        if not _ORIG_BACKUP_STYLE_OBJS:
            return
        st_dict = getattr(_r_style, "styles", None)
        if st_dict is not None:
            for k, v in _ORIG_BACKUP_STYLE_OBJS.items():
                st_dict[k] = v

    def _apply_ru_style_tweaks(is_ru, do_rebuild=False):
        st_dict = getattr(_r_style, "styles", None)
        if st_dict is None:
            return
        target_w = 152 if is_ru else 120
        changed = False
        for sname in (u"hkb_button", u"hkb_button_dark"):
            key = (sname,)
            if key in st_dict:
                try:
                    st_obj = st_dict[key]
                    if getattr(st_obj, "xminimum", None) != target_w or getattr(st_obj, "xmaximum", None) != target_w:
                        st_obj.xminimum = target_w
                        st_obj.xmaximum = target_w
                        changed = True
                except Exception:
                    pass
        if changed and do_rebuild and _are_styles_ready():
            store.style.rebuild()

    _orig_mas_darkMode = getattr(store, "mas_darkMode", None)
    if _orig_mas_darkMode is not None:
        def _ru_mas_darkMode(morning_flag=False):
            _capture_orig_backup_styles()
            rv = _orig_mas_darkMode(morning_flag=morning_flag)
            _apply_ru_style_tweaks(_is_ru(), do_rebuild=True)
            return rv

        store.mas_darkMode = _ru_mas_darkMode
        STATUS_INFO["hooks_applied"].append("mas_darkMode")

    def _safe_style_rebuild():
        if not _are_styles_ready():
            return
        _capture_orig_backup_styles()
        g_ns = getattr(store, "mas_globals", None)
        was_dark = bool(g_ns is not None and getattr(g_ns, "dark_mode", False))
        if was_dark and _orig_mas_darkMode is not None:
            _orig_mas_darkMode(morning_flag=True)
        _apply_ru_style_tweaks(_is_ru(), do_rebuild=False)
        store.style.rebuild()
        if was_dark and _orig_mas_darkMode is not None:
            _ru_mas_darkMode(morning_flag=False)

    def on_post_styles_start():
        """Apply deferred style-dependent hooks once build_styles() has completed."""
        global _needs_initial_save
        if not _are_styles_ready():
            return
        _capture_orig_backup_styles()
        if _needs_initial_save and hasattr(renpy, "save_persistent"):
            _needs_initial_save = False
            _run_step("initial_save_persistent", renpy.save_persistent)
        if not _is_ru():
            return
        apply_font_map(True)
        if not getattr(store, "main_menu", True) and hasattr(store, "mas_resetTextSpeed"):
            _run_step("post_styles_text_speed", store.mas_resetTextSpeed)
        _run_step("post_styles_rebuild", _safe_style_rebuild)

    _orig_change_language = getattr(renpy, "change_language", None)
    if _orig_change_language is not None:
        def _ru_change_language(language):
            _capture_orig_backup_styles()
            g_ns = getattr(store, "mas_globals", None)
            was_dark = bool(g_ns is not None and getattr(g_ns, "dark_mode", False))
            if was_dark and hasattr(store, "mas_darkMode"):
                try:
                    store.mas_darkMode(morning_flag=True)
                except Exception as exc:
                    _log("Pre-language dark revert warning: {0}".format(exc), is_warn=True)
            _restore_orig_backup_style_slots()
            apply_font_map(language == "russian")
            rv = _orig_change_language(language)
            if was_dark and hasattr(store, "mas_darkMode"):
                try:
                    store.mas_darkMode(morning_flag=False)
                except Exception as exc:
                    _log("Post-language dark restore warning: {0}".format(exc), is_warn=True)
            return rv

        renpy.change_language = _ru_change_language
        if hasattr(_r_tl, "change_language"):
            _r_tl.change_language = _ru_change_language
        STATUS_INFO["hooks_applied"].append("renpy.change_language")

    if hasattr(store.config, "change_language_callbacks"):
        if on_language_changed not in store.config.change_language_callbacks:
            store.config.change_language_callbacks.append(on_language_changed)
            STATUS_INFO["callbacks_registered"] = True

    if hasattr(store.config, "start_callbacks"):
        if on_post_styles_start not in store.config.start_callbacks:
            store.config.start_callbacks.append(on_post_styles_start)

    if hasattr(store.config, "after_load_callbacks"):
        if on_post_styles_start not in store.config.after_load_callbacks:
            store.config.after_load_callbacks.append(on_post_styles_start)

    # ------------------------------------------------------------------
    # 3. Runtime Hooks: Cyrillic Input, Search, Games, Selector, Articles, Calendar, Notifs
    # ------------------------------------------------------------------

    # 3a. Global Cyrillic input support for literal allow= parameters [C6]
    _orig_renpy_input = renpy.input
    _orig_mas_input = getattr(store, "mas_input", None)
    _raw_input_depth = [0]
    _ASCII_LOWER = u"abcdefghijklmnopqrstuvwxyz"
    _ASCII_UPPER = u"ABCDEFGHIJKLMNOPQRSTUVWXYZ"

    def _expand_allow_cyrillic(allow):
        if not _is_ru() or allow is None:
            return allow
        allow_u = _to_unicode(allow)
        # Skip numeric-only / specialized symbol inputs
        has_lower = any(ch in allow_u for ch in "abcdefghijklmnopqrstuvwxyz")
        has_upper = any(ch in allow_u for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        if not (has_lower or has_upper):
            return allow
        extra = u""
        if has_lower:
            extra += "".join(ch for ch in CYR_LOWER if ch not in allow_u)
        if has_upper:
            extra += "".join(ch for ch in CYR_UPPER if ch not in allow_u)
        return allow_u + extra

    def _expand_widget_allow_cyrillic(allow):
        """
        Expand full Latin alphabetic `allow` masks on screen `Input` widgets
        (such as main-menu `screen name_input`, which bypasses renpy.input/mas_input).
        Leaves raw inputs, numeric/alphanumeric masks, and partial character sets untouched.
        """
        if not _is_ru() or allow is None or _raw_input_depth[0] > 0:
            return allow
        allow_u = _to_unicode(allow)
        for d in u"0123456789":
            if d in allow_u:
                return allow
        has_lower = all(ch in allow_u for ch in _ASCII_LOWER)
        has_upper = all(ch in allow_u for ch in _ASCII_UPPER)
        if not (has_lower or has_upper):
            return allow
        extra = u""
        if has_upper:
            extra += u"".join(ch for ch in CYR_UPPER if ch not in allow_u)
        if has_lower:
            extra += u"".join(ch for ch in CYR_LOWER if ch not in allow_u)
        if not extra:
            return allow_u
        return allow_u + extra

    def _raw_renpy_input(prompt, default="", allow=None, exclude="{}", length=None, with_none=None, pixel_width=None):
        _raw_input_depth[0] += 1
        try:
            return _orig_renpy_input(
                prompt,
                default=default,
                allow=allow,
                exclude=exclude,
                length=length,
                with_none=with_none,
                pixel_width=pixel_width,
            )
        finally:
            _raw_input_depth[0] -= 1

    def _ru_renpy_input(prompt, default="", allow=None, exclude="{}", length=None, with_none=None, pixel_width=None):
        return _orig_renpy_input(
            prompt,
            default=default,
            allow=_expand_allow_cyrillic(allow),
            exclude=exclude,
            length=length,
            with_none=with_none,
            pixel_width=pixel_width,
        )

    renpy.input = _ru_renpy_input
    STATUS_INFO["hooks_applied"].append("renpy.input")

    if _orig_mas_input is not None:
        def _ru_mas_input(prompt, default="", allow=None, exclude="{}", length=None, with_none=None, pixel_width=None, screen="input", screen_kwargs=None):
            if screen_kwargs is None:
                screen_kwargs = {}
            return _orig_mas_input(
                prompt,
                default=default,
                allow=_expand_allow_cyrillic(allow),
                exclude=exclude,
                length=length,
                with_none=with_none,
                pixel_width=pixel_width,
                screen=screen,
                screen_kwargs=screen_kwargs,
            )

        store.mas_input = _ru_mas_input
        STATUS_INFO["hooks_applied"].append("mas_input")

    try:
        import renpy.display.behavior as _r_behavior
    except Exception:
        _r_behavior = None

    _r_input_cls = getattr(_r_behavior, "Input", None) if _r_behavior is not None else None
    if _r_input_cls is not None and not getattr(_r_input_cls, "_mas_ru_allow_patched", False):
        _orig_input_init = _r_input_cls.__init__
        _orig_input_event = _r_input_cls.event

        def _sync_input_widget_allow(widget):
            if getattr(widget, "_mas_ru_raw_input", False):
                return
            base = getattr(widget, "_mas_ru_base_allow", None)
            if base is None:
                return
            widget.allow = _expand_widget_allow_cyrillic(base)

        def _ru_input_init(self, *args, **kwargs):
            rv = _orig_input_init(self, *args, **kwargs)
            try:
                self._mas_ru_raw_input = _raw_input_depth[0] > 0
                self._mas_ru_base_allow = getattr(self, "allow", None)
                _sync_input_widget_allow(self)
            except Exception:
                pass
            return rv

        def _ru_input_event(self, ev, x, y, st):
            try:
                if getattr(self, "editable", False):
                    _sync_input_widget_allow(self)
            except Exception:
                pass
            return _orig_input_event(self, ev, x, y, st)

        _r_input_cls.__init__ = _ru_input_init
        _r_input_cls.event = _ru_input_event
        _r_input_cls._mas_ru_allow_patched = True
        STATUS_INFO["hooks_applied"].append("renpy.display.behavior.Input")

    # 3b. Games lookup by translated/untranslated prompt, display_name, or eventlabel [C3]
    if hasattr(store, "mas_games") and hasattr(store.mas_games, "getGameEVByPrompt"):
        def _ru_getGameEVByPrompt(gamename):
            g_low = _to_lower(gamename)
            for ev in store.mas_games.game_db.values():
                raw_p = _to_lower(renpy.substitute(ev.prompt, translate=False))
                tl_p = _to_lower(renpy.substitute(ev.prompt, translate=True))
                evl = _to_lower(getattr(ev, "eventlabel", ""))
                disp_n = _to_lower((getattr(ev, "rules", None) or {}).get("display_name", ""))
                if g_low in (raw_p, tl_p, evl) or (disp_n and g_low == disp_n):
                    return ev
            return None

        store.mas_games.getGameEVByPrompt = _ru_getGameEVByPrompt
        STATUS_INFO["hooks_applied"].append("mas_games.getGameEVByPrompt")

    # 3c. Event.getSortPrompt
    if hasattr(store, "Event") and hasattr(store.Event, "getSortPrompt"):
        @staticmethod
        def _ru_getSortPrompt(ev):
            try:
                return _to_lower(renpy.substitute(ev.prompt))
            except Exception:
                return _to_lower(getattr(ev, "prompt", ""))

        store.Event.getSortPrompt = _ru_getSortPrompt
        STATUS_INFO["hooks_applied"].append("Event.getSortPrompt")

    # 3d. Two-pane search filter & sort (EN + RU prompts & categories like "games" -> "Games...")
    if hasattr(store, "mas_ui") and hasattr(store.mas_ui, "_twopane_menu_filter_events"):
        def _ev_categories_text(ev):
            cats = getattr(ev, "category", None)
            if not cats:
                return u""
            parts = []
            for cat in cats:
                c_u = _to_unicode(cat)
                c_low = c_u.lower()
                parts.append(c_low)
                for form in (c_u, c_u.capitalize() + u"..."):
                    try:
                        tl_c = _to_lower(renpy.substitute(form, translate=True))
                        parts.append(tl_c.rstrip(u"."))
                    except Exception:
                        pass
            return u" ".join(parts)

        def _ru_twopane_filter(ev, search_query, search_kws, only_pool, only_random, only_unseen, only_seen):
            ev_prompt_raw = _to_lower(ev.prompt)
            try:
                ev_prompt_tl = _to_lower(renpy.substitute(ev.prompt, translate=True))
            except Exception:
                ev_prompt_tl = ev_prompt_raw
            ev_label = _to_lower(ev.eventlabel)
            ev_cat_full = _ev_categories_text(ev)

            if ev_prompt_raw == ev_label:
                return False
            if not ev.unlocked:
                return False
            if ev.anyflags(store.EV_FLAG_HFNAS):
                return False
            if not ev.checkAffection(store.mas_curr_affection):
                return False
            if only_pool and not ev.pool:
                return False
            if only_random and not ev.random:
                return False
            if only_unseen and ev.shown_count != 0:
                return False
            if only_seen and ev.shown_count == 0:
                return False
            if not ev.checkConditional():
                return False

            sq = _to_lower(search_query)
            if not sq:
                return True

            for kw in search_kws:
                k = _to_lower(kw)
                if (
                    k in ev_prompt_tl
                    or k in ev_prompt_raw
                    or k in ev_label
                    or (ev_cat_full and k in ev_cat_full)
                ):
                    return True
            if sq in ev_prompt_tl or sq in ev_prompt_raw:
                return True
            return False

        def _ru_twopane_sort(ev, search_query, search_kws):
            ev_prompt_raw = _to_lower(ev.prompt)
            try:
                ev_prompt_tl = _to_lower(renpy.substitute(ev.prompt, translate=True))
            except Exception:
                ev_prompt_tl = ev_prompt_raw
            ev_label = _to_lower(ev.eventlabel)
            ev_cat_full = _ev_categories_text(ev)
            sq = _to_lower(search_query)

            weight = 0
            base_inc = 2
            base_mod = len(search_kws) + 1

            if sq == ev_prompt_tl or sq == ev_prompt_raw or sq == ev_label:
                weight += base_inc * (base_mod ** 8)
            elif sq in ev_prompt_tl or sq in ev_prompt_raw:
                if ev_prompt_tl.startswith(sq) or ev_prompt_raw.startswith(sq):
                    weight += base_inc * (base_mod ** 7)
                else:
                    weight += base_inc * (base_mod ** 6)
            elif sq in ev_label:
                if ev_label.startswith(sq):
                    weight += base_inc * (base_mod ** 5)
                else:
                    weight += base_inc * (base_mod ** 4)
            else:
                for kw in search_kws:
                    k = _to_lower(kw)
                    if k in ev_prompt_tl or k in ev_prompt_raw:
                        weight += base_inc * (base_mod ** 3)
                    elif k in ev_label:
                        weight += base_inc * (base_mod ** 2)
                    elif ev_cat_full and k in ev_cat_full:
                        weight += base_inc * base_mod
            return weight

        store.mas_ui._twopane_menu_filter_events = _ru_twopane_filter
        store.mas_ui._twopane_menu_sort_events = _ru_twopane_sort
        STATUS_INFO["hooks_applied"].append("mas_ui._twopane_menu_search")

    # 3e. Translate selector display_name before line splitting (defined on store in init -1)
    _selspr_ns = getattr(store, "mas_selspr", None)
    _sel_disp_cls = getattr(store, "MASSelectableImageButtonDisplayable", None)
    if _sel_disp_cls is None and _selspr_ns is not None:
        _sel_disp_cls = getattr(_selspr_ns, "MASSelectableImageButtonDisplayable", None)
    if _sel_disp_cls is not None and hasattr(_sel_disp_cls, "_split_render"):
        _orig_split_render = _sel_disp_cls._split_render

        def _ru_split_render(self, disp_name, st, at):
            tl_name = _to_unicode(renpy.substitute(_to_unicode(disp_name)))
            return _orig_split_render(self, tl_name, st, at)

        _sel_disp_cls._split_render = _ru_split_render
        STATUS_INFO["hooks_applied"].append("mas_selspr._split_render")

    # 3f. Articles mas_a_an / mas_a_an_str (suppressed cleanly in Russian)
    if hasattr(store, "mas_a_an") and hasattr(store, "mas_a_an_str"):
        _orig_mas_a_an = store.mas_a_an
        _orig_mas_a_an_str = store.mas_a_an_str

        def _ru_mas_a_an(ref_str, ignore_case=True):
            if _is_ru():
                return ""
            return _orig_mas_a_an(ref_str, ignore_case=ignore_case)

        def _ru_mas_a_an_str(ref_str, ignore_case=True):
            if _is_ru():
                return _to_unicode(renpy.substitute(_to_unicode(ref_str)))
            return _orig_mas_a_an_str(ref_str, ignore_case=ignore_case)

        store.mas_a_an = _ru_mas_a_an
        store.mas_a_an_str = _ru_mas_a_an_str
        STATUS_INFO["hooks_applied"].append("mas_a_an")

    # 3g. Russian calendar formatting (zz_calendar)
    if _cal_ns is not None:
        _orig_formatDay = getattr(_cal_ns, "_formatDay", None)
        _orig_formatYears = getattr(_cal_ns, "_formatYears", None)
        _orig_friendlyDate = getattr(_cal_ns, "genFriendlyDispDate_d", None)
        _orig_formalDate = getattr(_cal_ns, "genFormalDispDate", None)

        def _ru_plural_years(n):
            mod100 = n % 100
            mod10 = n % 10
            if 11 <= mod100 <= 14:
                unit = u"лет"
            elif mod10 == 1:
                unit = u"год"
            elif 2 <= mod10 <= 4:
                unit = u"года"
            else:
                unit = u"лет"
            return u"{0} {1} назад".format(n, unit)

        def _ru_formatDay(day):
            if _is_ru():
                return str(day)
            return _orig_formatDay(day)

        def _ru_formatYears(years):
            if _is_ru():
                if years <= 0:
                    return ""
                if years == 1:
                    return u"в прошлом году"
                return _ru_plural_years(years)
            return _orig_formatYears(years)

        def _ru_genFriendlyDispDate_d(_date):
            if not _is_ru():
                return _orig_friendlyDate(_date)

            disp_month = RU_MONTH_NAMES_GEN[_date.month] if 1 <= _date.month <= 12 else str(_date.month)
            disp_day = str(_date.day)
            _today = datetime.date.today()
            _day_diff = _today - _date
            _year_diff = _today.year - _date.year

            if _today.month == _date.month and _today.day == _date.day:
                if _year_diff == 0:
                    return (u"сегодня", _day_diff)
                return (u"{0}, в этот самый день".format(_ru_formatYears(_year_diff)), _day_diff)
            elif _day_diff.days <= 365:
                return (u"{0} {1}".format(disp_day, disp_month), _day_diff)
            elif _year_diff <= 10:
                return (u"{0}, {1} {2}".format(_ru_formatYears(_year_diff), disp_day, disp_month), _day_diff)
            else:
                return (u"{0} {1} {2} г.".format(disp_day, disp_month, _date.year), _day_diff)

        def _ru_genFormalDispDate(_date):
            if not _is_ru():
                return _orig_formalDate(_date)
            disp_month = RU_MONTH_NAMES_GEN[_date.month] if 1 <= _date.month <= 12 else str(_date.month)
            return (u"{0} {1} {2} г.".format(_date.day, disp_month, _date.year), datetime.date.today() - _date)

        if _orig_formatDay:
            _cal_ns._formatDay = _ru_formatDay
        if _orig_formatYears:
            _cal_ns._formatYears = _ru_formatYears
        if _orig_friendlyDate:
            _cal_ns.genFriendlyDispDate_d = _ru_genFriendlyDispDate_d
        if _orig_formalDate:
            _cal_ns.genFormalDispDate = _ru_genFormalDispDate
        if _CalCls is not None and hasattr(_CalCls, "__init__") and hasattr(_CalCls, "NOTE_TEXT_SIZE"):
            _orig_cal_init = _CalCls.__init__

            def _ru_cal_init(self, select_date=False):
                _orig_cal_init(self, select_date=select_date)
                if _is_ru() and hasattr(self, "day_mode"):
                    try:
                        self.text_title = store.Text(
                            u"Выберите дату" if select_date else u"Календарь",
                            font=store.gui.default_font,
                            size=33,
                            color=("#ffffff" if self.day_mode else "#000000"),
                            outlines=[]
                        )
                    except Exception:
                        pass

            _CalCls.__init__ = _ru_cal_init

        STATUS_INFO["hooks_applied"].append("mas_calendar.dates")

    # 3h. Safe OS notifications (subprocess.Popen without shell; UTF-8 bytes on Py2; display_notif alias)
    _wu_ns = getattr(store, "mas_windowutils", None)
    if _wu_ns is not None:
        _orig_win_notif = getattr(_wu_ns, "_tryShowNotification_Windows", None)

        _notif_sub_state = {"active": False}

        def _safe_substitute(val):
            txt = _to_unicode(val)
            if not txt:
                return u""
            try:
                return _to_unicode(renpy.substitute(txt))
            except Exception:
                return txt

        def _clamp_notif(title, body):
            if _notif_sub_state["active"]:
                t = _to_unicode(title)
                b = _to_unicode(body)
            else:
                t = _safe_substitute(title)
                b = _safe_substitute(body)
            if len(t) > 60:
                t = t[:57] + u"..."
            if len(b) > 240:
                b = b[:237] + u"..."
            return t, b

        def _ru_tryShowNotification_Windows(title, body):
            t, b = _clamp_notif(title, body)
            if _orig_win_notif is not None:
                return _orig_win_notif(t, b)
            return False

        def _ru_tryShowNotification_Linux(title, body):
            t, b = _clamp_notif(title, body)
            try:
                subprocess.Popen([
                    "notify-send",
                    _to_platform_arg(t),
                    _to_platform_arg(b),
                    "-a",
                    "Monika",
                    "-u",
                    "low",
                ])
                return True
            except Exception as exc:
                _log("Linux notify-send failed: {0}".format(exc), is_warn=True)
                return False

        def _ru_tryShowNotification_OSX(title, body):
            t, b = _clamp_notif(title, body)
            script = "on run argv\ndisplay notification (item 2 of argv) with title (item 1 of argv)\nend run"
            try:
                subprocess.Popen([
                    "osascript",
                    "-e",
                    script,
                    _to_platform_arg(t),
                    _to_platform_arg(b),
                ])
                return True
            except Exception as exc:
                _log("OSX osascript notif failed: {0}".format(exc), is_warn=True)
                return False

        _wu_ns._tryShowNotification_Windows = _ru_tryShowNotification_Windows
        _wu_ns._tryShowNotification_Linux = _ru_tryShowNotification_Linux
        _wu_ns._tryShowNotification_OSX = _ru_tryShowNotification_OSX

        if renpy.windows:
            _wu_ns._tryShowNotif = _ru_tryShowNotification_Windows
        elif renpy.linux:
            _wu_ns._tryShowNotif = _ru_tryShowNotification_Linux
        else:
            _wu_ns._tryShowNotif = _ru_tryShowNotification_OSX

        if hasattr(store, "mas_display_notif"):
            _orig_mas_display_notif = store.mas_display_notif

            def _ru_mas_display_notif(title, body, group=None, skip_checks=False):
                tl_title = _safe_substitute(title) if title else u""
                if isinstance(body, (list, tuple)):
                    tl_body = [_safe_substitute(x) for x in body]
                else:
                    tl_body = _safe_substitute(body) if body else u""
                prev_active = _notif_sub_state["active"]
                _notif_sub_state["active"] = True
                try:
                    return _orig_mas_display_notif(tl_title, tl_body, group=group, skip_checks=skip_checks)
                finally:
                    _notif_sub_state["active"] = prev_active

            store.mas_display_notif = _ru_mas_display_notif
            if hasattr(store, "display_notif"):
                store.display_notif = _ru_mas_display_notif

        STATUS_INFO["hooks_applied"].append("mas_windowutils.notifs")

    # ------------------------------------------------------------------
    # 4. Safe label overrides & legacy persistent normalization
    # ------------------------------------------------------------------
    if hasattr(store, "mas_override_label"):
        try:
            store.mas_override_label("forced_update_now", "mas_ru_forced_update_now")
            store.mas_override_label("mas_bookmarks", "mas_ru_bookmarks")
            store.mas_override_label("game_hangman", "mas_ru_game_hangman")
            store.mas_override_label("mas_consumables_generic_get", "mas_ru_consumables_generic_get")
            store.mas_override_label("mas_consumables_generic_finish_having", "mas_ru_consumables_generic_finish_having")
            store.mas_override_label("mas_consumables_generic_running_out", "mas_ru_consumables_generic_running_out")
            store.mas_override_label("mas_consumables_generic_critical_low", "mas_ru_consumables_generic_critical_low")
            store.mas_override_label("mas_consumables_generic_queued_running_out_dlg", "mas_ru_consumables_generic_queued_running_out_dlg")
            store.mas_override_label("monika_consumables_check", "mas_ru_consumables_check")
            STATUS_INFO["overrides_registered"] = True
        except Exception as exc:
            _log("mas_override_label registration failed: {0}".format(exc), is_warn=True)

    def normalize_legacy_persistent():
        """Normalize legacy Russian persistent keys cleanly while keeping user data intact."""
        if getattr(store.persistent, "_mas_ru_legacy_normalized_v2", False):
            return
        try:
            ev_nick = store.mas_getEV("mas_affection_nickname") if hasattr(store, "mas_getEV") else None
            if ev_nick is not None and not getattr(ev_nick, "prompt", ""):
                ev_nick.prompt = "Can you call me by a nickname?"
        except Exception as exc:
            _log("Legacy nickname normalize skipped: {0}".format(exc), is_warn=True)

        try:
            tod = getattr(store.persistent, "mas_monika_good_tod", None)
            if isinstance(tod, _TEXT_TYPES):
                tod_u = _to_unicode(tod)
                tod_map = {
                    u"утро": "morning",
                    u"день": "afternoon",
                    u"вечер": "evening",
                    u"ночь": "night",
                }
                if tod_u in tod_map:
                    store.persistent.mas_monika_good_tod = tod_map[tod_u]
        except Exception as exc:
            _log("Legacy tod normalize skipped: {0}".format(exc), is_warn=True)

        try:
            filters = getattr(store.persistent, "_mas_windowreacts_notif_filters", None)
            if isinstance(filters, dict):
                ru_filter_map = {
                    u"Уведомления о темах": "Topic Alerts",
                    u"Уведомление на темы": "Topic Alerts",
                    u"Реакции на окна": "Window Reactions",
                    u"Реакция на окна": "Window Reactions",
                }
                for ru_k, en_k in ru_filter_map.items():
                    if ru_k in filters:
                        val = filters.pop(ru_k)
                        if en_k not in filters:
                            filters[en_k] = val
        except Exception as exc:
            _log("Legacy notif filter normalize skipped: {0}".format(exc), is_warn=True)

        store.persistent._mas_ru_legacy_normalized = True
        store.persistent._mas_ru_legacy_normalized_v2 = True

    def diagnostics_summary():
        lang = getattr(getattr(store, "_preferences", None), "language", None) or "english"
        return u"Язык: {0} | Шрифты RU: {1} | Хуки: {2} | Предупреждений: {3}".format(
            lang,
            u"да" if STATUS_INFO["fonts_applied"] else u"нет",
            len(STATUS_INFO["hooks_applied"]),
            len(STATUS_INFO["warnings"]),
        )

    def _clear_dummy_english_config():
        """Prevent third-party submods setting config.language='english' from overriding _preferences.language."""
        try:
            known_langs = renpy.known_languages() if hasattr(renpy, "known_languages") else ()
        except Exception:
            known_langs = ()
        if getattr(store.config, "language", None) == "english" and "english" not in known_langs:
            store.config.language = None
            return True
        return False

    if _clear_dummy_english_config():
        _log("Cleared dummy config.language='english' to preserve user preference")

    _orig_init_language = getattr(store, "_init_language", None)
    if _orig_init_language is not None:
        def _ru_init_language():
            _clear_dummy_english_config()
            prefs = getattr(store, "_preferences", None)
            if prefs is not None and getattr(prefs, "language", None) == "english":
                try:
                    known_langs = renpy.known_languages() if hasattr(renpy, "known_languages") else ()
                except Exception:
                    known_langs = ()
                if "english" not in known_langs:
                    prefs.language = None
            return _orig_init_language()

        store._init_language = _ru_init_language
        STATUS_INFO["hooks_applied"].append("store._init_language")

    # First launch: assign _preferences.language before renpy.translation.init_translation() runs
    normalize_legacy_persistent()
    _needs_initial_save = False
    if not getattr(store.persistent, "_mas_ru_lang_initialized", False):
        cur_lang = getattr(getattr(store, "_preferences", None), "language", None)
        if cur_lang in (None, "", "english"):
            try:
                store._preferences.language = "russian"
            except Exception as exc:
                _log("Initial language assignment failed: {0}".format(exc), is_warn=True)
        store.persistent._mas_ru_lang_initialized = True
        _needs_initial_save = True
    elif getattr(getattr(store, "_preferences", None), "language", None) == "english":
        try:
            known_langs = renpy.known_languages() if hasattr(renpy, "known_languages") else ()
        except Exception:
            known_langs = ()
        if "english" not in known_langs:
            store._preferences.language = None
    # Apply fonts cleanly now (full style rebuild runs after init_translation / build_styles)
    apply_font_map(_is_ru())
    if _are_styles_ready():
        on_language_changed()


# ----------------------------------------------------------------------
# 5. Submod Settings Pane (EN <-> RU live switch, PC + Android touch)
# ----------------------------------------------------------------------
screen mas_ru_language_pane():
    python:
        _is_touch = renpy.variant("touch") or renpy.mobile
        _cur_lang = getattr(_preferences, "language", None)
        _cur_label = u"Русский (RU)" if _cur_lang == "russian" else u"English (EN)"

    vbox:
        spacing 12
        xfill True

        text (u"Текущий язык / Current language: " + _cur_label):
            size (24 if _is_touch else 20)

        if _is_touch:
            vbox:
                spacing 12
                textbutton u"Русский (RU)":
                    style "generic_fancy_check_button"
                    action [Language("russian"), Function(renpy.save_persistent)]
                    selected (_cur_lang == "russian")
                textbutton u"English (EN)":
                    style "generic_fancy_check_button"
                    action [Language(None), Function(renpy.save_persistent)]
                    selected (_cur_lang is None)
        else:
            hbox:
                spacing 24
                textbutton u"Русский (RU)":
                    style "generic_fancy_check_button"
                    action [Language("russian"), Function(renpy.save_persistent)]
                    selected (_cur_lang == "russian")
                textbutton u"English (EN)":
                    style "generic_fancy_check_button"
                    action [Language(None), Function(renpy.save_persistent)]
                    selected (_cur_lang is None)

        text (store.mas_ru_bridge.diagnostics_summary()):
            size (18 if _is_touch else 15)
            color "#7A7A7A"


screen mas_extramenu_area():
    zorder 52

    key "e" action Jump("mas_extra_menu_close")
    key "E" action Jump("mas_extra_menu_close")

    frame:
        area (0, 0, 1280, 720)
        background Solid("#0000007F")

        # close button
        textbutton _("Close"):
            area (60, 596, 152 if _preferences.language == "russian" else 120, 35)
            style "hkb_button"
            action Jump("mas_extra_menu_close")

        # zoom control
        frame:
            area (195, 450, 80, 255)
            style "mas_extra_menu_frame"
            vbox:
                spacing 2
                label (u"Зум" if _preferences.language == "russian" else "Zoom"):
                    text_style "mas_extra_menu_label_text"
                    xalign 0.5

                # resets the zoom value back to default
                textbutton _("Reset"):
                    style "mas_adjustable_button"
                    selected False
                    xsize 72
                    ysize 35
                    xalign 0.3
                    text_size (18 if _preferences.language == "russian" else 22)
                    action SetField(store.mas_sprites, "zoom_level", store.mas_sprites.default_zoom_level)

                # actual slider for adjusting zoom
                bar value FieldValue(store.mas_sprites, "zoom_level", store.mas_sprites.max_zoom):
                    style "mas_adjust_vbar"
                    xalign 0.5
                $ store.mas_sprites.adjust_zoom()


# ----------------------------------------------------------------------
# 6. Label Overrides (mas_ru_*)
# ----------------------------------------------------------------------

# 6a. Safe forced update notice (never interferes with background checkUpdate thread)
label mas_ru_forced_update_now:
    $ mas_RaiseShield_core()
    m 1eka "The automatic updater is disabled while MAS RU Language is installed, [player]."
    m 3eua "Running the upstream patcher directly could break the translation files."
    m 1hua "Please check the MAS RU release page when you want to update safely!"

    if store.mas_globals.dlg_workflow:
        $ enable_esc()
        $ mas_MUINDropShield()
    else:
        $ mas_DropShield_core()
    return


# 6b. Bookmarks menu (translate prompt + suffix before menu rendering)
label mas_ru_bookmarks:
    show monika idle
    python:
        prompt_suffix_map = {
            "mas_song_": store.mas_songs.getPromptSuffix
        }
        bookmarks_items = []
        for ev in mas_get_player_bookmarks(persistent._mas_player_bookmarked):
            if Event._filterEvent(ev, flag_ban=EV_FLAG_HFM):
                label_prefix = mas_bookmarks_derand.getLabelPrefix(ev.eventlabel)
                suffix_func = prompt_suffix_map.get(label_prefix)
                prompt_suffix = suffix_func(ev) if suffix_func else ""
                tl_prompt = mas_ru_bridge._to_unicode(
                    renpy.substitute(mas_ru_bridge._to_unicode(ev.prompt))
                )
                tl_suffix = (
                    mas_ru_bridge._to_unicode(renpy.substitute(mas_ru_bridge._to_unicode(prompt_suffix)))
                    if prompt_suffix
                    else u""
                )
                bookmarks_items.append(
                    (tl_prompt + tl_suffix, ev.eventlabel, False, False)
                )

        bookmarks_items.sort(key=lambda item: mas_ru_bridge._to_lower(item[0]))
        bk_menu_final_items = (
            (mas_ru_bridge._to_unicode(renpy.substitute("I'd like to remove a bookmark")), "remove_bookmark", False, False, 20),
            (mas_ru_bridge._to_unicode(renpy.substitute("Nevermind")), "nevermind", False, False, 0),
        )
    jump mas_bookmarks_loop


# 6c. Generic consumables dialogue without EN "a/an" / "+s" suffixes
label mas_ru_consumables_generic_get(consumable):
    if store._preferences.language != "russian":
        python:
            dlg_props = consumable.dlg_props
            container = dlg_props.get(mas_consumables.PROP_CONTAINER)
            obj_ref = dlg_props.get(mas_consumables.PROP_OBJ_REF)
            plur = "s" if dlg_props.get(mas_consumables.PROP_PLUR, False) else ""
            if container:
                line_starter = renpy.substitute("I'm going to get [mas_a_an_str(container)] of [consumable.disp_name][plur].")
            elif obj_ref:
                line_starter = renpy.substitute("I'm going to get [mas_a_an_str(obj_ref)] of [consumable.disp_name][plur].")
            else:
                a_an = "some" if plur else mas_a_an(consumable.disp_name, ignore_case=True)
                line_starter = renpy.substitute("I'm going to get [a_an] [consumable.disp_name][plur].")
    else:
        python:
            disp_tl = mas_ru_bridge._to_unicode(renpy.substitute(consumable.disp_name))
            line_starter = u"Я схожу за порцией («{0}»).".format(disp_tl)

    if store.mas_globals.in_idle_mode or (mas_canCheckActiveWindow() and not mas_isFocused()):
        m 1eua "[line_starter] I'll be right back.{w=1}{nw}"
    else:
        m 1eua "[line_starter]"
        m 1eua "Hold on a moment."

    if (
        consumable.consumable_type == store.mas_consumables.TYPE_FOOD
        and monika_chr.is_wearing_acs(mas_acs_quetzalplushie)
    ):
        $ mas_acs_quetzalplushie.keep_on_desk = False

    call mas_transition_to_emptydesk

    python:
        renpy.pause(1.0, hard=True)
        consumable.acs.keep_on_desk = False
        monika_chr.remove_acs(mas_acs_quetzalplushie)
        monika_chr.wear_acs(consumable.acs)
        renpy.pause(4.0, hard=True)

    call mas_transition_from_emptydesk("monika 1eua")
    $ consumable.acs.keep_on_desk = True

    if store.mas_globals.in_idle_mode or (mas_canCheckActiveWindow() and not mas_isFocused()):
        m 1hua "Back!{w=1.5}{nw}"
    else:
        m 1eua "Okay, what else should we do today?"
    return


label mas_ru_consumables_generic_finish_having(consumable):
    python:
        get_more = (
            consumable.shouldHave()
            and (consumable.prepable() or (not consumable.prepable() and consumable.hasServing()))
        )
        plur = "" if store._preferences.language == "russian" else ("s" if consumable.dlg_props.get(mas_consumables.PROP_PLUR, False) else "")
        line_starter = mas_ru_bridge.cons_finish_line(consumable, get_more)

    if (not mas_canCheckActiveWindow() or mas_isFocused()) and not store.mas_globals.in_idle_mode:
        m 1eud "I finished my [consumable.disp_name][plur].{w=0.2} {nw}"
        extend 1eua "[line_starter]"
        m 3eua "Hold on a moment."
    elif store.mas_globals.in_idle_mode or (mas_canCheckActiveWindow() and not mas_isFocused()):
        m 1esd "Oh, I've finished my [consumable.disp_name][plur].{w=1}{nw}"
        m 1eua "[line_starter] I'll be right back.{w=1}{nw}"

    $ consumable.acs.keep_on_desk = False
    call mas_transition_to_emptydesk

    python:
        renpy.pause(1.0, hard=True)
        if not get_more:
            MASConsumable._reset(consumable.consumable_type)
            consumable.done_cons_until = datetime.datetime.now() + MASConsumable.DEF_DONE_CONS_TD
        else:
            consumable.have()
            consumable.re_serve()
            if not consumable.prepable():
                consumable.use()
        renpy.pause(4.0, hard=True)

    call mas_transition_from_emptydesk("monika 1eua")
    $ consumable.acs.keep_on_desk = True

    if store.mas_globals.in_idle_mode or (mas_canCheckActiveWindow() and not mas_isFocused()):
        m 1hua "Back!{w=1.5}{nw}"
        if (
            not mas_inEVL("mas_consumables_generic_queued_running_out")
            and mas_getEV("mas_consumables_generic_queued_running_out").timePassedSinceLastSeen_d(datetime.timedelta(days=7))
            and len(MASConsumable._getLowCons()) > 0
        ):
            $ mas_display_notif(m_name, ("Hey, [player]...",), "Topic Alerts")
            $ MASEventList.queue("mas_consumables_generic_queued_running_out")
    elif not get_more and consumable.isCriticalLow() and consumable.should_restock_warn:
        call mas_consumables_generic_critical_low(consumable=consumable)
    elif not get_more and consumable.isLow() and consumable.should_restock_warn:
        call mas_consumables_generic_running_out(consumable=consumable)
    else:
        m 1eua "Okay, what else should we do today?"
    return


label mas_ru_consumables_generic_running_out(consumable):
    $ amt_left = consumable.getStock()
    m 1euc "By the way, [player]..."

    if amt_left > 0:
        $ plur, about, line_ender = mas_ru_bridge.cons_running_out_parts(consumable, amt_left)
        m 3eud "I just wanted to let you know I only have [about][amt_left] [line_ender]"
        if not renpy.seen_label("mas_consumables_refill_explain"):
            call mas_consumables_refill_explain
    else:
        $ plur = "" if store._preferences.language == "russian" else ("s" if consumable.dlg_props.get(mas_consumables.PROP_PLUR, False) else "")
        m 3eud "I just wanted to let you know that I'm out of [consumable.disp_name][plur]."

    m 1eka "You wouldn't mind getting some more for me, would you?"
    return


label mas_ru_consumables_generic_critical_low(consumable):
    $ line_ender = mas_ru_bridge.cons_critical_low_line(consumable)
    m 1euc "Hey, [player]..."
    m 3eua "I only have one [line_ender]"

    if not renpy.seen_label("mas_consumables_refill_explain"):
        call mas_consumables_refill_explain

    m 3eka "Would you mind getting me some more sometime?"
    m 1hua "Thanks~"
    return


label mas_ru_consumables_generic_queued_running_out_dlg(low_cons):
    if not low_cons:
        return

    m 1esc "By the way, [player]..."
    if len(low_cons) > 2:
        $ mas_generateShoppingList(low_cons)
        m 3rksdla "I've been running out of a few things in here..."
        m 3eua "So I hope you don't mind, but I left you a list of things in the characters folder."
        $ them = u"их" if store._preferences.language == "russian" else "them"
    else:
        $ items_running_out_of = mas_ru_bridge.cons_low_list_text(low_cons)
        m 3rksdla "I'm running out of [items_running_out_of]."
        $ them = u"ещё немного" if store._preferences.language == "russian" else "some more"

    if not renpy.seen_label("mas_consumables_refill_explain"):
        call mas_consumables_refill_explain

    m 1eka "You wouldn't mind getting [them] for me, would you?"

    python:
        for cons in low_cons:
            cons.flagRestockWarn()
    return


label mas_ru_consumables_check:
    $ low_cons = MASConsumable._getLowCons()

    if len(low_cons) < 2 and random.random() > 0.5:
        if not low_cons:
            m 3eua "Oh{w=0.1}, I'm not running out of anything at the moment, [player]...{w=0.3}{nw}"
            extend 3hua "but I'll be sure to let you know if I do~"
        else:
            $ items_running_out_of = mas_ru_bridge.cons_low_list_text(low_cons)
            m 3rusdlb "Oh{w=0.1}, glad you asked!"
            m 1rksdla "I've been running out of [items_running_out_of]."
            m 1eka "I'd appreciate if you could get some for me~"
        return

    m 1rtd "Umm...{w=0.3}{nw}"
    extend 3eua "let me check.{w=0.2}.{w=0.2}.{w=0.2}{nw}"

    call mas_transition_to_emptydesk
    pause 5.0
    call mas_transition_from_emptydesk("monika 1eua")

    m 1hub "Back!"

    if len(low_cons) > 2:
        $ mas_generateShoppingList(low_cons)
        m 3rksdla "I'm actually running out of a few things..."
        m 3eua "I hope you don't mind, but I left you a list of things in the characters folder."
        m 1eka "You wouldn't mind getting them for me, would you?"
    elif len(low_cons) > 0:
        $ items_running_out_of = mas_ru_bridge.cons_low_list_text(low_cons)
        m 3rksdla "I'm running out of [items_running_out_of]."
        m 1eka "You wouldn't mind getting some more for me, would you?"
    else:
        m 3eua "I'm not running out of anything at the moment, [player]...{w=0.3}{nw}"
        extend 3hua "but I'll be sure to let you know if I do~"
    return


# 6d. Hangman override with full Cyrillic unicode handling, Easy Russian pool, and "е"/"ё" equivalence
transform mas_ru_hangman_missed_chars:
    xanchor 0 yanchor 0 xpos 842 ypos 95

label mas_ru_game_hangman:
    $ disable_esc()
    python:
        import store.mas_hangman as mas_hmg
        is_sayori = store.mas_egg_manager.sayori_enabled()
        is_window_sayori_visible = False
        _is_ru_hm = (store._preferences.language == "russian")

        if _is_ru_hm:
            instruct_txt = u"Угадай букву: (введи «?» для подсказки или «!» чтобы сдаться)"
            mas_hmg.game_name = u"Виселица"
        else:
            instruct_txt = "Guess a letter: (Type '?' to repeat the hint, '!' to give up)"
            mas_hmg.game_name = "Hangman"

    m "Choose a difficulty.{nw}"
    $ _history_list.pop()
    menu:
        m "Choose a difficulty.{fast}"
        "Easy.":
            $ hangman_mode = mas_hmg.EASY_MODE
        "Normal.":
            $ hangman_mode = mas_hmg.NORM_MODE
        "Hard.":
            $ hangman_mode = mas_hmg.HARD_MODE

label mas_ru_hangman_preloop:
    show monika at t21
    if store.mas_globals.dark_mode:
        show hm_frame_dark at hangman_board zorder 13
    else:
        show hm_frame at hangman_board zorder 13

    python:
        _missed_str = u"Ошибки:" if store._preferences.language == "russian" else "Missed:"
        missed_label = Text(
            _missed_str,
            font=mas_hmg.WORD_FONT,
            color=mas_hmg.WORD_COLOR,
            size=mas_hmg.WORD_SIZE,
            outlines=mas_hmg.WORD_OUTLINE
        )

    show text missed_label zorder 18 as hmg_mis_label at hangman_missed_label

    if hangman_mode not in mas_hmg.hm_words:
        $ hangman_mode = mas_hmg.EASY_MODE

    $ mas_hmg.addPlayername(hangman_mode)
    $ hm_words = mas_hmg.hm_words[hangman_mode]

label mas_ru_hangman_loop:
    m 1eua "I'll think of a word.{w=0.5}.{w=0.5}.{nw}"

    python:
        player_word = False
        if len(hm_words) == 0:
            mas_hmg.copyWordsList(hangman_mode)

        word = mas_hmg.randomSelect(hangman_mode)
        _pname_u = mas_ru_bridge._to_unicode(getattr(persistent, "playername", ""))
        if (
            word == -1
            and _pname_u
            and _pname_u.isalpha()
            and len(_pname_u) <= 15
        ):
            word_u = _pname_u.lower()
            display_word = mas_hmg.wordToDisplay(word_u)
            _who_hint = u"Мне" if store._preferences.language == "russian" else "I"
            hm_hint = mas_hmg.HM_HINT.format(_who_hint)
            word = word_u
            player_word = True
            persistent._mas_hangman_playername = True
        else:
            if word == -1:
                word = mas_hmg.randomSelect(hangman_mode)
            word_u = mas_ru_bridge._to_unicode(word[0])
            hint_who_u = mas_ru_bridge._to_unicode(word[1])
            display_word = mas_hmg.wordToDisplay(word_u)
            hm_hint = mas_hmg.HM_HINT.format(hint_who_u)
            word = word_u

    if is_sayori:
        if is_window_sayori_visible:
            show hm_s_win_6 as window_sayori at hangman_sayori_i
        else:
            show hm_s_win_6 as window_sayori at hangman_sayori
        $ is_window_sayori_visible = True

    m "Alright, I've got one."
    m "[hm_hint]"

    $ done = False
    $ win = False
    $ chances = 6
    $ guesses = 0
    $ missed = u""
    $ avail_letters = list(hm_ltrs_only)
    $ give_up = False
    $ dt_color = mas_hmg.WORD_COLOR

    while not done:
        python:
            if chances == 0:
                dt_color = mas_hmg.WORD_COLOR_MISS
            elif "_" not in display_word:
                dt_color = mas_hmg.WORD_COLOR_GET

            display_text = Text(
                u"".join(mas_ru_bridge._to_unicode(ch) for ch in display_word),
                font=mas_hmg.WORD_FONT,
                color=dt_color,
                size=mas_hmg.WORD_SIZE,
                outlines=mas_hmg.WORD_OUTLINE,
                kerning=mas_hmg.LETTER_SPACE
            )
            missed_text = Text(
                missed,
                font=mas_hmg.WORD_FONT,
                color=mas_hmg.WORD_COLOR,
                size=mas_hmg.WORD_SIZE,
                outlines=mas_hmg.WORD_OUTLINE,
                kerning=mas_hmg.LETTER_SPACE
            )

        show text display_text zorder 18 as hmg_dis_text at hangman_display_word
        if _is_ru_hm:
            show text missed_text zorder 18 as hmg_mis_text at mas_ru_hangman_missed_chars
        else:
            show text missed_text zorder 18 as hmg_mis_text at hangman_missed_chars

        if is_sayori:
            if chances == 0:
                $ mas_RaiseShield_core()
                $ hm_glitch_word = glitchtext(40) + "?"
                $ style.say_dialogue = style.edited
                show hm_s zorder 18 at hangman_hangman
                hide monika
                show monika_body_glitch1 as mbg zorder MAS_MONIKA_Z at i21
                show hm_s_win_0 as window_sayori
                show screen tear(20, 0.1, 0.1, 0, 40)
                play sound "sfx/s_kill_glitch1.ogg"
                pause 0.2
                stop sound
                hide screen tear
                m "{cps=*2}[hm_glitch_word]{/cps}{w=0.2}{nw}"
                $ _history_list.pop()
                show screen tear(20, 0.1, 0.1, 0, 40)
                play sound "sfx/s_kill_glitch1.ogg"
                pause 0.2
                stop sound
                hide screen tear
                hide mbg
                hide window_sayori
                hide hm_s
                show monika 1esa zorder MAS_MONIKA_Z at i21
                $ mas_resetTextSpeed()
                $ is_window_sayori_visible = False
                $ mas_MUINDropShield()
                $ enable_esc()
            else:
                $ next_window_sayori = "hm_s_win_" + str(chances)
                show expression next_window_sayori as window_sayori

        $ hm_display = mas_hmg.HM_IMG_NAME + str(chances)
        show expression hm_display zorder 18 as hmg_hanging_man at hangman_hangman

        if chances == 0:
            $ done = True
            if player_word:
                m 1eka "[player]..."
                m "You couldn't guess your own name?"
            m 1hua "Better luck next time~"
        elif "_" not in display_word:
            $ done = True
            $ win = True
        else:
            python:
                bad_input = True
                while bad_input:
                    _allow_chars = u"".join(avail_letters) + u"".join(ch.upper() for ch in avail_letters if ch.upper() not in avail_letters)
                    guess = mas_ru_bridge._raw_renpy_input(
                        instruct_txt,
                        allow=_allow_chars,
                        length=1
                    )
                    guess = mas_ru_bridge._to_unicode(guess).lower()
                    if len(guess) != 0 and guess in avail_letters:
                        bad_input = False

            if guess == "?":
                m "[hm_hint]"
            elif guess == "!":
                if is_window_sayori_visible:
                    show hm_s_win_fail as window_sayori at hangman_sayori_i3
                $ give_up = True
                $ done = True
                jump mas_ru_hangman_giveup
            else:
                $ guesses += 1
                python:
                    # Treat Russian е and ё as equivalent letters
                    _guess_set = set([guess])
                    if store._preferences.language == "russian" and guess in (u"е", u"ё"):
                        _guess_set = set([u"е", u"ё"])

                    _w_low = mas_ru_bridge._to_unicode(word).lower()
                    if any(ch in _w_low for ch in _guess_set):
                        for index in range(0, len(word)):
                            if _w_low[index] in _guess_set:
                                display_word[index] = word[index]
                    else:
                        chances -= 1
                        missed += guess
                        if chances == 0:
                            display_word = list(word)

                    for g_rm in _guess_set:
                        if g_rm in avail_letters:
                            avail_letters.remove(g_rm)

                hide text hmg_dis_text
                hide text hmg_mis_text
                hide hmg_hanging_man

    if win:
        if is_window_sayori_visible:
            show hm_s_win_6 as window_sayori at hangman_sayori_h
        if player_word:
            $ the_word = renpy.substitute("your name")
        else:
            $ the_word = renpy.substitute("the word")
        m 1hua "Wow, you guessed [the_word] correctly!"
        m "Good job, [player]!"
        if not persistent._mas_ever_won["hangman"]:
            $ persistent._mas_ever_won["hangman"] = True

    if give_up:
        jump mas_hangman_game_end

    m "Would you like to play again?{nw}"
    $ _history_list.pop()
    menu:
        m "Would you like to play again?{fast}"
        "Yes.":
            $ hang_ev = mas_getEV("mas_hangman")
            if hang_ev:
                $ hang_ev.shown_count += 1
            show monika at t21
            jump mas_ru_hangman_loop
        "No.":
            pass

    jump mas_hangman_game_end

label mas_ru_hangman_giveup:
    m 1lksdlb "[player]..."
    if guesses == 0:
        m "I thought you said you wanted to play [store.mas_hangman.game_name]."
        m 1lksdlc "You didn't even guess a single letter."
        m "..."
        m 1ekc "I really enjoy playing with you, you know."
    elif chances == 5:
        m 1ekc "Don't give up so easily."
        m 3eka "That was only your first wrong letter!"
        if chances > 1:
            m 1eka "You still had [chances] more lives left."
        else:
            m 1eka "You still had [chances] more life left."
        m 1hua "I know you can do it!"
        m 1eka "It would really mean a lot to me if you just tried a bit harder."
    else:
        m "You should at least play to the end..."
        m 1ekc "Giving up so easily is a sign of poor resolve."
        if chances > 1:
            m "I mean, you'd have to miss [chances] more letters to actually lose."
        else:
            m "I mean, you'd have to miss [chances] more letter to actually lose."
    m 1eka "Can you play to the end next time, [player]? For me?"
    jump mas_hangman_game_end
