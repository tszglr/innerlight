"""Nine more site languages (Dec 24, 2026): Vietnamese, Arabic, Korean,
Haitian Creole, French, Portuguese, Somali, Yoruba and Farsi.

The founder said yes to adding them, translated by hand inside the project
at no cost. This file is the one place that knows about them:

  - their codes, their names in their own language, and which two read
    right to left (Arabic and Farsi);
  - the speech-listening tag the Speak button uses for each;
  - a READINESS CHECK. A language is built but stays HIDDEN from visitors
    until every one of its hand-made files is in the repository and complete.
    Until then no menu lists it, and a link or saved choice for it
    (?lang=vi, a cookie) shows English. A language goes live only when all
    of it is done, so nothing a reader needs to stay safe is ever left in
    English for them.

The files one language needs (all in core/):
  i18n_ui/<lang>.json            the words of the landing page, the story
                                 screen, the crisis panel, the waiting
                                 screen, menus and page labels: every key of
                                 i18n_ui/en.json (except the note "_about"),
                                 none empty
  welcome_lines/<lang>.json      the 228 calming welcome lines (every key of
                                 welcome_lines/en.json)
  i18n_handoff_<lang>.json       the care page and the legal-help page
                                 ("clinical" and "legal"), whole pages
  i18n_join/<lang>.json          the provider sign-up page (every word the
                                 page has, keyed by its English)
  i18n_pages/<lang>_<page>.json  each information page, {"html": ..., "title": ...}

Nothing here calls any outside service or costs anything.
"""
import json
import os
import re
import threading

HERE = os.path.dirname(os.path.abspath(__file__))

CODES = ("vi", "ar", "ko", "ht", "fr", "pt", "so", "yo", "fa")

# Each language's name in its own language (shown in the language menus).
NATIVE = {
    "vi": "Tiếng Việt",
    "ar": "العربية",
    "ko": "한국어",
    "ht": "Kreyòl ayisyen",
    "fr": "Français",
    "pt": "Português",
    "so": "Soomaali",
    "yo": "Yorùbá",
    "fa": "فارسی",
}

ENGLISH = {
    "vi": "Vietnamese", "ar": "Arabic", "ko": "Korean", "ht": "Haitian Creole",
    "fr": "French", "pt": "Portuguese", "so": "Somali", "yo": "Yoruba", "fa": "Farsi",
}

# The name the site's companion and quality check use for each language.
MODEL_NAMES = {
    "vi": "Vietnamese",
    "ar": "Modern Standard Arabic",
    "ko": "Korean",
    "ht": "Haitian Creole",
    "fr": "French",
    "pt": "Brazilian Portuguese",
    "so": "Somali",
    "yo": "Yoruba (with tone marks and dotted letters)",
    "fa": "Persian (Farsi)",
}

RTL = frozenset({"ar", "fa"})

# Speech listening (the Speak button) and the spoken voice pick a language by
# these tags. Where a browser cannot listen in a language, the Speak button
# simply hears nothing; typing always works.
SPEECH = {
    "vi": "vi-VN", "ar": "ar-SA", "ko": "ko-KR", "ht": "ht-HT", "fr": "fr-FR",
    "pt": "pt-BR", "so": "so-SO", "yo": "yo-NG", "fa": "fa-IR",
}

# Tests may switch the readiness guard off for one language. Never set on the
# live site.
FORCE_READY = set()

_CFG = {"page_keys": (), "join_catalog": None}
_LOCK = threading.Lock()
_CACHE = {}


def configure(page_keys=None, join_catalog=None):
    """The app tells this file which information pages exist (their current
    keys) and how to list every word of the sign-up page."""
    if page_keys is not None:
        _CFG["page_keys"] = tuple(page_keys)
    if join_catalog is not None:
        _CFG["join_catalog"] = join_catalog
    with _LOCK:
        _CACHE.clear()


def page_keys():
    return _CFG["page_keys"]


def is_new(lang):
    return lang in CODES


def dir_of(lang):
    return "rtl" if lang in RTL else "ltr"


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def reference():
    """The English words every new language must cover (core/i18n_ui/en.json)."""
    d = _read_json(os.path.join(HERE, "i18n_ui", "en.json"))
    return d if isinstance(d, dict) else {}


def _same_shape(ref, got, where, out):
    """Every key of ref present in got, nothing empty, lists the same length."""
    if isinstance(ref, dict):
        if not isinstance(got, dict):
            out.append("%s: not a list of words" % where)
            return
        for k, v in ref.items():
            if k == "_about":      # a note for translators, not a word of the site
                continue
            if k not in got:
                out.append("%s: missing %r" % (where, k))
            else:
                _same_shape(v, got[k], "%s.%s" % (where, k), out)
    elif isinstance(ref, list):
        if not isinstance(got, list) or len(got) != len(ref):
            out.append("%s: needs %d entries" % (where, len(ref)))
            return
        for i, (a, b) in enumerate(zip(ref, got)):
            _same_shape(a, b, "%s[%d]" % (where, i), out)
    else:
        if not isinstance(got, str) or not got.strip():
            out.append("%s: empty" % where)


def _signature(lang):
    """File sizes and times, so the check runs again only when a file changes."""
    paths = [os.path.join(HERE, "i18n_ui", "en.json"),
             os.path.join(HERE, "i18n_ui", "%s.json" % lang),
             os.path.join(HERE, "welcome_lines", "en.json"),
             os.path.join(HERE, "welcome_lines", "%s.json" % lang),
             os.path.join(HERE, "i18n_handoff_%s.json" % lang),
             os.path.join(HERE, "i18n_join", "%s.json" % lang)]
    paths += [os.path.join(HERE, "i18n_pages", "%s_%s.json" % (lang, k)) for k in _CFG["page_keys"]]
    sig = []
    for p in paths:
        try:
            st = os.stat(p)
            sig.append((p, st.st_size, int(st.st_mtime)))
        except OSError:
            sig.append((p, None, None))
    return tuple(sig) + (_CFG["page_keys"],)


def problems(lang):
    """Everything still missing before `lang` can be shown. [] = complete."""
    if lang not in CODES:
        return ["not one of the new languages"]
    out = []
    # 1. the words of the landing page, story screen, crisis panel, menus
    ref = reference()
    if not ref:
        out.append("i18n_ui/en.json (the English list) is missing")
    ui = _read_json(os.path.join(HERE, "i18n_ui", "%s.json" % lang))
    if not isinstance(ui, dict):
        out.append("i18n_ui/%s.json is missing" % lang)
    elif ref:
        _same_shape(ref, ui, "i18n_ui", out)
    # 2. the 228 welcome lines
    wen = _read_json(os.path.join(HERE, "welcome_lines", "en.json")) or {}
    wl = _read_json(os.path.join(HERE, "welcome_lines", "%s.json" % lang))
    if not isinstance(wl, dict):
        out.append("welcome_lines/%s.json is missing" % lang)
    else:
        _same_shape({k: v for k, v in wen.items() if isinstance(v, str)}, wl, "welcome_lines", out)
    # 3. the care page and the legal-help page
    ho = _read_json(os.path.join(HERE, "i18n_handoff_%s.json" % lang))
    if not isinstance(ho, dict):
        out.append("i18n_handoff_%s.json is missing" % lang)
    else:
        for k in ("clinical", "legal"):
            v = ho.get(k)
            if not isinstance(v, str) or "<html" not in v or "</html>" not in v:
                out.append("i18n_handoff_%s.json: the %s page is missing or not a whole page" % (lang, k))
    # 4. the provider sign-up page
    jn = _read_json(os.path.join(HERE, "i18n_join", "%s.json" % lang))
    if not isinstance(jn, dict):
        out.append("i18n_join/%s.json is missing" % lang)
    elif _CFG["join_catalog"] is not None:
        try:
            cat = _CFG["join_catalog"]()
        except Exception:
            cat = []
        gap = [t for t in cat if not (isinstance(jn.get(t), str) and jn.get(t).strip())]
        if gap:
            out.append("i18n_join/%s.json: %d of %d words missing" % (lang, len(gap), len(cat)))
    # 5. every information page
    for k in _CFG["page_keys"]:
        pg = _read_json(os.path.join(HERE, "i18n_pages", "%s_%s.json" % (lang, k)))
        if not isinstance(pg, dict) or not str(pg.get("html") or "").strip():
            out.append("i18n_pages/%s_%s.json is missing" % (lang, k))
    return out


def ready(lang):
    """True once every file of `lang` is complete (or a test forced it)."""
    if lang not in CODES:
        return False
    if lang in FORCE_READY:
        return True
    sig = _signature(lang)
    with _LOCK:
        hit = _CACHE.get(lang)
        if hit and hit[0] == sig:
            return hit[1]
    ok = not problems(lang)
    with _LOCK:
        _CACHE[lang] = (sig, ok)
    return ok


def shown():
    """The new languages visitors can choose now, in menu order."""
    return tuple(c for c in CODES if ready(c))


def ui(lang):
    """One language's word list (i18n_ui/<lang>.json); English for a language
    that is not shown."""
    d = None
    if lang in CODES and ready(lang):
        d = _read_json(os.path.join(HERE, "i18n_ui", "%s.json" % lang))
    return d if isinstance(d, dict) else {}


def area(lang, name):
    v = ui(lang).get(name)
    return v if v is not None else None


# ---- right to left: numbers and Latin names held in their own little box ----
_FSI, _PDI = "\u2068", "\u2069"
_PHONE = re.compile(r"(?<![\w\u2068])((?:1-)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}|1-\d{3}-\d{3}-\d{4}|\d{3}-\d{3}-\d{4})(?![\w\u2069])")
_BRAND = re.compile(r"(?<![\w\u2068])(InnerLight)(?![\w\u2069])")


def isolate_text(s):
    """For a word list shown as plain text in Arabic or Farsi: phone numbers
    with dashes or brackets, and the name InnerLight, are wrapped in invisible
    isolate marks so they stay left to right and never reorder the sentence."""
    if not isinstance(s, str) or not s:
        return s
    s = _PHONE.sub(lambda m: _FSI + m.group(1) + _PDI, s)
    s = _BRAND.sub(lambda m: _FSI + m.group(1) + _PDI, s)
    return s


def isolate_deep(obj):
    if isinstance(obj, dict):
        return {k: isolate_deep(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [isolate_deep(v) for v in obj]
    return isolate_text(obj)


_TEXT_NODE = re.compile(r">([^<]+)<")


def isolate_html(html):
    """For a whole page in Arabic or Farsi: phone numbers and the name
    InnerLight inside the words of the page are put in <bdi dir="ltr">.
    Scripts, styles and attributes are left alone."""
    parts = re.split(r"(<script\b.*?</script>|<style\b.*?</style>|<title>.*?</title>|<!--.*?-->)", html, flags=re.S | re.I)
    for i, part in enumerate(parts):
        if i % 2 == 1:
            continue

        def fix(m):
            t = m.group(1)
            t = _PHONE.sub(lambda mm: '<bdi dir="ltr">%s</bdi>' % mm.group(1), t)
            t = _BRAND.sub(lambda mm: '<bdi dir="ltr">%s</bdi>' % mm.group(1), t)
            return ">" + t + "<"
        parts[i] = _TEXT_NODE.sub(fix, part)
    return "".join(parts)


def set_html_dir(html, lang):
    """Put lang= and dir= on the page's <html> tag."""
    d = dir_of(lang)

    def tag(m):
        t = m.group(0)
        t = re.sub(r'\slang="[^"]*"', "", t)
        t = re.sub(r'\sdir="[^"]*"', "", t)
        return t[:-1] + ' lang="%s" dir="%s">' % (lang, d)
    return re.sub(r"<html\b[^>]*>", tag, html, count=1)
