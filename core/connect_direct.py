"""CONNECT DIRECT (Dec 24 2026): the direct, sealed path from a person who asks
for a live human to the on-call professional who answers. Nobody stands in
between.

The founder's rule, in his own words, is absolute: "there is never a liason
to the provider it is just directly to the provider no intermediary person"
and "I will never jump on a call or allow anyone to be in in between for my
clients that is an absolute violation of my users privacy". He also said:
"you can notify me at the end of the day in a report not every call".

What it does
------------
1. DIRECT ONLY. A request for a person goes only to vetted providers who are
   on call in the role the person chose. Nobody else is told per request: no
   founder alert, no founder briefing, no join link for anyone else. If no
   one in that role is on call, no request is made at all and no one is
   paged; the person is shown the free lines (988, 911, 211) instead.
2. SEALED WORDS. The words a person chooses to send are sealed with AHP (the
   Axiom Harmony Protocol, InnerLight's own encryption) before anything is
   written to disk, and are opened only on the visit page of the provider
   who accepted that one visit. If the AHP data secret is not set, the words
   are not stored at all. Every record is deleted after 30 days.
3. PRIVATE ROOM FOR TWO. Rooms are private, expire after 3 hours and hold at
   most 2 people: the person and the provider who accepted. Each gets their
   own one-time pass with their own random user id. Passes are kept only in
   memory. There is no public-room fallback.
4. FIRST ACCEPT WINS. Every eligible provider sees the request in their
   portal, and those who added a Pushover key get a phone alert with no
   visitor words. The first to accept gets the visit.
5. NO ANSWER. After 2 minutes with no accept, the person is told plainly that
   no one in that role is free right now, shown 988 / 911 / 211, and offered
   to ring another role on the same side that is on call, directly again.
6. "IN THE ROOM" IS PROOF: the accepting provider's own user id is present.
7. RATINGS ONLY FROM A REAL VISIT, once.
8. ONE REPORT A DAY to the founder (default 9 PM US/Pacific, a setting):
   counts only, never words, names, provider names or links. Sent by
   Pushover with the founder's own settings, shown on The Watch, and
   remembered so a restart never sends it twice.

Every outside call goes through HTTP["fn"] (video service) or PUSH["fn"]
(Pushover), so tests replace them and never touch a real service.

Keys this reads (set by the founder in the hosting dashboard, never in code):
  AHP_DATA_SECRET (and AHP_PEPPER, used automatically by AHP when present)
  DAILY_API_KEY, PUSHOVER_APP_TOKEN, PUSHOVER_USER_KEY (the founder's own,
  used only for the daily report), PUBLIC_BASE_URL,
  CONNECT_REPORT_TIME (HH:MM, default 21:00), CONNECT_REPORT_TZ
  (default America/Los_Angeles)
"""

import fcntl
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover
    ZoneInfo = None

RETENTION_S = 30 * 24 * 60 * 60      # every record is deleted after 30 days
ROOM_LIFE_REAL_S = 3 * 60 * 60       # a real room lasts 3 hours, then everyone is ejected
ROOM_LIFE_TEST_S = 2 * 60 * 60
MAX_PEOPLE = 2                       # the person and the provider who accepted: nobody else
ACCEPT_WINDOW_S = ROOM_LIFE_REAL_S   # a provider can accept while the room can still exist
VISIT_VIEW_S = 12 * 60 * 60          # the accepting provider can reread the summary this long
NO_ANSWER_S = 2 * 60                 # after this long with no accept, say so and offer other doors
ROOM_RETRY_S = 20                    # try again to make a missing room at most this often
PRESENCE_EVERY_S = 8                 # ask the video service who is in the room at most this often
PRUNE_EVERY_S = 6 * 60 * 60
REPORT_EVERY_S = 60                  # how often the daily report clock is checked
STATS_KEEP_S = 90 * 24 * 60 * 60     # counts (never words) kept for 90 days
LOG_KEEP = 300                       # newest records kept (and never older than 30 days)
SEAL_SCOPE = "connect-handoff-v1"
PUSH_SCOPE = "provider-pushover-v1"
NOTE_SCOPE = "provider-note-v1"
BILL_SCOPE = "provider-billing-v1"
FEEDBACK_SCOPE = "provider-feedback-v1"
SEALED_PREFIX = "ahp1:"              # a sealed note in the database starts with this
REPORT_TIME_DEFAULT = "21:00"
REPORT_TZ_DEFAULT = "America/Los_Angeles"

LABEL_VISITOR = "Guest"

# Calm, easy-to-say words. One is shown to the person waiting and to the
# provider who accepts, so both know they found the right person.
WORDS = ["river", "cedar", "harbor", "lantern", "meadow", "willow", "summit",
         "anchor", "garden", "beacon", "orchard", "island", "maple", "compass",
         "sparrow", "valley", "ember", "breeze", "pebble", "clover"]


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


# ---------------------------------------------------------------- Pushover HTTP
def _real_push(form, timeout=10):
    data = urllib.parse.urlencode(form).encode("utf-8")
    req = urllib.request.Request("https://api.pushover.net/1/messages.json", data=data, method="POST")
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


PUSH = {"fn": _real_push}


def _push(form):
    code, body = PUSH["fn"](form)
    return code == 200 and isinstance(body, dict) and body.get("status") == 1


def _daily(method, path, body=None):
    return HTTP["fn"](method, path, body)


def video_on():
    return bool(_env("DAILY_API_KEY"))


# END-TO-END ENCRYPTED VISITS (Dec 24 2026), at no cost. The video service
# defaults to its server (SFU) mode, where media is opened on its server; in
# peer-to-peer (P2P) mode media goes device to device and stays end-to-end
# encrypted. Each visit room is set to stay P2P for the whole call. The exact
# documentation lines this relies on (read Dec 24 2026):
#  - daily.co/security/secure-calls: "Daily defaults to the Selective
#    Forwarding Unit (SFU) architecture for calls." ... on SFU calls "these
#    calls are not end-to-end encrypted." For peer-to-peer: "All media is
#    encrypted end-to-end." and "TURN servers do not and cannot decrypt the
#    media that they relay."
#  - Room config, sfu_switchover (default 0.5): "Dictates the participant
#    count after which room topology automatically switches from Peer-to-Peer
#    (P2P) to Selective Forwarding Unit (SFU) mode, or vice versa." ... "if
#    `sfu_switchover` is set to `2` and the current network topology is P2P,
#    the topology will switch to SFU mode when the _third_ participant joins
#    the call." ... "While `enable_adaptive_simulcast` is `true` (the
#    default), calls always use SFU mode and this threshold is ignored. To
#    keep a call on P2P, also set `enable_adaptive_simulcast` to `false`."
#  - Adaptive bitrate guide: "To disable it, set `enable_adaptive_simulcast`
#    to `false` on the domain or room." "While it is on, calls always use SFU
#    mode and `sfu_switchover` is ignored, so it must be off for a call to use
#    P2P."
#  - Intro to video architecture: "for a 1:1 call, set it to 2."
# So: sfu_switchover 2 with max_participants 2 means a third person can never
# join, so the switch to SFU can never happen; enable_adaptive_simulcast False
# so the threshold is honoured. No recording, transcription or live stream
# is ever turned on for these rooms, and nobody holds an owner pass, so no
# one can start one. (The SDK's setNetworkTopology can force SFU, but the docs
# call it "For testing only"; Daily Prebuilt, which these rooms use, does not
# call it.)
P2P_SWITCHOVER = 2

# Said on the provider's visit page; true only because of room_properties().
E2E_LINE_PROVIDER = ("The video and sound go straight between your device and theirs, and they are "
                     "encrypted end to end, so the video service cannot see or hear the visit. If a "
                     "network blocks the direct path, a relay passes them along still locked.")


def room_properties(exp):
    """The exact properties every visit room is made with."""
    return {
        "exp": int(exp),
        "eject_at_room_exp": True,
        "max_participants": MAX_PEOPLE,
        "sfu_switchover": max(P2P_SWITCHOVER, MAX_PEOPLE),
        "enable_adaptive_simulcast": False,
        "enable_prejoin_ui": False,
        "enable_knocking": False,
        "start_video_off": False,
        "start_audio_off": False,
    }


def make_room(name, life_s):
    """A PRIVATE room for two: only someone holding a pass for it can enter.
    It stays peer-to-peer for the whole call, so the video is end-to-end
    encrypted (see the documentation lines above)."""
    if not video_on():
        return None
    exp = int(time.time()) + int(life_s)
    code, info = _daily("POST", "/rooms", {
        "name": name,
        "privacy": "private",
        "properties": room_properties(exp)})
    if code == 200 and info.get("url"):
        return {"url": str(info["url"]), "name": str(info.get("name") or name), "exp": exp}
    print("[connect-direct] the video service did not make a room (http %s)" % code, flush=True)
    return None


def make_pass(room_name, uid, label, exp):
    """One meeting token for one person. The name shown in the room is a role
    label only, never a visitor's name. Nobody is the room's owner."""
    props = {"room_name": room_name, "exp": int(exp), "eject_at_token_exp": True,
             "user_name": label, "user_id": uid}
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


# ---------------------------------------------------------------- report clock
def report_zone():
    name = _env("CONNECT_REPORT_TZ") or REPORT_TZ_DEFAULT
    if ZoneInfo is not None:
        try:
            return ZoneInfo(name)
        except Exception:
            pass
        try:
            return ZoneInfo(REPORT_TZ_DEFAULT)
        except Exception:
            pass
    return timezone(timedelta(hours=-8))


def parse_hhmm(t):
    try:
        h, m = str(t or "").strip().split(":")
        h, m = int(h), int(m)
        if 0 <= h <= 23 and 0 <= m <= 59:
            return h, m
    except Exception:
        pass
    return None


def report_moment(now, hhmm):
    """(day label, report time as a timestamp) for the newest report time that
    is not after `now`."""
    tz = report_zone()
    h, m = parse_hhmm(hhmm) or parse_hhmm(REPORT_TIME_DEFAULT)
    local = datetime.fromtimestamp(now, tz)
    at = local.replace(hour=h, minute=m, second=0, microsecond=0)
    if at > local:
        at = (local - timedelta(days=1)).replace(hour=h, minute=m, second=0, microsecond=0)
    return at.strftime("%Y-%m-%d"), at.timestamp()


def _fmt_role_counts(d, labels):
    return ", ".join("%s %d" % (labels.get(k, k or "no role picked"), v)
                     for k, v in sorted(d.items(), key=lambda kv: (-kv[1], kv[0])) if v)


def report_text(rep, labels):
    """The plain words of one daily report. Counts only."""
    c = rep.get("counts") or {}
    lines = ["People who asked for a person: %d" % c.get("requests", 0)]
    if c.get("requests_by_role"):
        lines.append("  by role: " + _fmt_role_counts(c["requests_by_role"], labels))
    lines.append("Connected (person and provider both in the room): %d" % c.get("connected", 0))
    lines.append("Accepted by a provider: %d" % c.get("accepted", 0))
    lines.append("No one in that role answered: %d" % c.get("no_answer", 0))
    lines.append("No provider in that role was on call (nothing sent): %d" % c.get("none_on_call", 0))
    if c.get("none_on_call_by_role"):
        lines.append("  by role: " + _fmt_role_counts(c["none_on_call_by_role"], labels))
    lines.append("Moved to another on-call role at the person's choice: %d" % c.get("rerouted", 0))
    avg = c.get("avg_minutes_to_accept")
    lines.append("Average minutes to accept: " + ("%.1f" % avg if avg is not None else "none accepted"))
    hrs = c.get("oncall_hours_by_role") or {}
    lines.append("Provider on-call hours: " + (", ".join("%s %.1f" % (labels.get(k, k), v)
                                                       for k, v in sorted(hrs.items()) if v > 0) or "none"))
    rc, ra = c.get("ratings", 0), c.get("rating_average")
    lines.append("Ratings: %d" % rc + (" (average %.1f of 5)" % ra if rc and ra is not None else ""))
    er = c.get("errors") or {}
    lines.append("Problems: " + (", ".join("%s %d" % (k.replace("_", " "), v) for k, v in sorted(er.items()) if v)
                                 or "none"))
    return "\n".join(lines)


# ---------------------------------------------------------------- the module
def register(app, G):
    from flask import jsonify, request, session, redirect, make_response

    FILE_KEY = "_CONNECT_FILE"
    LOCK = G["_CONNECT_LOCK"]
    PASSES = {}            # (rid, who, uid) -> (link, exp)   memory only, never written
    PRESENCE_AT = {}       # rid -> last time the room was asked
    ROLE_LABEL = {r: l for _s, r, l in G["_PROVIDER_ROLES"]}
    ROLE_SIDE = {r: s for s, r, _l in G["_PROVIDER_ROLES"]}
    STATS_LOCK = threading.Lock()

    def _file():
        return G[FILE_KEY]

    def _stats_file():
        return G.get("_CONNECT_STATS_FILE") or os.path.join(os.path.dirname(_file()) or ".",
                                                            "innerlight_connect_stats.json")

    def _now_iso():
        return datetime.now(timezone.utc).isoformat()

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

    def seal_db(text, scope):
        """Text for a database column: sealed with AHP, or None when there is
        no text. Raises ValueError when there is text but no AHP secret, so
        plain text is never written."""
        if text is None or str(text) == "":
            return None
        if not can_seal():
            raise ValueError("no AHP secret")
        return SEALED_PREFIX + json.dumps(seal_text(str(text), scope))

    def open_db(value, scope):
        if not value:
            return ""
        v = str(value)
        if not v.startswith(SEALED_PREFIX):
            return None                      # never treat plain text as sealed
        return open_text(v[len(SEALED_PREFIX):], scope)

    def is_sealed_db(value):
        return (not value) or str(value).startswith(SEALED_PREFIX)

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
                  "were NOT stored (kind of help and time only).", flush=True)
        return entry

    def entry_words(entry):
        """(text, note) for the provider who accepted this visit."""
        st = entry.get("summary_state")
        if entry.get("summary_sealed"):
            t = open_text(entry["summary_sealed"])
            if t is not None:
                return t, ""
            return "", "The words were sealed, but they cannot be opened right now (the encryption key on the server is missing or changed). Ask them gently what they would like you to know."
        if st == "withheld":
            return "", "The person's words were not kept, because InnerLight's encryption key is not set on the server. Ask them gently what they would like you to know."
        return "", "No summary was captured for this request. Ask them gently what they would like you to know."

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
            note_event("save_failed")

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

    # ------------------------------------------------------------ counts (never words)
    class _FileLock:
        """One process at a time (the site may run more than one worker)."""
        def __enter__(self):
            STATS_LOCK.acquire()
            try:
                self.f = open(_stats_file() + ".lock", "a+")
                fcntl.flock(self.f, fcntl.LOCK_EX)
            except Exception:
                self.f = None
            return self

        def __exit__(self, *a):
            try:
                if self.f:
                    fcntl.flock(self.f, fcntl.LOCK_UN)
                    self.f.close()
            finally:
                STATS_LOCK.release()

    def _stats_load():
        try:
            with open(_stats_file()) as f:
                d = json.load(f)
        except Exception:
            d = {}
        if not isinstance(d, dict):
            d = {}
        d.setdefault("events", [])
        d.setdefault("reports", {})
        d.setdefault("settings", {})
        if not d.get("started_at"):
            d["started_at"] = time.time()      # counting starts now; no report for earlier days
            _stats_save(d)
        return d

    def _stats_save(d):
        cut = time.time() - STATS_KEEP_S
        d["events"] = [e for e in d.get("events", []) if float(e.get("ts") or 0) >= cut][-20000:]
        reps = d.get("reports", {})
        for k in sorted(reps)[:-90]:
            reps.pop(k, None)
        tmp = _stats_file() + ".tmp"
        try:
            with open(tmp, "w") as f:
                json.dump(d, f)
            os.replace(tmp, _stats_file())
        except Exception as e:
            print("[connect-direct] counts save failed:", str(e)[:120], flush=True)

    def note_event(kind, role="", n=1):
        """Count one thing that happened. Only a kind, a role key and a time."""
        try:
            with _FileLock():
                d = _stats_load()
                d["events"].append({"ts": time.time(), "k": str(kind)[:24], "role": str(role or "")[:30],
                                    "n": int(n)})
                _stats_save(d)
        except Exception as e:
            print("[connect-direct] count failed:", str(e)[:100], flush=True)

    # ------------------------------------------------------------ on-call hours
    def _spans(conn):
        conn.execute("CREATE TABLE IF NOT EXISTS provider_oncall_spans ("
                     "id INTEGER PRIMARY KEY AUTOINCREMENT, provider_id INTEGER, role TEXT, "
                     "start_ts REAL NOT NULL, end_ts REAL)")
        return conn

    def note_oncall(pid, role, online):
        """A provider went on call (or off). Only the provider id, the role key
        and the times are kept, so the report can add up hours by role."""
        try:
            with G["_ONCALL_LOCK"]:
                conn = _spans(G["_portal_db"]())
                try:
                    open_row = conn.execute("SELECT id FROM provider_oncall_spans WHERE provider_id=? "
                                            "AND end_ts IS NULL ORDER BY id DESC LIMIT 1", (int(pid),)).fetchone()
                    now = time.time()
                    if online and not open_row:
                        conn.execute("INSERT INTO provider_oncall_spans (provider_id, role, start_ts) VALUES (?,?,?)",
                                     (int(pid), str(role or ""), now))
                    elif not online:
                        conn.execute("UPDATE provider_oncall_spans SET end_ts=? WHERE provider_id=? AND end_ts IS NULL",
                                     (now, int(pid)))
                    conn.commit()
                finally:
                    conn.close()
        except Exception as e:
            print("[connect-direct] on-call hours:", str(e)[:100], flush=True)

    # ------------------------------------------------------------ 30-day deletion
    def prune():
        """Delete every connect record and every provider session note older
        than 30 days (and old founder alert records from before Dec 24 2026).
        Seal any plain provider notes or rating comments left from before
        sealing; with no AHP secret, plain ones are removed instead."""
        n = {"connect": 0, "alerts": 0, "notes": 0, "moved": 0, "sealed": 0}
        with LOCK:
            log = _load()
            keep = _fresh(log)
            n["connect"] = len(log) - len(keep)
            for c in keep:
                if c.get("summary"):
                    seal_entry_words(c, str(c.get("summary")))
                    n["moved"] += 1
                for k in ("guest_room", "responder_room", "responder_uid", "provider_name_full"):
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
                conn = _spans(G["_portal_db"]())
                try:
                    cur = conn.execute("UPDATE provider_sessions SET session_note=NULL "
                                       "WHERE seen_at < ? AND session_note IS NOT NULL", (cut,))
                    n["notes"] = cur.rowcount or 0
                    for r in conn.execute("SELECT id, provider_id, billing_notes, session_note FROM provider_sessions").fetchall():
                        upd = {}
                        for col, sc in (("session_note", NOTE_SCOPE), ("billing_notes", BILL_SCOPE)):
                            v = r[col]
                            if v and not is_sealed_db(v):
                                try:
                                    upd[col] = seal_db(v, sc + ":" + str(r["provider_id"]))
                                except ValueError:
                                    upd[col] = None
                        if upd:
                            conn.execute("UPDATE provider_sessions SET " + ", ".join(k + "=?" for k in upd)
                                         + " WHERE id=?", tuple(upd.values()) + (r["id"],))
                            n["sealed"] += 1
                    for r in conn.execute("SELECT id, provider_id, comment FROM provider_feedback").fetchall():
                        v = r["comment"]
                        if v and not is_sealed_db(v):
                            try:
                                nv = seal_db(v, FEEDBACK_SCOPE + ":" + str(r["provider_id"]))
                            except ValueError:
                                nv = None
                            conn.execute("UPDATE provider_feedback SET comment=? WHERE id=?", (nv, r["id"]))
                            n["sealed"] += 1
                    conn.execute("DELETE FROM provider_oncall_spans WHERE end_ts IS NOT NULL AND end_ts < ?",
                                 (time.time() - STATS_KEEP_S,))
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
        now = time.time()
        entry = {"id": rid, "ts": now, "ring_at": now, "when": time.strftime("%Y-%m-%d %H:%M:%S"),
                 "kind": kind, "pro": pro or "unspecified", "role": role or "",
                 "roles_tried": [role] if role else [],
                 "side": "legal" if kind == "legal" else "clinical", "word": word,
                 "room": None, "room_name": room_name, "room_exp": 0,
                 "visitor_uid": "v-" + secrets.token_hex(8),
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
            if video_on() and not test:
                note_event("room_service_down", role)
            elif not test:
                note_event("video_key_missing", role)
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
        else:
            note_event("room_service_down", e.get("role"))
        return find_entry(rid)

    def _mint(entry, who):
        """The one link for one person (the visitor or the provider who
        accepted). Kept in memory only. Nobody else ever gets a link."""
        if who not in ("visitor", "provider"):
            return None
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
        label = LABEL_VISITOR if who == "visitor" else ROLE_LABEL.get(entry.get("role"), "Provider")
        tok = make_pass(entry["room_name"], uid, label, exp)
        if not tok:
            if not entry.get("test"):
                note_event("room_pass_failed", entry.get("role"))
            return None
        link = entry["room"] + "?t=" + urllib.parse.quote(tok)
        PASSES[key] = (link, exp)
        if len(PASSES) > 3000:
            for k in list(PASSES.keys())[:1000]:
                PASSES.pop(k, None)
        return link

    def link_for(rid, who):
        e = ensure_room(rid) if who == "provider" else find_entry(rid)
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
            for who in ("visitor", "provider"):
                u = x.get(who + "_uid")
                if u and u in ids and not x.get(who + "_seen_at"):
                    x[who + "_seen_at"] = now
            x["answerer_here"] = bool(x.get("provider_uid") and x["provider_uid"] in ids)
        if e.get("test"):
            return e
        _, e2 = update_entry(rid, upd)
        return e2 or e

    def answered_in_room(e):
        return bool(e and e.get("provider_seen_at"))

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

    def roles_on_call(side=None):
        """Role keys with at least one vetted provider on call right now."""
        try:
            with G["_ONCALL_LOCK"]:
                conn = G["_portal_db"]()
                try:
                    rows = conn.execute(
                        "SELECT DISTINCT v.role role FROM vetted_providers v "
                        "JOIN provider_accounts a ON a.provider_id = v.id "
                        "WHERE v.status='vetted' AND v.is_sample=0 AND a.online=1").fetchall()
                finally:
                    conn.close()
        except Exception as e:
            print("[connect-direct] on-call lookup failed:", str(e)[:120], flush=True)
            return []
        out = [r["role"] for r in rows if r["role"] in ROLE_SIDE]
        if side:
            sd = "legal" if side == "legal" else "clinical"
            out = [r for r in out if ROLE_SIDE.get(r) == sd]
        return out

    def other_roles(e):
        tried = set(e.get("roles_tried") or [e.get("role")])
        return [r for r in roles_on_call(e.get("side")) if r not in tried]

    def ring_providers(entry):
        """Record who may accept, then ring each one who has a Pushover key.
        No visitor words ever leave the site. Returns how many were told."""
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
        _ring_keyed(entry["id"], entry.get("role"), entry.get("kind"), entry.get("word"), el)
        return len(pids)

    def _ring_keyed(rid, role, kind, word, el):
        keyed = [(p, s) for p, s in el if s]
        if keyed and _env("PUSHOVER_APP_TOKEN"):
            threading.Thread(target=_ring_now, args=(rid, role, kind, word, keyed), daemon=True).start()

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
            try:
                ok = _push(form)
            except Exception:
                ok = False
            if ok:
                sent += 1
            else:
                failed += 1
        update_entry(rid, lambda x: x.update(rang=sent, ring_failed=failed))
        if failed:
            note_event("provider_alert_failed", role, failed)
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

    def reroute(vpass, role):
        """At the person's own choice, after no one answered: ring another role
        on the same side that is on call, directly again. Their sealed words
        stay with the visit and go only to whoever accepts."""
        e = find_by_pass(vpass)
        if not e:
            return "no visit", None
        if role not in ROLE_SIDE or ROLE_SIDE[role] != e.get("side"):
            return "bad role", None
        el = _eligible(role)
        if not el:
            return "none", None
        pids = [p for p, _ in el]

        def fn(x):
            if x.get("accepted_by"):
                return "taken"
            if time.time() - float(x.get("ring_at") or x.get("ts") or 0) < NO_ANSWER_S:
                return "wait"
            if role in (x.get("roles_tried") or []):
                return "tried"
            x["role"] = role
            x["pro"] = ROLE_LABEL.get(role, role)
            x["ring_at"] = time.time()
            x.setdefault("roles_tried", []).append(role)
            x["eligible"] = pids
            x["rerouted"] = int(x.get("rerouted") or 0) + 1
            x.pop("rang", None)
            x.pop("no_answer_at", None)
            return "ok"
        res, e2 = update_entry(e["id"], fn)
        if res == "ok":
            note_event("rerouted", role)
            _ring_keyed(e["id"], role, e2.get("kind"), e2.get("word"), el)
        return res or "no visit", e2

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

    # ------------------------------------------------------------ the daily report
    def report_time():
        d = _stats_load()
        t = (d.get("settings") or {}).get("time") or _env("CONNECT_REPORT_TIME") or REPORT_TIME_DEFAULT
        return t if parse_hhmm(t) else REPORT_TIME_DEFAULT

    def _ts_of_iso(s):
        try:
            t = datetime.fromisoformat(str(s))
            if t.tzinfo is None:
                t = t.replace(tzinfo=timezone.utc)
            return t.timestamp()
        except Exception:
            return 0.0

    def build_report(start, end):
        """Counts only, for the time from `start` to `end`. Never any words,
        names, provider names, room links or visit ids."""
        log = [c for c in _load() if not c.get("test")]
        made = [c for c in log if start <= _entry_ts(c) < end]
        by_role = {}
        for c in made:
            r0 = (c.get("roles_tried") or [c.get("role") or ""])[0] or ""
            by_role[r0] = by_role.get(r0, 0) + 1
        acc = [c for c in log if c.get("accepted_at") and start <= float(c["accepted_at"]) < end]
        waits = [max(0.0, float(c["accepted_at"]) - _entry_ts(c)) / 60.0 for c in acc]
        connected = [c for c in made if c.get("provider_seen_at") and c.get("visitor_seen_at")]
        no_answer = [c for c in made if not c.get("accepted_by") and end - float(c.get("ring_at") or _entry_ts(c)) >= NO_ANSWER_S]
        d = _stats_load()
        ev = [e for e in d.get("events", []) if start <= float(e.get("ts") or 0) < end]
        none_by_role, errors, rerouted = {}, {}, 0
        for e in ev:
            k, n = e.get("k"), int(e.get("n") or 1)
            if k == "none_on_call":
                none_by_role[e.get("role") or ""] = none_by_role.get(e.get("role") or "", 0) + n
            elif k == "rerouted":
                rerouted += n
            else:
                errors[k] = errors.get(k, 0) + n
        hours, ratings = {}, []
        try:
            with G["_ONCALL_LOCK"]:
                conn = _spans(G["_portal_db"]())
                try:
                    for s in conn.execute("SELECT role, start_ts, end_ts FROM provider_oncall_spans "
                                          "WHERE start_ts < ? AND (end_ts IS NULL OR end_ts > ?)", (end, start)).fetchall():
                        a = max(start, float(s["start_ts"]))
                        b = min(end, float(s["end_ts"]) if s["end_ts"] is not None else min(end, time.time()))
                        if b > a:
                            hours[s["role"]] = hours.get(s["role"], 0.0) + (b - a) / 3600.0
                    for r in conn.execute("SELECT rating, created_at FROM provider_feedback").fetchall():
                        if r["rating"] and start <= _ts_of_iso(r["created_at"]) < end:
                            ratings.append(int(r["rating"]))
                finally:
                    conn.close()
        except Exception as e:
            print("[connect-direct] report lookup:", str(e)[:100], flush=True)
            errors["report_lookup_failed"] = errors.get("report_lookup_failed", 0) + 1
        return {"requests": len(made), "requests_by_role": by_role, "accepted": len(acc),
                "connected": len(connected), "no_answer": len(no_answer),
                "none_on_call": sum(none_by_role.values()), "none_on_call_by_role": none_by_role,
                "rerouted": rerouted,
                "avg_minutes_to_accept": (round(sum(waits) / len(waits), 1) if waits else None),
                "oncall_hours_by_role": {k: round(v, 2) for k, v in hours.items()},
                "ratings": len(ratings),
                "rating_average": (round(sum(ratings) / len(ratings), 2) if ratings else None),
                "errors": errors}

    def maybe_send_report(now=None):
        """Send the day's report once, at or after the report time. The day is
        marked as claimed before sending, under a lock every worker shares, so
        a restart or a second worker never sends it again. Returns the day
        sent, or None."""
        now = time.time() if now is None else now
        hhmm = report_time()
        day, at = report_moment(now, hhmm)
        with _FileLock():
            d = _stats_load()
            if day in d["reports"] or at < float(d.get("started_at") or 0):
                return None
            counts = build_report(at - 24 * 3600, at)
            rep = {"day": day, "from": at - 24 * 3600, "to": at, "time": hhmm, "counts": counts,
                   "claimed_at": now, "push": "sending"}
            d["reports"][day] = rep
            _stats_save(d)
        text = report_text(rep, ROLE_LABEL)
        app_tok, user = _env("PUSHOVER_APP_TOKEN"), _env("PUSHOVER_USER_KEY")
        if not (app_tok and user):
            state = "not_set_up"
        else:
            try:
                ok = _push({"token": app_tok, "user": user, "priority": "0",
                            "title": "InnerLight daily report, " + day,
                            "message": text[:1000]})
            except Exception:
                ok = False
            state = "sent" if ok else "failed"
        with _FileLock():
            d = _stats_load()
            r = d["reports"].get(day) or rep
            r["push"] = state
            r["sent_at"] = time.time()
            d["reports"][day] = r
            if state == "failed":
                d["events"].append({"ts": time.time(), "k": "report_push_failed", "role": "", "n": 1})
            _stats_save(d)
        print("[connect-direct] daily report for %s: %s" % (day, state), flush=True)
        return day

    def _report_loop():
        while True:
            try:
                maybe_send_report()
            except Exception as e:
                print("[connect-direct] report loop:", str(e)[:100], flush=True)
            time.sleep(REPORT_EVERY_S)

    # ------------------------------------------------------------ exports
    G.update({"_cd_new_visit": new_visit, "_cd_append": append_entry, "_cd_update": update_entry,
              "_cd_find": find_entry, "_cd_words": entry_words, "_cd_seal_words": seal_entry_words,
              "_cd_link": link_for, "_cd_ring": ring_providers, "_cd_prune": prune,
              "_cd_presence": check_presence, "_cd_roles_on_call": roles_on_call,
              "_cd_claim_rating": claim_rating, "_cd_accept": accept, "_cd_seal_text": seal_text,
              "_cd_open_text": open_text, "_cd_seal_db": seal_db, "_cd_open_db": open_db,
              "_cd_note_event": note_event, "_cd_note_oncall": note_oncall,
              "_cd_build_report": build_report, "_cd_send_report": maybe_send_report,
              "_cd_report_time": report_time, "_cd_reroute": reroute, "_cd_passes": PASSES,
              "_cd_words_list": WORDS})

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
        now = time.time()
        waited = now - float(e.get("ring_at") or e.get("ts") or now)
        no_answer = (not acc) and waited >= NO_ANSWER_S
        if no_answer and not e.get("no_answer_at"):
            update_entry(e["id"], lambda x: x.setdefault("no_answer_at", now))
        others = other_roles(e) if no_answer else []
        out = {"found": True, "accepted": acc, "role": e.get("role") if acc else "",
               "role_label": ROLE_LABEL.get(e.get("role"), "") if acc else "",
               "asked_role": e.get("role") or "", "asked_label": ROLE_LABEL.get(e.get("role"), ""),
               "name": (e.get("provider_name") or "").split(" ")[0] if acc else "",
               "room_ready": bool(e.get("room")), "join": link,
               "in_room": answered_in_room(e),
               "connected": bool(acc and e.get("provider_seen_at") and e.get("visitor_seen_at")),
               "waited": int(waited), "no_answer": no_answer,
               "others": [{"role": r, "label": ROLE_LABEL.get(r, r)} for r in others],
               "rated": bool(e.get("rated")), "video_on": video_on()}
        resp = jsonify(out)
        resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.route("/api/connect/reroute", methods=["POST"])
    def connect_reroute():
        if not G["_rate_ok"]("connect-reroute", 6, 3600):
            return jsonify({"ok": False, "reason": "rate"}), 429
        data = request.get_json(silent=True) or {}
        res, e2 = reroute(str(data.get("pass", ""))[:80], str(data.get("role", ""))[:40])
        code = {"ok": 200, "no visit": 404, "bad role": 400}.get(res, 409)
        out = {"ok": res == "ok", "reason": res}
        if res == "ok":
            out["role"] = e2.get("role")
            out["role_label"] = ROLE_LABEL.get(e2.get("role"), "")
        r = jsonify(out)
        r.headers["Cache-Control"] = "no-store"
        return r, code

    # ------------------------------------------------------------ the report on The Watch
    @app.route("/api/admin/connect-report", methods=["GET", "POST"])
    def admin_connect_report():
        if request.method == "POST":
            if not session.get("founder_ok"):
                return jsonify({"error": "auth"}), 403
            data = request.get_json(silent=True) or {}
            t = str(data.get("time", "")).strip()
            if not parse_hhmm(t):
                return jsonify({"ok": False, "message": "Please give a time like 21:00."}), 400
            h, m = parse_hhmm(t)
            with _FileLock():
                d = _stats_load()
                d["settings"]["time"] = "%02d:%02d" % (h, m)
                _stats_save(d)
            return jsonify({"ok": True, "time": "%02d:%02d" % (h, m)})
        if not G["_has_admin_access"]():
            return jsonify({"error": "auth"}), 403
        d = _stats_load()
        hhmm = report_time()
        day, at = report_moment(time.time(), hhmm)
        latest = []
        for k in sorted(d.get("reports", {}), reverse=True)[:7]:
            r = d["reports"][k]
            latest.append({"day": k, "push": r.get("push", ""), "text": report_text(r, ROLE_LABEL),
                           "counts": r.get("counts", {})})
        since = {"counts": build_report(at, time.time())}
        r = jsonify({"time": hhmm, "zone": _env("CONNECT_REPORT_TZ") or REPORT_TZ_DEFAULT,
                     "push_ready": bool(_env("PUSHOVER_APP_TOKEN") and _env("PUSHOVER_USER_KEY")),
                     "reports": latest, "since_last": report_text(since, ROLE_LABEL),
                     "never_contains": "No words, no names, no provider names, no room links, no visit ids."})
        r.headers["Cache-Control"] = "no-store"
        return r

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
                "<p class='muted'>This link is yours alone. Please do not share it.</p>"
                "<p class='muted'>&#128274; " + E2E_LINE_PROVIDER + "</p>") if link else (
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

    # When the current daily-report window began, so The Watch counts
    # requests over the same window as the report (counts only).
    G["_cd_report_since"] = lambda now=None: report_moment(time.time() if now is None else now, report_time())[1]

    if not G.get("_CD_NO_THREAD"):
        threading.Thread(target=_prune_loop, daemon=True).start()
        threading.Thread(target=_report_loop, daemon=True).start()
    return True
