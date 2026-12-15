"""The Watch source library, tested with recorded-shape answers.

Each source's parser is fed an answer shaped exactly like that source's
published format (eCFR, Federal Register, MedlinePlus, PubMed, openFDA,
CourtListener, GovInfo, Open States). No network is used here: the build
computer cannot reach those sites, so the live check happens after deploy.

Also checked: Cornell LII links are built correctly; search topics never
carry digits, emails or handles; a planning failure falls back to keywords;
the source check catches a law or case the study names but did not pull,
honors "(not in the pulled sources — verify)" marks, catches citation numbers
that do not exist, and flags diagnosing words in a medical study; the keyed
sources stay OFF with no key; the study endpoint returns sources and a check.
"""
import io
import json
import os
import sys
import unittest
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core"))
import watch_sources as ws  # noqa: E402

ECFR = {"results": [{"hierarchy": {"title": "45", "part": "164", "section": "164.508"},
                     "headings": {"section": "Uses and disclosures for which an authorization is required."},
                     "full_text_excerpt": "a covered entity must obtain an <strong>authorization</strong> for any use or disclosure of <strong>psychotherapy notes</strong>",
                     "starts_on": "2024-04-26"}]}
FEDREG = {"results": [{"title": "HIPAA Privacy Rule To Support Reproductive Health Care Privacy",
                       "type": "Rule", "abstract": "This final rule modifies the Standards for Privacy.",
                       "document_number": "2024-08503", "html_url": "https://www.federalregister.gov/documents/2024/04/26/2024-08503/x",
                       "publication_date": "2024-04-26", "agencies": [{"name": "Health and Human Services Department"}]}]}
MEDLINE = """<?xml version="1.0" encoding="UTF-8"?>
<nlmSearchResult><term>panic attack</term><count>1</count>
<list num="1" start="0" per="1">
<document rank="0" url="https://medlineplus.gov/panicdisorder.html">
<content name="title">&lt;span class="qt0"&gt;Panic&lt;/span&gt; Disorder</content>
<content name="organizationName">National Library of Medicine</content>
<content name="FullSummary">&lt;p&gt;Panic disorder is a type of anxiety disorder. It causes panic attacks.&lt;/p&gt;</content>
<content name="snippet">short</content>
</document></list></nlmSearchResult>"""
PM_SEARCH = {"esearchresult": {"idlist": ["38000001", "38000002"]}}
PM_SUMMARY = {"result": {"uids": ["38000001", "38000002"],
                         "38000001": {"title": "Crisis lines and suicide prevention: a systematic review.",
                                      "pubdate": "2025 Mar", "fulljournalname": "Crisis", "source": "Crisis"},
                         "38000002": {"title": "Safety planning interventions.", "pubdate": "2024",
                                      "fulljournalname": "JAMA Psychiatry", "source": "JAMA Psychiatry"}}}
FDA = {"results": [{"openfda": {"generic_name": ["SERTRALINE HYDROCHLORIDE"]}, "set_id": "abc-123",
                    "effective_time": "20250101", "boxed_warning": ["WARNING: SUICIDAL THOUGHTS AND BEHAVIORS"],
                    "indications_and_usage": ["Sertraline is indicated for major depressive disorder."]}]}
CL = {"results": [{"caseName": "Tarasoff v. Regents of University of California", "court": "California Supreme Court",
                   "citation": ["17 Cal. 3d 425"], "dateFiled": "1976-07-01",
                   "absolute_url": "/opinion/1175986/tarasoff-v-regents/", "opinions": [{"snippet": "duty to warn"}]}]}
GOVINFO = {"results": [{"title": "988 Lifeline Cybersecurity Responsibility Act", "packageId": "BILLS-118hr498ih",
                        "dateIssued": "2023-01-24"}]}
OPENSTATES = {"results": [{"identifier": "SB 243", "title": "Companion chatbots", "jurisdiction": {"name": "California"},
                           "latest_action_date": "2025-10-13", "openstates_url": "https://openstates.org/ca/bills/x/SB243/",
                           "latest_action_description": "Chaptered by Secretary of State"}]}


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def fake_opener(req, timeout=None):
    url = req.full_url
    host = urllib.parse.urlparse(url).netloc
    if "ecfr.gov" in host:
        body = ECFR
    elif "federalregister.gov" in host:
        body = FEDREG
    elif "wsearch.nlm.nih.gov" in host:
        return FakeResp(MEDLINE.encode())
    elif "esearch" in url:
        body = PM_SEARCH
    elif "esummary" in url:
        body = PM_SUMMARY
    elif "api.fda.gov" in host:
        body = FDA
    elif "courtlistener.com" in host:
        assert req.get_header("Authorization") == "Token T", "token header missing"
        body = CL
    elif "govinfo.gov" in host:
        body = GOVINFO
    elif "openstates.org" in host:
        assert req.get_header("X-api-key") == "K"
        body = OPENSTATES
    else:
        raise AssertionError("unexpected host " + host)
    return FakeResp(json.dumps(body).encode())


def boom(req, timeout=None):
    raise OSError("network down")


class Sources(unittest.TestCase):
    def setUp(self):
        ws._CACHE.clear()
        for k in ("COURTLISTENER_TOKEN", "GOVINFO_API_KEY", "OPENSTATES_API_KEY"):
            os.environ.pop(k, None)

    def test_ecfr(self):
        r = ws.search_ecfr("psychotherapy notes", opener=fake_opener)[0]
        self.assertEqual(r["cite"], "45 CFR § 164.508")
        self.assertEqual(r["url"], "https://www.ecfr.gov/current/title-45/section-164.508")
        self.assertEqual(r["lii"], "https://www.law.cornell.edu/cfr/text/45/164.508")
        self.assertNotIn("<strong>", r["excerpt"])

    def test_federal_register(self):
        r = ws.search_federal_register("hipaa", opener=fake_opener)[0]
        self.assertIn("Health and Human Services", r["publisher"])
        self.assertTrue(r["url"].startswith("https://www.federalregister.gov/"))

    def test_medlineplus_xml(self):
        r = ws.search_medlineplus("panic attack", opener=fake_opener)[0]
        self.assertEqual(r["title"], "Panic Disorder")
        self.assertIn("MedlinePlus.gov", r["publisher"])
        self.assertIn("panic attacks", r["excerpt"])

    def test_pubmed(self):
        out = ws.search_pubmed("crisis lines", opener=fake_opener)
        self.assertEqual([o["cite"] for o in out], ["PMID 38000001", "PMID 38000002"])
        self.assertEqual(out[0]["url"], "https://pubmed.ncbi.nlm.nih.gov/38000001/")

    def test_openfda(self):
        r = ws.search_openfda_label("sertraline", opener=fake_opener)[0]
        self.assertIn("BOXED WARNING", r["excerpt"])
        self.assertIn("setid=abc-123", r["url"])

    def test_keyed_sources_off_without_keys(self):
        self.assertEqual(ws.search_courtlistener("duty to warn", opener=boom), [])
        self.assertEqual(ws.search_govinfo("988", opener=boom), [])
        self.assertEqual(ws.search_openstates("chatbot", "CA", opener=boom), [])
        off = [x["name"] for x in ws.library_status() if not x["on"]]
        self.assertEqual(len(off), 3)

    def test_keyed_sources_on_with_keys(self):
        os.environ.update(COURTLISTENER_TOKEN="T", GOVINFO_API_KEY="G", OPENSTATES_API_KEY="K")
        self.assertEqual(ws.search_courtlistener("duty to warn", opener=fake_opener)[0]["cite"], "17 Cal. 3d 425")
        self.assertEqual(ws.search_govinfo("988", opener=fake_opener)[0]["cite"], "BILLS-118hr498ih")
        self.assertEqual(ws.search_openstates("chatbot", "CA", opener=fake_opener)[0]["cite"], "SB 243")
        self.assertTrue(all(x["on"] for x in ws.library_status()))

    def test_lii_links(self):
        self.assertEqual(ws.lii_link("42 U.S.C. § 290bb-36c"), "https://www.law.cornell.edu/uscode/text/42/290bb-36c")
        self.assertEqual(ws.lii_link("45 CFR 164.508"), "https://www.law.cornell.edu/cfr/text/45/164.508")
        self.assertEqual(ws.lii_link("42 CFR Part 2"), "https://www.law.cornell.edu/cfr/text/42/part-2")
        self.assertIsNone(ws.lii_link("no citation here"))

    def test_scrub_and_plan(self):
        self.assertEqual(ws.scrub_term("eviction at 123 Main st jane@x.com @jane"), "eviction at Main st")
        p = ws.parse_plan('Here: {"legal_terms":["retaliatory eviction 2026"],"health_terms":"panic attack",'
                          '"state":"ca","drug_names":[]}')
        self.assertEqual(p["legal_terms"], ["retaliatory eviction"])
        self.assertEqual(p["health_terms"], ["panic attack"])
        self.assertEqual(p["state"], "CA")

    def test_plan_falls_back_to_keywords(self):
        def broken(system, text):
            raise RuntimeError("model down")
        p = ws.plan_topics("A renter in California faces eviction after reporting mold", broken)
        self.assertEqual(p["planned_by"], "keywords")
        self.assertEqual(p["state"], "CA")
        self.assertTrue(p["legal_terms"])

    def test_gather_numbers_and_survives_failures(self):
        plan = {"health_terms": ["panic attack"], "research_terms": ["crisis lines"],
                "drug_names": ["sertraline"], "regulation_terms": ["psychotherapy notes"]}
        g = ws.gather("medical", plan, opener=fake_opener)
        self.assertEqual([s["n"] for s in g["sources"]], list(range(1, len(g["sources"]) + 1)))
        kinds = {s["kind"] for s in g["sources"]}
        self.assertTrue(any("Health topic" in k for k in kinds))
        self.assertTrue(any("drug label" in k for k in kinds))
        ws._CACHE.clear()
        g2 = ws.gather("medical", plan, opener=boom)
        self.assertEqual(g2["sources"], [])
        self.assertTrue(g2["errors"])
        self.assertIn("none came back", ws.sources_prompt_block([]))

    def test_check_study(self):
        srcs = ws.search_ecfr("x", opener=fake_opener)
        for i, s in enumerate(srcs, 1):
            s["n"] = i
        text = ("Psychotherapy notes need an authorization under 45 CFR 164.508 [1]. "
                "Tarasoff v. Regents may also matter. See also [7]. "
                "Cal. Civ. Code § 1942.5 (not in the pulled sources — verify) protects tenants.")
        c = ws.check_study(text, srcs, "legal")
        self.assertEqual(c["sources_cited"], [1])
        self.assertEqual(c["missing_numbers"], [7])
        self.assertTrue(any("Tarasoff" in n for n in c["unverified_names"]))
        self.assertFalse(any("164.508" in n for n in c["unverified_names"]))
        self.assertTrue(any("1942.5" in n for n in c["marked_for_checking"]))
        links = ws.lii_links_for(text, srcs)
        self.assertEqual(links[0]["url"], "https://www.law.cornell.edu/cfr/text/45/164.508")

    def test_medical_diagnosis_flag(self):
        sys.path.insert(0, str(ROOT / "core"))
        from handoff_report_engine import scan_for_diagnostic_language
        c = ws.check_study("This person has major depressive disorder.", [], "medical",
                           diag_scan=scan_for_diagnostic_language)
        self.assertTrue(c["diagnosis_words"], "a diagnosing sentence must be flagged")
        c2 = ws.check_study("A clinician would ask about sleep and safety [1].", [], "medical",
                            diag_scan=scan_for_diagnostic_language)
        self.assertEqual(c2["diagnosis_words"], [])


class Endpoint(unittest.TestCase):
    """The study endpoint returns sources, a check and Cornell links."""

    @classmethod
    def setUpClass(cls):
        try:
            import flask  # noqa: F401
        except Exception:
            raise unittest.SkipTest("flask not installed")
        os.environ.setdefault("STUDY_FILE", "/tmp/innerlight_study_test.json")
        import axiom_harmony_unified_app as appmod
        cls.m = appmod

    def test_study_with_sources(self):
        m = self.m
        ws._CACHE.clear()
        m._WS_PLAN_CACHE.clear()
        os.environ["ANTHROPIC_API_KEY"] = "test"
        calls = []

        def fake_model(key, system, user_text, max_tokens, timeout, effort=None):
            calls.append((system, user_text, effort))
            if effort == "low":
                return json.dumps({"legal_terms": ["psychotherapy notes privacy"],
                                   "regulation_terms": ["psychotherapy notes"],
                                   "health_terms": [], "research_terms": [], "drug_names": [],
                                   "state": None}), "end_turn"
            return "## Study\nAn authorization is required under 45 CFR 164.508 [1].", "end_turn"

        orig_model, orig_fetch = m._study_model_call, ws._fetch
        m._study_model_call = fake_model
        ws._fetch = lambda url, **kw: orig_fetch(url, **{**kw, "opener": fake_opener})
        try:
            c = m.app.test_client()
            with c.session_transaction() as s:
                s["founder_ok"] = True
            d = c.post("/api/admin/study", json={"scenario": "A counselor is asked to share therapy notes.",
                                                 "focus": "legal"}).get_json()
        finally:
            m._study_model_call, ws._fetch = orig_model, orig_fetch
        self.assertEqual(d["status"], "ok")
        self.assertTrue(d["sources"])
        self.assertEqual(d["check"]["sources_cited"], [1])
        self.assertEqual(d["check"]["unverified_names"], [])
        self.assertTrue(d["cornell"])
        study_system, study_user, _ = calls[-1]
        self.assertIn("SOURCE RULES", study_system)
        self.assertIn("[1] Federal regulation", study_user)

    def test_refusal_is_handled(self):
        m = self.m
        os.environ["ANTHROPIC_API_KEY"] = "test"
        orig = m._study_model_call
        m._study_model_call = lambda *a, **k: ("", "refusal")
        orig_fetch = ws._fetch
        ws._fetch = lambda url, **kw: orig_fetch(url, **{**kw, "opener": boom})
        try:
            c = m.app.test_client()
            with c.session_transaction() as s:
                s["founder_ok"] = True
            d = c.post("/api/admin/study", json={"scenario": "Another made-up scenario about rent.",
                                                 "focus": "medical"}).get_json()
        finally:
            m._study_model_call, ws._fetch = orig, orig_fetch
        self.assertEqual(d["status"], "error")


if __name__ == "__main__":
    unittest.main()
