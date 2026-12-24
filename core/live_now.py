"""Live now: one plain line that tells the founder what, if anything, needs him
right now. Standalone (no Flask), so it can be tested on its own.

The founder's rule (Dec 24 2026): no notice for each request for a person,
only a once-a-day report. So this line never changes colour, names a time, or
says "someone asked" because of a single request; requests show here only as
a count since the last daily report, the same window that report covers.

The line below is a starting value, suggested for the founder's approval:
- LONG_STAY_MIN: InnerLight's aim is the shortest time to a real person. The
  founder set 15 minutes as the point where Zenisys gently closes and points
  to human help, so the same mark is used here.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone, timedelta

try:
    from zoneinfo import ZoneInfo
    _PT = ZoneInfo("America/Los_Angeles")
except Exception:  # pragma: no cover
    _PT = timezone(timedelta(hours=-8))

LONG_STAY_MIN = 15


def pacific_clock(ts: float | None = None) -> str:
    """'8:14 PM' in Pacific time."""
    dt = datetime.fromtimestamp(ts if ts is not None else time.time(), _PT)
    h = dt.hour % 12 or 12
    return "%d:%02d %s" % (h, dt.minute, "AM" if dt.hour < 12 else "PM")


def pacific_hms(ts: float | None = None) -> str:
    return datetime.fromtimestamp(ts if ts is not None else time.time(), _PT).strftime("%H:%M:%S")


def _plural(n: int, one: str, many: str) -> str:
    return one if n == 1 else many


def _day_start(now: float) -> float:
    """Midnight Pacific of the day `now` falls in."""
    dt = datetime.fromtimestamp(now, _PT)
    return dt.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()


def asked_count(reaches: list, since_ts: float, now: float) -> int:
    """How many taps toward a person fall between since_ts and now. A count only."""
    n = 0
    for r in reaches or []:
        try:
            t = float(r.get("ts") or 0)
        except Exception:
            continue
        if since_ts <= t <= now:
            n += 1
    return n


def day_line(n: int) -> str:
    """The one sentence about requests: a total, never a time or a single request."""
    if n <= 0:
        return "Since your last daily report: no one has asked for a person."
    return ("Since your last daily report: %d %s for a person. The details come in your "
            "once-a-day report." % (n, _plural(n, "request", "requests")))


def live_action(active: list, roles_on: int, reaches: list, now: float | None = None,
                since_ts: float | None = None) -> dict:
    """Return {colour, line, step, jump, people, longest_min, roles_on,
    asked_since_report, day_line}.

    active: the live session rows (test sessions are left out of the count).
    roles_on: how many On Call roles are switched on right now.
    reaches: [{ts, kind, via}] taps toward a person (any age; only counted here).
    since_ts: when the last daily report's window ended (defaults to midnight
    Pacific). Requests are only ever counted from this moment; no request
    changes the colour or the line by itself.
    """
    now = time.time() if now is None else now
    real = [p for p in (active or []) if not p.get("test")]
    n = len(real)
    longest = max([float(p.get("held_min") or 0) for p in real], default=0.0)
    since = _day_start(now) if since_ts is None else float(since_ts)
    asked = asked_count(reaches, since, now)
    out = {"people": n, "longest_min": round(longest, 1), "roles_on": int(roles_on or 0),
           "asked_since_report": asked, "day_line": day_line(asked)}

    def done(colour, line, step, jump):
        out.update(colour=colour, line=line, step=step, jump=jump)
        return out

    if n and longest >= LONG_STAY_MIN:
        k = sum(1 for p in real if float(p.get("held_min") or 0) >= LONG_STAY_MIN)
        who = "Someone has" if k == 1 else "%d people have" % k
        return done("amber",
                    "%s been here %s minutes." % (who, ("%d" % int(longest)) if k == 1 else "%d or more" % LONG_STAY_MIN),
                    "InnerLight's aim is the shortest time to a real person. Watch their row in Live sessions; "
                    "the help buttons stay in front of them.",
                    "sec-live")
    if n and not roles_on:
        return done("amber",
                    "%d %s here and no one is on call." % (n, _plural(n, "person is", "people are")),
                    "Nothing is wrong yet. If someone asks for a person, they are shown 988, 911 and 211.",
                    "sec-oncall")
    if n:
        return done("green",
                    "%d %s here, and %d %s on call. Nothing needs you."
                    % (n, _plural(n, "person is", "people are"), roles_on, _plural(roles_on, "role is", "roles are")),
                    "", "sec-live")
    return done("green", "No one is here right now. Nothing needs you.", "", "sec-live")


def server_when_to_pacific(when: str) -> str:
    """Turn a stored server-clock stamp ('2026-12-17 04:14' or with seconds)
    into the founder's own time, e.g. 'Dec 16, 8:14 PM'. Stamps were written
    with the server's local clock (UTC on Render), so they are read back with
    the same clock before converting. Returns the input unchanged if unreadable."""
    s = str(when or "").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            st = time.strptime(s, fmt)
            break
        except Exception:
            st = None
    if st is None:
        return s
    try:
        ts = time.mktime(st)
    except Exception:
        return s
    return pacific_date_clock(ts)


def pacific_date_clock(ts: float) -> str:
    dt = datetime.fromtimestamp(ts, _PT)
    return "%s %d, %s" % (dt.strftime("%b"), dt.day, pacific_clock(ts))
