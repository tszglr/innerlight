"""The Watch, rebuilt from the ground up (December 15, 2026; rebuilt again Dec 21 2026
in the Security room's look: night colors with a day switch, numbers you can press,
tiles instead of lists, and every tool in a window with its actions at the top).

This file holds the new frame of the founder page: the list of every tool,
the Today screen, the All tools screen, Find, the bottom bar, the look, and
the script that moves between screens. The working parts of each tool (its
forms, tables, buttons and live readings) stay where they were in
axiom_harmony_unified_app.py; this frame only wraps them.

Research behind the design (layered, Dec 15 2026): Apple and Android both
call for 3 to 5 always-visible bottom places with words under the icons;
NN/g found hidden menus are used less and found more slowly; W3C's guide
for cognitive and learning disabilities says to make the most important
features stand out; fewer menu levels are faster (Larson & Czerwinski 1998,
Graphics Interface 2026); search must be visible and forgive other words;
tap areas at least 44 pt; text contrast at least 4.5:1.
"""
import html as _h
import json as _json

# ---- the groups, in the order they appear on All tools ----
GROUPS = [
    ("test",     "Test and try",          "#0F766E", "Try InnerLight safely with simulated people."),
    ("sound",    "Sound and voices",      "#6D28D9", "Zenisys, the music and the voices."),
    ("people",   "People and providers",  "#BE185D", "Sign-ups, partners and who is ready to help."),
    ("live",     "Live now",              "#1D4ED8", "What is happening on the site right now."),
    ("safety",   "Safety",                "#B91C1C", "Emergency readiness, referrals and security."),
    ("numbers",  "Numbers",               "#0369A1", "Counts for each day, and what people said."),
    ("research", "Research",              "#4338CA", "Your Study and the science behind the numbers."),
    ("money",    "Money",                 "#15803D", "The money engine."),
    ("site",     "Site and records",      "#0E7490", "Changes, undo, team access and signing out."),
]

# ---- every tool. id: "sec-..." opens a section on this page; href: its own room ----
# name / line are plain words; words: other words that should find it in Find.
TOOLS = [
    # Test and try
    dict(id="testlab", group="test", icon="flask", href="/watch/testlab", name="Crisis Test Lab",
         line="Run test people through the real InnerLight. No real help line is ever called.",
         words="test lab crisis practice simulated person user try run check simulation testlab"),
    dict(id="sec-proving", group="test", icon="planet", name="The Proving Ground",
         line="The full simulated site of InnerLight, for investors and new ideas, kept apart from real numbers.",
         words="proving ground simulation simulated site sim investors synthetic show"),
    dict(id="simconsole", group="test", icon="sliders", href="/watch/sim", name="Research console",
         line="The control room for the full simulated site: set it up and watch it run.",
         words="sim console simulation simulated site research control"),
    dict(id="sec-demo", group="test", icon="play", name="Demonstration mode",
         line="Show the whole flow to someone, safely, with no real people involved.",
         words="demo demonstration show present presentation"),
    # Sound and voices
    dict(id="studio", group="sound", icon="bars", href="/watch/studio", name="Zenisys Soundboard",
         line="Your sound studio: shape the music made live and keep every piece.",
         words="zenisys zenysis zenesis zen music sound songs beats studio audio soundboard board"),
    dict(id="nightlab", group="sound", icon="moon", href="/watch/lab", name="Zenisys Lab",
         line="The Creator's plans, a live console and the Calm DNA of every track.",
         words="zenisys lab night studio calm dna creator console music enter"),
    dict(id="voices", group="sound", icon="mic", href="/watch/voices", name="Voices",
         line="Hear every voice the site offers, and hide any that does not feel right.",
         words="voices voice speak speaking accents read aloud women men languages"),
    dict(id="sec-music", group="sound", icon="note", name="Music control",
         line="Listen to any track, and switch any track off.",
         words="music tracks songs switch off mute listen library"),
    dict(id="sec-playlog", group="sound", icon="list", name="Song play log",
         line="Every track that played, and when.",
         words="plays played play log history songs tracks"),
    # People and providers
    dict(id="sec-vetting", group="people", icon="check-person", name="Vetting",
         line="See who signed up to help, and check each provider before anyone reaches them.",
         words="signups sign ups join providers approve applications vet vetting new"),
    dict(id="sec-humanreq", group="people", icon="hand", name="Asked for a person",
         line="Everyone who reached the point of wanting a human, newest first.",
         words="human person handoff connect reach asked help"),
    dict(id="sec-oncall", group="people", icon="phone", name="On call right now",
         line="Who is ready to take a person right now.",
         words="on call oncall available ready schedule providers"),
    dict(id="sec-partners", group="people", icon="people", name="Partners",
         line="The providers and attorneys who receive people.",
         words="partners providers attorneys lawyers doctors counselors"),
    dict(id="sec-pvoices", group="people", icon="chat", name="Partner voices",
         line="Notes partners send back about the handoff, never about a person.",
         words="partner voices suggestions feedback notes field"),
    # Live now
    dict(id="sec-field", group="live", icon="sparkle", name="Lights in the room",
         line="Each light is a person being held right now, shown without names.",
         words="lights room now live people field held"),
    dict(id="sec-live", group="live", icon="pulse", name="Live sessions",
         line="Heart and face readings for sessions happening now.",
         words="live sessions biometric heart face monitor real time now"),
    dict(id="sec-room", group="live", icon="lanes", name="The room now",
         line="The music lanes ready to play, and what the room did today.",
         words="room lanes today music ready"),
    dict(id="sec-nightlog", group="live", icon="clock", name="Night log",
         line="Recent moments, told without names.",
         words="night log events feed moments recent"),
    dict(id="sec-personby", group="live", icon="rows", name="Today, person by person",
         line="Each anonymous session today, one row each.",
         words="person by person sessions today anonymous people rows"),
    # Safety
    dict(id="sec-exigent", group="safety", icon="siren", name="Exigent circumstances",
         line="Emergency dispatch readiness, and its switches.",
         words="exigent circumstances emergency readiness 911 dispatch danger"),
    dict(id="sec-referrals", group="safety", icon="doc", name="Crisis referrals",
         line="The count of crisis referrals for the state report.",
         words="crisis referrals 988 state report count"),
    dict(id="sec-security", group="safety", icon="shield", href="/watch/security", name="Security",
         line="What to do now, every attempt with its full evidence, and the attorney package.",
         words="security attacks hackers threats walls legal package investigation attorney robots scans evidence sign-ins passwords"),
    # Numbers
    dict(id="sec-ledger", group="numbers", icon="table", name="Daily ledger",
         line="The last fourteen days, one row for each day.",
         words="daily ledger metrics numbers stats overview days table"),
    dict(id="sec-sessperday", group="numbers", icon="chart", name="Sessions per day",
         line="A bar for each day's sessions.",
         words="sessions per day chart graph bars"),
    dict(id="sec-trackreact", group="numbers", icon="heart", name="Track reactions",
         line="How people reacted to each track.",
         words="track reactions liked disliked music research"),
    dict(id="sec-said", group="numbers", icon="quote", name="What people said",
         line="Words from real sessions, never tied to anyone.",
         words="what people said quotes words feedback voices sessions"),
    # Research
    dict(id="study", group="research", icon="book", href="/admin/study", name="Founder's Study",
         line="Study any situation with real sources, and the policy issues real cases raise.",
         words="study founder legal medical law research cases"),
    dict(id="courts", group="research", icon="scale", href="/watch/courts", name="Court records search",
         line="Search real court opinions, federal filings and oral arguments on CourtListener.",
         words="court courts courtlistener case law cases opinions judges filings dockets pacer recap oral arguments legal search lawsuit decision precedent"),
    dict(id="casereview", group="research", icon="target", href="/watch/case-review", name="Case review",
         line="Every real case read for you, with next steps you pick.",
         words="case review cases reviewed findings next steps companies agencies complaints partners waiting automatic"),
    dict(id="sec-heart", group="research", icon="heart-line", name="Heart signal coverage",
         line="How many heart readings were measured, estimated or held.",
         words="heart signal coverage bpm research integrity"),
    dict(id="sec-lenses", group="research", icon="eye", name="Three-lens calm reading",
         line="Body, face and self-report, side by side.",
         words="three lens calm reading body face self report slider hrv"),
    dict(id="sec-subzones", group="research", icon="target", name="Biometric sub-zones",
         line="The experimental face areas, and how often they agree.",
         words="biometric sub zones subzones face frontier"),
    dict(id="sec-scimethod", group="research", icon="steps", name="Scientific method",
         line="Where the study stands, step by step.",
         words="scientific method science study steps"),
    dict(id="sec-research-basis", group="research", icon="books", name="Research basis",
         line="The research behind every number on this page.",
         words="research basis sources papers science"),
    # Money
    dict(id="sec-dispatch", group="money", icon="coin", name="Dispatch",
         line="The monetary engine (Principle 7).",
         words="dispatch money engine monetary payments income revenue funds principle 7"),
    # Site and records
    dict(id="sec-updates", group="site", icon="news", name="Site update log",
         line="Every change to the site, and why.",
         words="update log updates changes history pushes"),
    dict(id="sec-adminlog", group="site", icon="undo", name="Admin activity & undo",
         line="What was changed in The Watch, and a way to undo it.",
         words="admin activity undo master key journal changes"),
    dict(id="sec-team", group="site", icon="key", name="Team access",
         line="Add people to The Watch and the Study.",
         words="team access add people grant link invite"),
    dict(id="signout", group="site", icon="door", href="/admin/logout", name="Sign out",
         line="Leave The Watch on this device.",
         words="sign out log out logout leave exit"),
]

# Shown on Today until he pins his own (a sensible start; one tap changes it).
DEFAULT_PINS = ["sec-vetting", "sec-live", "sec-updates", "study"]

# Old addresses keep working: old hashes and old section ids open the new screens.
OLD_HASHES = {
    "overview": "sec-ledger", "live": "sec-live", "music": "sec-music", "people": "sec-personby",
    "vetting": "sec-vetting", "partners": "sec-partners", "demo": "sec-demo", "security": "sec-security",
    "research": "sec-scimethod", "exigent": "sec-exigent", "dispatch": "sec-dispatch", "oncall": "sec-oncall",
    "updatelog": "sec-updates", "adminactivity": "sec-adminlog", "teamaccess": "sec-team",
    "provingground": "sec-proving", "voicesroom": "voices",
}

_ICONS = {
    "flask": '<path d="M9 3h6M10 3v6L4.5 18.5A2 2 0 0 0 6.2 21.5h11.6a2 2 0 0 0 1.7-3L14 9V3"/><path d="M7.5 15h9"/>',
    "bars": '<path d="M4 10v4M8 7v10M12 4v16M16 8v8M20 11v2"/>',
    "planet": '<circle cx="12" cy="12" r="5"/><path d="M3 15c4 2 14-2 18-6"/>',
    "sliders": '<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
    "play": '<circle cx="12" cy="12" r="9"/><path d="M10 8.5l5 3.5-5 3.5z"/>',
    "moon": '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
    "mic": '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
    "note": '<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>',
    "list": '<path d="M8 6h12M8 12h12M8 18h12M4 6h0M4 12h0M4 18h0"/>',
    "check-person": '<circle cx="9" cy="8" r="4"/><path d="M2 21c0-4 3-6 7-6s7 2 7 6M16 11l2 2 4-4"/>',
    "hand": '<path d="M8 13V5.5a1.5 1.5 0 0 1 3 0V12M11 11V4a1.5 1.5 0 0 1 3 0v7M14 11V5.5a1.5 1.5 0 0 1 3 0V14c0 4-3 7-7 7-3 0-5-2-6-4l-2-4a1.5 1.5 0 0 1 2.6-1.5L6 13"/>',
    "phone": '<path d="M5 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2z"/>',
    "people": '<circle cx="8" cy="8" r="3.5"/><circle cx="17" cy="9" r="3"/><path d="M1.5 20c0-3.5 3-5.5 6.5-5.5s6.5 2 6.5 5.5M15 14.5c3.5 0 7 1.5 7 5"/>',
    "chat": '<path d="M4 5h16v11H9l-5 4z"/>',
    "sparkle": '<path d="M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2z"/>',
    "pulse": '<path d="M2 12h4l3-7 4 14 3-7h6"/>',
    "lanes": '<path d="M3 7h18M3 12h12M3 17h7"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "rows": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M3 14h18"/>',
    "siren": '<path d="M6 18v-6a6 6 0 0 1 12 0v6M4 18h16v3H4zM12 2v2M4 6l1.5 1.5M20 6l-1.5 1.5"/>',
    "doc": '<path d="M6 2h9l5 5v15H6z"/><path d="M14 2v6h6M9 13h8M9 17h6"/>',
    "shield": '<path d="M12 2l8 3v6c0 5-3.5 9-8 11-4.5-2-8-6-8-11V5z"/><path d="M9 12l2 2 4-4"/>',
    "table": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M9 4v16"/>',
    "chart": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    "heart": '<path d="M12 21s-8-5-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 10c0 6-8 11-8 11z"/>',
    "quote": '<path d="M7 7h4v6c0 2-1 4-4 4M15 7h4v6c0 2-1 4-4 4"/>',
    "scale": '<path d="M12 3v18M7 21h10M5 7h14M12 5l-7 2M12 5l7 2"/><path d="M5 7l-3 7a3 3 0 0 0 6 0z"/><path d="M19 7l-3 7a3 3 0 0 0 6 0z"/>',
    "book": '<path d="M4 4h7a2 2 0 0 1 2 2v14a2 2 0 0 0-2-2H4zM20 4h-5a2 2 0 0 0-2 2v14a2 2 0 0 1 2-2h5z"/>',
    "heart-line": '<path d="M12 21s-8-5-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 10c0 6-8 11-8 11z"/><path d="M6 12h3l1.5-2 2 4 1.5-2h4"/>',
    "eye": '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
    "steps": '<path d="M4 20h5v-5h5v-5h5V5"/>',
    "books": '<path d="M5 3h4v18H5zM10 3h4v18h-4zM15.5 4l3.8-1 3 17.5-3.8 1z"/>',
    "coin": '<circle cx="12" cy="12" r="9"/><path d="M15 9a3 3 0 0 0-3-1.5c-1.7 0-3 .9-3 2.2 0 3 6 1.6 6 4.6 0 1.3-1.3 2.2-3 2.2a3 3 0 0 1-3-1.5M12 6v1.5M12 16.5V18"/>',
    "news": '<path d="M4 5h13v14H6a2 2 0 0 1-2-2zM17 9h3v8a2 2 0 0 1-2 2"/><path d="M7 9h7M7 13h7M7 16h4"/>',
    "undo": '<path d="M9 14L4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/>',
    "key": '<circle cx="7.5" cy="15.5" r="4.5"/><path d="M11 12l9-9M17 6l3 3M14 9l2 2"/>',
    "door": '<path d="M14 3H5v18h9M10 12h11M17 8l4 4-4 4"/>',
    "home": '<path d="M3 11l9-8 9 8M5 9.5V21h14V9.5"/><path d="M10 21v-6h4v6"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
    "grid": '<rect x="3" y="3" width="7.5" height="7.5" rx="1.5"/><rect x="13.5" y="3" width="7.5" height="7.5" rx="1.5"/><rect x="3" y="13.5" width="7.5" height="7.5" rx="1.5"/><rect x="13.5" y="13.5" width="7.5" height="7.5" rx="1.5"/>',
    "help": '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .8-1 1.5V14M12 17.5h0"/>',
}


def icon(name, size=24, stroke="currentColor", width=2):
    return ('<svg class="ic" width="%d" height="%d" viewBox="0 0 24 24" fill="none" stroke="%s" stroke-width="%s" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg>'
            % (size, size, stroke, width, _ICONS.get(name, _ICONS["grid"])))


# Group colours are CSS variables, so every group reads well in night and in day colours.
_GCOLOR = {g[0]: "var(--g-%s)" % g[0] for g in GROUPS}
_BYID = {t["id"]: t for t in TOOLS}

# The rooms he uses most: big buttons at the top of Today.
ROOMS = [
    ("testlab", "flask", "Crisis Test Lab", "Run test people through the real InnerLight."),
    ("studio", "bars", "Zenisys", "The Soundboard: shape the music made live."),
    ("sec-security", "shield", "Security", "What to do now, and the attorney package."),
    ("casereview", "target", "Case review", "Every real case, read for you."),
    ("study", "book", "Founder's Study", "Study any situation with real sources."),
    ("sec-live", "pulse", "Live sessions", "Who is in a session right now."),
]


def _href(t):
    return t.get("href") or ("#open=" + t["id"])


def _row(t, extra_cls=""):
    """One tool as a tile; the whole tile is the button."""
    e = _h.escape
    ext = ' data-ext="1"' if t.get("href") else ""
    return ('<a class="w-row%s" href="%s" data-tool="%s"%s style="--tc:%s">'
            '<span class="w-ric">%s</span>'
            '<span class="w-rtx"><b>%s</b><small>%s</small></span>'
            '<span class="w-go" aria-hidden="true">&rsaquo;</span></a>'
            % (extra_cls, e(_href(t)), e(t["id"]), ext, _GCOLOR[t["group"]],
               icon(t["icon"]), e(t["name"]), e(t["line"])))


def tool_head(tool_id):
    """A tool opens in its own window. Its actions sit at the very top:
    back to The Watch, the tool's name and one plain line, and Pin."""
    t = _BYID[tool_id]
    e = _h.escape
    return ('<section class="tool" id="tool-%s" data-tool="%s" style="--tc:%s" role="dialog" aria-modal="true" aria-labelledby="tt-%s">'
            '<div class="t-head">'
            '<a class="t-back" href="#today" data-back="1">&lsaquo; The Watch</a>'
            '<div class="t-title"><span class="t-ic">%s</span>'
            '<div><h1 id="tt-%s">%s</h1><p>%s</p></div></div>'
            '<button type="button" class="t-pin" data-pin="%s" aria-pressed="false">'
            '<span class="pin-off">&#9734; Pin to Today</span><span class="pin-on">&#9733; Pinned</span></button>'
            '</div><div class="t-body">'
            % (e(tool_id), e(tool_id), _GCOLOR[t["group"]], e(tool_id), icon(t["icon"], 26),
               e(tool_id), e(t["name"]), e(t["line"]), e(tool_id)))


TOOL_CLOSE = "</div></section>"


def _board():
    """Every room and tool, in tiles, with a filter for each group."""
    e = _h.escape
    seg = ['<button type="button" class="on" data-g="all">All</button>']
    for key, name, _c, _l in GROUPS:
        seg.append('<button type="button" data-g="%s">%s</button>' % (key, e(name)))
    tiles = []
    for key, name, _c, _l in GROUPS:
        for t in [x for x in TOOLS if x["group"] == key]:
            tiles.append(_row(t).replace('class="w-row"', 'class="w-row" data-g="%s"' % key, 1))
    return ('<section class="panel board" id="board" aria-labelledby="h-board">'
            '<div class="ph"><h2 id="h-board">Every room and tool <span class="sub" id="boardCount">%d</span></h2></div>'
            '<div class="w-seg" id="w-seg" role="group" aria-label="Show one group">%s</div>'
            '<div class="w-tiles" id="w-tiles">%s</div>'
            '<div class="empty" id="w-none" hidden>Nothing matched those words. Spelling does not have to be perfect: try one word, like &ldquo;music&rdquo; or &ldquo;money&rdquo;.</div>'
            '</section>' % (len(TOOLS), "".join(seg), "".join(tiles)))


def tools_page():
    # Every tool now sits on Today in tiles (no second list of the same tools).
    return ""


def find_page():
    # Find is the search box in the header; it filters the tiles in place.
    return ""


def today_page(kpi_cards):
    e = _h.escape
    rooms = []
    for tid, ic, name, line in ROOMS:
        t = _BYID[tid]
        rooms.append('<a class="room" href="%s" data-tool="%s"%s style="--tc:%s"><span class="w-ric">%s</span>'
                     '<span><b>%s</b><small>%s</small></span></a>'
                     % (e(_href(t)), e(tid), ' data-ext="1"' if t.get("href") else "", _GCOLOR[t["group"]],
                        icon(ic, 24), e(name), e(line)))
    return (
        '<div class="w-view open" id="v-today">'
        # 1. what needs him, and his rooms, all the way at the top
        '<div class="row r1">'
        '<section class="panel w-needs" aria-labelledby="h-needs"><div class="ph"><h2 id="h-needs">Needs you now</h2>'
        '<span class="sub" id="w-date"></span></div>'
        '<div id="w-needs-list" class="w-needs-list"><div class="w-calm">Checking&hellip;</div></div></section>'
        '<section class="panel" aria-labelledby="h-rooms"><div class="ph"><h2 id="h-rooms">Your rooms</h2></div>'
        '<div class="rooms">' + "".join(rooms) + '</div></section>'
        '</div>'
        # 2. every number opens what it counts
        '<div class="nums w-nums" role="group" aria-label="The last fourteen days. Press a number to see what it counts.">' + kpi_cards + '</div>'
        # 3. every room and tool in tiles, with his own shortcuts beside them
        '<div class="row r3">' + _board() +
        '<div class="side">'
        '<section class="panel" aria-labelledby="h-pins"><div class="ph"><h2 id="h-pins">Pinned</h2></div>'
        '<div class="w-rows" id="w-pins"></div><p class="small">Press &ldquo;Pin to Today&rdquo; at the top of any tool to keep it here.</p></section>'
        '<section class="panel" id="w-recent-card" aria-labelledby="h-recent"><div class="ph"><h2 id="h-recent">Opened lately</h2></div>'
        '<div class="w-rows" id="w-recent"></div></section>'
        '</div></div>'
        '<p class="small vow">Every light is a person. Nothing on this page can identify them. '
        'The Watch never scores distress. It only keeps company.</p>'
        '</div>')


# ---- At a glance: every number opens what it counts (Dec 16 2026) ----
GLANCE = [
    # key, label, small line, colour, unit, how the total is made, line, related tools
    ("sess",  "Sessions",       "last 14 days",        "var(--violet)", "",    "sum",
     "Each day's sessions. A session is one person's visit to InnerLight.",
     ["sec-sessperday", "sec-personby", "sec-ledger"]),
    ("first", "To first sound", "lower is better",     "var(--accent)", "s",   "avg",
     "How long it took, on average, from arriving to hearing the first sound. Lower is better.",
     ["sec-room", "sec-music", "sec-ledger"]),
    ("msgs",  "Messages",       "last 14 days",        "var(--act)", "",    "sum",
     "Each day's messages people typed or spoke to InnerLight. Counts only, never the words.",
     ["sec-personby", "sec-ledger"]),
    ("heart", "Avg heart rate", "bpm seen",            "var(--look)", " bpm", "avg",
     "The average heart rate the camera read each day, in beats a minute.",
     ["sec-heart", "sec-lenses", "sec-live"]),
    ("hand",  "Human handoffs", "bridges to a person", "var(--ok)", "",    "sum",
     "Each day's taps that bridged a person to a human, and where they went.",
     ["sec-humanreq", "sec-referrals", "sec-oncall"]),
]


def _day_label(key):
    try:
        import datetime as _dt
        d = _dt.date(int(key[0:4]), int(key[5:7]), int(key[8:10]))
        return d.strftime("%a, %b ") + str(d.day)
    except Exception:
        return key


def _fmt(v, unit):
    if v is None:
        return "&mdash;"
    if unit == "s":
        return "%.1fs" % v
    if unit == " bpm":
        return "%.0f bpm" % v
    return str(int(v))


def _since_label(key, long=False):
    try:
        import datetime as _dt
        d = _dt.date(int(key[0:4]), int(key[5:7]), int(key[8:10]))
        return d.strftime("%B " if long else "%b ") + str(d.day) + (d.strftime(", %Y") if long else "")
    except Exception:
        return str(key)


def glance_tiles(totals, alltime=None):
    """The six numbers. Each is a button. totals: key -> formatted text.
    alltime (Dec 22 2026): key -> (count, first day recorded), shown under the
    14-day number as an all-time total since that first day."""
    e = _h.escape
    alltime = alltime or {}
    out = ['<a class="num w-kpi" href="#open=sec-live" data-kpi="live" style="--kc:var(--look)">'
           '<span class="go">&rsaquo;</span><span class="n"><span id="kpi-live-n">0</span></span>'
           '<span class="t">Live right now</span><span class="kpi-s">people in a session</span></a>']
    ids = {"sess": "kpi-sess", "first": "kpi-first", "msgs": "kpi-msgs", "heart": "kpi-heart", "hand": "kpi-hand"}
    for key, label, sub, col, unit, how, line, rel in GLANCE:
        out.append('<a class="num w-kpi" href="#n=%s" data-kpi="%s" style="--kc:%s">'
                   '<span class="go">&rsaquo;</span><span class="n"><span id="%s">%s</span></span>'
                   '<span class="t">%s</span><span class="kpi-s">%s</span>%s</a>'
                   % (key, key, col, ids[key], totals.get(key, "&mdash;"), e(label), e(sub),
                      ('<span class="kpi-all">All time: <b>{:,}</b> since {}</span>'.format(alltime[key][0], e(_since_label(alltime[key][1])))
                       if key in alltime and alltime[key][1] else "")))
    return "".join(out)


ALLTIME_LINE = {
    "sess": "Since {since}, InnerLight has held {n} sessions. A session is one visit, so a person who came back twice counts twice.",
    "hand": "Since {since}, people tapped toward a real person {n} times: a provider, 988 or another human bridge.",
}


def glance_views(days, series, totals, extra=None, alltime=None):
    """One window for each number: the 14 days, newest first, each with a bar,
    then the tools that hold the full detail. With alltime, the window also
    opens with the all-time total and one plain sentence ready to copy."""
    e = _h.escape
    extra = extra or {}
    alltime = alltime or {}
    out = []
    for key, label, sub, col, unit, how, line, rel in GLANCE:
        vals = series.get(key, {})
        nums = [v for v in vals.values() if v is not None]
        top = max(nums + [0]) or 1
        rows = []
        for d in days:
            v = vals.get(d)
            w = 0 if not v else max(4, int(round(100.0 * v / top)))
            rows.append('<div class="g-day"><span class="g-d">%s</span>'
                        '<span class="g-bar"><i style="width:%d%%"></i></span>'
                        '<b class="g-v">%s</b></div>' % (_day_label(d), w, _fmt(v, unit) if v is not None else "&mdash;"))
        if not rows:
            rows.append('<div class="w-calm">Nothing recorded in the last 14 days yet.</div>')
        tot_word = "Last 14 days" if how == "sum" else "Average across the 14 days"
        links = "".join(_row(_BYID[t]) for t in rel if t in _BYID)
        out.append(
            '<div class="w-view g-view" id="v-n-%s" style="--tc:%s" role="dialog" aria-modal="true" aria-labelledby="gt-%s">'
            '<div class="t-head"><a class="t-back" href="#today" data-back="1">&lsaquo; The Watch</a>'
            '<div class="t-title"><div><h1 id="gt-%s">%s</h1><p>%s</p></div></div></div>'
            '<div class="t-body">'
            '<div class="g-total"><span>%s</span><b>%s</b></div>%s'
            '<section class="panel"><div class="ph"><h2>Day by day</h2><span class="sub">Newest first. Counts only, never names.</span></div>'
            '<div class="g-days">%s</div>%s</section>'
            '<section class="panel"><div class="ph"><h2>The full detail</h2><span class="sub">The tools that hold everything behind this number.</span></div>'
            '<div class="w-rows">%s</div></section></div></div>'
            % (key, col, key, key, e(label), e(line), tot_word, totals.get(key, "&mdash;"), _alltime_box(key, alltime), "".join(rows),
               extra.get(key, ""), links))
    return "".join(out)


def _alltime_box(key, alltime):
    if key not in alltime or not alltime[key][1]:
        return ""
    e = _h.escape
    n, first = alltime[key]
    sent = ALLTIME_LINE.get(key, "").format(since=_since_label(first, True), n="{:,}".format(n))
    return ('<div class="g-total g-all"><span>All time, since %s</span><b>%s</b></div>'
            '<section class="panel g-copy"><div class="ph"><h2>Ready to copy</h2>'
            '<span class="sub">For an application or a report. Counted from the first day the site recorded.</span></div>'
            '<p class="g-sent" id="g-sent-%s">%s</p>'
            '<button type="button" class="b sm" data-copy="g-sent-%s">Copy this sentence</button></section>'
            % (e(_since_label(first, True)), "{:,}".format(n), key, e(sent), key))


def top_bar():
    return (
        '<header class="top w-top"><div class="top-in">'
        '<h1 class="w-brand">The Watch</h1>'
        '<span class="live" id="w-live"><span id="statusText">all quiet</span></span>'
        '<span class="w-clock" id="clock">&mdash;</span>'
        '<span class="grow"></span>'
        '<input class="search" id="w-q" type="search" autocomplete="off" autocapitalize="off" spellcheck="false" '
        'placeholder="Find a tool: music, sign-ups, money" aria-label="Find a tool">'
        '<button class="ibtn" id="theme" type="button" aria-label="Switch between night and day colors">Day colors</button>'
        '<button class="ibtn" id="w-helpbtn" type="button" aria-expanded="false">Help</button>'
        '</div></header>'
        '<div class="panel w-help" id="w-help" hidden>'
        '<div class="ph"><h2>How The Watch works</h2><span class="grow"></span><button type="button" class="b sm" id="w-helpclose">Close help</button></div>'
        '<p><b>At the top</b> is what needs you now, with one button each, and your rooms.</p>'
        '<p><b>Every number</b> is a button. It opens what it counts, day by day.</p>'
        '<p><b>Every room and tool</b> sits in tiles. Press a group to see only that group, or type a word in Find at the top. Spelling does not have to be perfect.</p>'
        '<p><b>A tool</b> opens in its own window, with its actions at the top: back to The Watch, and Pin to Today.</p>'
        '<p><b>Day colors</b> switches between night and day colors in every room.</p>'
        '<p><b>The five buttons</b> are always there: <span class="w-only-phone">at the bottom of your phone</span><span class="w-only-computer">down the left side on a computer</span>.</p>'
        '<p><a href="/admin/logout">Sign out of The Watch</a></p>'
        '</div>')


def bottom_bar():
    items = [("today", "#today", "home", "Today", ""),
             ("testlab", "/watch/testlab", "flask", "Test Lab", "lab"),
             ("studio", "/watch/studio", "bars", "Zenisys", "zen"),
             ("security", "/watch/security", "shield", "Security", ""),
             ("tools", "#tools", "grid", "All tools", "")]
    out = ['<nav class="w-bar" aria-label="The Watch">']
    for key, href, ic, label, cls in items:
        out.append('<a href="%s" class="w-tab %s" data-tab="%s"%s>%s<span>%s</span></a>'
                   % (href, cls, key, ' data-ext="1" data-tool="%s"' % ("sec-security" if key == "security" else key) if href.startswith("/") else "",
                      icon(ic, 24), label))
    out.append('</nav>')
    return "".join(out)


def tools_json():
    data = [dict(id=t["id"], g=t["group"], n=t["name"], l=t["line"], w=t["words"], h=_href(t),
                 x=1 if t.get("href") else 0, c=_GCOLOR[t["group"]], i=icon(t["icon"])) for t in TOOLS]
    return (_json.dumps({"tools": data, "pins": DEFAULT_PINS, "old": OLD_HASHES})
            .replace("</", "<\\/"))


# ---------------------------------------------------------------------------
# The look: the Security room's colours, buttons, tiles and windows (shared in
# watch_night.py), then the parts only this page has, then night colours for
# the working parts inside each tool (their forms, tables and readings).
# ---------------------------------------------------------------------------
import watch_night as _wn

_SHELL_CSS = r"""
 :root,[data-theme="night"]{ --g-test:#22d3ee; --g-sound:#a78bfa; --g-people:#ff6fb5; --g-live:#5b9dff; --g-safety:#ff4d8d;
   --g-numbers:#38bdf8; --g-research:#818cf8; --g-money:#34e0a1; --g-site:#2dd4bf; }
 [data-theme="day"]{ --g-test:#0e7490; --g-sound:#6d28d9; --g-people:#be185d; --g-live:#1d4ed8; --g-safety:#d1135a;
   --g-numbers:#0369a1; --g-research:#4338ca; --g-money:#0f8a5f; --g-site:#0f766e; }
 html{ -webkit-text-size-adjust:100%; }
 body{ background:var(--bg) !important; color:var(--ink) !important; font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Arial,sans-serif !important; font-size:16px; }
 body::after{ display:none !important; }
 .page{ max-width:1280px !important; margin:0 auto; padding:0 16px 110px !important; }
 header.w-top{ display:block; padding:env(safe-area-inset-top) 0 0; margin:0 -16px 14px; }
 .w-brand{ font-size:21px; margin:0 6px 0 4px; white-space:nowrap; font-weight:800; letter-spacing:0; font-family:inherit; color:var(--ink); }
 .w-clock{ color:var(--soft); font-size:13.5px; font-variant-numeric:tabular-nums; white-space:nowrap; }
 .w-help{ margin:0 0 14px; } .w-help p{ margin:8px 0; font-size:15px; }
 /* screens and windows */
 .w-view{ display:none; } .w-view.open{ display:block; }
 #v-today .r1{ grid-template-columns:1.25fr 1fr; }
 #v-today .r3{ grid-template-columns:1fr 330px; align-items:start; }
 .w-needs-list{ display:grid; gap:8px; }
 .w-need{ display:flex; align-items:center; gap:12px; min-height:60px; padding:10px 12px; border-radius:14px; text-decoration:none;
   background:var(--panel2); color:var(--ink); border:1px solid var(--line); border-left:5px solid var(--tc,var(--look)); }
 .w-need.act{ background:var(--act-bg); border-color:var(--act); } .w-need.look{ background:var(--look-bg); border-color:var(--look); }
 .w-need .n{ font-size:26px; font-weight:900; color:var(--tc,var(--look)); min-width:34px; text-align:center; }
 .w-need .t{ flex:1; font-size:15.5px; font-weight:700; } .w-need .t small{ display:block; font-size:13.5px; color:var(--soft); font-weight:400; margin-top:2px; }
 .w-need .btn{ background:var(--tc,var(--look)); color:#fff; font-weight:900; font-size:14px; border-radius:10px; padding:9px 13px; white-space:nowrap; }
 [data-theme="night"] .w-need .btn{ color:#0b1026; }
 .w-calm{ display:flex; align-items:center; gap:10px; font-size:16px; padding:6px 2px; }
 .w-calm .ok{ width:28px; height:28px; border-radius:50%; background:var(--ok-bg); color:var(--ok); display:inline-flex; align-items:center; justify-content:center; font-weight:900; }
 .rooms{ display:grid; grid-template-columns:1fr 1fr; gap:8px; }
 .room{ display:flex; align-items:center; gap:10px; min-height:64px; padding:10px 12px; border-radius:14px; background:var(--panel2); border:1px solid var(--line);
   border-top:4px solid var(--tc); color:var(--ink); text-decoration:none; }
 .room:hover{ border-color:var(--tc); }
 .room b{ display:block; font-size:15.5px; } .room small{ display:block; font-size:12.5px; color:var(--soft); line-height:1.3; }
 .w-ric{ flex:none; width:40px; height:40px; border-radius:12px; display:flex; align-items:center; justify-content:center; color:var(--tc); background:var(--panel); border:1px solid var(--line); }
 /* numbers: each one a button */
 .w-nums{ grid-template-columns:repeat(6,1fr); }
 a.num{ display:block; text-decoration:none; color:var(--ink); }
 a.num .n{ color:var(--kc); }
 a.num .kpi-s{ display:block; font-size:12.5px; color:var(--faint); }
 a.num .kpi-all{ display:block; font-size:12.5px; color:var(--soft); margin-top:4px; padding-top:4px; border-top:1px solid var(--line); }
 a.num .kpi-all b{ color:var(--ink); }
 .g-total.g-all{ border-color:var(--ok); }
 .g-sent{ font-size:15.5px; margin:0 0 10px; background:var(--panel2); border-radius:12px; padding:10px 12px; }
 a.num:hover{ border-color:var(--kc); }
 a.num .dot{ display:none; }
 /* every room and tool, in tiles */
 .w-seg{ display:flex; flex-wrap:wrap; gap:6px; margin:0 0 10px; }
 .w-seg button{ min-height:38px; border-radius:999px; border:1px solid var(--line); background:var(--panel2); color:var(--soft); font-weight:800; font-size:13.5px; cursor:pointer; padding:0 12px; }
 .w-seg button.on{ background:var(--accent-bg); border-color:var(--accent); color:var(--accent); }
 .w-tiles{ display:grid; grid-template-columns:repeat(3,1fr); gap:10px; }
 .w-rows{ display:grid; gap:8px; }
 .w-row{ display:flex; align-items:center; gap:10px; min-height:64px; padding:10px 12px; border-radius:14px; background:var(--panel2);
   border:1px solid var(--line); border-top:4px solid var(--tc); text-decoration:none; color:var(--ink); min-width:0; }
 .w-rows .w-row{ border-top:1px solid var(--line); border-left:4px solid var(--tc); }
 .w-row:hover{ border-color:var(--tc); }
 .w-rtx{ flex:1; min-width:0; } .w-rtx b{ display:block; font-size:15px; font-weight:800; }
 .w-rtx small{ display:block; font-size:13px; line-height:1.3; color:var(--soft); margin-top:2px; }
 .w-go{ font-size:22px; color:var(--faint); font-weight:700; }
 .w-empty{ font-size:14px; color:var(--soft); }
 .vow{ text-align:center; margin:18px 0 0; }
 /* a tool, and each number's day-by-day screen, open in a window with its actions at the top */
 .tool{ display:none; }
 .tool.open, .g-view.open{ display:block; position:fixed; top:0; right:0; bottom:0; width:min(1000px,100%); z-index:90; overflow-y:auto;
   -webkit-overflow-scrolling:touch; background:var(--bg); border-left:1px solid var(--line); box-shadow:0 0 0 100vmax rgba(5,8,22,.55); padding:0 0 60px; }
 body.w-tool-open{ overflow:hidden; }
 .t-head{ position:sticky; top:0; z-index:3; display:flex; align-items:center; gap:10px; flex-wrap:wrap; background:var(--bg2); border-bottom:1px solid var(--line);
   border-top:4px solid var(--tc); padding:calc(6px + env(safe-area-inset-top)) 14px 8px; min-height:58px; }
 .t-back{ display:inline-flex; align-items:center; min-height:42px; padding:0 12px; border-radius:12px; border:1px solid var(--line); background:var(--btn);
   color:var(--btn-ink); font-weight:800; font-size:14.5px; text-decoration:none; white-space:nowrap; }
 .t-title{ display:flex; gap:10px; align-items:center; flex:1; min-width:200px; }
 .t-ic{ flex:none; width:40px; height:40px; border-radius:12px; background:var(--panel); border:1px solid var(--line); color:var(--tc); display:flex; align-items:center; justify-content:center; }
 .t-title h1{ font-size:18px; line-height:1.2; font-weight:900; color:var(--ink); font-family:inherit; margin:0; letter-spacing:0; }
 .t-title p{ font-size:13.5px; color:var(--soft); margin:2px 0 0; line-height:1.35; }
 .t-pin{ display:inline-flex; align-items:center; min-height:42px; padding:0 14px; border-radius:12px; border:1px solid var(--tc); background:none; color:var(--tc);
   font-weight:800; font-size:14px; cursor:pointer; white-space:nowrap; }
 .t-pin .pin-on{ display:none; } .t-pin[aria-pressed="true"]{ background:var(--tc); color:var(--bg); }
 .t-pin[aria-pressed="true"] .pin-on{ display:inline; } .t-pin[aria-pressed="true"] .pin-off{ display:none; }
 .t-body{ padding:14px 16px; font-size:15.5px; }
 .t-body > h2.ledger{ display:none !important; }
 .g-total{ display:flex; align-items:baseline; justify-content:space-between; gap:10px; margin:0 0 14px; padding:14px 16px; border-radius:16px;
   background:var(--panel); border:1px solid var(--line); color:var(--soft); }
 .g-total b{ font-size:30px; font-weight:900; color:var(--tc); }
 .g-days{ display:grid; gap:2px; }
 .g-day{ display:grid; grid-template-columns:7.2em 1fr 5.4em; align-items:center; gap:10px; min-height:44px; border-bottom:1px solid var(--line); font-size:15px; }
 .g-bar{ height:12px; border-radius:6px; background:var(--panel2); overflow:hidden; }
 .g-bar i{ display:block; height:100%; border-radius:6px; background:var(--tc); }
 .g-v{ text-align:right; font-variant-numeric:tabular-nums; }
 .g-where{ margin-top:14px; } .g-where h3{ font-size:15px; margin:0 0 6px; }
 .g-where div{ display:flex; justify-content:space-between; padding:8px 0; border-bottom:1px solid var(--line); font-size:15px; }
 details.lh-about{ margin:4px 0 12px; }
 details.lh-about > summary{ cursor:pointer; font-size:15px; font-weight:800; color:var(--accent); min-height:44px; display:flex; align-items:center; }
 details.lh-add{ margin:10px 0 16px; background:var(--panel2) !important; border:1px solid var(--line); border-radius:14px; padding:4px 14px; }
 details.lh-add > summary{ cursor:pointer; font-weight:800; color:var(--accent); min-height:46px; display:flex; align-items:center; }
 /* the five buttons that never go away */
 .w-bar{ position:fixed; left:0; right:0; bottom:0; z-index:70; display:flex; justify-content:space-around; gap:2px;
   padding:6px 6px calc(6px + env(safe-area-inset-bottom)); background:var(--bg2); border-top:1px solid var(--line); }
 .w-tab{ flex:1; max-width:140px; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:3px; min-height:54px;
   border-radius:12px; color:var(--soft); text-decoration:none; font-weight:800; font-size:12px; }
 .w-tab.on{ color:var(--accent); background:var(--accent-bg); }
 .w-tab.lab{ color:var(--g-test); } .w-tab.zen{ color:var(--g-sound); }
 @media(min-width:900px){
   body{ padding-left:104px !important; }
   .w-bar{ top:0; bottom:0; right:auto; width:104px; flex-direction:column; justify-content:flex-start; align-items:stretch; gap:8px;
     padding:16px 8px; border-top:0; border-right:1px solid var(--line); overflow-y:auto; }
   .w-tab{ flex:none; max-width:none; min-height:70px; font-size:13px; text-align:center; line-height:1.2; }
   .w-tab:hover{ background:var(--panel); color:var(--ink); }
   .w-only-phone{ display:none; }
 }
 @media(max-width:899px){ .w-only-computer{ display:none; } }
 @media (max-width:1100px){ .w-nums{ grid-template-columns:repeat(3,1fr); } #v-today .r3{ grid-template-columns:1fr; } .w-tiles{ grid-template-columns:repeat(2,1fr); } }
 @media (max-width:760px){ #v-today .r1{ grid-template-columns:1fr; } .top-in .search{ flex:1 1 100%; order:9; } }
 @media (max-width:540px){ .w-tiles{ grid-template-columns:1fr; } .w-nums{ grid-template-columns:repeat(2,1fr); } .rooms{ grid-template-columns:1fr 1fr; } }
 @media (prefers-reduced-motion: reduce){ *{ animation:none !important; transition:none !important; } }

 /* ---- inside each tool: the same working parts, in the room's colours ---- */
 .t-body{ --night:var(--bg); --night-2:var(--bg2); --field:var(--panel); --ember:var(--look); --candle:var(--violet); --core:var(--ink);
   --cream:var(--ink); --cream-dim:var(--soft); --cream-faint:var(--faint); --hairline:var(--line);
   --serif:-apple-system,BlinkMacSystemFont,'Segoe UI',Arial,sans-serif; --sans:var(--serif); color:var(--ink); }
 .t-body .panel, .t-body .tablewrap, .t-body .graph, .t-body .sci, .t-body .note, .t-body .lbox, .t-body .kpi, .t-body .lh-row,
 .t-body .vt-card, .t-body details.fold, .t-body .field-frame, .t-body .card{ background:var(--panel) !important; border-color:var(--line) !important; color:var(--ink) !important; box-shadow:none !important; }
 .t-body .badge, .t-body .lh-need, .t-body .vt-alert, .t-body .vt-d-look{ background:var(--panel2) !important; color:var(--ink) !important; border-color:var(--line) !important; }
 .t-body .vt-v-clear{ background:var(--ok-bg) !important; color:var(--ok) !important; }
 .t-body .vt-v-look, .t-body .vt-v-unknown, .t-body .vt-v-none, .t-body .vt-v-yours{ background:var(--look-bg) !important; color:var(--look) !important; }
 .t-body .vt-v-stop, .t-body .vt-btn.red{ background:var(--act-bg) !important; color:var(--act) !important; border-color:var(--act) !important; }
 .t-body table{ color:var(--ink); } .t-body th{ color:var(--soft) !important; background:var(--panel2) !important; }
 .t-body td, .t-body th{ border-color:var(--line) !important; }
 .t-body input, .t-body select, .t-body textarea{ background:var(--panel2) !important; color:var(--ink) !important; border:1px solid var(--line) !important; border-radius:10px; }
 .t-body button:not(.b):not(.t-pin){ border-radius:10px; }
 .t-body .hint, .t-body .note, .t-body small{ color:var(--soft) !important; }
 .t-body h2, .t-body h3, .t-body h4, .t-body b, .t-body strong{ color:inherit; }
 .t-body a{ color:var(--accent); }
 .t-body h2.sect, .t-body .sect-sub{ display:none; }
 .t-body .tablewrap{ overflow-x:auto; -webkit-overflow-scrolling:touch; }
 .t-body button, .t-body select, .t-body input[type=text], .t-body input[type=email], .t-body input[type=number]{ min-height:44px; }
 .t-body canvas#field{ height:340px; }
 .t-body .lanes{ grid-template-columns:1fr !important; margin-top:12px !important; gap:18px !important; }
 /* night colours for words and boxes that were coloured by hand for a light page */
 [data-theme="night"] .t-body [style*="background:#f" i], [data-theme="night"] .t-body [style*="background: #f" i],
 [data-theme="night"] .t-body [style*="background:#e" i], [data-theme="night"] .t-body [style*="background: #e" i],
 [data-theme="night"] .t-body [style*="background:white" i], [data-theme="night"] .t-body [style*="background-color:#f" i],
 [data-theme="night"] .t-body [style*="background:rgba(255,255,255" i]{ background:var(--panel2) !important; }
 [data-theme="night"] .t-body [style*="color:#0" i], [data-theme="night"] .t-body [style*="color:#1" i], [data-theme="night"] .t-body [style*="color:#2" i],
 [data-theme="night"] .t-body [style*="color:#3" i], [data-theme="night"] .t-body [style*="color: #1" i], [data-theme="night"] .t-body [style*="color: #3" i],
 [data-theme="night"] .t-body [style*="color:rgba(27,37,89" i]{ color:var(--ink) !important; }
 .t-body .vt-btn{ background:var(--look-bg) !important; color:var(--look) !important; border-color:var(--look) !important; }
 .t-body .vt-btn.go{ background:var(--look) !important; color:var(--bg) !important; }
 .t-body .vt-btn.quiet{ background:var(--panel2) !important; color:var(--soft) !important; border-color:var(--line) !important; }
 [data-theme="night"] .t-body [style*="color:rgba(" i]:not([style*="color:rgba(255" i]){ color:var(--soft) !important; }
 [data-theme="night"] .t-body [style*="color:#4" i], [data-theme="night"] .t-body [style*="color:#5" i], [data-theme="night"] .t-body [style*="color:#6" i],
 [data-theme="night"] .t-body [style*="color:#7" i], [data-theme="night"] .t-body [style*="color:#8" i], [data-theme="night"] .t-body [style*="color:#9" i]{ color:var(--soft) !important; }
"""

CSS = '<style id="watch-shell">' + _wn.CSS + _SHELL_CSS + '</style>'


JS = r"""
<script>
(function(){
  "use strict";
  var DATA = window.__WATCH__ || {tools:[], pins:[], old:{}};
  var byId = {}; DATA.tools.forEach(function(t){ byId[t.id] = t; });
  function $(id){ return document.getElementById(id); }
  function store(k, v){ try{ if(v === undefined) return JSON.parse(localStorage.getItem(k) || 'null'); localStorage.setItem(k, JSON.stringify(v)); }catch(e){ return null; } }
  // Copy this sentence (all-time totals, Dec 22 2026)
  document.addEventListener('click', function(ev){
    var b = ev.target && ev.target.closest ? ev.target.closest('[data-copy]') : null; if(!b) return;
    var el = $(b.getAttribute('data-copy')); if(!el) return;
    var txt = el.textContent, done = function(){ b.textContent = 'Copied'; setTimeout(function(){ b.textContent = 'Copy this sentence'; }, 2200); };
    try{ navigator.clipboard.writeText(txt).then(done, function(){ selectIt(el); }); }catch(e){ selectIt(el); }
    function selectIt(n){ try{ var r = document.createRange(); r.selectNodeContents(n); var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r); b.textContent = 'Selected: press Copy'; }catch(e2){} }
  });
  function esc(s){ return String(s == null ? '' : s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;'); }

  /* hello and date */
  var now = new Date();
  try{ if($('w-date')) $('w-date').textContent = now.toLocaleDateString(undefined, {weekday:'long', month:'long', day:'numeric'}); }catch(e){}
  /* night and day colours, shared by every room */
  (function(){ var b = $('theme'); if(!b) return;
    function lab(){ b.textContent = document.documentElement.getAttribute('data-theme') === 'day' ? 'Night colors' : 'Day colors'; }
    b.addEventListener('click', function(){ var t = document.documentElement.getAttribute('data-theme') === 'day' ? 'night' : 'day';
      document.documentElement.setAttribute('data-theme', t); try{ localStorage.setItem('il-sec-theme', t); }catch(e){} lab(); });
    lab(); })();

  /* long explanations fold under one line, so the working part shows first */
  Array.prototype.forEach.call(document.querySelectorAll('.t-body .hint'), function(h){
    if((h.textContent||'').trim().length < 40) return;
    var det = document.createElement('details'); det.className = 'lh-about';
    var sm = document.createElement('summary'); sm.textContent = 'About this tool'; det.appendChild(sm);
    h.parentNode.insertBefore(det, h); det.appendChild(h);
  });
  /* Sign-ups: the list comes first; adding a provider yourself folds under it */
  (function(){
    var list = $('vt-list'), make = $('vt-create');
    if(!list || !make) return;
    var form = make.parentElement, code = $('vt-code');
    if(!form || form.parentElement !== list.parentElement) return;
    var det = document.createElement('details'); det.className = 'lh-add';
    var sm = document.createElement('summary'); sm.textContent = '+ Add a provider yourself'; det.appendChild(sm);
    list.parentElement.insertBefore(list, form); list.parentElement.insertBefore(det, form);
    det.appendChild(form); if(code) det.appendChild(code);
  })();

  /* rows built in the page (pins, recent, results) */
  function row(t){
    return '<a class="w-row" href="' + esc(t.h) + '" data-tool="' + esc(t.id) + '"' + (t.x ? ' data-ext="1"' : '') +
      ' style="--tc:' + esc(t.c) + '"><span class="w-ric">' + t.i + '</span><span class="w-rtx"><b>' + esc(t.n) +
      '</b><small>' + esc(t.l) + '</small></span><span class="w-go" aria-hidden="true">&rsaquo;</span></a>';
  }
  function pins(){ var p = store('watch-pins'); return Array.isArray(p) ? p : DATA.pins.slice(); }
  function recent(){ var r = store('watch-recent'); return Array.isArray(r) ? r : []; }
  function remember(id){
    if(!byId[id]) return;
    var r = recent().filter(function(x){ return x !== id; }); r.unshift(id); store('watch-recent', r.slice(0, 4)); drawToday();
  }
  function drawToday(){
    var p = pins().filter(function(id){ return byId[id]; });
    if($('w-pins')) $('w-pins').innerHTML = p.length ? p.map(function(id){ return row(byId[id]); }).join('')
      : '<div class="w-empty">Nothing pinned yet.</div>';
    var r = recent().filter(function(id){ return byId[id] && p.indexOf(id) < 0; });
    if($('w-recent')) $('w-recent').innerHTML = r.map(function(id){ return row(byId[id]); }).join('');
    if($('w-recent-card')) $('w-recent-card').style.display = r.length ? '' : 'none';
    Array.prototype.forEach.call(document.querySelectorAll('.t-pin'), function(b){
      b.setAttribute('aria-pressed', p.indexOf(b.getAttribute('data-pin')) >= 0 ? 'true' : 'false');
    });
  }
  document.addEventListener('click', function(ev){
    var b = ev.target && ev.target.closest ? ev.target.closest('.t-pin') : null;
    if(!b) return;
    var id = b.getAttribute('data-pin'), p = pins(), i = p.indexOf(id);
    if(i >= 0) p.splice(i, 1); else p.push(id);
    store('watch-pins', p); drawToday();
  });

  /* screens */
  var trail = [];
  function setTab(key){
    Array.prototype.forEach.call(document.querySelectorAll('.w-tab'), function(a){
      var on = a.getAttribute('data-tab') === key; a.classList.toggle('on', on);
      if(on) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
  }
  function show(h){
    Array.prototype.forEach.call(document.querySelectorAll('.w-view.open,.tool.open'), function(p){ p.classList.remove('open'); });
    document.body.classList.remove('w-tool-open');
    var m, el, tab = 'today', jump = null;
    if((m = /^open=(.+)$/.exec(h)) && (el = $('tool-' + m[1]))){
      el.classList.add('open'); document.body.classList.add('w-tool-open'); tab = ''; remember(m[1]);
      el.scrollTop = 0;
      try{ window.dispatchEvent(new Event('resize')); }catch(e){}
      setTab(tab); return;
    }
    if((m = /^n=(\w+)$/.exec(h)) && (el = $('v-n-' + m[1]))){ el.classList.add('open'); el.scrollTop = 0; document.body.classList.add('w-tool-open'); setTab('today'); return; }
    el = $('v-today'); el.classList.add('open');
    if(h === 'tools' || /^g-/.test(h) || /^f=/.test(h)){
      tab = 'tools'; group(/^g-/.test(h) ? h.slice(2) : (/^f=/.test(h) ? h.slice(2) : 'all'));
      var bd = $('board'); if(bd && bd.scrollIntoView) bd.scrollIntoView({block:'start'});
    } else if(h === 'find'){
      tab = 'tools'; var bd2 = $('board'); if(bd2 && bd2.scrollIntoView) bd2.scrollIntoView({block:'start'});
      setTimeout(function(){ try{ $('w-q').focus(); }catch(e){} }, 60);
    } else { window.scrollTo(0, 0); }
    setTab(tab);
  }
  function route(){
    var h = (location.hash || '').replace(/^#/, '');
    if(DATA.old[h]){ var _o = byId[DATA.old[h]]; if(_o && _o.x){ location.replace(_o.h); return; } h = 'open=' + DATA.old[h]; }
    var _m = /^open=(.+)$/.exec(h); if(_m && byId[_m[1]] && byId[_m[1]].x){ location.replace(byId[_m[1]].h); return; }
    if(h === 'crisistestlab' || h === 'zenisyslab' || h === 'today') h = '';

    if(trail[trail.length - 2] === h) trail.pop(); else trail.push(h);
    show(h);
  }
  document.addEventListener('click', function(ev){
    var a = ev.target && ev.target.closest ? ev.target.closest('a') : null;
    if(!a) return;
    if(a.hasAttribute('data-back')){
      ev.preventDefault();
      if(trail.length > 1){ history.back(); } else { location.hash = (a.getAttribute('href') || '#tools').slice(1); }
      return;
    }
    if(a.hasAttribute('data-jump')){ ev.preventDefault(); var t = $(a.getAttribute('data-jump')); if(t) t.scrollIntoView({behavior:'smooth'}); return; }
    if(a.hasAttribute('data-ext') && a.getAttribute('data-tool')) remember(a.getAttribute('data-tool'));
    if(a.getAttribute('data-find')){ ev.preventDefault(); location.hash = 'find'; }
  });
  window.addEventListener('hashchange', route);

  /* Find: plain words, other words, and spelling that is close is good enough */
  function norm(s){ return String(s||'').toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim(); }
  function dist(a, b){
    if(Math.abs(a.length - b.length) > 2) return 9;
    var d = [], i, j; for(i = 0; i <= a.length; i++){ d[i] = [i]; } for(j = 1; j <= b.length; j++){ d[0][j] = j; }
    for(i = 1; i <= a.length; i++) for(j = 1; j <= b.length; j++)
      d[i][j] = Math.min(d[i-1][j] + 1, d[i][j-1] + 1, d[i-1][j-1] + (a[i-1] === b[j-1] ? 0 : 1));
    return d[a.length][b.length];
  }
  function score(t, q){
    var name = norm(t.n), hay = norm(t.n + ' ' + t.w + ' ' + t.l), words = norm(t.n + ' ' + t.w).split(' '), qs = q.split(' '), s = 0;
    if(name.indexOf(q) === 0) s += 50; else if(name.indexOf(q) >= 0) s += 30;
    qs.forEach(function(w){
      if(!w) return;
      if(hay.indexOf(w) >= 0){ s += 12; return; }
      var best = 9; words.forEach(function(x){ if(x.length < 3) return; best = Math.min(best, dist(w, x), (x.length > w.length + 2 ? dist(w, x.slice(0, w.length)) + 1 : 9)); });
      var lim = w.length >= 5 ? 2 : 1;
      if(best <= lim) s += 8 - best * 2;
    });
    return s;
  }
  var G = 'all';
  function group(g){
    G = (g && document.querySelector('#w-seg [data-g="' + g + '"]')) ? g : 'all';
    Array.prototype.forEach.call(document.querySelectorAll('#w-seg button'), function(b){ b.classList.toggle('on', b.getAttribute('data-g') === G); });
    search();
  }
  function search(){
    var qv = $('w-q'), q = norm(qv ? qv.value : ''), shown = 0;
    var tiles = Array.prototype.slice.call(document.querySelectorAll('#w-tiles .w-row'));
    var scored = tiles.map(function(a){ var t = byId[a.getAttribute('data-tool')]; return {a:a, s:(q && t) ? score(t, q) : 1, g:a.getAttribute('data-g')}; });
    scored.forEach(function(x){ var on = x.s > 0 && (q || G === 'all' || x.g === G); x.a.hidden = !on; if(on) shown++; });
    if(q){ scored.filter(function(x){ return x.s > 0; }).sort(function(a, b){ return b.s - a.s; }).forEach(function(x){ x.a.parentNode.appendChild(x.a); }); }
    if($('w-none')) $('w-none').hidden = shown > 0;
    if($('boardCount')) $('boardCount').textContent = q ? (shown + ' found') : String(shown);
  }
  if($('w-q')){
    $('w-q').addEventListener('input', function(){ var bd = $('board'); if(this.value && bd && bd.getBoundingClientRect && bd.getBoundingClientRect().top > window.innerHeight) bd.scrollIntoView({block:'start'}); search(); });
    $('w-q').addEventListener('keydown', function(ev){
      if(ev.key !== 'Enter') return;
      var first = document.querySelector('#w-tiles .w-row:not([hidden])'); if(first){ ev.preventDefault(); first.click(); }
    });
  }
  if($('w-seg')) $('w-seg').addEventListener('click', function(ev){ var b = ev.target.closest && ev.target.closest('[data-g]'); if(b){ if($('w-q')) $('w-q').value = ''; group(b.getAttribute('data-g')); } });
  document.addEventListener('keydown', function(ev){
    if(ev.key === 'Escape' && document.body.classList.contains('w-tool-open')){ var bk = document.querySelector('.tool.open .t-back, .g-view.open .t-back'); if(bk) bk.click(); }
  });

  /* Help: same spot on every screen */
  function help(open){ var h = $('w-help'), b = $('w-helpbtn'); if(!h) return; h.hidden = !open; if(b) b.setAttribute('aria-expanded', open ? 'true' : 'false'); if(open) window.scrollTo(0, 0); }
  if($('w-helpbtn')) $('w-helpbtn').addEventListener('click', function(){ help($('w-help').hidden); });
  if($('w-helpclose')) $('w-helpclose').addEventListener('click', function(){ help(false); });

  /* Needs you: only what is waiting on him, most important first */
  function needs(){
    var list = $('w-needs-list'); if(!list) return;
    var items = [], pending = 5;
    function done(){
      if(--pending > 0) return;
      if(!items.length){ list.innerHTML = '<div class="w-calm"><span class="ok">&#10003;</span>Nothing needs you right now.</div>'; return; }
      list.innerHTML = items.map(function(x){
        return '<a class="w-need' + (x.k ? ' ' + x.k : '') + '" href="' + (x.href || ('#open=' + x.id)) + '" style="--tc:' + x.c + '"><span class="n">' + x.n + '</span>'
          + '<span class="t">' + x.t + '<small>' + x.s + '</small></span><span class="btn">' + x.b + '</span></a>';
      }).join('');
    }
    fetch('/api/admin/vetting/list', {credentials:'same-origin'}).then(function(r){ return r.json(); }).then(function(d){
      var n = ((d && d.providers) || []).filter(function(p){ return p && p.status === 'pending' && !p.is_sample; }).length;
      if(n) items.unshift({id:'sec-vetting', c:'var(--g-people)', n:n, t:(n === 1 ? '1 new sign-up' : n + ' new sign-ups'), s:'Waiting for you to check them.', b:'Review'});
    }).catch(function(){}).then(done);
    fetch('/api/admin/partners/suggestions', {credentials:'same-origin'}).then(function(r){ return r.json(); }).then(function(d){
      var n = ((d && d.suggestions) || []).filter(function(s){ return s && !s.read; }).length;
      if(n) items.push({id:'sec-pvoices', c:'var(--g-people)', n:n, t:(n === 1 ? '1 new partner suggestion' : n + ' new partner suggestions'), s:'Partner voices: about the handoff, never about a person.', b:'Read'});
    }).catch(function(){}).then(done);
    fetch('/api/admin/case-review/summary', {credentials:'same-origin'}).then(function(r){ return r.json(); }).then(function(d){
      var c = (d && d.counts) || {};
      if(c.needs_look) items.push({id:'casereview', href:'/watch/case-review#look', k:'look', c:'var(--look)', n:c.needs_look, t:(c.needs_look === 1 ? '1 reviewed case needs your look' : c.needs_look + ' reviewed cases need your look'), s:'Safety, unfair treatment, or the reading was not sure.', b:'Look'});
      else if(c.waiting) items.push({id:'casereview', href:'/watch/case-review#waiting', c:'var(--violet)', n:c.waiting, t:(c.waiting === 1 ? '1 case waiting for review' : c.waiting + ' cases waiting for review'), s:(c.worth_action ? c.worth_action + ' reviewed cases are worth action.' : 'Nothing runs until you press start.'), b:'Open'});
      else if(c.worth_action) items.push({id:'casereview', href:'/watch/case-review#worth', c:'var(--g-research)', n:c.worth_action, t:(c.worth_action === 1 ? '1 case worth action' : c.worth_action + ' cases worth action'), s:'Reviewed and ready for your next step.', b:'Open'});
    }).catch(function(){}).then(done);
    fetch('/api/admin/security/room?lite=1&range=7d', {credentials:'same-origin'}).then(function(r){ return r.json(); }).then(function(d){
      var a = (d && d.act) || 0, l = (d && d.look) || 0;
      if(a) items.unshift({id:'sec-security', href:'/watch/security#act', k:'act', c:'var(--act)', n:a, t:(a === 1 ? '1 security matter to act on now' : a + ' security matters to act on now'), s:'Opens only the cases to act on, with their attorney package.', b:'Act'});
      else if(l) items.push({id:'sec-security', href:'/watch/security#look', k:'look', c:'var(--look)', n:l, t:(l === 1 ? '1 security matter to look at today' : l + ' security matters to look at today'), s:'Everything was stopped; this is for your eyes.', b:'Look'});
    }).catch(function(){}).then(done);
    Promise.all([
      fetch('/api/admin/connects', {credentials:'same-origin'}).then(function(r){ return r.json(); }).catch(function(){ return {}; }),
      fetch('/api/admin/reaches', {credentials:'same-origin'}).then(function(r){ return r.json(); }).catch(function(){ return {}; })
    ]).then(function(res){
      var all = ((res[0] && res[0].connects) || []).concat((res[1] && res[1].reaches) || []);
      var cut = new Date(Date.now() - 36 * 3600 * 1000).toISOString().slice(0, 10);
      var n = all.filter(function(x){ return String(x.when || '').slice(0, 10) >= cut; }).length;
      if(n) items.push({id:'sec-humanreq', k:'look', c:'var(--look)', n:n, t:(n === 1 ? '1 person asked for a human' : n + ' people asked for a human'), s:'Since yesterday.', b:'See'});
    }).catch(function(){}).then(done);
  }

  drawToday(); route(); needs(); setInterval(needs, 60000);
})();
</script>
"""


def script():
    """The tool list for Find and Today, then the script that runs the screens."""
    return '<script>window.__WATCH__ = ' + tools_json() + ';</script>' + JS
