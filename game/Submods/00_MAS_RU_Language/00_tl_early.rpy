# -*- coding: utf-8 -*-
# 00_MAS_RU_Language / 00_tl_early.rpy
# Early namespace priority guard for Ren'Py StringTranslator (Python 2.7 + Python 3 compatible).

python early:
    import renpy.store as store
    import renpy.translation as _mas_ru_tl_mod

    if not hasattr(store, "_mas_ru_tl_warnings"):
        store._mas_ru_tl_warnings = []

    _MAS_RU_BYTES_T = type(b"")
    _MAS_RU_UNICODE_T = type(u"")

    def _mas_ru_to_text(val):
        if val is None:
            return u""
        if isinstance(val, _MAS_RU_BYTES_T) and not isinstance(val, _MAS_RU_UNICODE_T):
            try:
                return val.decode("utf-8", "replace")
            except Exception:
                return u""
        if isinstance(val, _MAS_RU_UNICODE_T):
            return val
        try:
            return u"{0}".format(val)
        except Exception:
            return u""

    def _mas_ru_sanitize_loc(loc):
        """Return a PII-free gamedir-relative string representation of translation loc."""
        try:
            if isinstance(loc, (tuple, list)) and len(loc) >= 2:
                raw_path = _mas_ru_to_text(loc[0]).replace("\\", "/")
                line_no = _mas_ru_to_text(loc[1])
            else:
                raw_path = _mas_ru_to_text(loc).replace("\\", "/")
                line_no = u"?"

            gamedir = u""
            try:
                gamedir = _mas_ru_to_text(renpy.config.gamedir or "").replace("\\", "/").rstrip("/")
            except Exception:
                gamedir = u""

            if gamedir and raw_path.lower().startswith(gamedir.lower() + u"/"):
                rel_path = raw_path[len(gamedir) + 1:]
            else:
                idx = raw_path.lower().rfind(u"/game/")
                if idx != -1:
                    rel_path = raw_path[idx + 6:]
                else:
                    rel_path = raw_path
            return u"{0}:{1}".format(rel_path, line_no)
        except Exception:
            return u"<unknown>"

    def _mas_ru_loc_priority(loc):
        """Assign priority 2 to native game/tl/russian/ files and 1 to other sources."""
        norm = _mas_ru_sanitize_loc(loc).lower()
        if norm.startswith("tl/russian/") or "/tl/russian/" in norm:
            return 2
        return 1

    if not getattr(_mas_ru_tl_mod.StringTranslator, "_mas_ru_patched", False):
        _orig_string_translator_add = _mas_ru_tl_mod.StringTranslator.add

        def _mas_ru_string_translator_add(self, old, new, newloc):
            if old in self.translations:
                old_loc = self.translation_loc.get(old)
                old_prio = _mas_ru_loc_priority(old_loc)
                new_prio = _mas_ru_loc_priority(newloc)
                src_tag = _mas_ru_sanitize_loc(newloc)
                dst_tag = _mas_ru_sanitize_loc(old_loc)

                if new_prio > old_prio:
                    self.translations[old] = new
                    self.translation_loc[old] = newloc
                    store._mas_ru_tl_warnings.append(
                        u"[MAS RU] Promoted tl/russian string over lower-priority entry ({0} > {1})".format(
                            src_tag, dst_tag
                        )
                    )
                    return

                store._mas_ru_tl_warnings.append(
                    u"[MAS RU] Kept higher/earlier string translation ({0}); skipped duplicate from {1}".format(
                        dst_tag, src_tag
                    )
                )
                return

            return _orig_string_translator_add(self, old, new, newloc)

        _mas_ru_tl_mod.StringTranslator.add = _mas_ru_string_translator_add
        _mas_ru_tl_mod.StringTranslator._mas_ru_patched = True

init 10 python:
    def _mas_ru_flush_early_warnings():
        warnings_list = getattr(store, "_mas_ru_tl_warnings", None)
        if not warnings_list:
            return

        logger = None
        submod_utils = getattr(store, "mas_submod_utils", None)
        if submod_utils is not None:
            logger = getattr(submod_utils, "submod_log", None)

        for msg in warnings_list:
            try:
                if logger is not None:
                    logger.warning(msg)
                else:
                    renpy.log(msg)
            except Exception:
                pass

        store._mas_ru_tl_warnings = []

    _mas_ru_flush_early_warnings()
