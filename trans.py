"""Phrase translation layer for the labels and notes written in app.py.

Hindi and Arabic here are first drafts written for this prototype and need review by
native speakers. Product names, HS descriptions, official titles, notification numbers
and rates are data: they stay in the original language and are never translated.
"""
from __future__ import annotations

import functools
import re

PHRASES: list[tuple[str, str, str]] = []   # (English, Hindi, Arabic): filled by trans_data.py
_RULES: list[tuple[re.Pattern, str, str]] = []
_INDEX: dict[str, dict[str, str]] = {"hi": {}, "ar": {}}
_ORDER: dict[str, list[str]] = {"hi": [], "ar": []}
_SHORT: dict[str, list[str]] = {"hi": [], "ar": []}
_LOADED = False


def _load() -> None:
    global _LOADED
    if _LOADED:
        return
    try:
        from trans_data import PHRASES as P, RULES as R
    except Exception:
        P, R = [], []
    for en, hi, ar in P:
        _INDEX["hi"][en] = hi
        _INDEX["ar"][en] = ar
    for lang in ("hi", "ar"):
        _ORDER[lang] = sorted(_INDEX[lang], key=len, reverse=True)
        _SHORT[lang] = [p for p in _ORDER[lang] if len(p) < 12 or " " not in p]
    for pat, hi, ar in R:
        _RULES.append((re.compile(pat), hi, ar))
    _LOADED = True


def tx(text, lang: str):
    """Translate known phrases inside text. Unknown text is returned unchanged."""
    if lang == "en" or not isinstance(text, str) or not text:
        return text
    _load()
    if text.lstrip().startswith("<style"):
        return text
    idx = _INDEX.get(lang, {})
    if text in idx:
        return idx[text]
    out = text
    for pat, hi, ar in _RULES:
        out = pat.sub(hi if lang == "hi" else ar, out)
    for p in _ORDER.get(lang, []):
        if len(p) >= 12 and " " in p and p in out:
            out = out.replace(p, idx[p])
    if "<" in out:
        for p in _SHORT.get(lang, []):
            out = out.replace(">" + p + "<", ">" + idx[p] + "<")
    return out


_LABEL_FUNCS = ["checkbox", "selectbox", "multiselect", "radio", "slider", "number_input", "text_input", "text_area", "date_input", "toggle", "button",
                "download_button", "link_button", "expander", "file_uploader", "segmented_control", "pills", "popover", "progress"]
_TEXT_FUNCS = ["markdown", "caption", "write", "info", "warning", "error", "success", "subheader", "header", "title"]
_KW = ("placeholder", "help", "text")


def _cur_lang() -> str:
    try:
        import streamlit as st
        return st.session_state.get("_L", "en")
    except Exception:
        return "en"


def _wrap(orig, name: str, is_method: bool):
    @functools.wraps(orig)
    def w(*a, **k):
        lang = _cur_lang()
        if lang != "en":
            a = list(a)
            i = 1 if is_method else 0
            if len(a) > i and isinstance(a[i], str):
                a[i] = tx(a[i], lang)
            for key in _KW:
                if isinstance(k.get(key), str):
                    k[key] = tx(k[key], lang)
            if isinstance(k.get("label"), str):
                k["label"] = tx(k["label"], lang)
        return orig(*a, **k)
    w._cepa_wrapped = True
    return w


def _wrap_df(orig, is_method: bool):
    @functools.wraps(orig)
    def w(*a, **k):
        lang = _cur_lang()
        i = 1 if is_method else 0
        if lang != "en" and len(a) > i:
            try:
                import pandas as pd
                d = a[i]
                if isinstance(d, pd.DataFrame):
                    a = list(a)
                    a[i] = d.rename(columns={c: tx(c, lang) for c in d.columns if isinstance(c, str)})
            except Exception:
                pass
        return orig(*a, **k)
    w._cepa_wrapped = True
    return w


def install() -> None:
    import streamlit as st
    from streamlit.delta_generator import DeltaGenerator
    for name in _LABEL_FUNCS + _TEXT_FUNCS:
        f = getattr(st, name, None)
        if f is not None and not getattr(f, "_cepa_wrapped", False):
            setattr(st, name, _wrap(f, name, False))
        m = getattr(DeltaGenerator, name, None)
        if m is not None and not getattr(m, "_cepa_wrapped", False):
            setattr(DeltaGenerator, name, _wrap(m, name, True))
    for name in ("dataframe", "table"):
        f = getattr(st, name, None)
        if f is not None and not getattr(f, "_cepa_wrapped", False):
            setattr(st, name, _wrap_df(f, False))
        m = getattr(DeltaGenerator, name, None)
        if m is not None and not getattr(m, "_cepa_wrapped", False):
            setattr(DeltaGenerator, name, _wrap_df(m, True))
