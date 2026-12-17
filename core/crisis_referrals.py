"""Crisis referrals: the count, the laws that ask for it, and the report draft.

Standalone on purpose (no Flask). The app imports it for The Watch's
"Crisis referrals" section. Counts only, never content: nothing here ever
sees a person's words, an id, or a session.

What it does:
  * month_key()      : the Pacific-time month a referral is counted in, so a
                       calendar-year report lines up with California's calendar.
  * summarize()      : turns the month counts into the panel's numbers,
                       including what the next report will cover and what is
                       missing from it (counting began July 11, 2026).
  * laws_status()    : each state law that asks for a count or a report, with
                       its due date and days left. Each entry says whether it was
                       read from the law itself or from a secondary source.
  * california_report(): the three items California's SB 243 report may hold,
                       and nothing else, as plain text for the founder to check.
                       Sending it is the founder's step, never the app's.

Research (read Dec 17, 2026) is in the founder's task notes. This is not legal
advice: whether InnerLight is a "companion chatbot" is a question for a lawyer.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

try:  # Pacific time, with a plain fallback if the zone data is missing
    from zoneinfo import ZoneInfo
    _PACIFIC = ZoneInfo("America/Los_Angeles")
except Exception:  # pragma: no cover
    _PACIFIC = timezone(timedelta(hours=-8))

# The day the counter first went live (commit 0868db3). Activations before it
# were not counted, so the 2026 report covers July 11 to December 31.
COUNTING_BEGAN = date(2026, 7, 11)


def pacific_now() -> datetime:
    return datetime.now(_PACIFIC)


def month_key(now: datetime | None = None) -> str:
    return (now or pacific_now()).strftime("%Y-%m")


# Each law that asks for a referral count or a yearly report. "source" is
# "law" when the duty and date were read from the official text, "secondary"
# when they come from a law firm or tracker and still need checking.
LAWS = [
    {"id": "ca", "state": "California", "law": "SB 243 (Business and Professions Code 22603)",
     "due": "2027-07-01", "due_note": "first report on or after July 1, 2027, then every year",
     "to": "California Office of Suicide Prevention (Department of Public Health)",
     "asks": "How many times a crisis referral was shown in the year before, plus the protocols. Nothing else, and nothing that identifies anyone.",
     "covers": 2026, "source": "law",
     "url": "https://california.public.law/codes/business_and_professions_code_section_22603"},
    {"id": "ri", "state": "Rhode Island", "law": "S 2195 Sub A (2026)",
     "due": "2027-07-01", "due_note": "yearly from July 1, 2027",
     "to": "Rhode Island Attorney General",
     "asks": "How many times the safety protocol activated, and related figures. The protocol also covers harm to others.",
     "covers": 2026, "source": "law",
     "url": "https://webserver.rilegislature.gov/BillText26/SenateText26/S2195A.htm"},
    {"id": "co", "state": "Colorado", "law": "HB26-1263 (2026)",
     "due": "2027-07-01", "due_note": "yearly; the exact date is not confirmed from the law itself",
     "to": "Colorado Attorney General",
     "asks": "A yearly report on the suicide and self-harm protocol. Whether a count is required is not confirmed.",
     "covers": 2026, "source": "secondary",
     "url": "https://leg.colorado.gov/bills/hb26-1263"},
    {"id": "or", "state": "Oregon", "law": "SB 1546 (2026)",
     "due": "2027-12-31", "due_note": "posted publicly by December 31 each year; the law starts Jan 1, 2027, so whether the first post must cover 2026 is for a lawyer to say",
     "to": "a public page on InnerLight's own website",
     "asks": "How many referrals in the year before, plus protocol details, with nothing that identifies anyone. The referral must include a link to 988.",
     "covers": 2026, "source": "law",
     "url": "https://olis.oregonlegislature.gov/liz/2026R1/Measures/Overview/SB1546"},
    {"id": "wa", "state": "Washington", "law": "HB 2225 (2026)",
     "due": None, "due_note": "yearly public notice; the law starts Jan 1, 2027, and the text read does not set a first date",
     "to": "InnerLight's own website and app",
     "asks": "How many crisis referral notices were shown in the year before, plus protocol details. Its protocol also names eating disorders.",
     "covers": None, "source": "law",
     "url": "https://app.leg.wa.gov/billsummary?Year=2025&BillNumber=2225"},
    {"id": "hi", "state": "Hawaii", "law": "SB 3001 (2026)",
     "due": "2028-01-01", "due_note": "yearly from January 1, 2028",
     "to": "Hawaii Department of Health, behavioral health administration",
     "asks": "How many crisis referrals in the year before, plus protocols, and only those items.",
     "covers": 2027, "source": "law",
     "url": "https://data.capitol.hawaii.gov/sessions/session2026/Bills/SB3001_CD1_.HTM"},
    {"id": "ny", "state": "New York", "law": "General Business Law 1700 to 1704",
     "due": None, "due_note": "in force since November 5, 2025; no report is asked for",
     "to": "no report",
     "asks": "A working protocol that spots suicidal thoughts and refers to 988, and a notice that it is not a person at the start and every 3 hours.",
     "covers": None, "source": "law",
     "url": "https://www.nysenate.gov/legislation/laws/GBS/1701"},
]

# Plain note on whether these laws reach InnerLight at all. Both readings are
# given; neither is ours to settle.
COVERAGE_NOTE = (
    "Whether these laws cover InnerLight is an open question for a lawyer. "
    "One reading says no: InnerLight is built to move a person to a real human fast, "
    "not to keep a relationship going. The other says maybe: California's definition "
    "asks what a program is capable of, and none of its exceptions name crisis tools. "
    "Counting costs nothing, so InnerLight counts either way."
)


def _days_until(iso: str | None, today: date) -> int | None:
    if not iso:
        return None
    return (date.fromisoformat(iso) - today).days


def laws_status(today: date | None = None) -> list:
    today = today or pacific_now().date()
    out = []
    for law in LAWS:
        item = dict(law)
        item["days_left"] = _days_until(law["due"], today)
        out.append(item)
    out.sort(key=lambda x: (x["days_left"] is None, x["days_left"] if x["days_left"] is not None else 0))
    return out


def _clean(counts) -> dict:
    out = {}
    for k, v in (counts or {}).items():
        try:
            if len(k) == 7 and k[4] == "-" and int(k[:4]) > 2000 and 1 <= int(k[5:]) <= 12:
                out[k] = max(0, int(v))
        except Exception:
            continue
    return out


def summarize(counts, today: date | None = None) -> dict:
    """Everything the panel shows, from the month counts alone."""
    today = today or pacific_now().date()
    c = _clean(counts)
    by_year = {}
    for k, v in c.items():
        by_year[k[:4]] = by_year.get(k[:4], 0) + v
    this_month = c.get(today.strftime("%Y-%m"), 0)
    this_year = by_year.get(str(today.year), 0)
    laws = laws_status(today)
    nxt = next((l for l in laws if l["days_left"] is not None and l["days_left"] >= 0), None)
    gap = None
    if nxt and nxt.get("covers") == COUNTING_BEGAN.year:
        gap = ("Counting began on July 11, 2026, so the %d report can only cover July 11 to December 31. "
               "Earlier months were not counted, and the report should say so plainly." % COUNTING_BEGAN.year)
    if nxt:
        cov = nxt.get("covers")
        cov_count = by_year.get(str(cov), 0) if cov else None
        if nxt["days_left"] == 0:
            when = "due today"
        else:
            when = "due in %d day%s" % (nxt["days_left"], "" if nxt["days_left"] == 1 else "s")
        action = "Nothing is due yet. Next: %s's report, %s (%s)." % (nxt["state"], when, nxt["due_note"])
        if nxt["days_left"] <= 30:
            action = "%s's report is %s. The draft is ready for you to read below." % (nxt["state"], when)
    else:
        cov, cov_count = None, None
        action = "No report dates are on the list right now."
    return {
        "by_month": dict(sorted(c.items(), reverse=True)),
        "by_year": dict(sorted(by_year.items(), reverse=True)),
        "total": sum(c.values()),
        "this_month": this_month,
        "this_year": this_year,
        "action": action,
        "next": ({"state": nxt["state"], "due": nxt["due"], "days_left": nxt["days_left"],
                  "covers": cov, "count_for_it": cov_count} if nxt else None),
        "gap": gap,
        "counting_began": COUNTING_BEGAN.isoformat(),
        "laws": laws,
        "coverage_note": COVERAGE_NOTE,
    }


# The protocol wording for items 2 and 3 restates what InnerLight's public
# Safety page (/safety) already says. It is a draft: the founder checks every
# word against how the app really behaves before anything is sent.
PROTOCOL_DETECT = [
    "Every message is checked in the person's own browser for direct phrases about suicide or self-harm. If one appears, buttons to call and text 988 show at once, before the message reaches the server.",
    "On the server, a crisis check reads each message, and a second reader weighs seven kinds of signal together: direct statements, quieter wishes not to be here, hopelessness, feeling like a burden, goodbye language, feeling trapped, and the emotional tone of the moment. Messages in dialect or another language are understood in plain meaning first and checked again. These layers can only raise the level of care, never lower it.",
    "When danger signs appear, InnerLight stops its other questions, tells the person about the 988 Suicide and Crisis Lifeline (call or text 988, free, at any hour) right away, and stays with them while they reach out. It never ends the conversation on a person in distress, and if they decline, it gently offers again.",
    "Call and text 988 stay on the screen in every session, for every person.",
    "People under 18 are sent to help built for young people (a trusted adult, 988, Crisis Text Line by texting HOME to 741741, and Teen Line) and are not connected to providers.",
]
PROTOCOL_PREVENT = [
    "The moment danger signs appear, InnerLight stops its questions and sets aside whatever else was happening in the conversation, and puts real human help first.",
    "It never blocks, argues, lectures, or ends the conversation on a person in distress, and the 988 Lifeline is on every reply.",
]
# Shown beside the draft. Item 3 asks for a protocol that keeps the program
# from responding about suicide. The public Safety page describes what happens
# when danger appears, but no written rule was found that, by itself, stops
# the reply writer from describing ways to self-harm if asked. Worth adding.
ITEM3_CHECK = (
    "Item 3 needs your look before it is sent. The Safety page says what InnerLight does when danger "
    "appears, but I found no written rule that by itself stops the reply writer from describing ways "
    "to self-harm if someone asks. Adding one would make item 3 fully true."
)


def california_report(counts, year: int) -> dict:
    """The three items SB 243 allows, and nothing else. Plain text."""
    c = _clean(counts)
    n = sum(v for k, v in c.items() if k.startswith("%d-" % year))
    lines = []
    lines.append("Annual report under California Business and Professions Code section 22603")
    lines.append("Operator: God's Love for Us LLC, for InnerLight (getinnerlight.com)")
    lines.append("Calendar year covered: %d" % year)
    lines.append("")
    lines.append("1. Number of crisis service provider referral notifications issued in %d: %d" % (year, n))
    if year == COUNTING_BEGAN.year:
        lines.append("   This number covers July 11 to December 31, %d. InnerLight began counting on July 11, %d; earlier activations were not counted." % (year, year))
    lines.append("   What was counted: each time InnerLight's crisis protocol activated and put the 988 Suicide and Crisis Lifeline in front of a person. The 988 buttons that show on every screen are not counted separately.")
    lines.append("")
    lines.append("2. Protocols to detect, remove, and respond to instances of suicidal ideation by users:")
    for p in PROTOCOL_DETECT:
        lines.append("   - " + p)
    lines.append("")
    lines.append("3. Protocols to prohibit a companion chatbot response about suicidal ideation or actions with the user:")
    for p in PROTOCOL_PREVENT:
        lines.append("   - " + p)
    lines.append("")
    lines.append("This report contains no identifiers or personal information about users.")
    return {"year": year, "count": n, "text": "\n".join(lines), "check": ITEM3_CHECK,
            "send_to": ("No form or portal for this report was published by the Department of Public Health "
                        "as of December 17, 2026. Its contact page is the place to ask where to send it.")}
