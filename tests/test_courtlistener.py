"""Court records search (CourtListener), Dec 17 2026. Answers are shaped like
CourtListener's published v4 format; nothing here reaches the internet."""
import io
import json
import os
import sys
import unittest
import urllib.error
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "core"))
import courtlistener as cl  # noqa: E402

CASES = {"count": 1234, "next": "https://www.courtlistener.com/api/rest/v4/search/?cursor=abc%3D%3D&q=x&type=o",
         "results": [{"caseName": "Tarasoff v. Regents of University of California", "court": "California Supreme Court",
                      "court_id": "cal", "dateFiled": "1976-07-01", "citation": ["17 Cal. 3d 425", "551 P.2d 334"],
                      "citeCount": 1590, "docketNumber": "S.F. 23042", "status": "Published", "judge": "Tobriner",
                      "absolute_url": "/opinion/1234/tarasoff/",
                      "opinions": [{"id": 5678, "snippet": "a <mark>duty to warn</mark> <script>alert(1)</script> the victim"}]}]}
DOCKETS = {"count": 2, "next": None,
           "results": [{"caseName": "Doe v. Example Corp", "court": "District Court, N.D. California", "court_id": "cand",
                        "dateFiled": "2025-03-04", "docketNumber": "5:25-cv-01234", "cause": "28:1331 Federal Question",
                        "assignedTo": "Jane Judge", "docket_absolute_url": "/docket/99/doe-v-example/", "more_docs": True,
                        "recap_documents": [{"document_number": "1", "description": "COMPLAINT", "entry_date_filed": "2025-03-04",
                                             "is_available": True, "absolute_url": "/docket/99/1/doe/", "snippet": "the <mark>complaint</mark>"}]}]}
AUDIO = {"count": 1, "next": None, "results": [{"caseName": "State v. Someone", "court": "Ninth Circuit", "dateArgued": "2024-05-01",
                                                "docketNumber": "23-100", "absolute_url": "/audio/7/state/", "snippet": "argued"}]}
OPINION = {"id": 5678, "plain_text": "", "html_with_citations": "<p>First part.</p><p>Second &amp; last.</p>",
           "absolute_url": "/opinion/1234/tarasoff/"}

SEEN = []


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def opener(req, timeout=None):
    SEEN.append(req)
    u = req.full_url
    q = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
    if "/opinions/" in u:
        body = OPINION
    elif q.get("type") == ["r"]:
        body = DOCKETS
    elif q.get("type") == ["oa"]:
        body = AUDIO
    else:
        body = CASES
    return _Resp(json.dumps(body).encode())


def err(code):
    def op(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, code, "x", {}, None)
    return op


class CourtListenerTests(unittest.TestCase):
    def setUp(self):
        for n in cl.TOKEN_NAMES:
            os.environ.pop(n, None)
        os.environ["COURTLISTENER_TOKEN"] = "SECRET-T"
        cl._CACHE.clear(); cl._CALLS.clear(); cl._STATE["slow_until"] = 0.0
        SEEN.clear()

    def tearDown(self):
        os.environ.pop("COURTLISTENER_TOKEN", None)

    def test_key_names_and_off(self):
        os.environ.pop("COURTLISTENER_TOKEN")
        self.assertFalse(cl.is_on())
        os.environ["COURTLISTENER_API_KEY"] = "K"
        self.assertTrue(cl.is_on())
        os.environ.pop("COURTLISTENER_API_KEY")
        with self.assertRaises(cl.CLError) as c:
            cl.search("duty to warn", opener=opener)
        self.assertEqual(c.exception.code, "nokey")

    def test_case_law_meaning_search(self):
        r = cl.search("therapist must warn a person in danger", "o", meaning=True, court="cal ca9",
                      after="1970-01-01", before="1990-12-31", opener=opener)
        q = urllib.parse.parse_qs(urllib.parse.urlparse(SEEN[0].full_url).query)
        self.assertEqual(q["semantic"], ["true"])
        self.assertEqual(q["court"], ["cal ca9"])
        self.assertEqual(q["filed_after"], ["1970-01-01"])
        self.assertNotIn("order_by", q)                     # meaning search ranks by meaning
        self.assertEqual(SEEN[0].get_header("Authorization"), "Token SECRET-T")
        c = r["results"][0]
        self.assertEqual(r["count"], 1234)
        self.assertEqual(c["cites"][0], "17 Cal. 3d 425")
        self.assertEqual(c["cited_by"], 1590)
        self.assertEqual(c["opinion_id"], 5678)
        self.assertIn("<mark>duty to warn</mark>", c["snippet"])
        self.assertNotIn("<script>", c["snippet"])
        self.assertTrue(c["url"].startswith("https://www.courtlistener.com/opinion/1234"))
        self.assertEqual(urllib.parse.unquote(r["next"]), "abc==")
        self.assertNotIn("SECRET", json.dumps(r))

    def test_keyword_order_and_unpublished(self):
        cl.search("mold retaliation", "o", meaning=False, order="cited", unpublished=True, opener=opener)
        q = urllib.parse.parse_qs(urllib.parse.urlparse(SEEN[0].full_url).query)
        self.assertEqual(q["order_by"], ["citeCount desc"])
        self.assertEqual(q["stat_Unpublished"], ["on"])
        self.assertEqual(q["stat_Published"], ["on"])
        self.assertNotIn("semantic", q)

    def test_next_page_cursor_goes_back(self):
        r = cl.search("x", opener=opener)
        cl.search("x", cursor=r["next"], opener=opener)
        q = urllib.parse.parse_qs(urllib.parse.urlparse(SEEN[-1].full_url).query)
        self.assertEqual(q["cursor"], ["abc=="])

    def test_filings_and_audio(self):
        r = cl.search("complaint", "r", meaning=True, order="cited", opener=opener)
        q = urllib.parse.parse_qs(urllib.parse.urlparse(SEEN[0].full_url).query)
        self.assertNotIn("semantic", q)                     # meaning search is case law only
        self.assertEqual(q["order_by"], ["score desc"])     # "most cited" is case law only
        d = r["results"][0]
        self.assertEqual(d["docket"], "5:25-cv-01234")
        self.assertTrue(d["docs"][0]["available"])
        self.assertTrue(d["more_docs"])
        self.assertTrue(d["url"].endswith("/docket/99/doe-v-example/"))
        a = cl.search("argument", "oa", order="new", opener=opener)
        q = urllib.parse.parse_qs(urllib.parse.urlparse(SEEN[-1].full_url).query)
        self.assertEqual(q["order_by"], ["dateArgued desc"])
        self.assertEqual(a["results"][0]["date"], "2024-05-01")

    def test_bad_input_refused(self):
        for kw in ({"q": ""}, {"q": "x", "court": "ca9; drop"}, {"q": "x", "after": "yesterday"},
                   {"q": "x", "cursor": "http://evil/?a"}):
            with self.assertRaises(cl.CLError):
                cl.build_search_url(**kw)

    def test_only_courtlistener_api(self):
        with self.assertRaises(cl.CLError):
            cl.fetch("https://evil.example.com/api/", opener=opener)

    def test_cache_saves_requests(self):
        cl.search("same words", opener=opener)
        cl.search("same words", opener=opener)
        self.assertEqual(len(SEEN), 1)

    def test_speed_limit(self):
        for i in range(cl.PER_MINUTE):
            cl.search("q%d" % i, opener=opener)
        with self.assertRaises(cl.CLError) as c:
            cl.search("one too many", opener=opener)
        self.assertEqual(c.exception.code, "slow")

    def test_plain_errors(self):
        with self.assertRaises(cl.CLError) as c:
            cl.search("a", opener=err(429))
        self.assertEqual(c.exception.code, "slow")
        cl._STATE["slow_until"] = 0.0
        with self.assertRaises(cl.CLError) as c:
            cl.search("b", opener=err(401))
        self.assertEqual(c.exception.code, "badkey")
        self.assertNotIn("SECRET", str(c.exception))

    def test_read_opinion(self):
        d = cl.read_opinion(5678, opener=opener)
        self.assertIn("First part.", d["text"])
        self.assertIn("Second & last.", d["text"])
        self.assertIn("fields=", SEEN[0].full_url)
        with self.assertRaises(cl.CLError):
            cl.read_opinion("x")

    def test_study_cases_falls_back_to_keywords(self):
        calls = []

        def op(req, timeout=None):
            calls.append(req.full_url)
            if "semantic=true" in req.full_url:
                raise urllib.error.HTTPError(req.full_url, 500, "x", {}, None)
            return opener(req)
        r = cl.study_cases("duty to warn", opener=op)
        self.assertEqual(len(calls), 2)
        self.assertEqual(r[0]["name"], "Tarasoff v. Regents of University of California")


class CourtRoomTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("STUDY_FILE", "/tmp/st.json")
        import axiom_harmony_unified_app as m
        cls.m = m

    def setUp(self):
        os.environ["COURTLISTENER_TOKEN"] = "SECRET-T"
        cl._CACHE.clear(); cl._CALLS.clear(); cl._STATE["slow_until"] = 0.0

    def tearDown(self):
        os.environ.pop("COURTLISTENER_TOKEN", None)

    def test_room_needs_sign_in(self):
        c = self.m.app.test_client()
        self.assertNotIn('id="kinds"', c.get("/watch/courts").get_data(as_text=True))
        self.assertEqual(c.get("/api/courts/status").status_code, 403)
        self.assertEqual(c.post("/api/courts/search", json={"q": "x"}).status_code, 403)

    def test_room_and_status_for_founder(self):
        c = self.m.app.test_client()
        with c.session_transaction() as s:
            s["founder_ok"] = True
        page = c.get("/watch/courts").get_data(as_text=True)
        self.assertIn("Court records search", page)
        for brown in ("#7a4a5c", "#a86b6b", "#c56a2c", "#b24a2a", "#92400e", "#8b4513", "brown"):
            self.assertNotIn(brown, page.lower())
        d = c.get("/api/courts/status").get_json()
        self.assertTrue(d["on"])
        self.assertNotIn("SECRET", json.dumps(d))
        d = c.post("/api/courts/search", json={"q": ""}).get_json()
        self.assertIn("Type what you are looking for", d["error"])

    def test_tool_is_listed(self):
        import watch_shell as ws
        self.assertTrue(any(t["id"] == "courts" and t["href"] == "/watch/courts" for t in ws.TOOLS))
        self.assertIn("scale", ws._ICONS)


if __name__ == "__main__":
    unittest.main()
