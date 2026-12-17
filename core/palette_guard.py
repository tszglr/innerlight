"""Palette guard: no brown on InnerLight's public pages.

Toshay's rule (Dec 12, 2026, his words): "brown is no longer a color that is
selected any version of brown is no longer a color. It must be brighter colors
more engaging, more popping more vibrant".

Every brown, tan, rust and burnt-orange is mapped to the site's own palette:
the "Still Water" sea-greens and violet by day, and colors that also read on
the "Lantern at Night" panels. The bright lantern amber of the evening look
is a gold, not a brown, so it stays. His photos are image files and are
never touched; only colors written in the page code change.

The same map runs two ways:
  * once over the page code itself, so the source holds no brown; and
  * on every public page as it is sent, which catches colors inside page
    text that is stored with its translations (changing that text would make
    translated pages fall back to English while translations are paused).
"""
import colorsys
import re

_HEX = re.compile(r'(?<![&\w])#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b')
_RGB = re.compile(r'\b(rgba?)\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})(\s*[,)])')

# Exact choices for a few colors with a clear job.
_EXACT = {
    "7a4b21": "5B3CC4",   # day link/accent color -> violet
    "e9dcc4": "CFE6DE",   # day main button (sand) -> pale sea-glass
    "1a1405": "0F1626",   # text on the evening lantern button -> night ink
    "1a0b08": "0F1626",   # text on the evening help button -> night ink
}


def is_brown(r, g, b):
    h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    h *= 360
    # beige and tan paper tints (the pale end of brown)
    if 20 <= h <= 45 and ((0.88 <= l <= 0.96 and 0.15 <= s < 0.65) or (0.96 < l <= 0.975 and 0.2 <= s < 0.45)):
        return True
    if s < 0.10 or l > 0.90 or l < 0.045:
        return False
    if not (8 <= h <= 50):
        return False
    # the bright lantern amber and other clear golds stay
    if h >= 33 and s >= 0.75 and l >= 0.50:
        return False
    return True


def _pick(r, g, b, dark_is_night=False):
    h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    if l < 0.20:
        return (15, 22, 38) if dark_is_night else (20, 35, 31)
    if l < 0.32:
        return (29, 74, 68)            # deep sea-green  #1D4A44
    if l < 0.52:
        if s >= 0.50:
            return (108, 75, 216)      # orange-browns -> violet #6C4BD8
        return (31, 95, 87)            # #1F5F57 sea-green
    if l < 0.62:
        return (78, 127, 119)          # #4E7F77
    if l < 0.74:
        return (127, 203, 187)         # #7FCBBB mint
    if l < 0.86:
        return (207, 224, 217)         # #CFE0D9
    if l < 0.935:
        return (234, 242, 238)         # #EAF2EE pale sea-glass
    return (241, 246, 243)             # #F1F6F3 near-white with a green breath


def _hex_sub(m):
    x = m.group(1)
    full = "".join(c * 2 for c in x) if len(x) == 3 else x
    r, g, b = int(full[0:2], 16), int(full[2:4], 16), int(full[4:6], 16)
    if full.lower() in _EXACT:
        out = _EXACT[full.lower()]
        return "#" + (out.lower() if x.islower() else out)
    if not is_brown(r, g, b):
        return m.group(0)
    nr, ng, nb = _pick(r, g, b)
    out = "%02x%02x%02x" % (nr, ng, nb)
    return "#" + (out if not x.isupper() else out.upper())


def _rgb_sub(m):
    fn, r, g, b, tail = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4)), m.group(5)
    if max(r, g, b) > 255 or not is_brown(r, g, b):
        return m.group(0)
    nr, ng, nb = _pick(r, g, b, dark_is_night=True)
    return "%s(%d,%d,%d%s" % (fn, nr, ng, nb, tail)


def recolor(text):
    """Return text with every brown color swapped for a palette color."""
    if not text:
        return text
    return _RGB.sub(_rgb_sub, _HEX.sub(_hex_sub, text))


def has_brown(text):
    for m in _HEX.finditer(text or ""):
        x = m.group(1)
        full = "".join(c * 2 for c in x) if len(x) == 3 else x
        if full.lower() in _EXACT or is_brown(int(full[0:2], 16), int(full[2:4], 16), int(full[4:6], 16)):
            return True
    for m in _RGB.finditer(text or ""):
        r, g, b = int(m.group(2)), int(m.group(3)), int(m.group(4))
        if max(r, g, b) <= 255 and is_brown(r, g, b):
            return True
    return False


# Rooms that are not public pages, or that other work looks after.
_SKIP_EXACT = {"/console", "/zenisys"}
_SKIP_PREFIX = ("/admin", "/watch", "/api/", "/zenisys/", "/scenes/", "/audio/",
                "/vendor/", "/static/", "/af.js")


def register_palette_guard(app, G=None):
    from flask import request

    @app.after_request
    def _palette_guard(resp):
        try:
            p = request.path or "/"
            if p in _SKIP_EXACT or p.startswith(_SKIP_PREFIX):
                return resp
            if resp.status_code != 200 or resp.direct_passthrough or resp.is_streamed:
                return resp
            if (resp.mimetype or "") not in ("text/html", "application/manifest+json", "application/json"):
                return resp
            if resp.mimetype == "application/json" and p != "/manifest.json":
                return resp
            body = resp.get_data(as_text=True)
            if len(body) > 3_000_000 or not has_brown(body):
                return resp
            resp.set_data(recolor(body))
        except Exception as e:  # never let a color stop a page
            print("[palette-guard] skipped:", str(e)[:160])
        return resp
    return app
