"""Music control and the song play log: which of the founder's songs are on,
how often each one plays, and how each one sounds, with one line at the top
that says whether anything needs the founder.

Standalone (no Flask), so it can be tested on its own. Reads only the song
list, the play log (song, lane, time) and the measurements already kept with
the songs. It never changes a song or the order songs are played in; the
Zenisys rooms are separate and untouched.
"""
from __future__ import annotations

import live_now

LANE_NAMES = {"calm": "Calm (gentle arrival)", "deepcalm": "Deep calm (settles agitation)",
              "lifting": "Lifting (raises low mood)"}
LANE_ORDER = ["calm", "deepcalm", "lifting"]
WEEK = 7 * 86400
THIN_LANE = 3          # this many songs on, or fewer, and people may hear repeats
SHARE_MIN_PLAYS = 12   # a lane needs this many plays in a week before shares mean anything
SHARE_TIMES = 2.0      # a song is "more than its share" at this many times an even share
QUIET_LUFS = -17.0     # after the level trim, a song at or below this still plays quieter
TARGET_LUFS = -16.0
CALM_BEAT_HIGH = 90.0  # a measured beat above this in a calm lane is worth a listen


def track_name(file: str) -> str:
    base = str(file).rsplit(".", 1)[0]
    lane, _, num = base.partition("_")
    return "%s %s" % (LANE_NAMES.get(lane, lane).split(" (")[0], num) if num else base


def _times(n):
    return {1: "once", 2: "twice"}.get(int(n), "%d times" % int(n))


def _epoch(r):
    try:
        return float(r.get("epoch"))
    except Exception:
        return None


def _when_pt(r):
    e = _epoch(r)
    return live_now.pacific_date_clock(e) if e else live_now.server_when_to_pacific(r.get("ts", ""))


def board(tracks: list, plays: list, loudness: dict, music: dict, now: float) -> dict:
    """tracks: [{file, lane, enabled}] from the audio folder.
    plays: [{file, lane, ts, epoch}] oldest first."""
    week = [p for p in plays if (_epoch(p) or 0) >= now - WEEK]
    by_file_week, by_file_all, last = {}, {}, {}
    for p in plays:
        f = p.get("file", "?")
        by_file_all[f] = by_file_all.get(f, 0) + 1
        e = _epoch(p)
        if e and e >= last.get(f, (0, None))[0]:
            last[f] = (e, p)
    for p in week:
        f = p.get("file", "?")
        by_file_week[f] = by_file_week.get(f, 0) + 1

    lanes = {}
    for t in tracks:
        lanes.setdefault(t["lane"], []).append(t)
    lane_rows, notes_all = [], []
    for lane in sorted(lanes, key=lambda x: (LANE_ORDER.index(x) if x in LANE_ORDER else 9, x)):
        ts = lanes[lane]
        on = [t for t in ts if t.get("enabled")]
        lane_week = sum(by_file_week.get(t["file"], 0) for t in ts)
        even = (lane_week / float(len(on))) if on else 0.0
        rows = []
        for t in sorted(ts, key=lambda x: (_num(x["file"]))):
            f = t["file"]
            lw = by_file_week.get(f, 0)
            v = {"file": f, "name": track_name(f), "lane": lane, "enabled": bool(t.get("enabled")),
                 "plays_week": lw, "plays_all": by_file_all.get(f, 0),
                 "last_pt": _when_pt(last[f][1]) if f in last else "", "notes": []}
            v["plays_line"] = "Played %s this week" % _times(lw) if lw else "Not played this week"
            v["plays_all_line"] = "%d %s in all" % (v["plays_all"], "play" if v["plays_all"] == 1 else "plays")
            if v["last_pt"]:
                v["plays_line"] += " · last %s" % v["last_pt"]
            if v["enabled"] and lane_week >= SHARE_MIN_PLAYS and even and lw >= SHARE_TIMES * even:
                v["notes"].append("Played about %.0f times as often as an even share this week." % (lw / even))
                v["over_share"] = round(lw / even, 1)
            loud = loudness.get(f) or {}
            if loud.get("result_lufs") is not None and float(loud["result_lufs"]) <= QUIET_LUFS:
                v["notes"].append("Still plays about %.0f dB quieter than the others after the level trim, because raising it more would distort it." % (TARGET_LUFS - float(loud["result_lufs"])))
            beat = (music.get(f) or {}).get("beat")
            if beat:
                v["beat_line"] = "Beat measured near %d a minute" % round(float(beat))
                if lane in ("calm", "deepcalm") and float(beat) > CALM_BEAT_HIGH:
                    v["notes"].append("Its beat measured near %d a minute, faster than most calming music; worth a listen to decide if it belongs here." % round(float(beat)))
            else:
                v["beat_line"] = "Beat not clear"
            rows.append(v)
            for n in v["notes"]:
                notes_all.append((v["name"], n))
        lane_rows.append({"lane": lane, "title": LANE_NAMES.get(lane, lane), "on": len(on), "total": len(ts),
                          "plays_week": lane_week, "tracks": rows,
                          "line": "%d of %d songs on · %s this week" % (
                              len(on), len(ts), ("played %s" % _times(lane_week)) if lane_week else "no plays")})
    return {"lanes": lane_rows, "top": _action(lane_rows, len(week)), "plays_week": len(week)}


def _num(file):
    try:
        return int(str(file).rsplit("_", 1)[1].split(".")[0])
    except Exception:
        return 0


def _action(lanes: list, week_plays: int) -> dict:
    thin = [l for l in lanes if l["total"] and l["on"] <= THIN_LANE]
    if thin:
        l = thin[0]
        return {"colour": "amber",
                "line": "Only %d %s on in %s, so people may hear the same song again." % (
                    l["on"], "song is" if l["on"] == 1 else "songs are", l["title"].split(" (")[0]),
                "step": "Turn a song back on in that style below, if you are happy with how it sounds.",
                "jump": "lane-" + l["lane"]}
    over = [(t, l) for l in lanes for t in l["tracks"] if t.get("over_share")]
    if over:
        t, l = max(over, key=lambda x: x[0]["over_share"])
        return {"colour": "amber",
                "line": "%s played about %.0f times as often as an even share this week." % (t["name"], t["over_share"]),
                "step": "Listen to it below. If it is showing up too often, turn it off for a while; you can turn it back on any time.",
                "jump": "lane-" + l["lane"]}
    on = sum(l["on"] for l in lanes)
    total = sum(l["total"] for l in lanes)
    if not week_plays:
        return {"colour": "green", "line": "%d of %d songs are on. No songs played in the last 7 days." % (on, total),
                "step": "", "jump": ""}
    return {"colour": "green", "line": "%d of %d songs are on, and plays look even this week. Nothing needs you." % (on, total),
            "step": "", "jump": ""}


def play_log(plays: list, now: float, limit: int = 300) -> dict:
    """Newest first, with Pacific times, and a mark on a play when the same
    song played within the hour before it. The log cannot tell whether it was
    the same person."""
    prev = {}
    marked = []
    for p in plays:
        e = _epoch(p)
        f = p.get("file", "?")
        again = bool(e and f in prev and e - prev[f] < 3600)
        if e:
            prev[f] = e
        marked.append({"file": f, "name": track_name(f), "lane": p.get("lane", ""),
                       "when_pt": _when_pt(p), "again_within_hour": again, "epoch": e})
    week = [m for m in marked if (m["epoch"] or 0) >= now - WEEK]
    again_week = sum(1 for m in week if m["again_within_hour"])
    counts = {}
    for m in week:
        counts[m["file"]] = counts.get(m["file"], 0) + 1
    most = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    if week:
        line = "%d %s in the last 7 days." % (len(week), "play" if len(week) == 1 else "plays")
        if again_week:
            line += " %d %s the same song again within an hour; the log cannot tell whether it was the same person." % (
                again_week, "was" if again_week == 1 else "were")
    else:
        line = "No plays in the last 7 days."
    return {"line": line, "total": len(plays), "week": len(week), "again_week": again_week,
            "most_week": [{"file": f, "name": track_name(f), "count": c} for f, c in most],
            "recent": list(reversed(marked))[:limit]}
