"""CONNECT DIRECT (Dec 24 2026): the direct, sealed path from a person who asks
for a live human to the on-call professional who answers.

Why this was built (a rebuild of the connect path, not a patch)
---------------------------------------------------------------
Before this file, a request for a person:
  * kept the visitor's words in the connect log as plain text,
  * opened a PUBLIC video room (anyone with the address could walk in), with a
    free public-room service as the fallback, and the same address was handed
    to the visitor and to the responder,
  * paged only the founder; on-call providers were never told anyone was
    waiting, and never saw the summary the person chose to share,
  * counted "in the room" as "two people are in the room", whoever they were.

What it does now
----------------
1. SEALED WORDS. The words a person chooses to send (their own words, what
   they clarified, what they added) are sealed with AHP (the Axiom Harmony
   Protocol, InnerLight's own encryption) before anything is written to disk.
   They are opened only when shown to the person who answers: the founder on
   the briefing page, or the provider who accepted that one visit. If the AHP
   data secret is not set, the words are NOT stored at all (only the kind of
   help, the time and the room), because plain text on disk is never allowed.
   Every record is deleted after 30 days.
2. PRIVATE ROOMS, ONE PASS PER PERSON. Rooms are private, expire after 3 hours
   and hold at most 3 people. Each person (visitor, InnerLight responder,
   provider) gets their own one-time pass (a meeting token) with their own
   random user id, so no two people ever share a link. Passes are made when
   needed and kept only in memory, never on disk. There is no public-room
   fallback: if the video service cannot make a room, the request still rings
   everyone, and the person is told plainly that their room is being made.
3. A DIRECT PATH TO ON-CALL PROVIDERS. Every vetted provider who is on call in
   the role the person chose sees the request in their portal, and those who
   added a Pushover key get a phone alert at once. The alert carries no
   visitor words: only the kind of help, the matching word and a link to the
   accept page, which needs the provider's own sign-in. The first provider who
   accepts gets the visit; everyone else sees "already answered, thank you".
   The founder is alerted exactly as before, at the same moment, as backup.
4. "IN THE ROOM" IS PROOF, NOT A COUNT. The room counts as joined only when
   the user id of the responder or provider who answered is present.
5. RATINGS ONLY FROM A REAL VISIT. A rating needs the visitor's own visit pass,
   from a visit where both the visitor and that provider were in the room, and
   is accepted once per visit.

Every outside call goes through HTTP["fn"] (video service) or the founder
alert's own HTTP hook (Pushover), so tests replace them and never touch a real
service.

Keys this reads (set by the founder in the hosting dashboard, never in code):
  AHP_DATA_SECRET (and AHP_PEPPER, used automatically by AHP when present)
  DAILY_API_KEY, PUSHOVER_APP_TOKEN, PUBLIC_BASE_URL
"""

import hashlib
import hmac
import json
import os
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

RETENTION_S = 30 * 24 * 60 * 60      # every record is deleted after 30 days
ROOM_LIFE_REAL_S = 3 * 60 * 60       # a real room lasts 3 hours, then everyone is ejected
ROOM_LIFE_TEST_S = 2 * 60 * 60
MAX_PEOPLE = 3                       # visitor, responder, provider
ACCEPT_WINDOW_S = ROOM_LIFE_REAL_S   # a provider can accept while the room can still exist
VISIT_VIEW_S = 12 * 60 * 60          # the accepting provider can reread the summary this long
ROOM_RETRY_S = 20                    # try again to make a missing room at most this often
PRESENCE_EVERY_S = 8                 # ask the video service who is in the room at most this often
PRUNE_EVERY_S = 6 * 60 * 60
LOG_KEEP = 300                       # newest records kept (and never older than 30 days)
SEAL_SCOPE = "connect-handoff-v1"
PUSH_SCOPE = "provider-pushover-v1"

LABEL_VISITOR = "Guest"
LABEL_RESPONDER = "InnerLight responder"


def _env(k):
    return os.environ.get(k, "").strip()


def can_seal():
    """Words may be stored only when AHP's own data secret is set."""
    return bool(_env("AHP_DATA_SECRET"))


def pass_hash(p):
    return hashlib.sha256(("visit-pass::" + str(p or "")).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------- video HTTP
def _real_http(method, path, body=None, timeout=8):
    url = "https://api.daily.co/v1" + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Authorization": "Bearer " + _env("DAILY_API_KEY"),
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8") or "{}")
        except Exception:
            return e.code, {}
    except Exception as e:
        return 0, {"error": str(e)[:160]}


HTTP = {"fn": _real_http}


def _daily(method, path, body=None):
    return HTTP["fn"](method, path, body)


def video_on():
    return bool(_env("DAILY_API_KEY"))


def make_room(name, life_s):
    """A PRIVATE room: only someone holding a pass for it can enter."""
    if not video_on():
        return None
    exp = int(time.time()) + int(life_s)
    code, info = _daily("POST", "/rooms", {
        "name": name,
        "privacy": "private",
        "properties": {
            "exp": exp,
            "eject_at_room_exp": True,
            "max_participants": MAX_PEOPLE,
            "enable_prejoin_ui": False,
            "enable_knocking": False,
            "start_video_off": False,
            "start_audio_off": False,
        }})
    if code == 200 and info.get("url"):
        return {"url": str(info["url"]), "name": str(info.get("name") or name), "exp": exp}
    print("[connect-direct] the video service did not make a room (http %s)" % code, flush=True)
    return None


def make_pass(room_name, uid, label, owner, exp):
    """One meeting token for one person. The name shown in the room is a role
    label only, never a visitor's name."""
    props = {"room_name": room_name, "exp": int(exp), "eject_at_token_exp": True,
             "user_name": label, "user_id": uid}
    if owner:
        props["is_owner"] = True
    code, info = _daily("POST", "/meeting-tokens", {"properties": props})
    if code == 200 and info.get("token"):
        return str(info["token"])
    print("[connect-direct] the video service did not make a pass (http %s)" % code, flush=True)
    return None


def present_ids(room_name):
    """The user ids the video service says are in the room right now, or None
    if it could not be asked."""
    code, info = _daily("GET", "/rooms/" + urllib.parse.quote(room_name) + "/presence")
    if code != 200:
        return None
    out = set()
    for p in info.get("data") or []:
        if isinstance(p, dict):
            u = p.get("userId") or p.get("user_id")
            if u:
                out.add(str(u))
    return out


# ---------------------------------------------------------------- the module
def register(app, G):
    from flask import jsonify, request, session, redirect, render_template_string, make_response

    import founder_alert as _fa

    FILE_KEY = "_CONNECT_FILE"
    LOCK = G["_CONNECT_LOCK"]
    PASSES = {}            # (rid, who) -> (link, exp)   memory only, never written
    PRESENCE_AT = {}       # rid -> last time the room was asked
    ROLE_LABEL = {r: l for _s, r, l in G["_PROVIDER_ROLES"]}
    ROLE_SIDE = {r: s for s, r, _l in G["_PROVIDER_ROLES"]}

    def _file():
        return G[FILE_KEY]

    # ------------------------------------------------------------ sealing
    def seal_text(text, scope=SEAL_SCOPE):
        if not text or not can_seal():
            return None
        return G["encrypt_payload"](scope, {"text": str(text)})

    def open_text(sealed, scope=SEAL_SCOPE):
        if isinstance(sealed, str):          # a sealed key kept as JSON text
            try:
                sealed = json.loads(sealed)
            except Exception:
                return None
        if not sealed or not can_seal():
            return None
        try:
            got = G["decrypt_payload"](scope, sealed)
            return (got or {}).get("text")
        except Exception as e:
            print("[connect-direct] a sealed record could not be opened:", str(e)[:100], flush=True)
            return None

    def seal_entry_words(entry, summary):
        """Put the visitor's words into the entry sealed, or not at all."""
        entry.pop("summary", None)
        if not summary:
            entry["summary_state"] = "none"
        elif can_seal():
            entry["summary_sealed"] = seal_text(summary)
            entry["summary_state"] = "sealed"
        else:
            entry["summary_state"] = "withheld"
            print("[connect-direct] WARNING: AHP_DATA_SECRET is not set, so the person's words "
                  "were NOT stored (kind of help, time and room only).", flush=True)
        return entry

    def entry_words(entry):
        """(text, note) for the authorized person who is answering."""
        st = entry.get("summary_state")
        if entry.get("summary_sealed"):
            t = open_text(entry["summary_sealed"])
            if t is not None:
                return t, ""
            return "", "The words were sealed, but they cannot be opened right now (the encryption key on the server is missing or changed)."
        if st == "withheld":
            return "", "The person's words were not kept, because InnerLight's encryption key is not set on the server. Ask them gently what they would like you to know."
        if entry.get("summary"):       # a record from before sealing (moved on start)
            return str(entry["summary"]), ""
        return "", "No summary was captured for this request."

    # ------------------------------------------------------------ storage
    def _load():
        try:
            with open(_file()) as f:
                d = json.load(f)
                return d if isinstance(d, list) else []
        except Exception:
            return []

    def _save(log):
        log = _fresh(log)[-LOG_KEEP:]
        tmp = _file() + ".tmp"
        try:
            with open(tmp, "w") as f:
                json.dump(log, f)
            os.replace(tmp, _file())
        except Exception as e:
            print("[connect-direct] save failed:", str(e)[:120], flush=True)

    def _entry_ts(c):
        try:
            return float(c.get("ts"))
        except Exception:
            pass
        try:
            return time.mktime(time.strptime(str(c.get("when", "")), "%Y-%m-%d %H:%M:%S"))
        except Exception:
            return 0.0

    def _fresh(log):
        cut = time.time() - RETENTION_S
        return [c for c in log if isinstance(c, dict) and _entry_ts(c) >= cut]

    def append_entry(entry):
        with LOCK:
            log = _load()
            log.append(entry)
            _save(log)

    def update_entry(rid, fn):
        """Atomic read-change-write of one record. fn returns any value."""
        with LOCK:
            log = _load()
            for c in log:
                if isinstance(c, dict) and c.get("id") == rid:
                    res = fn(c)
                    _save(log)
                    return res, json.loads(json.dumps(c))
            return None, None

    def find_entry(rid):
        for c in _load():
            if isinstance(c, dict) and c.get("id") == rid:
                return c
        try:
            return G["_test_lab_find_connect"](rid)
        except Exception:
            return None

    def find_by_pass(p):
        if not p:
            return None
        h = pass_hash(p)
        for c in _load():
            if isinstance(c, dict) and c.get("pass_hash") and hmac.compare_digest(c["pass_hash"], h):
                return c
        return None

    # ------------------------------------------------------------ 30-day deletion
    def prune():
        """Delete every connect record, founder alert record and provider
        session note older than 30 days. Also seal (or drop) any plain words
        a record from before this change still holds."""
        n = {"connect": 0, "alerts": 0, "notes": 0, "moved": 0}
        with LOCK:
            log = _load()
            keep = _fresh(log)
            n["connect"] = len(log) - len(keep)
            for c in keep:
                if c.get("summary"):
                    seal_entry_words(c, str(c.get("summary")))
                    n["moved"] += 1
                for k in ("guest_room", "responder_room"):
                    c.pop(k, None)
            if n["connect"] or n["moved"] or keep != log:
                _save(keep)
        try:
            n["alerts"] = G["_founder_alert_prune"]()
        except Exception as e:
            print("[connect-direct] alert prune:", str(e)[:100], flush=True)
        try:
            cut = (datetime.now(timezone.utc) - timedelta(seconds=RETENTION_S)).isoformat()
            with G["_ONCALL_LOCK"]:
                conn = G["_portal_db"]()
                try:
                    cur = conn.execute("UPDATE provider_sessions SET session_note=NULL "
                                       "WHERE seen_at < ? AND session_note IS NOT NULL", (cut,))
                    n["notes"] = cur.rowcount or 0
                    conn.commit()
                finally:
                    conn.close()
        except Exception as e:
            print("[connect-direct] note prune:", str(e)[:100], flush=True)
        return n

    def _prune_loop():
        while True:
            try:
                prune()
            except Exception as e:
                print("[connect-direct] prune loop:", str(e)[:100], flush=True)
            time.sleep(PRUNE_EVERY_S)

    # ------------------------------------------------------------ rooms and passes
    def new_visit(rid, room_name, kind, pro, role, summary, word, test=False, test_code=""):
        """Build (and for a real request, do not yet save) one visit record.
        Returns (entry, visit_pass, visitor_link)."""
        vpass = secrets.token_urlsafe(24)
        entry = {"id": rid, "ts": time.time(), "when": time.strftime("%Y-%m-%d %H:%M:%S"),
                 "kind": kind, "pro": pro or "unspecified", "role": role or "",
                 "side": "legal" if kind == "legal" else "clinical", "word": word,
                 "room": None, "room_name": room_name, "room_exp": 0,
                 "visitor_uid": "v-" + secrets.token_hex(8),
                 "responder_uid": "r-" + secrets.token_hex(8),
                 "pass_hash": pass_hash(vpass)}
        if test:
            entry["test"] = True
            entry["test_code"] = test_code
        seal_entry_words(entry, summary)
        rm = make_room(room_name, ROOM_LIFE_TEST_S if test else ROOM_LIFE_REAL_S)
        if rm:
            entry.update(room=rm["url"], room_name=rm["name"], room_exp=rm["exp"])
        else:
            entry["room_try_at"] = time.time()
        link = None
        if entry["room"]:
            link = _mint(entry, "visitor")
        return entry, vpass, link

    def ensure_room(rid):
        """Make the room now if it could not be made before (throttled)."""
        e = find_entry(rid)
        if not e or e.get("room") or e.get("test") or not video_on():
            return e
        if time.time() - float(e.get("room_try_at") or 0) < ROOM_RETRY_S:
            return e

        def mark(x):
            if x.get("room") or time.time() - float(x.get("room_try_at") or 0) < ROOM_RETRY_S:
                return False
            x["room_try_at"] = time.time()
            return True
        go, _ = update_entry(rid, mark)
        if not go:
            return find_entry(rid)
        rm = make_room(e["room_name"], ROOM_LIFE_REAL_S)
        if rm:
            def put(x):
                if not x.get("room"):
                    x.update(room=rm["url"], room_name=rm["name"], room_exp=rm["exp"])
            update_entry(rid, put)
        return find_entry(rid)

    def _mint(entry, who):
        """The one link for one person. Kept in memory only."""
        if not entry or not entry.get("room"):
            return None
        uid = entry.get(who + "_uid")
        if not uid:
            return None
        key = (entry["id"], who, uid)
        got = PASSES.get(key)
        if got and got[1] > time.time() + 60:
            return got[0]
        exp = int(entry.get("room_exp") or (time.time() + ROOM_LIFE_REAL_S))
        if who == "visitor":
            label, owner = LABEL_VISITOR, False
        elif who == "responder":
            label, owner = LABEL_RESPONDER, True
        else:
            label, owner = ROLE_LABEL.get(entry.get("role"), "Provider"), False
        tok = make_pass(entry["room_name"], uid, label, owner, exp)
        if not tok:
            return None
        link = entry["room"] + "?t=" + urllib.parse.quote(tok)
        PASSES[key] = (link, exp)
        if len(PASSES) > 3000:
            for k in list(PASSES.keys())[:1000]:
                PASSES.pop(k, None)
        return link

    def link_for(rid, who):
        e = ensure_room(rid) if who != "visitor" else find_entry(rid)
        return _mint(e, who)

    # ------------------------------------------------------------ presence (proof)
    def check_presence(rid, force=False):
        """Ask the room who is there, and record each person's own user id when
        seen. Returns the record (or None)."""
        e = find_entry(rid)
        if not e or not e.get("room") or not video_on():
            return e
        now = time.time()
        if not force and now - PRESENCE_AT.get(rid, 0) < PRESENCE_EVERY_S:
            return e
        PRESENCE_AT[rid] = now
        ids = present_ids(e["room_name"])
        if ids is None:
            return e

        def upd(x):
            for who in ("visitor", "responder", "provider"):
                u = x.get(who + "_uid")
                if u and u in ids and not x.get(who + "_seen_at"):
                    x[who + "_seen_at"] = now
            x["answerer_here"] = any(x.get(w + "_uid") in ids for w in ("responder", "provider")
                                     if x.get(w + "_uid"))
        if e.get("test"):
            return e
        _, e2 = update_entry(rid, upd)
        return e2 or e

    def answered_in_room(e):
        return bool(e and (e.get("responder_seen_at") or e.get("provider_seen_at")))

    def alert_extra(rid):
        """For the founder alert's Answer Bridge: did a provider accept, and is
        the person who answered really in the room (by their own user id)."""
        e = check_presence(rid)
        if not e:
            return {}
        return {"accepted": bool(e.get("accepted_by")), "accepted_role": e.get("role") if e.get("accepted_by") else "",
                "in_room": answered_in_room(e)}

    # ------------------------------------------------------------ providers
    def _eligible(role):
        """Vetted, real, on-call providers in this role: (pid, sealed key)."""
        if not role:
            return []
        with G["_ONCALL_LOCK"]:
            conn = G["_portal_db"]()
            try:
                rows = conn.execute(
                    "SELECT v.id pid, a.pushover_sealed ps FROM vetted_providers v "
                    "JOIN provider_accounts a ON a.provider_id = v.id "
                    "WHERE v.status='vetted' AND v.is_sample=0 AND a.online=1 AND v.role=?",
                    (role,)).fetchall()
            finally:
                conn.close()
        return [(int(r["pid"]), r["ps"]) for r in rows]

    def ring_providers(entry):
        """Record who may accept, then ring each one who has a Pushover key.
        No visitor words ever leave the site."""
        if entry.get("test"):
            return 0
        try:
            el = _eligible(entry.get("role"))
        except Exception as e:
            print("[connect-direct] provider lookup failed:", str(e)[:120], flush=True)
            el = []
        if not el:
            return 0
        pids = [p for p, _ in el]
        update_entry(entry["id"], lambda x: x.update(eligible=pids))
        keyed = [(p, s) for p, s in el if s]
        if keyed and _env("PUSHOVER_APP_TOKEN"):
            threading.Thread(target=_ring_now, args=(entry["id"], entry.get("role"), entry.get("kind"),
                                                     entry.get("word"), keyed), daemon=True).start()
        return len(pids)

    def _ring_now(rid, role, kind, word, keyed):
        label = ROLE_LABEL.get(role, "professional")
        base = _env("PUBLIC_BASE_URL").rstrip("/")
        link = (base + "/provider/accept/" + rid) if base else ("/provider/accept/" + rid)
        sent = failed = 0
        for pid, sealed in keyed:
            key = open_text(sealed, PUSH_SCOPE + ":" + str(pid))
            if not key:
                failed += 1
                continue
            form = {"token": _env("PUSHOVER_APP_TOKEN"), "user": key,
                    "title": "InnerLight: someone is waiting for a " + label.lower(),
                    "message": ("A real person asked for a " + label.lower() + " ("
                                + ("legal help" if kind == "legal" else "care") + ") and you are on call. "
                                "Their word is " + str(word or "").upper() + ". Open the link to accept. "
                                "The first person to accept meets them."),
                    "priority": "1", "url": link, "url_title": "Open to accept"}
            code, body = _fa._http("POST", "https://api.pushover.net/1/messages.json", form=form)
            if code == 200 and isinstance(body, dict) and body.get("status") == 1:
                sent += 1
            else:
                failed += 1
        update_entry(rid, lambda x: x.update(rang=sent, ring_failed=failed))
        print("[connect-direct] %s: %d on-call provider(s) alerted, %d could not be" % (rid[:6], sent, failed), flush=True)

    def accept(rid, prov):
        """First accept wins. Returns 'won', 'mine', 'taken', 'closed' or 'no'."""
        pid = int(prov["id"])
        name = ""
        try:
            with G["_ONCALL_LOCK"]:
                conn = G["_portal_db"]()
                try:
                    r = conn.execute("SELECT display_name FROM provider_accounts WHERE provider_id=?", (pid,)).fetchone()
                    name = (r["display_name"] or "") if r else ""
                finally:
                    conn.close()
        except Exception:
            name = ""

        def fn(x):
            if x.get("test"):
                return "no"
            if pid not in (x.get("eligible") or []):
                return "no"
            if x.get("accepted_by"):
                return "mine" if int(x["accepted_by"]) == pid else "taken"
            if time.time() - float(x.get("ts") or 0) > ACCEPT_WINDOW_S:
                return "closed"
            x["accepted_by"] = pid
            x["accepted_at"] = time.time()
            x["provider_uid"] = "p-" + secrets.token_hex(8)
            x["provider_name"] = name[:40]
            return "won"
        res, _ = update_entry(rid, fn)
        return res or "no"

    def claim_rating(vpass, provider_id=None):
        """A rating is accepted only with the visitor's own pass, from a visit
        where both the visitor and the accepting provider were really in the
        room, and only once. Returns (provider_id or None, reason)."""
        e = find_by_pass(vpass)
        if not e:
            return None, "no visit"
        e = check_presence(e["id"]) or e

        def fn(x):
            if not x.get("accepted_by"):
                return None, "no provider"
            if provider_id not in (None, "", 0) and int(provider_id) != int(x["accepted_by"]):
                return None, "not this provider"
            if not (x.get("provider_seen_at") and x.get("visitor_seen_at")):
                return None, "not connected"
            if x.get("rated"):
                return None, "already"
            x["rated"] = True
            return int(x["accepted_by"]), "ok"
        res, _ = update_entry(e["id"], fn)
        return res if res else (None, "no visit")

    # ------------------------------------------------------------ exports
    G.update({"_cd_new_visit": new_visit, "_cd_append": append_entry, "_cd_update": update_entry,
              "_cd_find": find_entry, "_cd_words": entry_words, "_cd_seal_words": seal_entry_words,
              "_cd_link": link_for, "_cd_ring": ring_providers, "_cd_prune": prune,
              "_cd_presence": check_presence, "_connect_alert_extra": alert_extra,
              "_cd_claim_rating": claim_rating, "_cd_accept": accept, "_cd_seal_text": seal_text,
              "_cd_open_text": open_text, "_cd_passes": PASSES})

    # ------------------------------------------------------------ visitor status
    @app.route("/api/connect/visit", methods=["POST"])
    def connect_visit():
        data = request.get_json(silent=True) or {}
        e = find_by_pass(str(data.get("pass", ""))[:80])
        if not e:
            return jsonify({"found": False}), 404
        if not e.get("room"):
            e = ensure_room(e["id"]) or e
        e = check_presence(e["id"]) or e
        link = _mint(e, "visitor") if e.get("room") else None
        acc = bool(e.get("accepted_by"))
        out = {"found": True, "accepted": acc, "role": e.get("role") if acc else "",
               "role_label": ROLE_LABEL.get(e.get("role"), "") if acc else "",
               "name": (e.get("provider_name") or "").split(" ")[0] if acc else "",
               "room_ready": bool(e.get("room")), "join": link,
               "in_room": answered_in_room(e),
               "connected": bool(acc and e.get("provider_seen_at") and e.get("visitor_seen_at")),
               "rated": bool(e.get("rated")), "video_on": video_on()}
        resp = jsonify(out)
        resp.headers["Cache-Control"] = "no-store"
        return resp

    # ------------------------------------------------------------ provider side
    def _page(title, body, status=200):
        html = ("<!doctype html><html lang='en'><head><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width, initial-scale=1'>"
                "<meta name='robots' content='noindex,nofollow'><title>" + title + "</title>"
                "<style>body{margin:0;font-family:Georgia,serif;color:#14231f;background:linear-gradient(160deg,#0f1a24,#16232f);min-height:100vh;}"
                ".wrap{max-width:640px;margin:0 auto;padding:30px 18px 60px;}"
                ".card{background:#fffdf8;border-radius:16px;padding:22px;margin:14px 0;box-shadow:0 8px 30px rgba(0,0,0,.25);}"
                "h1{color:#e8f0f8;font-size:21px;margin:0 0 6px;} h2{font-size:16px;color:#1d4e6f;margin:0 0 10px;}"
                ".why{white-space:pre-wrap;font-size:15.5px;line-height:1.65;}"
                ".btn{display:inline-block;background:#1d4e6f;color:#fff;border:0;border-radius:999px;padding:15px 30px;"
                "font-weight:700;font-size:16px;text-decoration:none;cursor:pointer;font-family:inherit;}"
                ".muted{color:#1f5f57;font-size:13.5px;} .word{font-size:22px;letter-spacing:1px;color:#1d4e6f;}"
                "</style></head><body><div class='wrap'>" + body + "</div></body></html>")
        r = make_response(html, status)
        r.headers["Cache-Control"] = "no-store"
        r.headers["Referrer-Policy"] = "no-referrer"
        return r

    def _esc(s):
        return (str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                .replace('"', "&quot;"))

    @app.route("/provider/accept/<rid>", methods=["GET", "POST"])
    def provider_accept(rid):
        rid = "".join(ch for ch in rid if ch.isalnum() or ch in "-_")[:20]
        prov = G["_portal_provider"]()
        if not prov:
            return _page("Sign in first", "<h1>Please sign in first</h1><div class='card'><p>Open your own InnerLight "
                         "provider link on this phone, then press the alert again. The person's words are shown "
                         "only after you sign in and accept.</p></div>", 403)
        e = find_entry(rid)
        if not e or e.get("test") or int(prov["id"]) not in (e.get("eligible") or []):
            return _page("Not found", "<h1>This request is not open to you</h1><div class='card'><p>It may have "
                         "ended, or it was for a different kind of help.</p><p><a class='btn' href='/provider'>Back to your portal</a></p></div>", 404)
        if e.get("accepted_by"):
            if int(e["accepted_by"]) == int(prov["id"]):
                return redirect("/provider/visit/" + rid)
            return _page("Already answered", "<h1>Already answered, thank you</h1><div class='card'><p>Another "
                         "professional accepted this person first, so they are cared for. Thank you for being on call.</p>"
                         "<p><a class='btn' href='/provider'>Back to your portal</a></p></div>")
        label = ROLE_LABEL.get(e.get("role"), "professional")
        if request.method == "GET":
            return _page("Someone is waiting", "<h1>Someone is waiting for a " + _esc(label.lower()) + "</h1>"
                         "<div class='card'><p>Their word is <b class='word'>" + _esc(str(e.get("word") or "").upper())
                         + "</b>. They see the same word, so you both know you found each other.</p>"
                         "<p class='muted'>When you accept, you will see the words they chose to share for this visit "
                         "only, and your own private link to the video room. The first person to accept meets them.</p>"
                         "<form method='post'><button class='btn' type='submit'>I accept. I am going to them now.</button></form></div>")
        res = accept(rid, prov)
        if res in ("won", "mine"):
            ensure_room(rid)
            return redirect("/provider/visit/" + rid)
        if res == "taken":
            return _page("Already answered", "<h1>Already answered, thank you</h1><div class='card'><p>Another "
                         "professional accepted this person first, so they are cared for. Thank you for being on call.</p>"
                         "<p><a class='btn' href='/provider'>Back to your portal</a></p></div>")
        return _page("Closed", "<h1>This request has closed</h1><div class='card'><p>Thank you for being on call.</p>"
                     "<p><a class='btn' href='/provider'>Back to your portal</a></p></div>", 410)

    @app.route("/provider/visit/<rid>")
    def provider_visit(rid):
        rid = "".join(ch for ch in rid if ch.isalnum() or ch in "-_")[:20]
        prov = G["_portal_provider"]()
        if not prov:
            return redirect("/join")
        e = find_entry(rid)
        if (not e or not e.get("accepted_by") or int(e["accepted_by"]) != int(prov["id"])
                or time.time() - float(e.get("accepted_at") or 0) > VISIT_VIEW_S):
            return _page("Not available", "<h1>This visit is not available</h1><div class='card'>"
                         "<p>A visit's summary is shown only to the professional who accepted it, for that visit only.</p>"
                         "<p><a class='btn' href='/provider'>Back to your portal</a></p></div>", 404)
        words, note = entry_words(e)
        link = link_for(rid, "provider")
        label = ROLE_LABEL.get(e.get("role"), "professional")
        join = ("<a class='btn' href='" + _esc(link) + "' target='_blank' rel='noopener'>Join the video room now</a>"
                "<p class='muted'>This link is yours alone. Please do not share it.</p>") if link else (
                "<p><b>The video room is still being made.</b> Refresh this page in a moment and your own link will be here.</p>")
        return _page("Your visit", "<h1>You accepted. They are waiting.</h1>"
                     "<div class='card'><h2>Wants: " + _esc(label) + " &middot; " + _esc(e.get("when")) + "</h2>"
                     "<p>Their word: <b class='word'>" + _esc(str(e.get("word") or "").upper()) + "</b></p>"
                     "<h2>In their words</h2><div class='why'>" + _esc(words) + "</div>"
                     + ("<p class='muted'>" + _esc(note) + "</p>" if note else "") +
                     "<p class='muted'>Shown to you only for this visit. It is deleted from InnerLight after 30 days.</p></div>"
                     "<div class='card' style='text-align:center;'>" + join + "</div>")

    @app.route("/api/provider/waiting")
    def provider_waiting():
        prov = G["_portal_provider"]()
        if not prov:
            return jsonify({"error": "auth"}), 403
        pid = int(prov["id"])
        now = time.time()
        out = []
        for c in reversed(_load()):
            if (isinstance(c, dict) and pid in (c.get("eligible") or []) and not c.get("accepted_by")
                    and now - float(c.get("ts") or 0) < ACCEPT_WINDOW_S):
                out.append({"id": c["id"], "label": ROLE_LABEL.get(c.get("role"), "professional"),
                            "word": str(c.get("word") or "").upper(), "minutes": int((now - float(c.get("ts") or now)) // 60)})
        mine = [{"id": c["id"], "label": ROLE_LABEL.get(c.get("role"), "professional")}
                for c in reversed(_load()) if isinstance(c, dict) and c.get("accepted_by") == pid
                and now - float(c.get("accepted_at") or 0) < VISIT_VIEW_S]
        r = jsonify({"waiting": out[:10], "mine": mine[:10]})
        r.headers["Cache-Control"] = "no-store"
        return r

    @app.route("/api/provider/alerts", methods=["POST"])
    def provider_alerts_save():
        """A provider adds (or removes) their own Pushover user key and the
        first name shown to the person. The key is sealed with AHP."""
        prov = G["_portal_provider"]()
        if not prov:
            return jsonify({"error": "auth"}), 403
        data = request.get_json(silent=True) or {}
        pid = int(prov["id"])
        sets, vals = [], []
        if "display_name" in data:
            nm = "".join(ch for ch in str(data.get("display_name") or "") if ch.isalpha() or ch in " -'.")
            sets.append("display_name=?")
            vals.append(nm.strip().split(" ")[0][:30] if nm.strip() else None)
        msg = "Saved."
        if "pushover" in data:
            key = "".join(ch for ch in str(data.get("pushover") or "") if ch.isalnum())[:40]
            if not key:
                sets.append("pushover_sealed=?")
                vals.append(None)
                msg = "Phone alerts are off. You will still see waiting people here."
            elif len(key) < 25:
                return jsonify({"ok": False, "message": "That does not look like a Pushover user key. It is about 30 letters and numbers, shown at the top of the Pushover app or pushover.net."}), 400
            elif not can_seal():
                return jsonify({"ok": False, "message": "Your key was not saved, because InnerLight's encryption key is not set on the server yet. Please tell the InnerLight team."}), 409
            else:
                sets.append("pushover_sealed=?")
                vals.append(json.dumps(seal_text(key, PUSH_SCOPE + ":" + str(pid))))
                msg = "Saved. Your phone will get an alert when someone asks for your kind of help while you are on call."
        if not sets:
            return jsonify({"ok": False, "message": "Nothing to save."}), 400
        with G["_ONCALL_LOCK"]:
            conn = G["_portal_db"]()
            try:
                conn.execute("UPDATE provider_accounts SET " + ", ".join(sets) + " WHERE provider_id=?",
                             tuple(vals) + (pid,))
                conn.commit()
            finally:
                conn.close()
        return jsonify({"ok": True, "message": msg})

    if not G.get("_CD_NO_THREAD"):
        threading.Thread(target=_prune_loop, daemon=True).start()
    return True
