"""
FOUNDER ALERT (rebuilt Dec 2026): reaching a real person's phone, for real.

Why this was rebuilt instead of patched
---------------------------------------
The old path sent one push to an ntfy topic, threw away any error, and the
Test Lab showed "phone ready" whenever a setting existed. Nothing ever proved
that a phone rang or that a person saw it. This module replaces that with an
alert that is only counted as SEEN when the person on call proves it:

  1. Pushover, emergency priority: repeats every 30 seconds until he presses
     Acknowledge in the Pushover app (or it expires). Pushover tells us the
     moment it is acknowledged (callback) and we also ask Pushover directly
     (receipt check), so a lost callback can never leave us guessing.
  2. A real phone call (Twilio): a voice reads a fresh 3-digit code and he
     types it back. A voicemail or a call-screening assistant cannot type a
     code it was never meant to know, so only a person who listened can
     accept. If he does not answer, the call is placed again.

The first of the two that proves a person saw it stops everything else.
A TEST alert (sent by the founder from the Test Lab) waits for BOTH, because
the green "phone ready" sign may only show after he has confirmed both.

What the waiting person sees (the Answer Bridge) comes from /api/alert/status,
which only ever reports what really happened: sent, ringing, seen, in the room.

Privacy: no words a visitor typed are ever sent to Pushover or the phone
company.

Dec 24 2026 (the founder's rule: no one in between a person and their
provider): the visitor connect path no longer calls this module at all. A
request goes only to the on-call providers in the role the person chose
(connect_direct.py), and the founder gets one counts-only report a day. What
stays here is his own phone test for the Watch's readiness sign, and the
30-day deletion of alert records made before the change.

Nothing here is ever turned on by a setting alone. With no keys it says
plainly "not set up" and every sign stays grey.

Keys this reads (all set by the founder in the hosting dashboard, never in
code and never on the site):
  PUSHOVER_APP_TOKEN, PUSHOVER_USER_KEY
  TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER, FOUNDER_PHONE
  PUBLIC_BASE_URL (already set)
"""

import base64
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

# Calm, easy-to-say words. One is shown to the person waiting and in the
# briefing, so both sides know they found the right person.
WORDS = ["river", "cedar", "harbor", "lantern", "meadow", "willow", "summit",
         "anchor", "garden", "beacon", "orchard", "island", "maple", "compass",
         "sparrow", "valley", "ember", "breeze", "pebble", "clover"]

RETENTION_S = 30 * 24 * 60 * 60   # alert records are deleted after 30 days
REAL_EXPIRE_S = 15 * 60       # Pushover keeps repeating for up to 15 minutes
TEST_EXPIRE_S = 10 * 60
REDIAL_AFTER_S = 75           # place the call again this long after the last one began
MAX_CALLS_REAL = 5
MAX_CALLS_TEST = 2
POLL_EVERY_S = 15
READY_FOR_S = 24 * 60 * 60    # a confirmed test keeps a sign green this long
TEST_UNCONFIRMED_RED_S = 5 * 60


def _env(k):
    return os.environ.get(k, "").strip()


# The founder's choice on Dec 16, 2026: "Use Pushover alone". The phone call
# way (Twilio) stays in this file but is switched off, so no call is ever
# placed and the sign goes green from a confirmed Pushover test alone.
# To turn the phone call back on later, set this to True (only on his word).
CALL_IN_USE = False


def ways_in_use():
    """The ways a confirmed test must cover before the phone sign is green."""
    return ["pushover", "call"] if CALL_IN_USE else ["pushover"]


def setup_state():
    """Which ways are set up (keys present). Says nothing about whether they
    WORK: only a confirmed test says that. A way that is switched off counts
    as not set up, so it is never used."""
    po = bool(_env("PUSHOVER_APP_TOKEN") and _env("PUSHOVER_USER_KEY"))
    tw = bool(_env("TWILIO_ACCOUNT_SID") and _env("TWILIO_AUTH_TOKEN")
              and _env("TWILIO_FROM_NUMBER") and _env("FOUNDER_PHONE"))
    base = bool(_env("PUBLIC_BASE_URL"))
    return {"pushover": po, "call": bool(CALL_IN_USE and tw and base), "base": base}


# ---------------------------------------------------------------- HTTP
# Every outside request goes through _http so tests can replace it and never
# touch a real service.
def _real_http(method, url, form=None, auth=None, timeout=10):
    data = urllib.parse.urlencode(form, doseq=True).encode("utf-8") if form is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    if auth:
        tok = base64.b64encode((auth[0] + ":" + auth[1]).encode("utf-8")).decode("ascii")
        req.add_header("Authorization", "Basic " + tok)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read().decode("utf-8") or "{}")
        except Exception:
            body = {}
        return e.code, body
    except Exception as e:
        return 0, {"error": str(e)[:160]}


HTTP = {"fn": _real_http}


def _http(*a, **k):
    return HTTP["fn"](*a, **k)


def twilio_signature(auth_token, url, params):
    """Twilio's documented webhook signature: base64(HMAC-SHA1(token,
    url + each POST key+value sorted by key))."""
    s = url + "".join(k + params[k] for k in sorted(params.keys()))
    mac = hmac.new(auth_token.encode("utf-8"), s.encode("utf-8"), hashlib.sha1)
    return base64.b64encode(mac.digest()).decode("ascii")


def register_founder_alert(app, G):
    from flask import jsonify, request, session, Response

    data_dir = G["_DATA_DIR"]
    FILE = os.environ.get("FOUNDER_ALERT_FILE", data_dir + "/innerlight_founder_alerts.json")
    LOCK = threading.Lock()

    # ------------------------------------------------------------ storage
    def _load():
        try:
            with open(FILE) as f:
                d = json.load(f)
                d.setdefault("alerts", {})
                d.setdefault("checks", {})
                return d
        except Exception:
            return {"alerts": {}, "checks": {}}

    def _save(d):
        # Every alert record is deleted after 30 days (Dec 24 2026), and at
        # most the newest 300 are kept.
        al = d.get("alerts", {})
        cut = time.time() - RETENTION_S
        for k in [k for k, v in al.items() if float((v or {}).get("created", 0) or 0) < cut]:
            al.pop(k, None)
        if len(al) > 300:
            for k in sorted(al, key=lambda k: al[k].get("created", 0))[:len(al) - 300]:
                al.pop(k, None)
        tmp = FILE + ".tmp"
        try:
            with open(tmp, "w") as f:
                json.dump(d, f)
            os.replace(tmp, FILE)
        except Exception as e:
            print("[founder-alert] save failed:", str(e)[:120])

    def _get(aid):
        return _load()["alerts"].get(aid)

    def _update(aid, fn):
        with LOCK:
            d = _load()
            a = d["alerts"].get(aid)
            if a is None:
                return None
            fn(a)
            _save(d)
            return json.loads(json.dumps(a))

    def _event(a, text):
        a.setdefault("log", []).append([round(time.time(), 1), text[:160]])
        a["log"] = a["log"][-60:]
        # Also write the step to the server log (no visitor words are ever in
        # these steps), so a missed acknowledgment can be traced afterward.
        try:
            print("[founder-alert] " + ("TEST " if a.get("kind") == "test" else "")
                  + str(a.get("id", ""))[:6] + ": " + text[:160], flush=True)
        except Exception:
            pass

    def _base():
        return _env("PUBLIC_BASE_URL").rstrip("/")

    # ------------------------------------------------------------ Pushover
    def _pushover_send(a):
        st = setup_state()
        if not st["pushover"]:
            return
        test = a["kind"] == "test"
        title = ("TEST - InnerLight phone check" if test
                 else "InnerLight: someone is waiting for a " + (a.get("pro") or "person"))
        if a.get("lab"):
            title = "TEST - Crisis Lab " + (a.get("test_code") or "")
        msg = (("TEST from the Crisis Lab. No real person is waiting. Test person "
                + (a.get("test_code") or "") + " asked for a " + (a.get("pro") or "person") + ".")
               if a.get("lab") else
               "This is a TEST you started. Press Acknowledge to confirm this way reaches you."
               if test else
               "A real person asked for a " + (a.get("pro") or "real person")
               + ". Press Acknowledge if you are going to them now. Their word is: "
               + a["word"].upper() + ".")
        form = {"token": _env("PUSHOVER_APP_TOKEN"), "user": _env("PUSHOVER_USER_KEY"),
                "title": title, "message": msg, "priority": "2", "retry": "30",
                "expire": str(TEST_EXPIRE_S if test else REAL_EXPIRE_S)}
        if _base():
            form["callback"] = _base() + "/api/alert/pushover/" + a["id"] + "/" + a["cbkey"]
            if not test and a.get("brief"):
                form["url"] = a["brief"]
                form["url_title"] = "Open the briefing"
        code, body = _http("POST", "https://api.pushover.net/1/messages.json", form=form)
        def upd(x):
            if code == 200 and body.get("status") == 1 and body.get("receipt"):
                x["pushover"].update(status="sent", receipt=str(body["receipt"])[:40], sent_at=time.time())
                _event(x, "Pushover alert sent")
            else:
                errs = body.get("errors") or body.get("error") or ("http " + str(code))
                x["pushover"].update(status="failed", error=str(errs)[:200])
                _event(x, "Pushover alert failed: " + str(errs)[:120])
        _update(a["id"], upd)

    def _pushover_check(aid):
        a = _get(aid)
        if not a or a["pushover"].get("status") not in ("sent",):
            return
        rc = a["pushover"].get("receipt")
        if not rc:
            return
        code, body = _http("GET", "https://api.pushover.net/1/receipts/" + urllib.parse.quote(rc)
                           + ".json?token=" + urllib.parse.quote(_env("PUSHOVER_APP_TOKEN")))
        if code != 200 or body.get("status") != 1:
            print("[founder-alert] " + str(aid)[:6] + ": Pushover receipt check did not work (http "
                  + str(code) + " " + str(body.get("errors") or body.get("error") or "")[:100] + ")", flush=True)
            return
        if int(body.get("acknowledged") or 0) == 1:
            def upd(x):
                if x["pushover"].get("status") != "acknowledged":
                    x["pushover"].update(status="acknowledged",
                                         acked_at=float(body.get("acknowledged_at") or time.time()))
                    _event(x, "Pushover alert acknowledged on the phone")
                    _mark_seen(x, "pushover")
            _update(aid, upd)
        elif int(body.get("expired") or 0) == 1:
            def upd2(x):
                if x["pushover"].get("status") == "sent":
                    x["pushover"]["status"] = "expired"
                    _event(x, "Pushover alert ran out without being acknowledged")
            _update(aid, upd2)

    def _pushover_cancel(a):
        rc = a["pushover"].get("receipt")
        if rc and a["pushover"].get("status") == "sent":
            _http("POST", "https://api.pushover.net/1/receipts/" + urllib.parse.quote(rc) + "/cancel.json",
                  form={"token": _env("PUSHOVER_APP_TOKEN")})

    # ------------------------------------------------------------ phone call
    def _twilio_auth():
        return (_env("TWILIO_ACCOUNT_SID"), _env("TWILIO_AUTH_TOKEN"))

    def _call_place(aid):
        a = _get(aid)
        if not a or not setup_state()["call"]:
            return
        base = _base()
        form = {"To": _env("FOUNDER_PHONE"), "From": _env("TWILIO_FROM_NUMBER"),
                "Url": base + "/api/alert/voice/" + aid, "Method": "POST",
                "StatusCallback": base + "/api/alert/callstatus/" + aid,
                "StatusCallbackMethod": "POST",
                "StatusCallbackEvent": ["initiated", "ringing", "answered", "completed"],
                "Timeout": "25"}
        sid = _env("TWILIO_ACCOUNT_SID")
        code, body = _http("POST", "https://api.twilio.com/2010-04-01/Accounts/"
                           + urllib.parse.quote(sid) + "/Calls.json", form=form, auth=_twilio_auth())
        def upd(x):
            c = x["call"]
            c["attempts"] = int(c.get("attempts", 0)) + 1
            c["last_at"] = time.time()
            if code in (200, 201) and body.get("sid"):
                c["sids"] = (c.get("sids", []) + [str(body["sid"])[:40]])[-8:]
                c["status"] = "calling"
                _event(x, "Phone call " + str(c["attempts"]) + " placed")
            else:
                c["status"] = "failed"
                c["error"] = (str(body.get("message") or body.get("error") or ("http " + str(code))))[:200]
                _event(x, "Phone call could not be placed: " + c["error"][:120])
        _update(aid, upd)

    def _call_stop_all(a):
        sid = _env("TWILIO_ACCOUNT_SID")
        for csid in a["call"].get("sids", []):
            url = ("https://api.twilio.com/2010-04-01/Accounts/" + urllib.parse.quote(sid)
                   + "/Calls/" + urllib.parse.quote(csid) + ".json")
            code, _ = _http("POST", url, form={"Status": "canceled"}, auth=_twilio_auth())
            if code not in (200, 201):
                _http("POST", url, form={"Status": "completed"}, auth=_twilio_auth())

    # ------------------------------------------------------------ seen
    def _mark_seen(x, how):
        """Called inside an _update. A real alert: the first proof wins and
        everything else stops. A test: each way is recorded; the test is
        confirmed only when every way that is set up has been confirmed."""
        now = time.time()
        if how == "call":
            x["call"]["confirmed_at"] = now
        if x["kind"] == "real":
            if not x.get("seen_at"):
                x["seen_at"] = now
                x["seen_by"] = how
                x["state"] = "seen"
                _event(x, "Seen by a real person (" + how + ")")
        else:
            need = [w for w in ("pushover", "call") if x["ways"].get(w)]
            got = [w for w in need if (w == "pushover" and x["pushover"].get("status") == "acknowledged")
                   or (w == "call" and x["call"].get("confirmed_at"))]
            if need and len(got) == len(need) and not x.get("seen_at"):
                x["seen_at"] = now
                x["state"] = "confirmed"
                _event(x, "Test confirmed by you on every way that is set up")

    # ------------------------------------------------------------ worker
    def _work(aid):
        a = _get(aid)
        if not a:
            return
        if a["ways"].get("pushover"):
            _pushover_send(a)
        if a["ways"].get("call"):
            _call_place(aid)
        max_calls = MAX_CALLS_TEST if a["kind"] == "test" else MAX_CALLS_REAL
        expire = TEST_EXPIRE_S if a["kind"] == "test" else REAL_EXPIRE_S
        while True:
            time.sleep(POLL_EVERY_S if not G.get("_FOUNDER_ALERT_FAST") else 0.05)
            a = _get(aid)
            if not a:
                return
            if a.get("state") in ("seen", "confirmed", "cancelled"):
                break
            if time.time() - a["created"] > expire:
                def upd(x):
                    if x.get("state") == "ringing":
                        x["state"] = "unanswered"
                        _event(x, "No one confirmed in time")
                _update(aid, upd)
                break
            if a["ways"].get("pushover"):
                _pushover_check(aid)
                a = _get(aid)
                if a.get("state") in ("seen", "confirmed"):
                    break
            c = a["call"]
            if (a["ways"].get("call") and not c.get("confirmed_at")
                    and c.get("status") in ("no-answer", "busy", "completed", "failed", "canceled")
                    and int(c.get("attempts", 0)) < max_calls
                    and time.time() - float(c.get("last_at", 0)) >= REDIAL_AFTER_S
                    and not (c.get("status") == "failed" and c.get("error"))):
                _call_place(aid)
        a = _get(aid)
        if a and a.get("state") == "seen":
            # A real person has it: stop the other way so his phone goes quiet.
            if a.get("seen_by") != "pushover":
                _pushover_cancel(a)
            _call_stop_all(a)

    # ------------------------------------------------------------ public api (python)
    def start_alert(kind, rid=None, pro="", side="care", room_url=None, test_code="", word=None):
        """kind: 'real' (a visitor asked for a person), 'test' (the founder's
        own phone check) or 'lab' (a Crisis Test Lab request; never rings
        unless the founder opted in, and then it is marked TEST)."""
        st = setup_state()
        aid = secrets.token_urlsafe(16)
        pid = secrets.token_urlsafe(16)
        a = {"id": aid, "pid": pid, "cbkey": secrets.token_urlsafe(12),
             "kind": "test" if kind in ("test", "lab") else "real", "lab": kind == "lab",
             "rid": rid, "pro": (pro or "")[:60], "side": side, "room": room_url,
             "test_code": test_code[:8], "word": (word if word in WORDS else secrets.choice(WORDS)),
             "code": "".join(secrets.choice("123456789") for _ in range(3)),
             "created": time.time(), "state": "ringing" if (st["pushover"] or st["call"]) else "not_set_up",
             "ways": {"pushover": st["pushover"], "call": st["call"]},
             "pushover": {"status": "off" if not st["pushover"] else "sending"},
             "call": {"status": "off" if not st["call"] else "starting", "attempts": 0},
             "log": []}
        with LOCK:
            d = _load()
            d["alerts"][aid] = a
            _save(d)
        if a["state"] == "ringing":
            threading.Thread(target=_work, args=(aid,), daemon=True).start()
        return {"id": aid, "pid": pid, "word": a["word"], "state": a["state"]}

    def find_by_rid(rid):
        for a in _load()["alerts"].values():
            if a.get("rid") == rid:
                return a
        return None

    def readiness():
        """Proof-based signs for the founder. Green ONLY after a test he
        confirmed on every way that is set up, within the last 24 hours."""
        st = setup_state()
        d = _load()
        tests = sorted([a for a in d["alerts"].values() if a["kind"] == "test" and not a.get("lab")],
                       key=lambda a: a["created"], reverse=True)
        last = tests[0] if tests else None
        phone = {"setup": st, "state": "not_set_up", "detail": ""}
        need = ways_in_use()
        label = {"pushover": "Pushover", "call": "the phone call"}
        have = [w for w in need if st[w]]
        missing = [w for w in need if not st[w]]

        def cap(t):
            return t[0].upper() + t[1:]

        def way_ok(w):
            if not (last and last["ways"].get(w)):
                return False
            return (last["pushover"].get("status") == "acknowledged" if w == "pushover"
                    else bool(last["call"].get("confirmed_at")))

        # One line per way in use, so a confirmed way is plain to see.
        ways = []
        for w in need:
            way = {"name": "Pushover" if w == "pushover" else "Phone call", "ok": False,
                   "text": "not set up yet"}
            if st[w]:
                way["text"] = "set up, not tested yet"
                if last and last["ways"].get(w):
                    if way_ok(w):
                        way.update(ok=True, at=(last["pushover"].get("acked_at") if w == "pushover"
                                                else last["call"].get("confirmed_at")),
                                   text="reached you, and you confirmed it")
                    elif last.get("state") == "ringing":
                        way["text"] = "test sent, waiting for you to confirm"
                    else:
                        way["text"] = "last test was not confirmed"
            ways.append(way)
        phone["ways"] = ways
        fresh_ring = bool(last and last.get("state") == "ringing"
                          and time.time() - last["created"] < TEST_UNCONFIRMED_RED_S)
        wait_detail = " and ".join(
            ["press Acknowledge in Pushover" if w == "pushover" else "type the code you hear on the call"
             for w in have])
        if not have:
            phone.update(state="not_set_up",
                         detail="Not set up yet: " + " and ".join(label[w] for w in need) + ".")
        elif missing:
            # Only part of the ways in use are set up (only possible while the
            # phone call is switched on). He can test what is set up, but the
            # sign stays not ready until every way in use reaches him.
            if fresh_ring:
                phone.update(state="waiting", test_id=last["id"],
                             detail="Test sent. " + cap(wait_detail) + ".")
            else:
                if last and last.get("state") == "confirmed" and all(way_ok(w) for w in have):
                    phone.update(confirmed_one_at=last.get("seen_at"),
                                 detail=cap(" and ".join(label[w] for w in have)) + " reached you: you confirmed the test. "
                                 + cap(" and ".join(label[w] for w in missing)) + " is not set up yet, so this sign stays not ready.")
                else:
                    phone.update(detail=cap(" and ".join(label[w] for w in have)) + " is set up and can be tested now. "
                                 + cap(" and ".join(label[w] for w in missing)) + " is not set up yet, so this sign stays not ready.")
                phone["state"] = "half"
        elif not last:
            phone.update(state="not_tested", detail="Set up, but never tested. Press Send a test.")
        else:
            confirmed = last.get("state") == "confirmed" and all(way_ok(w) for w in need)
            if confirmed and time.time() - float(last.get("seen_at", 0)) < READY_FOR_S:
                phone.update(state="ready", confirmed_at=last["seen_at"],
                             detail="You confirmed " + " and ".join(
                                 "the Pushover alert" if w == "pushover" else "the phone call" for w in need)
                             + ". This stays green for 24 hours after a confirmed test.")
            elif confirmed:
                phone.update(state="stale", detail="Your last confirmed test is more than 24 hours old. Send a new test.")
            elif fresh_ring:
                phone.update(state="waiting", test_id=last["id"], code_hint=("call" in need),
                             detail="Test sent. " + cap(wait_detail) + ".")
            else:
                why = []
                if "pushover" in need and not way_ok("pushover"):
                    why.append("Pushover was not acknowledged" + (" (" + last["pushover"].get("error", "") + ")" if last["pushover"].get("error") else ""))
                if "call" in need and not way_ok("call"):
                    why.append("the call code was not typed in" + (" (" + last["call"].get("error", "") + ")" if last["call"].get("error") else ""))
                phone.update(state="failed", detail="The last test was not confirmed: " + "; ".join(why or ["no answer"]) + ".")
        vchk = d["checks"].get("video") or {}
        video = {"state": "not_tested", "detail": "Never tested. Press Test the video room."}
        if not _env("DAILY_API_KEY"):
            video = {"state": "backup", "detail": "The video service key is missing, so no private video room can be made. Requests still ring, and people are offered phone help."}
        elif vchk.get("confirmed_at") and time.time() - vchk["confirmed_at"] < READY_FOR_S:
            video = {"state": "ready", "confirmed_at": vchk["confirmed_at"],
                     "detail": "You joined a test room and said you could see and hear it."}
        elif vchk.get("confirmed_at"):
            video = {"state": "stale", "detail": "Your last video test is more than 24 hours old."}
        elif vchk.get("room") and time.time() - vchk.get("created", 0) < 30 * 60:
            video = {"state": "waiting", "room": vchk["room"], "joined": bool(vchk.get("joined_at")),
                     "detail": ("The room saw you join. Press I can see and hear it if you could."
                                if vchk.get("joined_at") else "Open the test room on your phone.")}
        return {"phone": phone, "video": video}

    def prune():
        """Delete alert records older than 30 days. Returns how many."""
        with LOCK:
            d = _load()
            before = len(d.get("alerts", {}))
            _save(d)
            return before - len(d.get("alerts", {}))

    G["_founder_alert_start"] = start_alert
    G["_founder_alert_prune"] = prune
    G["_founder_alert_find_rid"] = find_by_rid
    G["_founder_alert_readiness"] = readiness

    def _founder():
        return bool(session.get("founder_ok"))

    # ------------------------------------------------------------ Twilio webhooks
    def _twilio_ok():
        tok = _env("TWILIO_AUTH_TOKEN")
        if not tok or not _base():
            return False
        url = _base() + request.path
        if request.query_string:
            url += "?" + request.query_string.decode("utf-8", "replace")
        params = {k: request.form.get(k) for k in request.form.keys()}
        want = twilio_signature(tok, url, params)
        return hmac.compare_digest(want, request.headers.get("X-Twilio-Signature", ""))

    def _twiml(xml):
        return Response('<?xml version="1.0" encoding="UTF-8"?><Response>' + xml + "</Response>",
                        mimetype="text/xml")

    def _say(t):
        return "<Say>" + t + "</Say>"

    @app.route("/api/alert/voice/<aid>", methods=["POST"])
    def alert_voice(aid):
        if not _twilio_ok():
            return Response("forbidden", status=403)
        a = _get(aid)
        if not a:
            return _twiml(_say("This alert has ended. Goodbye.") + "<Hangup/>")
        if a.get("state") in ("seen", "confirmed") and a["kind"] == "real":
            return _twiml(_say("Someone has already answered this request. Thank you. Goodbye.") + "<Hangup/>")
        spoken = ", ".join(a["code"])
        if a.get("lab"):
            intro = "This is a test from the InnerLight Crisis Lab. No real person is waiting. "
        elif a["kind"] == "test":
            intro = "This is a test from InnerLight. No one is waiting. "
        else:
            intro = "InnerLight. A real person is waiting for a " + (a.get("pro") or "person") + ". "
        g = ('<Gather input="dtmf" numDigits="3" timeout="12" action="/api/alert/code/' + aid
             + '" method="POST">' + _say(intro + "To accept, type the code. " + spoken
                                       + ". Again, the code is " + spoken + ".") + "</Gather>")
        return _twiml(g + _say("No code was typed. We will try again. Goodbye.") + "<Hangup/>")

    @app.route("/api/alert/code/<aid>", methods=["POST"])
    def alert_code(aid):
        if not _twilio_ok():
            return Response("forbidden", status=403)
        digits = "".join(ch for ch in (request.form.get("Digits") or "") if ch.isdigit())[:6]
        res = {"ok": False}
        def upd(x):
            if digits and hmac.compare_digest(digits, x["code"]):
                res["ok"] = True
                x["call"]["status"] = "confirmed"
                _event(x, "Call code typed correctly")
                _mark_seen(x, "call")
            else:
                x["call"]["wrong"] = int(x["call"].get("wrong", 0)) + 1
                _event(x, "Wrong call code typed")
        a = _update(aid, upd)
        if not a:
            return _twiml(_say("This alert has ended. Goodbye.") + "<Hangup/>")
        if res["ok"]:
            if a["kind"] == "test":
                return _twiml(_say("Thank you. The phone call part of your test is confirmed. Goodbye.") + "<Hangup/>")
            return _twiml(_say("Thank you. You accepted. The person has been told a real person is coming. "
                               "Their word is " + a["word"] + ". Goodbye.") + "<Hangup/>")
        if int(a["call"].get("wrong", 0)) >= 3:
            return _twiml(_say("That code did not match. Goodbye.") + "<Hangup/>")
        spoken = ", ".join(a["code"])
        return _twiml('<Gather input="dtmf" numDigits="3" timeout="12" action="/api/alert/code/' + aid
                      + '" method="POST">' + _say("That code did not match. The code is " + spoken + ".")
                      + "</Gather>" + "<Hangup/>")

    @app.route("/api/alert/callstatus/<aid>", methods=["POST"])
    def alert_callstatus(aid):
        if not _twilio_ok():
            return Response("forbidden", status=403)
        cs = (request.form.get("CallStatus") or "")[:20]
        def upd(x):
            c = x["call"]
            if c.get("status") == "confirmed":
                return
            if cs in ("initiated", "queued"):
                c["status"] = "calling"
            elif cs == "ringing":
                c["status"] = "ringing"; c.setdefault("rang_at", time.time())
            elif cs == "in-progress":
                c["status"] = "answered"; _event(x, "Call answered (waiting for the code)")
            elif cs in ("completed", "no-answer", "busy", "failed", "canceled"):
                c["status"] = cs; _event(x, "Call ended: " + cs)
        _update(aid, upd)
        return Response("", status=204)

    # ------------------------------------------------------------ Pushover callback
    @app.route("/api/alert/pushover/<aid>/<key>", methods=["POST"])
    def alert_pushover_cb(aid, key):
        a = _get(aid)
        if not a or not hmac.compare_digest(key, a.get("cbkey", "")):
            return Response("", status=404)
        print("[founder-alert] " + str(aid)[:6] + ": Pushover callback arrived", flush=True)
        # Never trust the callback's word alone: ask Pushover directly.
        _pushover_check(aid)
        return Response("", status=204)

    # ------------------------------------------------------------ Answer Bridge (person waiting)
    @app.route("/api/alert/status/<pid>")
    def alert_status(pid):
        pid = "".join(ch for ch in pid if ch.isalnum() or ch in "-_")[:40]
        a = None
        for x in _load()["alerts"].values():
            if x.get("pid") == pid:
                a = x
                break
        if not a:
            return jsonify({"found": False}), 404
        now = time.time()
        ringing = (a["pushover"].get("status") in ("sent", "acknowledged")
                   or a["call"].get("status") in ("ringing", "answered", "confirmed", "completed", "no-answer", "busy"))
        out = {"found": True, "word": a["word"], "elapsed": int(now - a["created"]),
               "set_up": a["state"] != "not_set_up",
               "sent": True, "ringing": bool(ringing), "seen": bool(a.get("seen_at")),
               "in_room": bool(a.get("in_room_at")), "ended": a.get("state") == "unanswered"}
        # Dec 24 2026: "In the room" is decided by proof, not by a count. The
        # connect module asks the video service who is there and answers yes
        # only when the user id of the responder or the provider who answered
        # is present. It also says when an on-call provider accepted, which
        # means a real person has seen the request and is on the way.
        hook = G.get("_connect_alert_extra")
        if hook and a.get("rid") and a["kind"] == "real":
            try:
                ex = hook(a["rid"]) or {}
            except Exception:
                ex = {}
            if ex.get("accepted"):
                out["seen"] = True
                out["ended"] = False
                out["accepted_role"] = ex.get("accepted_role") or ""
            if ex.get("in_room") and not a.get("in_room_at"):
                def upd(x):
                    if not x.get("in_room_at"):
                        x["in_room_at"] = now
                        _event(x, "The person who answered is in the video room")
                _update(a["id"], upd)
                out["in_room"] = True
            if out["in_room"]:
                out["seen"] = True
                out["ended"] = False
        return jsonify(out)

    def _presence(name):
        req = urllib.request.Request("https://api.daily.co/v1/rooms/" + urllib.parse.quote(name) + "/presence",
                                     headers={"Authorization": "Bearer " + _env("DAILY_API_KEY")})
        if HTTP["fn"] is not _real_http:
            return _http("GET", "https://api.daily.co/v1/rooms/" + urllib.parse.quote(name) + "/presence")
        try:
            with urllib.request.urlopen(req, timeout=6) as r:
                return r.status, json.loads(r.read().decode("utf-8") or "{}")
        except Exception as e:
            return 0, {"error": str(e)[:100]}

    # ------------------------------------------------------------ founder: tests and signs
    @app.route("/api/alert/ready")
    def alert_ready():
        if not _founder():
            return jsonify({"error": "founder only"}), 403
        return jsonify(readiness())

    @app.route("/api/alert/test", methods=["POST"])
    def alert_test():
        if not _founder():
            return jsonify({"error": "founder only"}), 403
        st = setup_state()
        if not (st["pushover"] or st["call"]):
            return jsonify({"status": "not_set_up",
                            "message": "Pushover is not set up yet, so there is nothing to test." if not CALL_IN_USE else "Pushover and the phone call are not set up yet, so there is nothing to test."}), 409
        r = start_alert("test")
        return jsonify({"status": "ok", "id": r["id"]})

    @app.route("/api/alert/test/<aid>")
    def alert_test_view(aid):
        if not _founder():
            return jsonify({"error": "founder only"}), 403
        a = _get(aid)
        if not a or a["kind"] != "test":
            return jsonify({"error": "none"}), 404
        return jsonify({"state": a["state"], "pushover": a["pushover"].get("status"),
                        "call": a["call"].get("status"), "call_ok": bool(a["call"].get("confirmed_at")),
                        "log": a.get("log", [])[-12:]})

    @app.route("/api/alert/videotest", methods=["POST"])
    def alert_videotest():
        if not _founder():
            return jsonify({"error": "founder only"}), 403
        body = request.get_json(silent=True) or {}
        act = body.get("action")
        key = _env("DAILY_API_KEY")
        if not key:
            return jsonify({"status": "backup", "message": "The video service key is missing."}), 409
        with LOCK:
            d = _load()
            v = d["checks"].get("video") or {}
        if act == "start":
            name = "innerlight-test-verify-" + secrets.token_hex(4)
            payload = json.dumps({"name": name, "privacy": "public",
                                  "properties": {"exp": int(time.time()) + 30 * 60, "eject_at_room_exp": True,
                                                 "enable_prejoin_ui": False, "max_participants": 2}}).encode("utf-8")
            try:
                if HTTP["fn"] is not _real_http:
                    code, info = _http("POST", "https://api.daily.co/v1/rooms", form={"name": name})
                else:
                    req = urllib.request.Request("https://api.daily.co/v1/rooms", data=payload,
                                                 headers={"Authorization": "Bearer " + key,
                                                          "Content-Type": "application/json"})
                    with urllib.request.urlopen(req, timeout=8) as r:
                        code, info = r.status, json.loads(r.read().decode("utf-8"))
            except Exception as e:
                code, info = 0, {"error": str(e)[:100]}
            if code != 200 or not info.get("url"):
                return jsonify({"status": "error", "message": "The video service did not make a room."}), 502
            v = {"room": info["url"], "name": name, "created": time.time()}
        elif act == "poll":
            if v.get("name") and not v.get("joined_at"):
                code, pres = _presence(v["name"])
                if code == 200 and int(pres.get("total_count") or 0) >= 1:
                    v["joined_at"] = time.time()
        elif act == "confirm":
            if not v.get("joined_at"):
                return jsonify({"status": "error",
                                "message": "The room has not seen anyone join yet, so it cannot be marked ready."}), 409
            v["confirmed_at"] = time.time()
        else:
            return jsonify({"status": "error"}), 400
        with LOCK:
            d = _load()
            d["checks"]["video"] = v
            _save(d)
        return jsonify({"status": "ok", "video": readiness()["video"]})
