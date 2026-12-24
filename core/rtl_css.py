"""Right to left for Arabic and Farsi (Dec 24, 2026).

A page in Arabic or Farsi reads from the right, so spacing, borders, corner
rounding and the corner buttons all turn around. Rather than change the
styles every other language uses, this file reads a page's own style rules
and writes the turned-around copy of only the parts that point left or
right, each one starting with html[dir="rtl"]. That copy does nothing at all
on a page that reads left to right, so the 14 languages the site already has
look exactly as before.

Left alone on purpose: the photo reel, the moon, the breathing light, the
moving motes and other pictures that are not about reading direction
(DECOR below), and anything centered on the screen.
"""
import re

PREFIX = 'html[dir="rtl"]'

# Pictures and motion that stay exactly where they are in every language.
DECOR = (
    ".bar", ".gate-photo", ".gate-presence", ".gate-greeting::before", "#il-presence", ".il-bloom",
    "#gate-motes", ".gate-motes", ".mote", "#calm-photo", ".gate-stage", ".gate-grade", ".gate-scrim",
    ".gate-vignette", ".gate-veil", ".glow", ".il-hero", "#il-anchor-w", "@keyframes", ".zn-",
    "#zn-", ".il-moon", ".moon", ".reel", ".il-reel", "#gate-photo", ".breath", ".il-breath",
)

_SIDES = ("top", "right", "bottom", "left")


def _split_rules(css):
    """Yield (prelude, body) for each rule; @media/@supports blocks are walked
    into and returned as ('@media ...', [inner rules])."""
    i, n = 0, len(css)
    out = []
    while i < n:
        j = css.find("{", i)
        if j < 0:
            break
        prelude = css[i:j].strip()
        depth, k = 1, j + 1
        while k < n and depth:
            ch = css[k]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            k += 1
        body = css[j + 1:k - 1]
        if prelude.startswith("@media") or prelude.startswith("@supports"):
            out.append((prelude, _split_rules(body)))
        else:
            out.append((prelude, body))
        i = k
    return out


def _decls(body):
    out = []
    for part in re.split(r";(?![^(]*\))", body):
        if ":" not in part:
            continue
        p, v = part.split(":", 1)
        p = p.strip().lower()
        v = v.strip()
        if p and v:
            out.append((p, v))
    return out


def _box(v):
    """1-4 value shorthand -> [top, right, bottom, left] (None if not simple)."""
    imp = ""
    if v.endswith("!important"):
        imp = " !important"
        v = v[:-10].strip()
    vals = re.findall(r"[^\s(]+(?:\([^)]*\))?", v)
    if not vals or len(vals) > 4 or "/" in v:
        return None, imp
    if len(vals) == 1:
        vals = vals * 4
    elif len(vals) == 2:
        vals = [vals[0], vals[1], vals[0], vals[1]]
    elif len(vals) == 3:
        vals = [vals[0], vals[1], vals[2], vals[1]]
    return vals, imp


def _flip_value(v):
    return re.sub(r"\b(left|right)\b", lambda m: "right" if m.group(1) == "left" else "left", v)


def _is_decor(sel):
    return any(d in sel for d in DECOR)


def _prefix(sel):
    out = []
    for s in sel.split(","):
        s = s.strip()
        if not s:
            continue
        if s.startswith(":root"):
            out.append(PREFIX + s[5:])
        elif re.match(r"html\b", s):
            out.append('html[dir="rtl"]' + s[4:])
        elif s.startswith("body") or s.startswith("*") or s[0] in ".#[:" or s[0].isalpha():
            out.append(PREFIX + " " + s)
        else:
            out.append(PREFIX + " " + s)
    return ", ".join(out)


def flip_rule(sel, body):
    """The turned-around declarations of one rule, or [] when nothing points
    left or right."""
    d = _decls(body)
    if not d:
        return []
    decor = _is_decor(sel)
    side = {"margin": {}, "padding": {}, "border": {}, "pos": {}}
    radius = {}
    flips = []
    centered = any(p in ("left", "right") and v.replace("!important", "").strip() == "50%" for p, v in d)
    for p, v in d:
        if p in ("margin", "padding"):
            vals, imp = _box(v)
            if vals:
                side[p].update({"top": vals[0] + imp, "right": vals[1] + imp, "bottom": vals[2] + imp, "left": vals[3] + imp})
        elif p in ("margin-left", "margin-right", "padding-left", "padding-right"):
            a, s = p.split("-")
            side[a][s] = v
        elif p == "border":
            for s in ("right", "left"):
                side["border"][s] = v
        elif p in ("border-left", "border-right"):
            side["border"][p.split("-")[1]] = v
        elif re.fullmatch(r"border-(left|right)-(color|width|style)", p):
            flips.append((_flip_value(p), v, p))
        elif p == "border-radius":
            vals, imp = _box(v)
            if vals:
                radius = {"tl": vals[0] + imp, "tr": vals[1] + imp, "br": vals[2] + imp, "bl": vals[3] + imp}
        elif re.fullmatch(r"border-(top|bottom)-(left|right)-radius", p):
            flips.append((_flip_value(p), v, p))
        elif p in ("left", "right") and not decor and not centered:
            side["pos"][p] = v
        elif p in ("float", "clear") and re.search(r"\b(left|right)\b", v):
            flips.append((p, _flip_value(v), None))
        elif p == "text-align" and re.search(r"\b(left|right)\b", v):
            flips.append((p, _flip_value(v), None))
    out = []
    zero = {"margin": "0", "padding": "0", "border": "none", "pos": "auto"}
    for grp, vals in side.items():
        l, r = vals.get("left"), vals.get("right")
        if l is None and r is None or l == r:
            continue
        name = (lambda s: s) if grp == "pos" else (lambda s, g=grp: "%s-%s" % (g, s))
        z = zero[grp]
        imp_l = " !important" if (l or "").endswith("!important") else ""
        imp_r = " !important" if (r or "").endswith("!important") else ""
        new_l = r if r is not None else z + imp_l
        new_r = l if l is not None else z + imp_r
        if new_l == (l if l is not None else z + imp_l) and new_r == (r if r is not None else z + imp_r):
            continue   # already the same on both sides
        out.append("%s:%s" % (name("left"), new_l))
        out.append("%s:%s" % (name("right"), new_r))
    if radius and (radius["tl"] != radius["tr"] or radius["bl"] != radius["br"]):
        out.append("border-radius:%s %s %s %s" % (radius["tr"].replace(" !important", ""), radius["tl"].replace(" !important", ""),
                                                  radius["bl"].replace(" !important", ""), radius["br"]))
    for p, v, orig in flips:
        out.append("%s:%s" % (p, v))
        if orig and orig != p:
            # the side it moved away from goes back to plain
            if "radius" in orig:
                out.append("%s:0" % orig)
    return out


def rtl_css(css):
    """The turned-around copy of a style sheet (only what points left/right)."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    lines = []
    count = 0

    def walk(rules, indent=""):
        nonlocal count
        res = []
        for prelude, body in rules:
            if isinstance(body, list):
                inner = walk(body, indent + "  ")
                if inner:
                    res.append("%s%s {\n%s\n%s}" % (indent, prelude, "\n".join(inner), indent))
                continue
            if prelude.startswith("@"):
                continue
            decls = flip_rule(prelude, body)
            if decls:
                count += len(decls)
                res.append("%s%s { %s; }" % (indent, _prefix(prelude), "; ".join(decls)))
        return res
    lines = walk(_split_rules(css))
    return "\n".join(lines), count


def rtl_for_page(html):
    """Read every <style> block of a page and return the turned-around copy."""
    css = "\n".join(re.findall(r"<style\b[^>]*>(.*?)</style>", html, flags=re.S | re.I))
    return rtl_css(css)


# Corner pieces and spacing written straight onto page parts (not in a style
# block). These rules only apply when the page reads right to left.
MANUAL = """
html[dir="rtl"] #lang-pill-wrap { left:auto !important; right:12px !important; }
html[dir="rtl"] #lang-menu { left:auto !important; right:0 !important; }
html[dir="rtl"] #preview-hide { right:auto !important; left:-6px !important; }
html[dir="rtl"] #heart-chip { left:auto !important; right:22px !important; }
html[dir="rtl"] #il-anchor-pill { left:auto !important; right:22px !important; }
html[dir="rtl"] [style*="margin-right:6px"] { margin-right:0 !important; margin-left:6px !important; }
html[dir="rtl"] [style*="margin-right:8px"] { margin-right:0 !important; margin-left:8px !important; }
html[dir="rtl"] [style*="margin-left:8px"] { margin-left:0 !important; margin-right:8px !important; }
html[dir="rtl"] [style*="margin-left:10px"] { margin-left:0 !important; margin-right:10px !important; }
html[dir="rtl"] [style*="padding-left:20px"] { padding-left:0 !important; padding-right:20px !important; }
html[dir="rtl"] [style*="border-left:4px"] { border-left-width:1px !important; border-right-width:4px !important; }
html[dir="rtl"] a[href^="tel:"], html[dir="rtl"] a[href^="sms:"] { unicode-bidi:isolate; }
html[dir="rtl"] bdi[dir="ltr"], html[dir="rtl"] .il-ltr { direction:ltr; unicode-bidi:isolate; }
html[dir="rtl"] input[type="tel"], html[dir="rtl"] input[type="email"], html[dir="rtl"] input[type="url"] { direction:ltr; text-align:end; }
"""

# Arrows are not turned around by the browser (quote marks such as « » and
# brackets are, by themselves), so they are swapped here.
_ARROWS = {"\u2190": "\u2192", "\u2192": "\u2190", "&larr;": "&rarr;", "&rarr;": "&larr;",
           "&#8592;": "&#8594;", "&#8594;": "&#8592;", "\u21d0": "\u21d2", "\u21d2": "\u21d0",
           "&lArr;": "&rArr;", "&rArr;": "&lArr;"}
_ARROW_RX = re.compile("|".join(re.escape(k) for k in sorted(_ARROWS, key=len, reverse=True)))


def mirror_arrows_text(s):
    """Back and next arrows point the other way when the page reads right to
    left."""
    return _ARROW_RX.sub(lambda m: _ARROWS[m.group(0)], s)


def mirror_arrows_html(html):
    """The whole page, words and the words its scripts write."""
    return mirror_arrows_text(html)
