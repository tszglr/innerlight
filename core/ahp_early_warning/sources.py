"""
Where the early warning indicator gets its information.

Every source here is free. One (abuse.ch ThreatFox) needs a free key that
the founder signs up for; it stays off until that key is set. Each source is
read over HTTPS only, with a time limit and a size limit, and everything it
returns is treated as plain data: nothing a feed says is ever run, opened or
followed. Only titles, dates, short descriptions and links are kept.

Each source turns what it reads into "signals" with the same shape:
  {source, kind, id, title, date, text, link, cves, products, extra}
kind is one of: exploited, vuln, breach, ioc, news, advisory
"""

from __future__ import annotations

import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

TIMEOUT = 20
MAX_BYTES = 8 * 1024 * 1024
DEFAULT_UA = "AHP-EarlyWarning/1.0"


class SourceError(Exception):
    pass


def _ua() -> str:
    # Some sources ask automated readers to name themselves. The founder can
    # add a contact address with EW_USER_AGENT; nothing personal is sent
    # unless he chooses to.
    return os.environ.get("EW_USER_AGENT", DEFAULT_UA)


def http_get(url: str, headers: dict | None = None, data: bytes | None = None,
             method: str | None = None) -> bytes:
    if not url.startswith("https://"):
        raise SourceError("only https addresses are read")
    h = {"User-Agent": _ua(), "Accept": "*/*"}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read(MAX_BYTES + 1)
    except Exception as exc:
        raise SourceError(f"could not read {urllib.parse.urlsplit(url).netloc}: {str(exc)[:120]}")
    if len(body) > MAX_BYTES:
        raise SourceError("answer too large; refused")
    return body


def _json(body: bytes):
    try:
        return json.loads(body.decode("utf-8"))
    except Exception:
        raise SourceError("answer was not readable data")


def _safe_xml(body: bytes) -> ET.Element:
    # Feeds are outside data. A document that declares its own entities can
    # be used to blow up memory, so any such document is refused outright.
    head = body[:4096].lower()
    if b"<!doctype" in head or b"<!entity" in body.lower():
        raise SourceError("feed declared its own entities; refused")
    try:
        return ET.fromstring(body)
    except ET.ParseError:
        raise SourceError("feed was not readable")


_TAG = re.compile(r"<[^>]{0,500}>")
_CVE = re.compile(r"CVE-\d{4}-\d{4,7}", re.I)


def clean(text: str | None, limit: int = 400) -> str:
    t = _TAG.sub(" ", text or "")
    t = re.sub(r"\s+", " ", t).strip()
    return t[:limit]


def _iso(d: str | None) -> str:
    if not d:
        return ""
    d = d.strip()
    try:
        return parsedate_to_datetime(d).astimezone(timezone.utc).strftime("%Y-%m-%d")
    except Exception:
        pass
    m = re.match(r"(\d{4}-\d{2}-\d{2})", d)
    return m.group(1) if m else ""


def _signal(source, kind, sid, title, date, text="", link="", cves=None,
            products=None, extra=None) -> dict:
    if link and not link.startswith("https://"):
        link = ""
    return {"source": source, "kind": kind, "id": str(sid)[:80],
            "title": clean(title, 200), "date": _iso(date) if date else "",
            "text": clean(text), "link": link[:300],
            "cves": sorted({c.upper() for c in (cves or [])})[:20],
            "products": [clean(p, 60).lower() for p in (products or []) if p][:10],
            "extra": extra or {}}


# --------------------------------------------------------------------------
# 1. CISA Known Exploited Vulnerabilities: weaknesses attackers are using
#    right now, confirmed by the U.S. Cybersecurity and Infrastructure
#    Security Agency. Free, public, no key.
# --------------------------------------------------------------------------
KEV_URLS = [
    "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json",
    # CISA's own copy on GitHub, used if the first address cannot be reached.
    "https://raw.githubusercontent.com/cisagov/kev-data/main/known_exploited_vulnerabilities.json",
]


def parse_kev(doc: dict) -> tuple[list[dict], dict]:
    if not isinstance(doc, dict) or not isinstance(doc.get("vulnerabilities"), list):
        raise SourceError("KEV answer had no vulnerability list")
    out = []
    for v in doc["vulnerabilities"]:
        if not isinstance(v, dict) or not v.get("cveID"):
            continue
        out.append(_signal(
            "cisa-kev", "exploited", v["cveID"],
            v.get("vulnerabilityName") or v["cveID"], v.get("dateAdded"),
            v.get("shortDescription", ""),
            "https://nvd.nist.gov/vuln/detail/" + str(v["cveID"]),
            [v["cveID"]], [v.get("vendorProject", ""), v.get("product", "")],
            {"ransomware": v.get("knownRansomwareCampaignUse") == "Known",
             "due": str(v.get("dueDate", ""))[:10],
             "action": clean(v.get("requiredAction", ""), 200)}))
    meta = {"catalog": str(doc.get("catalogVersion", ""))[:20],
            "count": len(out)}
    return out, meta


def fetch_kev() -> tuple[list[dict], dict]:
    last = None
    for url in KEV_URLS:
        try:
            return parse_kev(_json(http_get(url)))
        except SourceError as exc:
            last = exc
    raise last or SourceError("KEV unreachable")


# --------------------------------------------------------------------------
# 2. OSV (Open Source Vulnerabilities, run by Google with the open-source
#    community): known weaknesses in the EXACT package versions InnerLight
#    runs. Free, no key. Includes GitHub's and PyPI's own advisories.
# --------------------------------------------------------------------------
OSV_BATCH = "https://api.osv.dev/v1/querybatch"
OSV_VULN = "https://api.osv.dev/v1/vulns/"


def _fixed_versions(vuln: dict, package: str) -> list[str]:
    fixed = []
    for aff in vuln.get("affected", []) or []:
        pkg = (aff.get("package") or {})
        if re.sub(r"[-_.]+", "-", str(pkg.get("name", ""))).lower() != package:
            continue
        for rng in aff.get("ranges", []) or []:
            for ev in rng.get("events", []) or []:
                if ev.get("fixed"):
                    fixed.append(str(ev["fixed"])[:30])
    return sorted(set(fixed))


def parse_osv_vuln(vuln: dict, package: str, version: str) -> dict:
    aliases = [a for a in vuln.get("aliases", []) or [] if _CVE.fullmatch(str(a))]
    sev = ""
    dbs = vuln.get("database_specific") or {}
    if isinstance(dbs, dict):
        sev = str(dbs.get("severity", ""))[:20]
    return _signal(
        "osv", "vuln", vuln.get("id", "?"),
        vuln.get("summary") or vuln.get("id", ""),
        vuln.get("published") or vuln.get("modified"),
        vuln.get("details", ""),
        "https://osv.dev/vulnerability/" + urllib.parse.quote(str(vuln.get("id", ""))),
        aliases, [package],
        {"package": package, "running": version, "fixed": _fixed_versions(vuln, package),
         "severity": sev, "direct": True})


def fetch_osv(packages: dict[str, str]) -> tuple[list[dict], dict]:
    names = sorted(packages)
    if not names:
        return [], {"checked": 0}
    q = {"queries": [{"package": {"ecosystem": "PyPI", "name": n}, "version": packages[n]}
                     for n in names]}
    res = _json(http_get(OSV_BATCH, {"Content-Type": "application/json"},
                         json.dumps(q).encode(), "POST"))
    out = []
    for name, r in zip(names, res.get("results", []) or []):
        for v in (r or {}).get("vulns", []) or []:
            vid = str(v.get("id", ""))
            if not re.fullmatch(r"[A-Za-z0-9.\-:]{3,60}", vid):
                continue
            try:
                full = _json(http_get(OSV_VULN + urllib.parse.quote(vid)))
            except SourceError:
                full = {"id": vid, "summary": vid}
            out.append(parse_osv_vuln(full, name, packages[name]))
    return out, {"checked": len(names)}


# --------------------------------------------------------------------------
# 3. EPSS (Exploit Prediction Scoring System, from FIRST): the chance, from
#    0 to 1, that a weakness will be used by attackers in the next 30 days.
#    Free, no key. Used to rank weaknesses that touch InnerLight.
# --------------------------------------------------------------------------
EPSS_URL = "https://api.first.org/data/v1/epss?cve="


def parse_epss(doc: dict) -> dict[str, dict]:
    out = {}
    for row in (doc or {}).get("data", []) or []:
        try:
            out[str(row["cve"]).upper()] = {"epss": float(row["epss"]),
                                           "percentile": float(row["percentile"]),
                                           "date": str(row.get("date", ""))[:10]}
        except Exception:
            continue
    return out


def fetch_epss(cves: list[str]) -> dict[str, dict]:
    cves = [c for c in sorted(set(cves)) if _CVE.fullmatch(c)][:100]
    if not cves:
        return {}
    return parse_epss(_json(http_get(EPSS_URL + ",".join(cves))))


# --------------------------------------------------------------------------
# 4. Have I Been Pwned: the public list of data breaches, with the date each
#    was added and what kinds of data were taken. Free, no key. Its data is
#    shared under CC BY 4.0, so the founder page names it as the source.
# --------------------------------------------------------------------------
HIBP_URL = "https://haveibeenpwned.com/api/v3/breaches"


def parse_hibp(doc) -> list[dict]:
    if not isinstance(doc, list):
        raise SourceError("breach list was not a list")
    out = []
    for b in doc:
        if not isinstance(b, dict) or not b.get("Name"):
            continue
        domain = str(b.get("Domain", ""))[:80].lower()
        out.append(_signal(
            "hibp", "breach", b["Name"], b.get("Title") or b["Name"],
            b.get("AddedDate"), "", "https://haveibeenpwned.com/",
            [], [domain, str(b.get("Name", "")).lower()],
            {"domain": domain, "count": int(b.get("PwnCount") or 0),
             "data": [clean(x, 40) for x in (b.get("DataClasses") or [])][:12],
             "breach_date": str(b.get("BreachDate", ""))[:10],
             "verified": bool(b.get("IsVerified"))}))
    return out


def fetch_hibp() -> tuple[list[dict], dict]:
    items = parse_hibp(_json(http_get(HIBP_URL)))
    return items, {"count": len(items)}


# --------------------------------------------------------------------------
# 5. RSS news and advisory feeds: CISA's advisories (official) and Axios
#    (news; the founder's own pick). Only the headline, date and link are
#    kept. Headlines are shown only on the founder page, never on the public
#    site.
# --------------------------------------------------------------------------
FEEDS = {
    "cisa-advisories": ("advisory", "https://www.cisa.gov/cybersecurity-advisories/all.xml"),
    "axios": ("news", "https://api.axios.com/feed/all/"),
}

# Words that mark a news story as being about attacks, breaches or theft.
CYBER_WORDS = ["hack", "breach", "cyber", "ransomware", "malware", "phishing",
               "data leak", "leaked", "exploit", "vulnerab", "zero-day", "zero day",
               "stolen", "theft", "smuggl", "spyware", "botnet", "ddos",
               "credential", "password", "intrusion", "espionage", "supply chain",
               "chip", "nvidia", "encryption", "quantum",
               # news about the locking methods themselves (AHP's own kind)
               "cryptograph", "cipher", "side-channel", "side channel", "scrypt",
               "aes-", "cracked", "cyberattack"]


def parse_rss(body: bytes, source: str, kind: str, keep_all: bool) -> list[dict]:
    root = _safe_xml(body)
    out = []
    items = root.iter("item")
    atom = "{http://www.w3.org/2005/Atom}"
    for it in list(items) or list(root.iter(atom + "entry")):
        def g(tag):
            el = it.find(tag)
            if el is None:
                el = it.find(atom + tag)
            return (el.text or "") if el is not None else ""
        title = g("title")
        link = g("link")
        if not link:
            le = it.find(atom + "link")
            link = le.get("href", "") if le is not None else ""
        desc = g("description") or g("summary")
        date = g("pubDate") or g("published") or g("updated")
        blob = (title + " " + desc).lower()
        if not keep_all and not any(w in blob for w in CYBER_WORDS):
            continue
        out.append(_signal(source, kind, link or title, title, date, desc,
                           link.strip(), _CVE.findall(title + " " + desc)))
    return out


def fetch_feed(name: str) -> tuple[list[dict], dict]:
    kind, url = FEEDS[name]
    items = parse_rss(http_get(url), name, kind, keep_all=(kind == "advisory"))
    return items, {"count": len(items)}


# --------------------------------------------------------------------------
# 6. abuse.ch ThreatFox (run with Spamhaus): addresses of machines that are
#    attacking or controlling hacked computers right now. Free, but since
#    June 30, 2025 it needs a free key (EW_ABUSECH_KEY). Off until set.
# --------------------------------------------------------------------------
THREATFOX_URL = "https://threatfox-api.abuse.ch/api/v1/"
_IPPORT = re.compile(r"^(\d{1,3}(?:\.\d{1,3}){3})(?::\d{1,5})?$")


def parse_threatfox(doc: dict) -> list[dict]:
    out = []
    data = (doc or {}).get("data")
    if not isinstance(data, list):
        return out
    for row in data:
        if not isinstance(row, dict):
            continue
        ioc = str(row.get("ioc", ""))
        m = _IPPORT.match(ioc)
        if not m or int(row.get("confidence_level") or 0) < 75:
            continue
        if not all(0 <= int(p) <= 255 for p in m.group(1).split(".")):
            continue
        out.append(_signal("threatfox", "ioc", m.group(1),
                           str(row.get("malware_printable", "attacker address")),
                           row.get("first_seen"), str(row.get("threat_type_desc", "")),
                           "https://threatfox.abuse.ch/", [], [],
                           {"ip": m.group(1), "confidence": int(row.get("confidence_level") or 0)}))
    return out


def fetch_threatfox() -> tuple[list[dict], dict]:
    key = os.environ.get("EW_ABUSECH_KEY", "")
    if not key:
        raise SourceError("off: needs the free abuse.ch key (EW_ABUSECH_KEY)")
    body = json.dumps({"query": "get_iocs", "days": 1}).encode()
    items = parse_threatfox(_json(http_get(THREATFOX_URL, {"Auth-Key": key,
                                                         "Content-Type": "application/json"}, body, "POST")))
    return items, {"count": len(items)}


# Plain-words description of every source, for the founder page and the PDF.
CATALOG = [
    {"name": "cisa-kev", "who": "U.S. Cybersecurity and Infrastructure Security Agency (CISA)",
     "what": "Weaknesses attackers are confirmed to be using right now", "cost": "Free", "key": "None"},
    {"name": "osv", "who": "OSV, run by Google with the open-source community",
     "what": "Known weaknesses in the exact package versions InnerLight runs", "cost": "Free", "key": "None"},
    {"name": "epss", "who": "FIRST (Forum of Incident Response and Security Teams)",
     "what": "The chance a weakness will be used by attackers in the next 30 days", "cost": "Free", "key": "None"},
    {"name": "hibp", "who": "Have I Been Pwned",
     "what": "Newly reported data breaches, and what kinds of data were taken", "cost": "Free", "key": "None"},
    {"name": "cisa-advisories", "who": "CISA advisories feed",
     "what": "Official alerts and warnings", "cost": "Free", "key": "None"},
    {"name": "axios", "who": "Axios (news)",
     "what": "News headlines about hacking, breaches and theft", "cost": "Free", "key": "None"},
    {"name": "threatfox", "who": "abuse.ch ThreatFox, with Spamhaus",
     "what": "Addresses of machines attacking right now, for the site's shield", "cost": "Free",
     "key": "Free sign-up key"},
]
