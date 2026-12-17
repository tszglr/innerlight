"""Vetting checks: the app checks official public lists for the founder.

Built Dec 17, 2026 for The Watch's Vetting panel. Before this, the panel only
had a box the founder ticked by hand ("discipline history checked"). Now, when
a provider is added (by the founder or through the public sign-up page), the
app checks the official lists itself, re-checks every provider every month,
and gives one plain line for each provider: safe to approve, needs your look,
do not approve, or waiting on a step only the founder can do.

Every check here is free. Nothing here sends anyone's crisis words anywhere:
the only things looked up are a provider's own professional details (their
national provider number, license or bar number, and name).

Research behind it (layered, read Dec 17 2026):
- HHS Office of Inspector General exclusion list (LEIE): free monthly CSV with
  NPI and date of birth; no API. A name-only hit is a POSSIBLE match that OIG
  says must be confirmed on its own online search.
  https://oig.hhs.gov/exclusions/exclusions_list.asp
- NPPES NPI Registry API v2.1: free, live, no key. Status "A" = active. The
  license number in it is self-reported, so it points to a license; it does
  not prove one. https://npiregistry.cms.hhs.gov/api/?version=2.1
- Medi-Cal Suspended and Ineligible Provider List: California's own exclusion
  list, free CSV on the state's open data portal (CC BY).
  https://data.chhs.ca.gov/dataset/8f70e05d-baa5-4296-a5ab-36318d530670
- State Bar of California profile pages: no data feed; one gentle read of the
  public profile per bar number. Status words from the Bar's own key: Active,
  Inactive, Not Eligible to Practice Law, Disbarred, Resigned.
  https://www.calbar.ca.gov/Portals/0/documents/members/Status.html
- National Sex Offender Public Website: "Automated searching of NSOPW is
  strictly prohibited", so it stays a button plus the founder's own tick.
- Credentialing practice since NCQA's July 1, 2025 standards: exclusion and
  license checks monthly; re-verify before deciding if a file is older than
  120 days; full re-vet every 36 months.
"""
import csv
import io
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

USER_AGENT = "InnerLight-provider-vetting/1.0 (founder credential check)"

LEIE_URL = "https://oig.hhs.gov/exclusions/downloadables/UPDATED.csv"
OIG_SEARCH_URL = "https://exclusions.oig.hhs.gov/"
NPPES_URL = "https://npiregistry.cms.hhs.gov/api/?version=2.1&number="
NPPES_PAGE = "https://npiregistry.cms.hhs.gov/provider-view/"
MEDICAL_PACKAGE_URL = ("https://data.chhs.ca.gov/api/3/action/package_show?"
                       "id=8f70e05d-baa5-4296-a5ab-36318d530670")
MEDICAL_PAGE = "https://data.chhs.ca.gov/dataset/8f70e05d-baa5-4296-a5ab-36318d530670"
CALBAR_PROFILE = "https://apps.calbar.ca.gov/attorney/Licensee/Detail/"
DCA_SEARCH = "https://search.dca.ca.gov/"
NSOPW_URL = "https://www.nsopw.gov/"

LIST_MAX_AGE_DAYS = 30        # download the lists again after this
RECHECK_DAYS = 30             # re-check every provider this often
REVERIFY_DAYS = 120           # a pending file older than this is checked again before a decision
REVET_MONTHS = 36             # a full re-vet is suggested after this

# Plain status words the panel uses.
CLEAR, STOP, LOOK, YOURS, UNKNOWN = "clear", "stop", "look", "yours", "unknown"

_CRED_WORDS = {
    "DR", "MD", "DO", "PHD", "PSYD", "LCSW", "LMFT", "LPCC", "LPC", "MSW", "MFT",
    "RN", "NP", "PA", "ESQ", "JD", "MA", "MS", "BA", "BS", "MPH", "LMHC", "ASW",
    "AMFT", "APCC", "CADC", "LCADC", "MR", "MRS", "MS.", "MX", "JR", "SR", "II",
    "III", "IV", "PMHNP", "FNP", "LVN", "CNS",
}


def _now():
    return datetime.now(timezone.utc)


def _iso(dt=None):
    return (dt or _now()).replace(microsecond=0).isoformat()


def _parse_iso(s):
    try:
        d = datetime.fromisoformat(str(s))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _norm(s):
    return re.sub(r"[^A-Z0-9 ]+", " ", str(s or "").upper()).split()


def split_name(full):
    """'Dr. Jane A. Smith-Lee, LCSW' -> ('SMITH LEE', 'JANE'). Credentials and
    titles are dropped. Returns (last, first); either may be ''."""
    raw = str(full or "")
    if "," in raw:
        # "Smith, Jane" is last-first; "Jane Smith, LCSW" is first-last + credential
        head, tail = raw.split(",", 1)
        tail_words = [w for w in _norm(tail) if w not in _CRED_WORDS]
        head_words = [w for w in _norm(head) if w not in _CRED_WORDS]
        if tail_words and len(head_words) == 1:
            return head_words[0], tail_words[0]
        raw = head
    words = [w for w in _norm(raw) if w not in _CRED_WORDS]
    words = [w for w in words if len(w) > 1 or not words]  # drop middle initials
    if not words:
        return "", ""
    if len(words) == 1:
        return words[0], ""
    return words[-1], words[0]


def _nice_date(s):
    """'20200101' or '2020-01-01' -> 'Jan 1, 2020'; anything else -> as given."""
    d = _digits(s)
    if len(d) == 8 and d != "00000000":
        try:
            dt = datetime(int(d[:4]), int(d[4:6]), int(d[6:]))
            return dt.strftime("%b ") + str(dt.day) + dt.strftime(", %Y")
        except ValueError:
            return str(s or "")
    return str(s or "").strip()


def _digits(s):
    return re.sub(r"\D", "", str(s or ""))


def _http_get(url, timeout=25, max_bytes=60_000_000):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                               "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError("file larger than expected")
    return data


def _key_name(last, first):
    return " ".join(_norm(last)), (_norm(first) or [""])[0]


def _key_lic(lic):
    v = re.sub(r"[^A-Z0-9]", "", str(lic or "").upper())
    return v if len(v) >= 4 else ""


def _key_npi(npi):
    n = _digits(npi)
    return n if len(n) == 10 and n != "0000000000" else ""


def parse_leie(raw_bytes):
    """Read the OIG LEIE CSV (record layout: LASTNAME, FIRSTNAME, MIDNAME,
    BUSNAME, GENERAL, SPECIALTY, UPIN, NPI, DOB, ADDRESS, CITY, STATE, ZIP,
    EXCLTYPE, EXCLDATE, REINDATE, WAIVERDATE, WVRSTATE). Yields rows of
    (npi, last, first, business, license, state, since)."""
    text = io.TextIOWrapper(io.BytesIO(raw_bytes), encoding="utf-8-sig", errors="replace", newline="")
    for r in csv.DictReader(text):
        r = {str(k or "").strip().upper(): (v or "").strip() for k, v in r.items()}
        rein = _digits(r.get("REINDATE", ""))
        if rein and rein != "00000000":
            continue  # reinstated: no longer excluded
        last, first = _key_name(r.get("LASTNAME", ""), r.get("FIRSTNAME", ""))
        yield (_key_npi(r.get("NPI", "")), last, first,
               " ".join(_norm(r.get("BUSNAME", ""))), "",
               r.get("STATE", "").upper()[:2], r.get("EXCLDATE", ""))


def _pick(cols, *needles, avoid=()):
    for c in cols:
        cu = c.upper()
        if all(n in cu for n in needles) and not any(a in cu for a in avoid):
            return c
    return None


def parse_medical(raw_bytes):
    """Read the Medi-Cal Suspended and Ineligible list CSV. Its column names
    have changed over the years, so the columns are found by their words."""
    text = io.TextIOWrapper(io.BytesIO(raw_bytes), encoding="utf-8-sig", errors="replace", newline="")
    reader = csv.DictReader(text)
    cols = [c for c in (reader.fieldnames or []) if c]
    c_npi = _pick(cols, "NPI")
    c_last = _pick(cols, "LAST")
    c_first = _pick(cols, "FIRST")
    c_name = None if c_last else (_pick(cols, "PROVIDER", "NAME") or _pick(cols, "NAME", avoid=("BUS",)))
    c_bus = _pick(cols, "BUS") or _pick(cols, "ENTITY")
    c_lic = _pick(cols, "LICENSE", avoid=("TYPE", "STATE"))
    c_date = _pick(cols, "DATE")
    for r in reader:
        get = lambda c: (r.get(c) or "").strip() if c else ""
        last, first = get(c_last), get(c_first)
        if not last and c_name:
            last, first = split_name(get(c_name))
        last, first = _key_name(last, first)
        yield (_key_npi(get(c_npi)), last, first, " ".join(_norm(get(c_bus))),
               _key_lic(get(c_lic)), "", get(c_date))


def read_nppes(payload):
    """Turn an NPPES API answer into plain facts."""
    try:
        d = json.loads(payload) if isinstance(payload, (bytes, str)) else payload
    except ValueError:
        return None
    res = (d or {}).get("results") or []
    if not res:
        return {"found": False}
    p = res[0]
    b = p.get("basic") or {}
    if p.get("enumeration_type") == "NPI-2":
        name = b.get("organization_name", "")
    else:
        name = " ".join(x for x in [b.get("first_name", ""), b.get("last_name", "")] if x)
    lic = [{"license": t.get("license", ""), "state": t.get("state", ""),
            "what": t.get("desc", ""), "primary": bool(t.get("primary"))}
           for t in (p.get("taxonomies") or [])]
    return {"found": True, "active": b.get("status", "A") == "A",
            "name": name, "last": b.get("last_name", ""), "first": b.get("first_name", ""),
            "org": b.get("organization_name", ""),
            "credential": b.get("credential", ""), "updated": b.get("last_updated", ""),
            "kind": p.get("enumeration_type", ""), "licenses": lic}


_BAR_STATUSES = [
    ("NOT ELIGIBLE TO PRACTICE", STOP, "Not eligible to practice law"),
    ("DISBARRED", STOP, "Disbarred"),
    ("RESIGNED", STOP, "Resigned"),
    ("DECEASED", STOP, "Deceased"),
    ("INACTIVE", LOOK, "Inactive"),
    ("ACTIVE", CLEAR, "Active"),
]


def read_calbar(html_bytes):
    """Find the license status on a State Bar of California profile page."""
    text = re.sub(r"<[^>]+>", " ", html_bytes.decode("utf-8", errors="replace"))
    text = re.sub(r"&nbsp;|&#160;", " ", text)
    text = re.sub(r"\s+", " ", text).upper()
    out = {"status": None, "label": "", "discipline": None}
    m = re.search(r"LICENSE STATUS\s*:?\s*(.{0,60})", text)
    zone = m.group(1) if m else ""
    for word, verdict, label in _BAR_STATUSES:
        if word in zone:
            out.update(status=verdict, label=label)
            break
    if "NO PUBLIC RECORD OF DISCIPLINE" in text:
        out["discipline"] = "none"
    elif "DISCIPLINARY AND RELATED ACTIONS" in text and re.search(
            r"DISCIPLINARY AND RELATED ACTIONS.{0,400}(SUSPENSION|PROBATION|DISBAR|REPROVAL|DISCIPLINE IMPOSED)", text):
        out["discipline"] = "listed"
    return out


class VettingChecker:
    """Holds the downloaded lists and runs the checks. Safe to share across
    threads. `fetch` can be swapped for tests (it takes a URL and returns bytes)."""

    def __init__(self, data_dir, fetch=None):
        self.dir = os.path.join(data_dir, "vetting_lists")
        os.makedirs(self.dir, exist_ok=True)
        self.fetch = fetch or _http_get
        self._lock = threading.Lock()
        self._refresh_lock = threading.Lock()
        self.list_errors = {}

    # ---------- the lists ----------
    # The lists live in a small database file beside the downloads, so the
    # server never holds tens of thousands of names in memory.
    def _db(self):
        import sqlite3
        conn = sqlite3.connect(os.path.join(self.dir, "lists.db"), timeout=30)
        conn.execute("CREATE TABLE IF NOT EXISTS listed (list TEXT, npi TEXT, last TEXT, "
                     "first TEXT, bus TEXT, lic TEXT, state TEXT, since TEXT)")
        for col in ("npi", "last", "bus", "lic"):
            conn.execute("CREATE INDEX IF NOT EXISTS listed_%s ON listed(list, %s)" % (col, col))
        return conn

    def _meta_path(self):
        return os.path.join(self.dir, "lists.json")

    def _read_meta(self):
        try:
            with open(self._meta_path(), encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def _write_meta(self, meta):
        tmp = self._meta_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(meta, f)
        os.replace(tmp, self._meta_path())

    def _medical_csv_url(self):
        d = json.loads(self.fetch(MEDICAL_PACKAGE_URL))
        res = ((d or {}).get("result") or {}).get("resources") or []
        csvs = [r for r in res if str(r.get("format", "")).upper() == "CSV"
                or str(r.get("url", "")).lower().endswith(".csv")]
        if not csvs:
            raise ValueError("no CSV on the state's page")
        csvs.sort(key=lambda r: str(r.get("last_modified") or r.get("created") or ""), reverse=True)
        return csvs[0]["url"], str(csvs[0].get("last_modified") or csvs[0].get("created") or "")[:10]

    def refresh_lists(self, force=False):
        """Download each list if it is missing or older than LIST_MAX_AGE_DAYS.
        A failed download keeps the last good copy and is reported plainly."""
        with self._refresh_lock:
            meta = self._read_meta()
            for name in ("leie", "medical"):
                got = _parse_iso((meta.get(name) or {}).get("downloaded_at"))
                fresh = got and (_now() - got) < timedelta(days=LIST_MAX_AGE_DAYS)
                if fresh and not force:
                    continue
                try:
                    if name == "leie":
                        raw, src_date, parser = self.fetch(LEIE_URL), "", parse_leie
                    else:
                        url, src_date = self._medical_csv_url()
                        raw, parser = self.fetch(url), parse_medical
                    count = [0]

                    def _rows():
                        for r in parser(raw):
                            count[0] += 1
                            yield (name,) + r
                    conn = self._db()
                    try:
                        # one transaction: the old copy stays until the new one is complete
                        conn.execute("BEGIN")
                        conn.execute("DELETE FROM listed WHERE list=?", (name,))
                        conn.executemany("INSERT INTO listed VALUES (?,?,?,?,?,?,?,?)", _rows())
                        if count[0] < 10:
                            conn.rollback()
                            raise ValueError("the list came back nearly empty")
                        conn.commit()
                    finally:
                        conn.close()
                    del raw
                    meta[name] = {"downloaded_at": _iso(), "rows": count[0], "source_date": src_date}
                    self._write_meta(meta)
                    with self._lock:
                        self.list_errors.pop(name, None)
                except Exception as e:  # keep the last good copy
                    with self._lock:
                        self.list_errors[name] = "%s at %s" % (type(e).__name__, _iso())

    def list_status(self):
        meta = self._read_meta()
        out = {}
        for name, label in (("leie", "Federal exclusion list"), ("medical", "Medi-Cal suspended list")):
            m = meta.get(name) or {}
            out[name] = {"label": label, "downloaded_at": m.get("downloaded_at"),
                         "rows": m.get("rows", 0), "error": self.list_errors.get(name)}
        return out

    # ---------- one provider ----------
    def _list_check(self, name, label, link, npi, last, first, org, state, lic):
        m = self._read_meta().get(name) or {}
        if not m.get("rows"):
            return {"id": name, "name": label, "status": UNKNOWN, "link": link,
                    "line": "Could not read this list yet. The app tries again on its own."}
        conn = self._db()
        try:
            q = lambda sql, *a: conn.execute("SELECT state, since FROM listed WHERE list=? AND " + sql,
                                             (name,) + a).fetchall()
            n = _key_npi(npi)
            hit = q("npi=?", n) if n else []
            if hit:
                since = _nice_date(hit[0][1])
                return {"id": name, "name": label, "status": STOP, "link": link,
                        "line": "Their provider number is on this list%s. Do not approve." %
                                ((" (since " + since + ")") if since else "")}
            lk = _key_lic(lic)
            if lk and q("lic=?", lk):
                return {"id": name, "name": label, "status": STOP, "link": link,
                        "line": "Their license number is on this list. Do not approve."}
            hits = []
            if last:
                kl, kf = _key_name(last, first)
                hits = q("last=? AND first=?", kl, kf)
                st = str(state or "").strip().upper()[:2]
                if st and hits and any(h[0] for h in hits):
                    hits = [h for h in hits if h[0] == st]
            if not hits and org:
                hits = q("bus=?", " ".join(_norm(org)))
        finally:
            conn.close()
        if hits:
            return {"id": name, "name": label, "status": LOOK, "link": link,
                    "line": "Someone with the same name is on this list. It may be a different person. "
                            "Open the official search and check it before you decide."}
        when = _nice_date(m.get("source_date") or (m.get("downloaded_at") or "")[:10])
        return {"id": name, "name": label, "status": CLEAR, "link": link,
                "line": "Not on this list%s." % ((" (list of " + when + ")") if when else "")}

    def check(self, p):
        """p: dict with org, contact, side, credential_type, credential_id,
        credential_state, application (dict or None), manual (dict).
        Returns {verdict, line, checks:[...], checked_at}."""
        app = p.get("application") or {}
        manual = p.get("manual") or {}
        side = p.get("side") or "clinical"
        contact = p.get("contact") or app.get("contact") or ""
        last, first = split_name(contact)
        org = p.get("org") or ""
        state = (p.get("credential_state") or "").strip().upper()[:2]
        cid = p.get("credential_id") or ""
        ctype = (p.get("credential_type") or "").upper()
        npi = _digits(app.get("npi") or "")
        if not npi and ("NPI" in ctype or len(_digits(cid)) == 10 and side == "clinical"):
            npi = _digits(cid) if len(_digits(cid)) == 10 else ""
        lic = cid if "NPI" not in ctype else ""
        checks = []

        if side == "clinical":
            # 1. national provider number
            if npi:
                try:
                    info = read_nppes(self.fetch(NPPES_URL + npi))
                except Exception:
                    info = None
                link = NPPES_PAGE + npi
                if info is None:
                    checks.append({"id": "npi", "name": "National provider number", "status": UNKNOWN,
                                   "link": link, "line": "Could not reach the national registry. The app tries again on its own."})
                elif not info["found"]:
                    checks.append({"id": "npi", "name": "National provider number", "status": LOOK, "link": link,
                                   "line": "This number is not in the national registry. Ask them to check it."})
                elif not info["active"]:
                    checks.append({"id": "npi", "name": "National provider number", "status": STOP, "link": link,
                                   "line": "This number has been deactivated. Do not approve until they explain."})
                else:
                    reg_last = " ".join(_norm(info.get("last")))
                    name_ok = (not last) or info["kind"] == "NPI-2" or not reg_last or \
                        reg_last == " ".join(_norm(last)) or " ".join(_norm(last)) in reg_last
                    if not lic:
                        prim = [x for x in info["licenses"] if x["primary"]] or info["licenses"]
                        if prim:
                            lic = prim[0]["license"]
                            state = state or (prim[0]["state"] or "")[:2].upper()
                    lic_ok = True
                    if cid and "NPI" not in ctype and info["licenses"]:
                        mine = re.sub(r"[^A-Z0-9]", "", cid.upper())
                        lic_ok = any(re.sub(r"[^A-Z0-9]", "", (x["license"] or "").upper()).endswith(mine[-5:])
                                     for x in info["licenses"] if x["license"])
                    if not name_ok:
                        checks.append({"id": "npi", "name": "National provider number", "status": LOOK, "link": link,
                                       "line": "The number belongs to %s, not the name they gave. Ask them about it." % info["name"].title()})
                    elif not lic_ok:
                        checks.append({"id": "npi", "name": "National provider number", "status": LOOK, "link": link,
                                       "line": "Active, but the license number they gave is not the one in the registry. Ask them which is right."})
                    else:
                        what = next((x["what"] for x in info["licenses"] if x["primary"]), "") or \
                            (info["licenses"][0]["what"] if info["licenses"] else "")
                        checks.append({"id": "npi", "name": "National provider number", "status": CLEAR, "link": link,
                                       "line": "Active, and it matches %s%s." % (info["name"].title() or "them",
                                                                               (" (" + what + ")") if what else "")})
            else:
                checks.append({"id": "npi", "name": "National provider number", "status": LOOK, "link": NPPES_PAGE,
                               "line": "They did not give one. Most licensed clinicians have one; ask them for it."})
            # 2 and 3. exclusion lists
            checks.append(self._list_check("leie", "Federal exclusion list", OIG_SEARCH_URL,
                                           npi, last, first, org, state, ""))
            checks.append(self._list_check("medical", "California's Medi-Cal suspended list", MEDICAL_PAGE,
                                           npi, last, first, org, state, lic))
            # 4. license status: needs the founder (California's API needs his own sign-up)
            done = manual.get("license")
            if done:
                checks.append({"id": "license", "name": "License and discipline", "status": STOP if done.get("found") else CLEAR,
                               "link": DCA_SEARCH, "manual": True,
                               "line": ("You found a problem on %s." if done.get("found") else "You checked it on %s: current, no discipline.") % done.get("on", "")[:10]})
            else:
                where = "California's license search" if state in ("", "CA") else "the %s licensing board" % state
                checks.append({"id": "license", "name": "License and discipline", "status": YOURS,
                               "link": DCA_SEARCH if state in ("", "CA") else "", "manual": True,
                               "line": "Open %s%s, then tell the app what you saw." %
                                       (where, (" and search license " + lic) if lic else "")})
        else:
            # attorneys: the State Bar
            bar = _digits(cid)
            if state in ("", "CA") and bar:
                link = CALBAR_PROFILE + bar
                try:
                    info = read_calbar(self.fetch(CALBAR_PROFILE + bar))
                except Exception:
                    info = None
                if not info or not info["status"]:
                    checks.append({"id": "bar", "name": "State Bar status", "status": UNKNOWN, "link": link,
                                   "line": "Could not read the State Bar page. Open it to see their status."})
                else:
                    line = {CLEAR: "Active, allowed to practice law in California.",
                            LOOK: "Inactive. They cannot practice law right now.",
                            STOP: "%s. Do not approve." % info["label"]}[info["status"]]
                    checks.append({"id": "bar", "name": "State Bar status", "status": info["status"],
                                   "link": link, "line": line})
                disc = manual.get("bar_discipline")
                if info and info.get("discipline") == "listed":
                    checks.append({"id": "bar_discipline", "name": "Bar discipline", "status": LOOK, "link": link,
                                   "line": "Their profile lists discipline. Read it before you decide."})
                elif disc:
                    checks.append({"id": "bar_discipline", "name": "Bar discipline", "status": STOP if disc.get("found") else CLEAR,
                                   "link": link, "manual": True,
                                   "line": ("You found discipline on %s." if disc.get("found") else "You checked it on %s: no discipline.") % disc.get("on", "")[:10]})
                elif info and info.get("discipline") == "none":
                    checks.append({"id": "bar_discipline", "name": "Bar discipline", "status": CLEAR, "link": link,
                                   "line": "Their profile shows no public record of discipline."})
                else:
                    checks.append({"id": "bar_discipline", "name": "Bar discipline", "status": YOURS, "link": link,
                                   "manual": True, "line": "Open their State Bar page, read the discipline part, then tell the app what you saw."})
            elif not bar:
                checks.append({"id": "bar", "name": "State Bar status", "status": LOOK, "link": "",
                               "line": "They did not give a bar number. Ask them for it."})
            else:
                checks.append({"id": "bar", "name": "State Bar status", "status": YOURS, "link": "", "manual": True,
                               "line": "Their bar is in %s. Look them up on that state's bar website, then tell the app what you saw." % state})
                done = manual.get("bar_discipline")
                if done:
                    checks[-1].update(status=STOP if done.get("found") else CLEAR,
                                      line=("You found a problem on %s." if done.get("found") else "You checked it on %s: active, no discipline.") % done.get("on", "")[:10])

        # 5. sex offender registry: by hand only (its rules forbid automatic searching)
        done = manual.get("nsopw")
        if done:
            checks.append({"id": "nsopw", "name": "Sex offender registry", "status": STOP if done.get("found") else CLEAR,
                           "link": NSOPW_URL, "manual": True,
                           "line": ("You found a record on %s. Do not approve." if done.get("found") else "You searched it on %s: no record.") % done.get("on", "")[:10]})
        else:
            checks.append({"id": "nsopw", "name": "Sex offender registry", "status": YOURS, "link": NSOPW_URL, "manual": True,
                           "line": "Its rules forbid automatic searching. Search their name there yourself, then tell the app what you saw."})

        return summarize(checks)


def summarize(checks):
    stops = [c for c in checks if c["status"] == STOP]
    looks = [c for c in checks if c["status"] == LOOK]
    yours = [c for c in checks if c["status"] == YOURS]
    unknown = [c for c in checks if c["status"] == UNKNOWN]
    left = ""
    if yours:
        left = " %d step%s left for you: %s." % (
            len(yours), "" if len(yours) == 1 else "s", ", ".join(c["name"].lower() for c in yours))
    if stops:
        c = stops[0]
        why = c["line"].replace(" Do not approve until they explain.", "").replace(" Do not approve.", "")
        verdict, line = STOP, "Do not approve. " + c["name"] + ": " + why
    elif looks:
        verdict, line = LOOK, "Needs your look. " + looks[0]["name"] + ": " + looks[0]["line"]
    elif unknown:
        verdict = UNKNOWN
        names = [c["name"] for c in unknown]
        named = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
        line = ("Not finished yet. The app could not reach: %s. It tries again on its own." % named) + left
    elif yours:
        verdict, line = YOURS, "Everything the app can check is clear." + left
    else:
        verdict, line = CLEAR, "Safe to approve. Every check is clear."
    return {"verdict": verdict, "line": line, "checks": checks, "checked_at": _iso()}


def needs_recheck(checked_at, days=RECHECK_DAYS):
    d = _parse_iso(checked_at)
    return d is None or (_now() - d) >= timedelta(days=days)


def due_note(created_at, decided_at, status):
    """A plain reminder about re-verifying and re-vetting, or ''."""
    now = _now()
    if status == "pending":
        c = _parse_iso(created_at)
        if c and (now - c) >= timedelta(days=REVERIFY_DAYS):
            return "Waiting over 120 days. The app checked again today; decide on today's results."
    if status == "vetted":
        d = _parse_iso(decided_at)
        if d and (now - d) >= timedelta(days=30 * REVET_MONTHS):
            return "Approved over 3 years ago. A full re-vet is due."
    return ""
