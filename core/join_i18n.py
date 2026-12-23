"""Provider sign-up (/join) in every site language (Dec 23, 2026).

The sign-up page was built English-only: it had no language menu, and most of
its words (step names, buttons, the lists to tick, messages) are written by the
page's own script, where the page translator cannot reach. Here every word the
page shows is one entry in a list, keyed by its English text (the method most
software uses for this, "source text as the key"):

  - words in the page itself are swapped on the server before the page is sent;
  - words the script writes come from a small table (JT) the page carries;
  - what a provider picks or types is still SENT IN ENGLISH (only the label
    changes), so the founder reads every application the same way.

The translations live in the repository (core/i18n_join/<lang>.json), so the
page costs nothing to show. Before a language is shown, the site's
independent quality judge scores that language's whole list once, against the
founder's 0.8 bar. Below the bar, the page stays in English for that language.
The score is kept on the lasting disk and never paid for again unless the
English or the translation changes. This one check is allowed while the rest
of page translation stays paused (the founder's choice, Dec 23, 2026).
"""
import hashlib
import json
import os
import re
import threading
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_DIR = os.path.join(_HERE, "i18n_join")
_STATE_DIR = "/var/data" if os.path.isdir("/var/data") else "/tmp/il_i18n"
_STATE = os.path.join(_STATE_DIR, "join_i18n_judged.json")
_LOCK = threading.Lock()
_RUNNING = set()

# Attributes whose words a visitor sees or hears (a screen reader reads aria-label).
_ATTRS = ("placeholder", "aria-label", "label")

# The founder's switch for this one check (Dec 23, 2026: "Sign-up page only").
JOIN_JUDGE_ON = True
THRESHOLD = 0.8


def _norm(t):
    return " ".join((t or "").split())


def _body(page):
    """The part of the page whose words are swapped on the server: from the
    body to the page script. The top strip and scripts are left alone."""
    a = page.find("<body")
    b = page.find("<script>\n(function(){", a)
    return a, (b if b > 0 else len(page))


def html_strings(page):
    """Every visible English text in the page body, and the visible attributes."""
    a, b = _body(page)
    body = page[a:b]
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    out = []
    for m in re.finditer(r">([^<]+)<", body):
        t = _norm(m.group(1))
        if t and re.search(r"[A-Za-z]", t) and t not in ("@@TOP@@",):
            out.append(t)
    for m in re.finditer(r'\s(%s)="([^"]*)"' % "|".join(_ATTRS), body):
        t = _norm(m.group(2))
        if t and re.search(r"[A-Za-z]", t):
            out.append(t)
    return out


def script_strings(page):
    """Every English text the page script shows: the T('...') calls, the lists
    to tick, the reminders, and the step names."""
    j = page.find("<script>\n(function(){")
    js = page[j:] if j > 0 else ""
    out = []
    for m in re.finditer(r"\b[TL]\('((?:[^'\\]|\\.)*)'\)", js):
        out.append(m.group(1).replace("\\'", "'"))
    for name in ("LIC_TYPES", "TRAIN", "SETTINGS", "POPS", "WHEN", "COST"):
        m = re.search(r"var %s = (.*?);\n" % name, js, flags=re.S)
        if m:
            out += [x.replace("\\'", "'") for x in re.findall(r"'((?:[^'\\]|\\.)*)'", m.group(1))
                    if x not in ("care", "legal")]
    # reminders the form shows (passed through T when shown)
    m = re.search(r"function problems\(n\)\{(.*?)return out;", js, flags=re.S)
    if m:
        out += re.findall(r"out\.push\('([^']+)'\)", m.group(1))
        out += re.findall(r"\['story_\w+','([^']+)'\]", m.group(1))
    a, b = _body(page)
    out += re.findall(r'data-name="([^"]+)"', page[a:b])
    return out


def catalog(page):
    """The page's whole word list, in order, without repeats."""
    seen, out = set(), []
    for t in html_strings(page) + script_strings(page):
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


def catalog_hash(page):
    return hashlib.sha256("\n".join(catalog(page)).encode("utf-8")).hexdigest()[:16]


_CACHE = {}


def load(lang):
    """The saved translation for one language, or {}."""
    if lang in _CACHE:
        return _CACHE[lang]
    d = {}
    try:
        with open(os.path.join(_DIR, "%s.json" % lang), encoding="utf-8") as f:
            got = json.load(f)
        if isinstance(got, dict):
            d = {str(k): str(v) for k, v in got.items() if isinstance(v, str) and v.strip()}
    except Exception:
        pass
    _CACHE[lang] = d
    return d


def _file_hash(lang):
    d = load(lang)
    return hashlib.sha256(json.dumps(d, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def _state():
    try:
        with open(_STATE, encoding="utf-8") as f:
            got = json.load(f)
        return got if isinstance(got, dict) else {}
    except Exception:
        return {}


def _save_state(st):
    try:
        os.makedirs(_STATE_DIR, exist_ok=True)
        with open(_STATE + ".tmp", "w", encoding="utf-8") as f:
            json.dump(st, f)
        os.replace(_STATE + ".tmp", _STATE)
    except Exception as e:
        print("[join_i18n] state save failed: %s" % str(e)[:100])


def status(lang, page):
    """'pass', 'fail', 'missing' (no file or not every word), or 'unjudged'."""
    d = load(lang)
    cat = catalog(page)
    if not d or any(t not in d for t in cat):
        return "missing"
    rec = _state().get(lang) or {}
    if rec.get("cat") != catalog_hash(page) or rec.get("file") != _file_hash(lang):
        return "unjudged"
    return "pass" if (rec.get("score") is not None and rec["score"] >= THRESHOLD) else "fail"


def judge(lang, page, engine):
    """One independent quality check of a language's whole word list. Spends
    one judge call (about 2 US cents). Runs once per English/translation pair."""
    with _LOCK:
        if lang in _RUNNING:
            return
        _RUNNING.add(lang)
    try:
        if status(lang, page) != "unjudged":
            return
        if not JOIN_JUDGE_ON or engine.account_paused():
            return
        d = load(lang)
        cat = catalog(page)
        src = "\n".join("%d. %s" % (i + 1, t) for i, t in enumerate(cat))
        out = "\n".join("%d. %s" % (i + 1, d[t]) for i, t in enumerate(cat))
        score, notes = engine.judge_html_with_notes(src, out, lang)
        if score is None:
            print("[join_i18n] %s: judge could not be reached; will try at the next start" % lang)
            return
        st = _state()
        st[lang] = {"score": round(score, 2), "cat": catalog_hash(page), "file": _file_hash(lang),
                    "notes": notes[:8], "t": time.time()}
        _save_state(st)
        print("[join_i18n] %s: sign-up page scored %.2f (%s)" % (
            lang, score, "shown" if score >= THRESHOLD else "kept in English"))
    finally:
        with _LOCK:
            _RUNNING.discard(lang)


def judge_all_soon(langs, page, engine):
    """At start-up, check every language that has not been checked yet, one at a
    time, in the background. Each language is checked once, ever."""
    if not os.environ.get("ANTHROPIC_API_KEY", "").strip():
        return

    def _work():
        time.sleep(40)
        for lg in langs:
            try:
                judge(lg, page, engine)
            except Exception as e:
                print("[join_i18n] %s: %s" % (lg, str(e)[:100]))
    threading.Thread(target=_work, daemon=True).start()


def _swap_html(page, d):
    a, b = _body(page)
    body = page[a:b]

    def text(m):
        raw = m.group(1)
        t = _norm(raw)
        if t in d:
            lead = raw[:len(raw) - len(raw.lstrip())]
            tail = raw[len(raw.rstrip()):]
            return ">" + lead + d[t] + tail + "<"
        return m.group(0)

    def attr(m):
        t = _norm(m.group(2))
        if t in d:
            return ' %s="%s"' % (m.group(1), d[t].replace('"', "&quot;"))
        return m.group(0)

    # comments are kept as they are
    parts = re.split(r"(<!--.*?-->)", body, flags=re.S)
    for i, ptxt in enumerate(parts):
        if ptxt.startswith("<!--"):
            continue
        ptxt = re.sub(r">([^<]+)<", text, ptxt)
        ptxt = re.sub(r'\s(%s)="([^"]*)"' % "|".join(_ATTRS), attr, ptxt)
        parts[i] = ptxt
    return page[:a] + "".join(parts) + page[b:]


def render(page, lang, engine=None):
    """The page in `lang` when that language passed the check, else English.
    Returns (html, shown_lang)."""
    if lang and lang != "en":
        st = status(lang, page)
        if st == "unjudged" and engine is not None:
            threading.Thread(target=judge, args=(lang, page, engine), daemon=True).start()
        if st == "pass":
            d = load(lang)
            out = _swap_html(page, d)
            jt = {t: d[t] for t in script_strings(page) if t in d}
            js = "<script>window.JT=%s;</script>" % json.dumps(jt, ensure_ascii=False).replace("</", "<\\/")
            return out.replace("@@JT@@", js).replace("@@HTMLLANG@@", lang), lang
    return page.replace("@@JT@@", "").replace("@@HTMLLANG@@", "en"), "en"
