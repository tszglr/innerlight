"""One shared connection to CourtListener (Free Law Project), December 17, 2026.

Used by three parts of The Watch, so they share one key, one speed limit and
one memory of recent answers:
  * the Court records search panel (/watch/courts), its own room,
  * the Founder's Study, when it gathers case law for a study,
  * the citation check that runs on every finished study.

Research behind it (layered, Dec 17 2026):
  * CourtListener's v4 Search API searches case law (type o), federal court
    filings and dockets from PACER (type r), and oral argument audio
    (type oa). Results come back in pages with a "next" cursor.
  * Since November 2025 the API can search case law by MEANING
    (semantic=true): an encoder model turns the question and every opinion
    into numbers and finds the closest meaning, so a plain-words question
    finds cases written in other words. Words in "quotes" are also matched
    exactly (hybrid search). Meaning search is for case law only.
  * Ranking is CourtListener's own "Citegeist" engine.
  * Search answers are cached on their side for ten minutes; we keep ours
    for ten minutes too, so the same search never costs a second request.
  * Since May 7 2026 API access comes with a CourtListener membership, and
    each tier has its own speed limit. We do not know his tier, so this
    file keeps its own gentle limit (well under the old default) and stops
    politely when CourtListener asks to slow down (HTTP 429).
  * The key stays on the server. The browser never sees it, and it is
    never written to a log, a file or a page.
"""
import html as _h
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional

BASE = "https://www.courtlistener.com"
API = BASE + "/api/rest/v4/"
TIMEOUT = 10
CACHE_SECONDS = 600            # same as CourtListener's own search cache
READ_CACHE_SECONDS = 12 * 3600 # an opinion's text does not change
USER_AGENT = "InnerLight-Watch/1.0 (+https://getinnerlight.com)"

# Our own speed limit, shared by the panel, the Study and the citation check.
PER_MINUTE = 20
PER_HOUR = 240

# The names a CourtListener key may have been saved under in Render.
TOKEN_NAMES = ("COURTLISTENER_TOKEN", "COURTLISTENER_API_TOKEN", "COURTLISTENER_API_KEY",
               "COURTLISTENER_KEY", "COURT_LISTENER_TOKEN", "COURT_LISTENER_API_KEY", "CL_TOKEN")

KINDS = {
    "o": "Case law (court opinions)",
    "r": "Federal court filings and dockets",
    "oa": "Oral arguments (audio)",
}

ORDERS = {
    "best": ("Best match", "score desc"),
    "new": ("Newest first", "dateFiled desc"),
    "old": ("Oldest first", "dateFiled asc"),
    "cited": ("Most cited", "citeCount desc"),   # case law only
}

# Courts he is most likely to need first; any other court code can be typed.
COURTS = [
    ("", "All courts"),
    ("scotus", "U.S. Supreme Court"),
    ("ca9", "U.S. Court of Appeals, 9th Circuit (California and the West)"),
    ("ca2", "U.S. Court of Appeals, 2nd Circuit (New York)"),
    ("ca4", "U.S. Court of Appeals, 4th Circuit (North Carolina)"),
    ("cadc", "U.S. Court of Appeals, D.C. Circuit"),
    ("cand", "U.S. District Court, Northern District of California (San Jose)"),
    ("cacd", "U.S. District Court, Central District of California"),
    ("cal", "Supreme Court of California"),
    ("calctapp", "California Court of Appeal"),
    ("ny", "New York Court of Appeals"),
    ("nyappdiv", "New York Appellate Division"),
    ("nc", "Supreme Court of North Carolina"),
    ("ncctapp", "North Carolina Court of Appeals"),
]

_COURT_CODE = re.compile(r"^[a-z][a-z0-9]{1,15}$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_CURSOR = re.compile(r"^[A-Za-z0-9=_\-%.]{1,400}$")

_LOCK = threading.Lock()
_CACHE: Dict[str, Any] = {}
_CALLS: List[float] = []
_STATE = {"slow_until": 0.0, "last_error": "", "searches_today": 0, "day": ""}


class CLError(Exception):
    """A plain-words problem to show him."""
    def __init__(self, msg: str, code: str = "error"):
        super().__init__(msg)
        self.code = code


# ------------------------------------------------------------------ key
def token() -> str:
    for n in TOKEN_NAMES:
        v = os.environ.get(n, "").strip()
        if v:
            return v
    return ""


def is_on() -> bool:
    return bool(token())


# ------------------------------------------------------------------ limiter
def _take_slot() -> None:
    now = time.time()
    with _LOCK:
        if now < _STATE["slow_until"]:
            wait = int(_STATE["slow_until"] - now) + 1
            raise CLError("CourtListener asked us to slow down. Please try again in about %d seconds." % wait, "slow")
        _CALLS[:] = [t for t in _CALLS if now - t < 3600]
        last_min = sum(1 for t in _CALLS if now - t < 60)
        if last_min >= PER_MINUTE:
            raise CLError("That is a lot of searches in one minute. Please wait a minute so your CourtListener account stays in good standing.", "slow")
        if len(_CALLS) >= PER_HOUR:
            raise CLError("You reached this hour's search limit that keeps your CourtListener account safe. It opens again within the hour.", "slow")
        _CALLS.append(now)
        day = time.strftime("%Y-%m-%d")
        if _STATE["day"] != day:
            _STATE["day"], _STATE["searches_today"] = day, 0
        _STATE["searches_today"] += 1


def usage() -> Dict[str, Any]:
    now = time.time()
    with _LOCK:
        recent = [t for t in _CALLS if now - t < 3600]
        return {"this_minute": sum(1 for t in recent if now - t < 60), "this_hour": len(recent),
                "per_minute": PER_MINUTE, "per_hour": PER_HOUR,
                "today": _STATE["searches_today"] if _STATE["day"] == time.strftime("%Y-%m-%d") else 0,
                "slowed": now < _STATE["slow_until"]}


# ------------------------------------------------------------------ fetch
def fetch(url: str, *, data: Optional[bytes] = None, opener: Optional[Callable[..., Any]] = None,
          cache_seconds: int = CACHE_SECONDS, raise_plain: bool = True) -> Any:
    """GET or POST one CourtListener address with the key. Cached. Raises
    CLError in plain words (or the raw error when raise_plain is False)."""
    tok = token()
    if not tok:
        raise CLError("No CourtListener key is set on the server.", "nokey")
    if not url.startswith(API):
        raise CLError("Only CourtListener's own API can be asked.", "error")
    key = url + "|" + (data.decode("utf-8", "ignore") if data else "")
    now = time.time()
    with _LOCK:
        hit = _CACHE.get(key)
        if hit and now - hit[0] < cache_seconds:
            return hit[1]
    _take_slot()
    h = {"User-Agent": USER_AGENT, "Accept": "application/json", "Authorization": "Token " + tok}
    if data is not None:
        h["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=data, headers=h)
    op = opener or urllib.request.urlopen
    try:
        with op(req, timeout=TIMEOUT) as resp:
            raw = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if not raise_plain:
            raise
        if e.code == 429:
            with _LOCK:
                _STATE["slow_until"] = time.time() + 60
            raise CLError("CourtListener asked us to slow down. Please try again in a minute.", "slow")
        if e.code in (401, 403):
            raise CLError("CourtListener did not accept the key saved on the server. The key in Render may need to be checked.", "badkey")
        if e.code == 400:
            raise CLError("CourtListener could not read that search. Try fewer special marks, or plainer words.", "bad")
        raise CLError("CourtListener had a problem answering (code %s). Please try again shortly." % e.code, "error")
    except CLError:
        raise
    except Exception:
        if not raise_plain:
            raise
        raise CLError("CourtListener did not answer in time. Please try again shortly.", "error")
    out = json.loads(raw)
    with _LOCK:
        if len(_CACHE) > 400:
            for k in sorted(_CACHE, key=lambda k: _CACHE[k][0])[:150]:
                _CACHE.pop(k, None)
        _CACHE[key] = (now, out)
    return out


# ------------------------------------------------------------------ cleaning
def safe_snippet(s: Any, limit: int = 900) -> str:
    """Escape everything, then allow back only CourtListener's <mark> tags,
    which show the words that matched."""
    txt = re.sub(r"\s+", " ", str(s or "")).strip()
    if len(txt) > limit:
        txt = txt[:limit].rsplit(" ", 1)[0] + " …"
    esc = _h.escape(txt, quote=True)
    esc = esc.replace("&lt;mark&gt;", "<mark>").replace("&lt;/mark&gt;", "</mark>")
    # close any mark the cut left open
    if esc.count("<mark>") > esc.count("</mark>"):
        esc += "</mark>"
    return esc


def plain(s: Any, limit: int = 300) -> str:
    t = re.sub(r"<[^>]+>", " ", str(s or ""))
    t = _h.unescape(re.sub(r"\s+", " ", t)).strip()
    return (t[: limit - 1] + "…") if len(t) > limit else t


def _link(path: Any) -> str:
    p = str(path or "")
    if p.startswith("/") and not p.startswith("//"):
        return BASE + p
    return BASE + "/"


# ------------------------------------------------------------------ search
def build_search_url(q: str, kind: str = "o", meaning: bool = False, court: str = "",
                     after: str = "", before: str = "", order: str = "best",
                     unpublished: bool = False, cursor: str = "") -> str:
    q = re.sub(r"\s+", " ", str(q or "")).strip()[:500]
    if not q:
        raise CLError("Type what you are looking for first.", "bad")
    if kind not in KINDS:
        kind = "o"
    p = [("type", kind), ("q", q), ("highlight", "on")]
    use_meaning = bool(meaning) and kind == "o"
    if use_meaning:
        p.append(("semantic", "true"))
    o = ORDERS.get(order) or ORDERS["best"]
    ob = o[1]
    if order == "cited" and kind != "o":
        ob = "score desc"
    if kind == "oa":
        ob = ob.replace("dateFiled", "dateArgued")
    if not (use_meaning and order == "best"):
        p.append(("order_by", ob))
    courts = [c for c in re.split(r"[\s,]+", str(court or "").lower()) if c][:6]
    for c in courts:
        if not _COURT_CODE.match(c):
            raise CLError("That court code does not look right. Codes are short, like ca9 or cal.", "bad")
    if courts:
        p.append(("court", " ".join(courts)))
    if after:
        if not _DATE.match(after):
            raise CLError("The from date must be a full date.", "bad")
        p.append(("filed_after", after))
    if before:
        if not _DATE.match(before):
            raise CLError("The to date must be a full date.", "bad")
        p.append(("filed_before", before))
    if unpublished and kind == "o":
        p.append(("stat_Published", "on"))
        p.append(("stat_Unpublished", "on"))
    if cursor:
        if not _CURSOR.match(cursor):
            raise CLError("That next page could not be opened. Please search again.", "bad")
        p.append(("cursor", urllib.parse.unquote(cursor)))
    return API + "search/?" + urllib.parse.urlencode(p, quote_via=urllib.parse.quote)


def _next_cursor(nxt: Any) -> str:
    if not nxt:
        return ""
    try:
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(str(nxt)).query)
        c = (qs.get("cursor") or [""])[0]
        return urllib.parse.quote(c, safe="") if c else ""
    except Exception:
        return ""


def _norm_case(r: Dict[str, Any]) -> Dict[str, Any]:
    snip, op_id = "", None
    for op in (r.get("opinions") or []):
        if op_id is None and op.get("id"):
            op_id = op.get("id")
        if op.get("snippet") and not snip:
            snip = op.get("snippet")
    cites = [str(c) for c in (r.get("citation") or []) if c][:4]
    return {"kind": "o", "name": plain(r.get("caseName"), 220), "court": plain(r.get("court"), 120),
            "court_id": plain(r.get("court_id"), 20), "date": plain(r.get("dateFiled"), 12),
            "cites": cites, "cited_by": r.get("citeCount") if isinstance(r.get("citeCount"), int) else None,
            "docket": plain(r.get("docketNumber"), 80), "status": plain(r.get("status"), 30),
            "judge": plain(r.get("judge"), 120), "snippet": safe_snippet(snip),
            "url": _link(r.get("absolute_url")), "opinion_id": op_id if isinstance(op_id, int) else None,
            "docs": [], "more_docs": False}


def _norm_docket(r: Dict[str, Any]) -> Dict[str, Any]:
    docs = []
    for d in (r.get("recap_documents") or [])[:3]:
        docs.append({"number": plain(d.get("document_number"), 12),
                     "what": plain(d.get("description") or d.get("short_description"), 220),
                     "date": plain(d.get("entry_date_filed"), 12),
                     "available": bool(d.get("is_available")),
                     "snippet": safe_snippet(d.get("snippet"), 400),
                     "url": _link(d.get("absolute_url"))})
    return {"kind": "r", "name": plain(r.get("caseName"), 220), "court": plain(r.get("court"), 120),
            "court_id": plain(r.get("court_id"), 20), "date": plain(r.get("dateFiled"), 12),
            "cites": [], "cited_by": None, "docket": plain(r.get("docketNumber"), 80),
            "status": plain(r.get("cause") or r.get("suitNature"), 120),
            "judge": plain(r.get("assignedTo"), 120), "snippet": "",
            "url": _link(r.get("docket_absolute_url") or r.get("absolute_url")),
            "opinion_id": None, "docs": docs, "more_docs": bool(r.get("more_docs"))}


def _norm_audio(r: Dict[str, Any]) -> Dict[str, Any]:
    return {"kind": "oa", "name": plain(r.get("caseName"), 220), "court": plain(r.get("court"), 120),
            "court_id": plain(r.get("court_id"), 20), "date": plain(r.get("dateArgued"), 12),
            "cites": [], "cited_by": None, "docket": plain(r.get("docketNumber"), 80),
            "status": "", "judge": plain(r.get("judge"), 120), "snippet": safe_snippet(r.get("snippet"), 500),
            "url": _link(r.get("absolute_url")), "opinion_id": None, "docs": [], "more_docs": False}


def search(q: str, kind: str = "o", meaning: bool = False, court: str = "", after: str = "",
           before: str = "", order: str = "best", unpublished: bool = False, cursor: str = "",
           opener: Optional[Callable[..., Any]] = None) -> Dict[str, Any]:
    url = build_search_url(q, kind, meaning, court, after, before, order, unpublished, cursor)
    d = fetch(url, opener=opener)
    norm = {"o": _norm_case, "r": _norm_docket, "oa": _norm_audio}.get(kind if kind in KINDS else "o")
    results = [norm(r) for r in (d.get("results") or []) if isinstance(r, dict)]
    return {"count": d.get("count") if isinstance(d.get("count"), int) else len(results),
            "results": results, "next": _next_cursor(d.get("next")),
            "meaning": bool(meaning) and kind == "o", "kind": kind if kind in KINDS else "o"}


def read_opinion(opinion_id: Any, opener: Optional[Callable[..., Any]] = None) -> Dict[str, Any]:
    try:
        oid = int(opinion_id)
    except Exception:
        raise CLError("That opinion could not be opened.", "bad")
    if oid <= 0:
        raise CLError("That opinion could not be opened.", "bad")
    url = API + "opinions/%d/?fields=id,plain_text,html_with_citations,html,absolute_url" % oid
    d = fetch(url, opener=opener, cache_seconds=READ_CACHE_SECONDS)
    text = str(d.get("plain_text") or "").strip()
    if not text:
        raw = str(d.get("html_with_citations") or d.get("html") or "")
        raw = re.sub(r"(?i)<\s*(br|/p|/div|/h\d|/li)\s*/?>", "\n", raw)
        text = _h.unescape(re.sub(r"<[^>]+>", "", raw))
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    cut = len(text) > 120000
    return {"id": oid, "text": text[:120000], "cut": cut,
            "url": _link(d.get("absolute_url")) if d.get("absolute_url") else BASE + "/opinion/%d/" % oid}


# ------------------------------------------------------------------ for the Study
def study_cases(term: str, n: int = 4, opener: Optional[Callable[..., Any]] = None) -> List[Dict[str, Any]]:
    """Case law for the Founder's Study: meaning search first (it finds
    cases written in other words), keyword search if that fails."""
    if not is_on() or not (term or "").strip():
        return []
    try:
        res = search(term, "o", meaning=True, opener=opener)
    except CLError as e:
        if e.code in ("nokey", "badkey", "slow"):
            raise
        res = search(term, "o", meaning=False, opener=opener)
    return res["results"][:n]


def citation_lookup(text: str, opener: Optional[Callable[..., Any]] = None) -> Any:
    body = urllib.parse.urlencode({"text": (text or "")[:60000]}).encode()
    return fetch(API + "citation-lookup/", data=body, opener=opener, raise_plain=False)


# ------------------------------------------------------------------ the room
def register_court_search(app, G):
    """G is the main app's globals(); the room borrows its sign-in check."""
    from flask import jsonify, request, render_template_string

    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "courts_page.html"),
              encoding="utf-8") as fh:
        page = fh.read()

    def _auth():
        return G["_has_study_access"]() or G["_has_admin_access"]()

    @app.route("/watch/courts")
    def court_search_room():
        if not _auth():
            return render_template_string(G["LOGIN_PAGE"]), 200
        from flask import make_response
        resp = make_response(page)
        resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.route("/api/courts/status")
    def court_search_status():
        if not _auth():
            return jsonify({"error": "not signed in"}), 403
        return jsonify({"on": is_on(), "kinds": KINDS,
                        "orders": {k: v[0] for k, v in ORDERS.items()},
                        "courts": COURTS, "usage": usage()})

    @app.route("/api/courts/search", methods=["POST"])
    def court_search_api():
        if not _auth():
            return jsonify({"error": "not signed in"}), 403
        b = request.get_json(silent=True) or {}
        try:
            res = search(str(b.get("q") or ""), str(b.get("kind") or "o"), bool(b.get("meaning")),
                         str(b.get("court") or ""), str(b.get("after") or ""), str(b.get("before") or ""),
                         str(b.get("order") or "best"), bool(b.get("unpublished")), str(b.get("cursor") or ""))
        except CLError as e:
            return jsonify({"error": str(e), "code": e.code, "usage": usage()}), 200
        res["usage"] = usage()
        return jsonify(res)

    @app.route("/api/courts/opinion/<int:oid>")
    def court_search_read(oid):
        if not _auth():
            return jsonify({"error": "not signed in"}), 403
        try:
            return jsonify(read_opinion(oid))
        except CLError as e:
            return jsonify({"error": str(e), "code": e.code}), 200
