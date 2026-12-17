"""The study room for The Watch: what the research numbers say, and what to do next.

Standalone on purpose (no Flask). It reads the anonymous day counters the app
already keeps (the same dictionary the Watch page reads) and turns them into a
short list of checks, each with a colour, one plain line, and one next step.

Colours follow the pilot-study guidance (Mellor 2023; Lewis 2021): they are
flags, not verdicts. Red = needs attention now. Amber = worth knowing, or the
data is too thin to say. Green = no concern. Every number that sets a colour is
a starting value for the founder to confirm, written next to its reason.

Nothing here ever sees a person's words, face, or identity: day counts only.
"""
from __future__ import annotations

import html
from datetime import date, timedelta

# ---- starting values (the founder confirms or changes these) ----
PILOT_TARGET = 70          # Teare et al. 2014: about 70 for a continuous measure
EARLY_FLOOR = 20           # under this, nothing about calm can be said yet
MEASURED_FLOOR = 0.50      # under half the heart readings passing the quality check = red
QUIET_DAYS = 3             # no sessions for this many days = a flag

PAPERWORK = [
    ("criteria", "Write down, before looking at results, what counts as green, amber and red for the pilot",
     "CONSORT pilot extension, item 6c; Mellor 2023"),
    ("prereg", "Register the pilot plan on the Open Science Framework, labeled as a pilot",
     "Center for Open Science, 2025"),
    ("consent", "Make sure the consent words tell people the camera reads their pulse and face movement",
     "EU AI Act Article 50 (since Aug 2, 2026) for anyone in the EU; good practice everywhere"),
    ("harms", "Keep a harms log: anything that went wrong for a person during a session",
     "CONSORT 2025, new harms item"),
    ("public", "Note how people with lived experience shaped the study",
     "CONSORT 2025 and SPIRIT 2025, new item on patient and public involvement"),
    ("sharing", "Write a data-sharing plan: what anonymous data others may see, and how",
     "CONSORT 2025, new open-science section"),
]

_COLOURS = {
    "red": ("#FDE8EE", "#C81E4A", "Needs you now"),
    "amber": ("#FEF3C7", "#F59E0B", "Worth knowing"),
    "green": ("#E3F7EC", "#138A52", "No concern"),
}


def _sessions(d: dict) -> int:
    return max(int(d.get("sessions", 0) or 0), len(d.get("by_session", {}) or {}))


def _days(m: dict) -> list:
    return sorted(k for k in (m or {}).keys() if isinstance(k, str) and len(k) == 10 and k[4] == "-")


def study_checks(m: dict, today: date | None = None, recent_days: int = 14) -> dict:
    """Every check, worst first, plus the single next step."""
    today = today or date.today()
    all_days = _days(m)
    recent = [k for k in all_days if k >= (today - timedelta(days=recent_days - 1)).isoformat()]
    checks = []

    # 1. Fresh data
    active = [k for k in all_days if _sessions(m[k]) > 0]
    if not active:
        checks.append(dict(key="fresh", colour="amber", title="No sessions recorded yet",
                           line="The study has nothing to read until people use InnerLight.",
                           step="Nothing to do yet. The board fills in as people use the app.", jump="sec-sessperday"))
    else:
        last = date.fromisoformat(active[-1])
        gap = (today - last).days
        if gap >= QUIET_DAYS:
            checks.append(dict(key="fresh", colour="amber", title="No new sessions for %d days" % gap,
                               line="The last session was on %s." % (last.strftime("%b ") + str(last.day)),
                               step="Check that the site is up and that people can reach it.", jump="sec-sessperday"))
        else:
            checks.append(dict(key="fresh", colour="green", title="New sessions are coming in",
                               line="The last session was on %s." % (last.strftime("%b ") + str(last.day)),
                               step="", jump="sec-sessperday"))

    # 2. Heart readings that passed the quality check (last 14 days)
    tiers = {}
    for k in recent:
        for t, v in ((m[k].get("heart") or {}).get("tiers") or {}).items():
            tiers[t] = tiers.get(t, 0) + int(v or 0)
    total = sum(tiers.values())
    if total:
        measured = tiers.get("measured", 0)
        share = measured / total
        pct = round(100 * share)
        if share < MEASURED_FLOOR:
            checks.append(dict(key="heart", colour="red",
                               title="Only %d%% of heart readings passed the quality check" % pct,
                               line="%d of %d readings in the last 14 days were measured. The rest were estimated or held from an earlier value, so they should not be reported as measurements." % (measured, total),
                               step="Report only the measured readings. When the camera signal is weak, the app can ask people to rest the phone and face a light.",
                               jump="sec-heart"))
        else:
            checks.append(dict(key="heart", colour="green",
                               title="%d%% of heart readings passed the quality check" % pct,
                               line="%d of %d readings in the last 14 days were measured." % (measured, total),
                               step="Keep reporting only the measured readings.", jump="sec-heart"))
    else:
        checks.append(dict(key="heart", colour="amber", title="No heart readings yet",
                           line="They gather as people turn on the camera.", step="", jump="sec-heart"))

    # 3. Who the heart readings may be missing
    checks.append(dict(key="fair", colour="amber",
                       title="The board cannot yet see whether heart readings drop out for darker skin",
                       line="Recent studies found camera pulse readings fail far more often for the darkest skin tones: about 25 to 49 percent succeed, against 85 to 89 percent for the lightest. Readings that do pass are about as accurate.",
                       step="Your call: an optional, private skin-tone question (the 10-shade Monk scale), used only to check fairness. Until then, do not describe heart results as covering everyone.",
                       jump="sec-heart"))

    # 4. Reaching a real person (the outcome that matters most)
    sess_all = sum(_sessions(m[k]) for k in all_days)
    taps = sum(sum(int(v or 0) for v in (m[k].get("handoffs") or {}).values()) for k in all_days)
    checks.append(dict(key="human", colour="amber",
                       title="The board counts taps toward a person, not whether a person answered",
                       line="%d taps toward a person across %d sessions so far. Whether someone reached a live human is the outcome that matters most, and this board cannot see it yet." % (taps, sess_all),
                       step="A suggestion for your approval: record, with no names or words, whether a person answered and how long the wait was.",
                       jump="sec-humanreq"))

    # 5. Progress toward the pilot (start and later calm answers)
    pairs = sum(min(int(m[k].get("sam_arrival_count", 0) or 0), int(m[k].get("sam_later_count", 0) or 0)) for k in all_days)
    a_sum = sum(float(m[k].get("sam_arrival_sum", 0) or 0) for k in all_days)
    a_n = sum(int(m[k].get("sam_arrival_count", 0) or 0) for k in all_days)
    l_sum = sum(float(m[k].get("sam_later_sum", 0) or 0) for k in all_days)
    l_n = sum(int(m[k].get("sam_later_count", 0) or 0) for k in all_days)
    if pairs >= PILOT_TARGET:
        colour, title = "green", "The pilot has enough calm answers to read: %d of %d" % (pairs, PILOT_TARGET)
        step = "Read the calm change with the reminder below in mind."
    elif pairs >= EARLY_FLOOR:
        colour, title = "amber", "Early pattern only: %d of %d calm answers" % (pairs, PILOT_TARGET)
        step = "Keep collecting. Do not present the calm change as a result yet. About %d more needed." % (PILOT_TARGET - pairs)
    else:
        colour, title = "amber", "Not enough calm answers yet: %d of %d" % (pairs, PILOT_TARGET)
        step = "Keep collecting. Nothing can be said about calm yet. About %d more needed." % (PILOT_TARGET - pairs)
    line = "Counted when a person answered the wordless calm question at the start and again later."
    if a_n and l_n:
        line += " Average at the start %.1f, later %.1f, on a 1 to 5 scale." % (a_sum / a_n, l_sum / l_n)
    checks.append(dict(key="pilot", colour=colour, title=title, line=line, step=step, jump="sec-lenses",
                       progress=min(1.0, pairs / float(PILOT_TARGET))))

    # 6. Heart variability: experimental
    hv = sum(int((m[k].get("hrv") or {}).get("n", 0) or 0) for k in all_days)
    checks.append(dict(key="hrv", colour="amber",
                       title="Heart variability from a phone camera is experimental",
                       line="%d clean readings so far. Studies find beat-to-beat timing from a phone camera is not reliable enough to report yet." % hv,
                       step="Keep it on this board as an experiment. Do not present it as a finding.", jump="sec-lenses"))

    order = {"red": 0, "amber": 1, "green": 2}
    actionable = [c for c in checks if c["colour"] != "green" and c.get("step")]
    actionable.sort(key=lambda c: order[c["colour"]])
    nxt = actionable[0] if actionable else None
    counts = {k: sum(1 for c in checks if c["colour"] == k) for k in order}
    return {"checks": sorted(checks, key=lambda c: order[c["colour"]]), "next": nxt, "counts": counts,
            "pilot_target": PILOT_TARGET}


def render_html(result: dict, paperwork_done: dict | None = None) -> str:
    """The study room's top: next step, the checks, and the paperwork list."""
    e = html.escape
    done = paperwork_done or {}
    out = []
    nxt = result.get("next")
    if nxt:
        bg, edge, _ = _COLOURS[nxt["colour"]]
        out.append('<div style="background:%s;border-left:5px solid %s;border-radius:12px;padding:12px 14px;color:#1B2559;">'
                   '<div style="font-size:12px;letter-spacing:.08em;text-transform:uppercase;font-weight:800;color:%s;">Your next step</div>'
                   '<div style="font-size:16px;font-weight:800;margin-top:3px;">%s</div>'
                   '<div style="margin-top:4px;">%s</div>'
                   '<a href="#open=%s" style="display:inline-block;margin-top:8px;background:#fff;border:1px solid %s;color:#1B2559;border-radius:999px;padding:6px 14px;font-weight:700;text-decoration:none;">Open it</a></div>'
                   % (bg, edge, edge, e(nxt["title"]), e(nxt["step"]), e(nxt["jump"]), edge))
    else:
        out.append('<div style="background:#E3F7EC;border-left:5px solid #138A52;border-radius:12px;padding:12px 14px;color:#1B2559;font-weight:800;">All checks are green.</div>')
    c = result.get("counts", {})
    out.append('<div style="margin:10px 0 4px;color:#1B2559;">%d need you now &middot; %d worth knowing &middot; %d with no concern</div>'
               % (c.get("red", 0), c.get("amber", 0), c.get("green", 0)))
    for ch in result.get("checks", []):
        bg, edge, word = _COLOURS[ch["colour"]]
        bar = ""
        if "progress" in ch:
            bar = ('<div style="height:8px;background:#fff;border-radius:99px;margin-top:6px;overflow:hidden;">'
                   '<div style="height:8px;width:%d%%;background:%s;"></div></div>' % (round(100 * ch["progress"]), edge))
        step = ('<div style="margin-top:4px;"><b>Next:</b> %s</div>' % e(ch["step"])) if ch.get("step") else ""
        out.append('<div style="background:%s;border-left:4px solid %s;border-radius:10px;padding:9px 12px;margin-top:8px;color:#1B2559;">'
                   '<div><span style="font-size:11px;font-weight:800;color:%s;text-transform:uppercase;letter-spacing:.06em;">%s</span> '
                   '<b>%s</b></div><div style="margin-top:2px;">%s</div>%s%s'
                   '<a href="#open=%s" style="display:inline-block;margin-top:6px;color:#2F6BFF;font-weight:700;text-decoration:none;">Open the numbers</a></div>'
                   % (bg, edge, edge, word, e(ch["title"]), e(ch["line"]), bar, step, e(ch["jump"])))
    out.append('<div style="margin-top:10px;background:#E8F0FF;border-radius:10px;padding:9px 12px;color:#1B2559;">'
               '<b>Read every calm number with this in mind:</b> people often calm down on their own after the worst moment, '
               'so part of any change would likely have happened anyway. This board cannot yet say how much of it comes from InnerLight.</div>')
    out.append('<div style="margin-top:6px;font-size:12.5px;color:#475569;">'
               'The lines that turn a check red or amber (a %d-session pilot goal, under %d%% of pulse readings passing, '
               '%d days with no sessions) are starting suggestions for you to confirm or change.</div>'
               % (PILOT_TARGET, int(MEASURED_FLOOR * 100), QUIET_DAYS))
    # paperwork: placed right under the next-step banner so its buttons are in reach
    pw = []
    left = [p for p in PAPERWORK if not done.get(p[0])]
    pw.append('<details style="margin-top:10px;background:#F8FAFF;border:1px solid rgba(47,107,255,.2);border-radius:10px;padding:8px 12px;"%s><summary style="cursor:pointer;font-weight:800;color:#1B2559;">Study paperwork: %d of %d done%s (tap to mark items done)</summary>'
               % ("", len(PAPERWORK) - len(left), len(PAPERWORK),
                  (" &middot; next: " + e(left[0][1].lower())) if left else ""))
    for key, words, why in PAPERWORK:
        ok = bool(done.get(key))
        pw.append('<div style="display:flex;gap:10px;align-items:flex-start;padding:7px 0;border-bottom:1px solid rgba(47,107,255,.12);color:#1B2559;">'
                   '<button type="button" class="sb-pw" data-key="%s" data-done="%s" style="min-width:96px;border-radius:999px;padding:5px 10px;font-weight:700;cursor:pointer;%s">%s</button>'
                   '<div><div>%s</div><div style="font-size:12px;color:rgba(27,37,89,.65);">%s</div></div></div>'
                   % (key, "1" if ok else "0",
                      "background:#E3F7EC;color:#138A52;border:1px solid #138A52;" if ok else "background:#fff;color:#2F6BFF;border:1px solid #2F6BFF;",
                      "Done" if ok else "Mark done", e(words), e(why)))
    pw.append('</details>')
    out[1:1] = pw
    return "".join(out)
