"""
Plugging the early warning indicator into the InnerLight site.

The main site file adds two lines (like the Test Lab and Voices room do):

    from ahp_early_warning.plug import register_early_warning
    register_early_warning(app, globals())

This adds, for the founder only:
  /admin/early-warning           the warning page (boxed, tap to open)
  /api/admin/early-warning       the same, as data
  /api/admin/early-warning/check run a check now (POST)

and it turns on the automatic, undoable steps for the current level:
  * the shield's limits on sign-up, feedback, provider feedback and facility
    search are tightened (never crisis help);
  * at Raised and Severe, attacker addresses from ThreatFox are turned away
    from the founder pages and sign-up/feedback forms only. Crisis help is
    never refused to anyone, because attackers often share an address with
    ordinary people (phone networks, public Wi-Fi);
  * at Severe, temporary admin links pause and the founder signs in again
    after 2 hours;
  * once, when the level first reaches Severe, a Pushover notice goes to the
    founder's phone (only if Pushover is already set up).

Turn the whole thing off with the setting EW_OFF=1.
"""

from __future__ import annotations

import html
import json
import os
import threading
import time
import urllib.parse
import urllib.request

from . import check as _check, current as _current, sources

# Paths where a listed attacker address is turned away at Raised and Severe.
# Everything else (crisis chat, check-in, connecting to a person, voice,
# music, saved memories, the public pages) stays open to every address.
GUARDED_PREFIXES = ("/admin", "/api/admin", "/api/join", "/api/feedback", "/api/keys",
                    "/api/v1/keys", "/api/partner", "/api/provider", "/api/audit", "/api/sim")


def _pushover(text: str) -> None:
    tok, user = os.environ.get("PUSHOVER_APP_TOKEN"), os.environ.get("PUSHOVER_USER_KEY")
    if not (tok and user):
        raise RuntimeError("Pushover is not set up")
    base = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
    data = {"token": tok, "user": user, "title": "InnerLight early warning",
            "message": text, "priority": "1"}
    if base.startswith("https://"):
        data["url"] = base + "/admin/early-warning"
    req = urllib.request.Request("https://api.pushover.net/1/messages.json",
                                 data=urllib.parse.urlencode(data).encode(), method="POST")
    with urllib.request.urlopen(req, timeout=15) as r:
        r.read(4096)


def register_early_warning(app, G):
    from flask import jsonify, redirect, request, session

    if os.environ.get("EW_OFF") == "1":
        return
    data_dir = G.get("_DATA_DIR", "/tmp")
    core_dir = os.path.dirname(os.path.abspath(G.get("__file__", __file__)))
    req_path = os.environ.get("EW_REQUIREMENTS") or os.path.join(os.path.dirname(core_dir), "requirements.txt")
    is_founder = G.get("_has_admin_access") or (lambda: bool(session.get("founder_ok")))
    client_ip = G.get("_client_ip") or (lambda: request.remote_addr or "?")
    RUN = threading.Lock()
    CUR = {"v": _current(data_dir), "at": 0.0}

    def cur():
        # Never lets a problem here reach a visitor: on any error the last
        # reading (or Calm) is used and the site carries on as normal.
        try:
            if time.time() - CUR["at"] > 30:
                CUR["v"] = _current(data_dir)
                CUR["at"] = time.time()
        except Exception:  # noqa: BLE001
            CUR["at"] = time.time()
        return CUR["v"]

    def run_check():
        if not RUN.acquire(blocking=False):
            return None
        try:
            r = _check(data_dir, req_path,
                       on_severe=lambda res: _pushover("Warning level is now Severe. "
                                                       "Open the early warning page for the steps."))
            CUR["v"] = _current(data_dir); CUR["at"] = time.time()
            return r
        finally:
            RUN.release()

    # ---- automatic step 1: tighter limits on non-crisis forms ------------
    from .posture import TIGHTEN_SCOPES
    orig_rate_ok = G.get("_rate_ok")
    if callable(orig_rate_ok):
        def _rate_ok(scope, limit, window_sec):
            try:
                f = float(cur()["posture"]["limit_factor"])
            except Exception:  # noqa: BLE001
                f = 1.0
            if scope in TIGHTEN_SCOPES and f < 1:
                limit = max(1, int(limit * f))
            return orig_rate_ok(scope, limit, window_sec)
        _rate_ok.__wrapped__ = orig_rate_ok
        G["_rate_ok"] = _rate_ok

    # ---- automatic steps 2 and 3: attacker addresses, sign-in length ------
    @app.before_request
    def _ew_guard():
        # Fail open: an error in this guard must never block a person in crisis.
        try:
            return _ew_guard_inner()
        except Exception:  # noqa: BLE001
            return None

    def _ew_guard_inner():
        c = cur()
        p = c["posture"]
        path = request.path or "/"
        if p["block_attacker_addresses"] and c["ioc_ips"] and path.startswith(GUARDED_PREFIXES):
            if client_ip() in set(c["ioc_ips"]):
                return jsonify({"status": "refused",
                                "message": "This address is on a current attack list. If you need "
                                           "help now, call or text 988."}), 403
        if path.startswith("/admin") or path.startswith("/api/admin"):
            if p["pause_temporary_admins"] and session.get("team_scope") == "admin" \
                    and not session.get("founder_ok"):
                return jsonify({"status": "paused",
                                "message": "Temporary admin access is paused during a Severe warning."}), 403
            hrs = p["founder_session_hours"]
            if session.get("founder_ok"):
                first = session.get("ew_signed_at")
                if not first:
                    session["ew_signed_at"] = time.time()
                elif hrs and time.time() - float(first) > hrs * 3600:
                    session.pop("founder_ok", None)
                    session.pop("ew_signed_at", None)
                    return redirect("/admin")

    # ---- the founder page and data ---------------------------------------
    @app.route("/api/admin/early-warning")
    def ew_data():
        if not is_founder():
            return jsonify({"error": "auth"}), 403
        from . import store
        st, status = store.load(data_dir)
        return jsonify({"current": cur(), "last": st.get("last", {}), "saved_file": status,
                        "history": st.get("history", [])[-30:], "sources": sources.CATALOG})

    @app.route("/api/admin/early-warning/check", methods=["POST"])
    def ew_check_now():
        if not is_founder():
            return jsonify({"error": "auth"}), 403
        r = run_check()
        if r is None:
            return jsonify({"status": "a check is already running"}), 409
        return jsonify({"status": "done", "level": r["level"], "name": r["name"]})

    @app.route("/admin/early-warning")
    def ew_page():
        if not is_founder():
            return redirect("/admin")
        from . import store
        st, status = store.load(data_dir)
        return page_html(st.get("last", {}), cur(), status)

    # ---- background checking ----------------------------------------------
    def loop():
        time.sleep(60)
        while True:
            try:
                run_check()
            except Exception as exc:  # noqa: BLE001
                print("[early-warning] check failed:", str(exc)[:160])
            time.sleep(max(5, int(cur()["posture"]["check_every_min"])) * 60)

    threading.Thread(target=loop, name="ahp-early-warning", daemon=True).start()
    G["_early_warning_current"] = cur
    print("[early-warning] loaded; level", cur()["level"])


COLORS = {1: "#18b88a", 2: "#2f8cf5", 3: "#f59f1a", 4: "#ef3b5d"}


def page_html(last: dict, cur: dict, saved: str) -> str:
    e = html.escape
    lvl = int(cur.get("level", 1))
    col = COLORS[lvl]
    acts = "".join(
        f"<li><b>{e(a.get('outcome',''))}:</b> {e(a.get('step',''))}"
        f"<div class=why>{e(a.get('why',''))}</div></li>" for a in last.get("actions", [])
    ) or "<li>Nothing for you to do right now.</li>"
    auto = "".join(f"<li>{e(x)}</li>" for x in last.get("automatic", []))
    why = "".join(f"<li>{e(x)}</li>" for x in last.get("reasons", [])) or "<li>Nothing tied to InnerLight stands out.</li>"
    src = "".join(f"<li><b>{e(s['who'])}</b>: {e(s['what'])}. {e(s['cost'])}.</li>" for s in sources.CATALOG)
    note = "" if saved in ("ok", "empty") else "<p class=warn>The saved warning file did not pass its seal check.</p>"
    return f"""<!doctype html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width, initial-scale=1"><title>Early warning</title>
<style>body{{margin:0;font-family:'Segoe UI',system-ui,sans-serif;background:#0b1430;color:#eef3ff}}
.w{{max-width:760px;margin:0 auto;padding:18px 14px 60px}}a{{color:#7fd3ff}}
.lvl{{border-radius:18px;padding:18px;background:{col};color:#fff;margin:10px 0 16px}}
.lvl h1{{margin:0;font-size:26px}}details{{background:#14204a;border:1px solid #2c3d7a;border-radius:14px;margin:10px 0;padding:12px 14px}}
summary{{font-weight:600;cursor:pointer;font-size:16px}}li{{margin:8px 0;line-height:1.4}}.why{{color:#a9b8e8;font-size:13px}}
.warn{{background:#ef3b5d;padding:10px;border-radius:10px}}button{{background:#7b5cff;color:#fff;border:0;border-radius:999px;padding:10px 18px;font-size:15px}}</style></head>
<body><div class=w><a href="/admin">Back to the founder page</a>
<div class=lvl><div>AHP early warning</div><h1>Level {lvl}: {e(cur.get('name',''))}</h1>
<div>Last check: {e(str(last.get('checked_at',''))[:16].replace('T',' '))} UTC</div></div>{note}
<details open><summary>What to do</summary><ul>{acts}</ul></details>
<details><summary>Why the level is where it is</summary><ul>{why}</ul></details>
<details><summary>What tightened on its own</summary><ul>{auto}</ul></details>
<details><summary>Where the information comes from</summary><ul>{src}</ul>
<div class=why>Breach data from <a href="https://haveibeenpwned.com/">Have I Been Pwned</a>.</div></details>
<button onclick="fetch('/api/admin/early-warning/check',{{method:'POST'}}).then(()=>location.reload())">Check now</button>
</div></body></html>"""
