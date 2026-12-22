"""Legislative monitor adapter: categories, stage mapping, failure keeps the previous copy."""
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import legislation as L

BILL = {"NumberCode": "C-22", "IsProForma": False, "ShortTitleEn": "Lawful Access Act, 2026", "LongTitleEn": "An Act respecting lawful access",
        "StatusNameEn": "At consideration in committee in the House of Commons", "ParliamentNumber": 45, "SessionNumber": 1, "IsHouseBill": True,
        "PassedHouseFirstReadingDateTime": "2026-10-01T10:00:00-04:00", "PassedHouseSecondReadingDateTime": "2026-11-01T10:00:00-04:00",
        "ReceivedRoyalAssentDateTime": "0001-01-01T00:00:00", "BillDocumentTypeNameEn": "House Government Bill", "SponsorPersonName": " "}


class LegislationTest(unittest.TestCase):
    def test_categories_are_subjects_not_false_matches(self):
        self.assertIn("surveillance_privacy", L.categories("Lawful Access Act"))
        self.assertNotIn("elections", L.categories("An Act to amend the Electricity and Gas Inspection Act"))
        self.assertIn("elections", L.categories("An Act to amend the Canada Elections Act"))
        self.assertEqual(L.categories("An Act relating to railways"), [])

    def test_stage_mapping(self):
        self.assertEqual(L._stage_ca({"StatusNameEn": "Royal assent received"}), "enacted")
        self.assertEqual(L._stage_ca({"StatusNameEn": "At report stage in the House of Commons"}), "committee")
        self.assertEqual(L._stage_ca({"StatusNameEn": "Bill defeated"}), "defeated")
        self.assertEqual(L._stage_ca({"StatusNameEn": "At second reading in the Senate"}), "second_reading")

    def test_collect_and_fallback(self):
        with mock.patch.object(L, "http_get", lambda *a, **k: json.dumps([BILL, {**BILL, "NumberCode": "S-1", "IsProForma": True}]).encode()):
            r = L.collect({"jurisdictions": ["CA-federal"]}, None)
        self.assertEqual([b["number"] for b in r["bills"]], ["C-22"])
        b = r["bills"][0]
        self.assertEqual((b["stage"], b["dates"]["royal_assent"], b["sponsor"]), ("committee", None, None))
        self.assertTrue(b["url"].endswith("/45-1/C-22"))

        def boom(*a, **k):
            raise OSError("down")
        with mock.patch.object(L, "http_get", boom):
            r2 = L.collect({"jurisdictions": ["CA-federal"]}, r)
        self.assertFalse(r2["jurisdictions"][0]["ok"])
        self.assertEqual(len(r2["bills"]), 1)              # previous copy kept, marked stale


if __name__ == "__main__":
    unittest.main()


class UKParliamentTest(unittest.TestCase):
    def test_bills_api_adapter(self):
        import json
        from unittest import mock
        page = {"items": [
            {"billId": 1, "shortTitle": "Public Order Bill", "currentHouse": "Commons", "lastUpdate": "2026-12-20T10:00:00", "isAct": False,
             "isDefeated": False, "billWithdrawn": None, "introducedSessionId": 40,
             "currentStage": {"description": "Committee stage", "house": "Commons", "stageSittings": [{"date": "2027-01-05T00:00:00"}]}},
            {"billId": 2, "shortTitle": "Highways (Financing) Bill", "lastUpdate": "2026-12-21T10:00:00", "currentStage": {"description": "2nd reading"}},
            {"billId": 3, "shortTitle": "Investigatory Powers (Amendment) Bill", "lastUpdate": "2026-12-19T10:00:00", "isAct": True,
             "currentStage": {"description": "Royal Assent", "house": "Unassigned"}}], "totalResults": 3}
        with mock.patch.object(L, "http_get", return_value=json.dumps(page)):
            recs = L.uk_parliament({"pages": 1})
        self.assertEqual([(r["id"], r["stage"]) for r in recs], [("UK-1", "committee"), ("UK-3", "enacted")])   # newest first; roads bill not a civil-liberty subject
        self.assertEqual(recs[0]["categories"], ["assembly_protest"])
        self.assertEqual(recs[0]["url"], "https://bills.parliament.uk/bills/1")
        self.assertEqual(recs[0]["dates"]["next_or_last_sitting"], "2027-01-05")
        self.assertEqual(L._stage_uk({"currentStage": {"description": "Consideration of Lords amendments"}}), "passed")
        self.assertEqual(L._stage_uk({"isDefeated": True}), "defeated")
        self.assertEqual(L._stage_uk({"billWithdrawn": "2026-11-01T00:00:00"}), "not_proceeded")


class ApprovalTest(unittest.TestCase):
    """The approval script must refuse people, malformed input and invalid sources, and never touch the file then."""

    def run_script(self, body):
        import subprocess
        import tempfile
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "config")); os.makedirs(os.path.join(d, "scripts"))
            import shutil
            shutil.copytree(os.path.join(root, "pipeline"), os.path.join(d, "pipeline"))
            shutil.copy(os.path.join(root, "scripts", "apply_profile_approval.py"), os.path.join(d, "scripts"))
            with open(os.path.join(d, "config", "entities.json"), "w") as f:
                f.write("[]")
            r = subprocess.run([sys.executable, os.path.join(d, "scripts", "apply_profile_approval.py")], capture_output=True, text=True,
                               env={**os.environ, "ISSUE_BODY": body, "ISSUE_USER": "owner", "ISSUE_URL": "https://github.com/o/r/issues/1"})
            with open(os.path.join(d, "config", "entities.json")) as f:
                return r.returncode, json.load(f)

    def test_valid_organisation_is_added_with_reviewer(self):
        draft = {"id": "example-front-hun", "name": "Example Front", "type": "group", "iso3": "HUN", "sources": ["https://example.org/a"]}
        code, ents = self.run_script("ok\n```json\n" + json.dumps(draft) + "\n```")
        self.assertEqual(code, 0)
        self.assertEqual((ents[0]["reviewed_by"], ents[0]["review_ref"]), ("owner", "https://github.com/o/r/issues/1"))

    def test_people_and_bad_input_are_refused(self):
        person = {"id": "some-person-hun", "name": "Some Person", "type": "person", "iso3": "HUN", "sources": ["https://example.org/a"]}
        for body in ["```json\n" + json.dumps(person) + "\n```", "no json here", "```json\n{broken\n```",
                     "```json\n" + json.dumps({"id": "x-hun", "name": "X", "type": "group", "iso3": "HUN", "sources": ["javascript:alert(1)"]}) + "\n```",
                     "```json\n" + json.dumps({"id": "y-hun", "name": "Y", "type": "group", "iso3": "HUN", "sources": ["https://e.org"], "home_address": "1 Main Street"}) + "\n```"]:
            code, ents = self.run_script(body)
            self.assertEqual((code, ents), (2, []), body[:40])

ON_HTML = """<div class="view-content"><div>
<div class="views-row"><div class="views-field views-field-field-frontend-title"><h2 class="field-content"><a href="/en/legislative-business/bills/parliament-44/session-1/bill-90" hreflang="en">Bill 90, Protecting Ontario Act, 2026</a></h2></div>
<div class="field field--name-field-full-name-by-last-name field--type-string">Minister, Example</div>
<table><tr><thead><th>Date</th><th>Bill stage</th><th>Event</th><th>Outcome</th><th>Committee</th></thead></tr><tbody>
<tr><td>March 5, 2026</td><td>Royal Assent</td><td>Royal Assent received</td><td>-</td><td>-</td>
<tr><td>March 4, 2026</td><td>Third Reading</td><td><a href='/en/legislative-business/votes-search/parliament-44/session-1/bill-90-vote-third-reading'>Vote</a></td><td>Carried</td><td>-</td>
<tr><td>March 3, 2026</td><td>Second Reading</td><td>Time allocated</td><td>-</td><td>-</td>
<tr><td>March 2, 2026</td><td>First Reading</td><td>Vote</td><td>Carried</td><td>-</td>
</tbody></table></div>
<div class="views-row"><div class="views-field"><h2 class="field-content"><a href="/en/legislative-business/bills/parliament-44/session-1/bill-91" hreflang="en">Bill 91, Freedom of Information Amendment Act, 2026</a></h2></div>
<table><tbody><tr><td>April 9, 2026</td><td>Second Reading</td><td>Ordered referred to Standing Committee</td><td>-</td><td>Standing Committee on Justice Policy</td>
<tr><td>April 1, 2026</td><td>First Reading</td><td>Vote</td><td>Carried</td><td>-</td></tbody></table></div>
<div class="views-row"><h2 class="field-content"><a href="/en/legislative-business/bills/parliament-44/session-1/bill-92" hreflang="en">Bill 92, Pickle Appreciation Day Act, 2026</a></h2>
<table><tbody><tr><td>April 2, 2026</td><td>First Reading</td><td>Vote</td><td>Carried</td><td>-</td></tbody></table></div>
</div></div>"""


class OntarioTest(unittest.TestCase):
    def test_parse_stages_procedure_and_votes(self):
        with mock.patch.object(L, "http_get", return_value=ON_HTML):
            bills = {b["number"]: b for b in L.ontario({})}
        self.assertEqual(set(bills), {"Bill 90", "Bill 91"})                       # Bill 92: no subject, no limited debate
        b90 = bills["Bill 90"]
        self.assertEqual((b90["stage"], b90["dates"]["introduced"], b90["dates"]["passed_house"], b90["dates"]["royal_assent"]),
                         ("enacted", "2026-03-02", "2026-03-04", "2026-03-05"))
        self.assertEqual(b90["categories"], ["expedited_procedure", "fast_passage"])   # from the procedural record and the official dates
        self.assertEqual(b90["days_to_assent"], 3)
        self.assertEqual(b90["procedure"], ["time allocation"])
        self.assertTrue(any(e.get("record", "").endswith("bill-90-vote-third-reading") for e in b90["events"]))
        self.assertEqual([e["date"] for e in b90["events"]], sorted(e["date"] for e in b90["events"]))
        self.assertEqual((b90["id"], b90["sponsor"], b90["url"]), ("CA-ON-44-1-90", "Minister, Example",
                                                                  "https://www.ola.org/en/legislative-business/bills/parliament-44/session-1/bill-90"))
        self.assertEqual((bills["Bill 91"]["stage"], bills["Bill 91"]["categories"]), ("committee", ["information"]))

    def test_layout_change_is_an_error_not_an_empty_list(self):
        with mock.patch.object(L, "http_get", return_value="<html><body>Maintenance</body></html>"), self.assertRaises(ValueError):
            L.ontario({})

AB_LIST = """<div class="adr-search"><a href="https://search.assembly.ab.ca/laosearch.html?legid=31_2">Document Search</a></div><div id="adrbills"><div class="items">
<div class="header">Government Bills</div><div class="item billgt"><div><a href="/assembly-business/bills/bill?billinfoid=1&from=bills">Bill&nbsp;2</a></div><div>Back to Work Example Act</div></div>
<div class="item billgt"><div><a href="/assembly-business/bills/bill?billinfoid=2&from=bills">Bill&nbsp;4</a></div><div>Emergency Statutes Amendment Act, 2025</div></div>
<div class="header">Private Members' Public Bills</div><div class="item"><div><a href="/assembly-business/bills/bill?billinfoid=3&from=bills">Bill&nbsp;201</a></div><div>Pickle Week Act</div></div></div></div>"""


def ab_bill(steps, sponsor="Example"):
    blocks = "".join(f'<div class="b_header"><div class="b_readingtitle">{st}</div></div>' + "".join(
        f'<div class="b_entry"><div class="b_flex"><div class="b_date"><span class="rwd-show">x</span><span class="rwd-hide">{w}</span></div>\n<div class="b_status">{s}</div>\n</div></div>'
        for w, s in ents) for st, ents in steps)
    return f'<div class="detail"><div>Sponsor</div>  <div><a href="/members?mid=1">{sponsor}</a></div></div><div class="bill-entries">{blocks}</div>'


AB_PAGES = {"1": ab_bill([("First Reading", [("October 27, 2025", "passed")]), ("Second Reading", [("October 27, 2025 afternoon", "passed on division")]),
                          ("Committee of the Whole", [("October 27, 2025 evening", "passed")]), ("Third Reading", [("October 27, 2025 evening", "passed on division")]),
                          ("Royal Assent", [("October 28, 2025", "outside of House sitting")]), ("Comes into Force", [("on October 28, 2025", " SA 2025 cB-0.5")])]),
            "2": ab_bill([("First Reading", [("October 30, 2025", "passed")]), ("Second Reading", [("November 4, 2025 afternoon", "adjourned")])]),
            "3": ab_bill([("First Reading", [("November 1, 2025", "passed")])])}


class AlbertaTest(unittest.TestCase):
    def fake(self, url, **k):
        self.calls.append(url)
        return AB_PAGES[url.split("billinfoid=")[1].split("&")[0]] if "billinfoid=" in url else AB_LIST

    def test_stages_fast_passage_and_coming_into_force(self):
        self.calls = []
        with mock.patch.object(L, "http_get", side_effect=self.fake), mock.patch("time.sleep"):
            out = L.alberta({}, None, [])
        vis = {b["number"]: b for b in out if not b.get("hidden")}
        self.assertEqual(set(vis), {"Bill 2", "Bill 4"})                           # Bill 201: no subject, not fast
        b2 = vis["Bill 2"]
        self.assertEqual((b2["stage"], b2["days_to_assent"], b2["categories"], b2["session"]), ("enacted", 1, ["labour", "fast_passage"], "31-2"))
        self.assertEqual(b2["in_force"], "on October 28, 2025 (SA 2025 cB-0.5)")
        self.assertEqual((vis["Bill 4"]["stage"], vis["Bill 4"]["categories"]), ("second_reading", ["emergency_powers"]))
        self.assertEqual(len(self.calls), 4)                                         # list + three bill pages
        # the next run reuses cached details (no bill page refetched within a day; bills in force never)
        self.calls = []
        with mock.patch.object(L, "http_get", side_effect=self.fake), mock.patch("time.sleep"):
            again = L.alberta({}, None, out)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual({b["number"]: b["stage"] for b in again if not b.get("hidden")}, {"Bill 2": "enacted", "Bill 4": "second_reading"})

BC_PARL = {"data": {"allParliaments": {"nodes": [
    {"number": 44, "id": 76, "startDate": "2026-10-26", "endDate": None, "sessionsByParliamentId": {"nodes": []}},
    {"number": 43, "id": 43, "startDate": "2025-02-18", "endDate": "2026-09-22", "sessionsByParliamentId": {"nodes": [
        {"number": 2, "id": 206, "startDate": "2026-02-12", "endDate": "2026-09-22", "annotation": "nd"}]}}]}}}
BC_POB = [
    {"billId": 1, "billNumber": 9, "title": "Freedom of Information Amendment Act, 2026", "firstReading": "2026-02-26", "secondReading": "2026-03-10",
     "committeeReading": "2026-05-01", "reportReading": "2026-05-01", "thirdReading": "2026-05-27", "royalAssent": "2026-05-28", "chapterNumber": 19,
     "billTypeId": 1, "memberAlias": "Example Minister", "ruledOutOfOrder": False,
     "files": {"nodes": [{"readingTypeId": 3, "fileName": "gov09-3.htm", "path": "/ldp/43rd2nd/3rd_read/gov09-3.htm"}]}},
    {"billId": 2, "billNumber": 22, "title": "Supply Act, 2026-2027", "firstReading": "2026-05-28", "royalAssent": "2026-05-28", "billTypeId": 1},
    {"billId": 3, "billNumber": 240, "title": "Transparency of Advocacy Organizations Act", "firstReading": "2026-04-02", "billTypeId": 2,
     "files": {"nodes": [{"fileName": "m240-1.htm", "path": "/ldp/43rd2nd/1st_read/m240-1.htm"}]}},
    {"billId": 4, "billNumber": 5, "title": "Strike Settlement Act", "firstReading": "2026-06-01", "secondReading": "2026-06-01", "thirdReading": "2026-06-02",
     "royalAssent": "2026-06-02", "billTypeId": 1}]


class BritishColumbiaTest(unittest.TestCase):
    def test_last_session_after_dissolution(self):
        with mock.patch("pipeline.util.http_post_json", return_value=BC_PARL), mock.patch.object(L, "http_get", return_value=json.dumps(BC_POB)):
            out = {b["number"]: b for b in L.british_columbia({})}
        self.assertEqual(set(out), {"Bill 9", "Bill M 240", "Bill 5"})          # the supply bill is never "fast passage"
        self.assertEqual((out["Bill 9"]["stage"], out["Bill 9"]["chapter"], out["Bill 9"]["days_to_assent"]), ("enacted", "SBC 2026 c 19", 91))
        self.assertTrue(out["Bill 9"]["url"].endswith("/43rd-parliament/2nd-session/bills/3rd_read/gov09-3.htm"))
        self.assertEqual(out["Bill M 240"]["stage"], "not_proceeded")              # died on the order paper at dissolution
        self.assertIn("session ended", out["Bill M 240"]["status"])
        self.assertEqual(out["Bill 5"]["categories"], ["labour", "fast_passage"])
        self.assertTrue(L.fast("Back to Work Act", 1) and not L.fast("Interim Supply Act", 0) and not L.fast("Appropriation Act, 2026", 1))


class RetryTest(unittest.TestCase):
    def test_only_transient_failures_are_retried_and_others_kept(self):
        self.assertTrue(L.transient({"ok": False, "error": "<urlopen error timed out>"}))
        self.assertFalse(L.transient({"ok": False, "error": "HTTP Error 403: Forbidden"}))
        prev = {"jurisdictions": [{"id": "CA-federal", "ok": True, "bills": 1}, {"id": "CA-BC", "ok": False, "error": "timed out", "bills": 0}],
                "bills": [{"jurisdiction": "CA-federal", "id": "f1"}]}
        with mock.patch.dict(L.ADAPTERS, {"CA-BC": ("BC", "src", lambda cfg, cache: [{"jurisdiction": "CA-BC", "id": "b1"}], "u")}):
            out = L.collect({"jurisdictions": ["CA-federal", "CA-BC"]}, prev, only={"CA-BC"})
        self.assertEqual([b["id"] for b in out["bills"]], ["f1", "b1"])                 # federal kept untouched, BC refetched
        self.assertEqual([j["ok"] for j in out["jurisdictions"]], [True, True])


QC_HTML = """<table id="tblListeProjetLoi" class="tableTriable"><caption>Bills</caption><thead><tr><th>No.</th><th>Title</th><th>Type</th><th>Last stage</th></tr></thead><tbody>
<tr><td> 1 </td><td><span style="display:none;">An Act respecting the Members of the National Assembly</span><ul class="ListeLien"><li><a href='/en/travaux-parlementaires/projets-loi/projet-loi-1-44-1.html'>Stages</a></li></ul></td><td>Government bills</td><td>Présentation</td><td></td></tr>
<tr><td> 7 </td><td><span style="display:none;">An Act respecting protests near health facilities</span><ul class="ListeLien"><li><a href='/en/travaux-parlementaires/projets-loi/projet-loi-7-44-1.html'>Stages</a></li></ul></td><td>Government bills</td><td>Étude détaillée en commission</td><td></td></tr>
<tr><td> 8 </td><td><span style="display:none;">An Act to amend the Election Act</span></td><td>Government bills</td><td>Sanction</td><td></td></tr>
</tbody></table>"""


class QuebecTest(unittest.TestCase):
    def test_list_and_stages(self):
        with mock.patch.object(L, "http_get", return_value=QC_HTML):
            out = {b["number"]: b for b in L.quebec({})}
        self.assertEqual(set(out), {"Bill 7", "Bill 8"})                  # "National Assembly" is not a protest or assembly bill
        self.assertEqual((out["Bill 7"]["stage"], out["Bill 7"]["categories"], out["Bill 7"]["session"]), ("committee", ["assembly_protest"], "44-1"))
        self.assertTrue(out["Bill 7"]["url"].endswith("/projet-loi-7-44-1.html"))
        self.assertEqual((out["Bill 8"]["stage"], out["Bill 8"]["status"]), ("enacted", "Last stage completed: Sanction"))

    def test_bill_page_stage_dates_vote_assent(self):
        with open(os.path.join(os.path.dirname(__file__), "fixtures", "qc_bill_2_44_1.html"), encoding="utf-8") as f:
            d = L.quebec_detail(f.read())
        self.assertEqual((d["introduced"], d["passed"], d["assent"], d["chapter"]), ("2026-12-04", "2026-12-11", "2026-12-11", "SQ 2026, chapitre 22"))
        self.assertIn("Vote: Pour 122, Contre 0", " ".join(x["outcome"] for x in d["steps"]))
        self.assertFalse(d["exceptional"])
        detail_page = QC_HTML.replace("Étude détaillée en commission", "Adoption")
        with mock.patch.object(L, "http_get", side_effect=lambda url, **k: detail_page if "projets-loi-" in url else
                               _fx("qc_bill_2_44_1.html").decode("utf-8")), mock.patch("time.sleep"):
            out = {b["number"]: b for b in L.quebec({})}
        self.assertEqual((out["Bill 7"]["days_to_assent"], out["Bill 7"]["dates"]["royal_assent"]), (7, "2026-12-11"))

    def test_missing_table_is_an_error(self):
        with mock.patch.object(L, "http_get", return_value="<html>maintenance</html>"), self.assertRaises(ValueError):
            L.quebec({})


def _words(name):
    with open(os.path.join(os.path.dirname(__file__), "fixtures", name), encoding="utf-8") as f:
        return json.load(f)["pages"]


class PrairiesTest(unittest.TestCase):
    def test_manitoba_status_pdf_columns(self):
        with mock.patch.object(L, "http_get", return_value=b"%PDF"), mock.patch.object(L, "_pdf_words", return_value=_words("mb_status_words.json")), \
                mock.patch.object(L, "categories", lambda t: ["x"]):
            out = {b["number"]: b for b in L.manitoba({})}
        b2 = out["Bill 2"]
        self.assertEqual(b2["session"], "43-4")
        self.assertEqual(b2["title"], "The Livestock and Livestock Products Amendment Act")              # English part of a bilingual title
        self.assertEqual([(e["stage"], e["date"]) for e in b2["events"]], [("First reading", "2026-11-19"), ("Second reading", "2026-11-26"), ("Committee", "2026-12-03")])
        self.assertEqual((b2["stage"], b2["events"][2]["committee"], b2["sponsor"]), ("committee", "Agriculture and Food", "Hon. Mr. KOSTYSHYN"))
        self.assertNotIn("Bill 1", out)                                                                   # formal bill (oaths), not printed
        self.assertEqual((b2["type"], out["Bill 200"]["type"]), ("Government Bills", "Private Members' Public Bills"))
        self.assertNotIn("in_force", out["Bill 200"])                                                     # the page footer is not data

    def test_saskatchewan_progress_pdf_columns(self):
        page = '<p>Current Bills before the Assembly: <a href="/media/abc123/progress-of-bills.pdf">Progress of Bills</a></p>'
        with mock.patch.object(L, "http_get", side_effect=lambda url, **k: b"%PDF" if url.endswith(".pdf") else page), \
                mock.patch.object(L, "_pdf_words", return_value=_words("sk_progress_words.json")), mock.patch.object(L, "categories", lambda t: ["x"]):
            out = {b["number"]: b for b in L.saskatchewan({})}
        b62 = out["Bill 62"]
        self.assertEqual((b62["session"], b62["title"], b62["sponsor"]), ("30-3", "The Statute Law Amendment Act, 2026", "McLeod, Tim"))
        self.assertEqual((b62["stage"], b62["dates"]["introduced"], b62["dates"]["royal_assent"], b62["days_to_assent"]), ("enacted", "2026-10-29", "2026-12-09", 41))
        self.assertEqual(b62["in_force"], "comes into force on assent and on a specific event (A-SE)")
        self.assertEqual(b62["url"], "https://www.legassembly.sk.ca/media/abc123/progress-of-bills.pdf")   # the current file is found from the bills page
        self.assertEqual(out["Bill 640"]["type"], "Private Members' Public Bills")
        self.assertEqual(out["Bill 640"]["sponsor"].split(",")[0], "Conway")


NB_PAGE = """<nav>x</nav><div class="list">
<article class="list-item bill-list-item"><a href="/en/legislation/bills/61/3/21/spending-accountability-act"><span class="bill-number">Bill No. 21</span>
<span class="bill-title">Spending Accountability Act</span><ul class="bill-list-item-meta"><li><span><i></i>Introduced:</span> <span>12/8/2026</span></li>
<li><span><i></i>Bill Type:</span> <span>Private Member's Public Bill</span></li><li><span><i></i>Sponsored by:</span> <span>Margaret JOHNSON</span></li>
<li><span><i></i>Status:</span> <span>Second Reading (Motion Defeated)</span></li></ul></a></article>
<article class="list-item bill-list-item"><a href="/en/legislation/bills/61/3/5/emergency-measures-act"><span class="bill-title">Emergency Measures Amendment Act</span>
<ul><li><span>Introduced:</span> <span>11/4/2026</span></li><li><span>Status:</span> <span>Royal Assent</span></li></ul></a></article>
<article class="list-item bill-list-item"><a href="/en/legislation/bills/61/2/40/old-elections-act"><span class="bill-title">Elections Act</span></a></article></div>"""

NU_PAGE = """<table><tbody><tr class="odd"><td headers="view-title-table-column" class="views-field"><strong>BILL 7<br><a href="/sites/default/files/b7.pdf">AN ACT TO AMEND THE ACCESS TO INFORMATION AND PROTECTION OF PRIVACY ACT</a></strong></td>
<td headers="view-field-first-reading-table-column"><time datetime="2026-10-23T09:00:00Z">October 23, 2026</time></td>
<td headers="view-field-second-reading-table-column"><time datetime="2026-10-26T17:00:00Z">October 26, 2026</time></td>
<td headers="view-field-reported-table-column"></td><td headers="view-field-third-reading-table-column"></td><td headers="view-field-date-of-assent-table-column"></td></tr></tbody></table>"""


class AtlanticNorthTest(unittest.TestCase):
    def test_new_brunswick_current_session_only(self):
        with mock.patch.object(L, "http_get", return_value=NB_PAGE):
            out = {b["number"]: b for b in L.new_brunswick({"max_pages": 1})}
        self.assertEqual(set(out), {"Bill 21", "Bill 5"})                        # bill 40 is from the previous session
        self.assertEqual((out["Bill 21"]["stage"], out["Bill 21"]["dates"]["introduced"], out["Bill 21"]["sponsor"]), ("defeated", "2026-12-08", "Margaret JOHNSON"))
        self.assertEqual((out["Bill 5"]["stage"], out["Bill 5"]["session"]), ("enacted", "61-3"))

    def test_nunavut_stage_dates(self):
        with mock.patch.object(L, "http_get", return_value=NU_PAGE):
            out = L.nunavut({})
        self.assertEqual(len(out), 1)
        b = out[0]
        self.assertEqual((b["number"], b["stage"], b["dates"]["introduced"]), ("Bill 7", "second_reading", "2026-10-23"))
        self.assertEqual(b["title"], "An Act to Amend the Access to Information and Protection of Privacy Act")
        self.assertEqual(b["url"], "https://assembly.nu.ca/sites/default/files/b7.pdf")



def _fx(name):
    with open(os.path.join(os.path.dirname(__file__), "fixtures", name), "rb") as f:
        return f.read()


class NovaScotiaNewfoundlandTest(unittest.TestCase):
    def test_nova_scotia_status_table_and_detail(self):
        session, bill, calls = _fx("ns_session.html"), _fx("ns_bill.html"), []

        def get(url, **k):
            calls.append(url)
            return session if url.endswith("assembly-65-session-1") else bill
        with mock.patch.object(L, "http_get", side_effect=get), mock.patch("time.sleep") as slept:
            out = L.nova_scotia({"session": "assembly-65-session-1", "max_details": 10, "pause_seconds": 10})
        vis = {b["number"]: b for b in out if not b.get("hidden")}
        self.assertEqual(set(vis), {"Bill 150", "Bill 133", "Bill 240"})         # privacy, media and equality titles; others kept hidden
        self.assertEqual(vis["Bill 240"]["categories"], ["minority_rights"])
        foi = vis["Bill 150"]
        self.assertEqual((foi["stage"], foi["status"], foi["latest"], foi["dates"]["royal_assent"]), ("enacted", "Royal Assent", "2025-10-03", "2025-10-03"))
        self.assertEqual(sorted(foi["categories"]), ["information", "surveillance_privacy"])
        self.assertEqual((vis["Bill 133"]["stage"], vis["Bill 133"]["type"], vis["Bill 133"]["party"]), ("introduced", "Private Member's Bill", "Liberal"))
        # detail pages: the three matching bills and the non-matching bill with Royal Assent (needed for fast passage); 10 s apart
        self.assertEqual(len(calls), 5)
        self.assertTrue(all(c.args == (10,) for c in slept.call_args_list) and slept.call_count == 3)
        self.assertEqual(L.ns_detail(bill.decode())["introduced"], "2025-09-24")
        self.assertEqual(L.ns_detail(bill.decode())["sponsor"], "Derek Mombourquette, Sydney–Membertou")
        # an unchanged status is not refetched on the next run
        calls.clear()
        with mock.patch.object(L, "http_get", side_effect=get), mock.patch("time.sleep"):
            L.nova_scotia({"session": "assembly-65-session-1", "max_details": 10}, None, out)
        self.assertEqual(len(calls), 1)

    def test_nova_scotia_fast_passage_from_detail(self):
        session = _fx("ns_session.html")
        fast = (b'<h1>Financial Measures (2025) Act - Bill 68</h1><p>Introduced by Honourable A Minister, Somewhere</p>'
                b'<table class="views-table bill-metadata-table"><tbody><tr class="odd"><td>First Reading</td><td>March 24, 2025 - x</td></tr>'
                b'<tr class="even"><td>Third Reading</td><td>March 25, 2025</td></tr><tr class="odd"><td>Royal Assent</td><td>March 26, 2025</td></tr></tbody></table>')
        with mock.patch.object(L, "http_get", side_effect=lambda u, **k: session if u.endswith("session-1") else fast), mock.patch("time.sleep"):
            out = {b["number"]: b for b in L.nova_scotia({"session": "assembly-65-session-1"})}
        fm = out["Bill 68"]                                                     # synthetic stage dates in the real layout
        self.assertEqual((fm["days_to_assent"], fm["categories"], fm.get("hidden")), (2, ["fast_passage"], None))

    def test_newfoundland_progress_table(self):
        page = _fx("nl_session.html")
        idx = b'<a href="ga50session2/">50-2</a> <a href="ga51session1/">51-1</a> <a href="ga49session3/">49-3</a>'
        urls = []

        def get(url, **k):
            urls.append(url)
            return idx if url.endswith("/Bills/") else page
        with mock.patch.object(L, "http_get", side_effect=get):
            out = {b["number"]: b for b in L.newfoundland({})}
        self.assertEqual(urls[1], "https://www.assembly.nl.ca/HouseBusiness/Bills/ga51session1/")
        self.assertEqual(set(out), {"Bill 1", "Bill 20", "Bill 21"})            # supply and loan acts are not listed
        da = out["Bill 1"]
        self.assertEqual((da["stage"], da["dates"]["introduced"], da["dates"]["passed_house"], da["dates"]["royal_assent"]),
                         ("enacted", "2026-03-02", "2026-03-19", "2026-04-20"))
        self.assertEqual((da["chapter"], da["amended"], da["categories"], da["as_of"]), ("SNL 2026 c.D-24.1", True, ["minority_rights"], "2026-11-26"))
        self.assertEqual(da["url"], "https://www.assembly.nl.ca/HouseBusiness/Bills/ga51session1/bill2601.htm")
        self.assertEqual((out["Bill 20"]["days_to_assent"], out["Bill 20"]["categories"]), (2, ["fast_passage"]))   # synthetic row
        el = out["Bill 21"]
        self.assertEqual((el["stage"], el["categories"], [e["stage"] for e in el["events"]]), ("introduced", ["elections"], ["First Reading"]))

    def test_subject_rules_exclude_common_false_matches(self):
        self.assertEqual(L.categories("House of Assembly Act (amended)"), [])
        self.assertEqual(L.categories("Emergency Department Accountability Act"), ["oversight"])
        self.assertEqual(L.categories("Emergency Management Act (amended)"), ["emergency_powers"])
        self.assertEqual(L.categories("Affordable and Accessible Child Care Act"), [])
        self.assertEqual(L.categories("Accessible Alberta Act"), ["minority_rights"])
        self.assertEqual(L.categories("Cross-border Emergency Ambulance Services Strategy Act"), [])
        self.assertFalse(L.fast("Loan Act, 2026", 0))


class ParallelCollectTest(unittest.TestCase):
    def test_legislatures_fetched_concurrently_in_configured_order(self):
        import time

        def slow(name):
            def fn(cfg, cache=None):
                time.sleep(0.3)
                return [{"jurisdiction": name, "id": name + "-1", "number": "1", "title": "Act"}]
            return fn

        def broken(cfg, cache=None):
            raise OSError("down")
        fake = {"A": ("A", "a", slow("A"), "u"), "B": ("B", "b", slow("B"), "u"), "C": ("C", "c", broken, "u")}
        prev = {"jurisdictions": [{"id": "C", "ok": True, "bills": 1}], "bills": [{"jurisdiction": "C", "id": "C-old"}]}
        with mock.patch.dict(L.ADAPTERS, fake, clear=False), mock.patch.object(L, "log"):
            t0 = time.time()
            out = L.collect({"jurisdictions": ["B", "A", "C"]}, prev)
            dt = time.time() - t0
        self.assertLess(dt, 0.55)                                                # both 0.3 s adapters ran at once
        self.assertEqual([j["id"] for j in out["jurisdictions"]], ["B", "A", "C"])
        self.assertEqual([b["id"] for b in out["bills"]], ["B-1", "A-1", "C-old"])  # the failed one keeps its old records
        self.assertTrue(out["jurisdictions"][2]["stale"])


class EscribeTest(unittest.TestCase):
    """Municipal pilot: eSCRIBE agendas (Region of Waterloo, Kitchener)."""
    PAGE = open(os.path.join(os.path.dirname(__file__), "fixtures", "escribe_agenda.html"), encoding="utf-8").read()

    def test_agenda_items_without_procedure(self):
        self.assertEqual(L.escribe_items(self.PAGE), [("7.1", "Kitchener Central Transit Hub Recommended Art Proposal for PAAC Endorsement")])

    def cal(self, *ms):
        return {"d": [{"ID": mid, "MeetingName": name, "StartDate": day.replace("-", "/") + " 13:00:00",
                       "MeetingDocumentLink": [{"Type": "Agenda", "Format": "HTML", "Url": f"/Meeting.aspx?Id={mid}&Agenda=Agenda&lang=English"}]}
                      for mid, name, day in ms]}

    def test_categorised_items_listed_and_agendas_read_once(self):
        from datetime import date
        page = ("<DIV class='AgendaItemCounter' >3.</DIV><DIV class='AgendaItemTitle' ><a>Declarations of Pecuniary Interest</a></DIV>"
                "<DIV class='AgendaItemCounter' >6.1</DIV><DIV class='AgendaItemTitle' ><a>Waterloo Regional Police Service 2027 Budget</a></DIV>"
                "<DIV class='AgendaItemCounter' >6.2</DIV><DIV class='AgendaItemTitle' ><a>Snow Clearing Contract</a></DIV>")
        gets, sleeps = [], []
        cal = self.cal(("aaaaaaaa-1", "Regional Council", "2027-01-10"), ("bbbbbbbb-2", "Planning Committee", "2026-12-01"))

        def get(url):
            gets.append(url)
            return page
        recs = L.escribe("CA-ON-WR", {}, None, [], date(2026, 12, 21), lambda u, b: cal, get, sleeps.append)
        shown = [r for r in recs if not r.get("hidden")]
        self.assertEqual([(r["number"], r["stage"], r["categories"], r["dates"]["meeting"]) for r in shown],
                         [("6.1", "agenda", ["policing_security"], "2026-12-01"), ("6.1", "agenda", ["policing_security"], "2027-01-10")])
        self.assertTrue(shown[0]["url"].startswith("https://pub-regionofwaterloo.escribemeetings.com/Meeting.aspx?Id=bbbbbbbb-2"))
        self.assertEqual((len(gets), len(sleeps)), (2, 1))
        again = L.escribe("CA-ON-WR", {}, None, recs, date(2026, 12, 22), lambda u, b: cal, get, sleeps.append)
        self.assertEqual(len(gets), 2)                                   # neither meeting is within two days: not read again
        self.assertEqual(sorted(r["id"] for r in again), sorted(r["id"] for r in recs))
        L.escribe("CA-ON-WR", {}, None, recs, date(2027, 1, 9), lambda u, b: {"d": cal["d"][:1]}, get, sleeps.append)
        self.assertEqual(len(gets), 3)                                   # the meeting is tomorrow: its agenda may have changed
        later = L.escribe("CA-ON-WR", {}, None, recs, date(2028, 2, 1), lambda u, b: {"d": []}, get, sleeps.append)
        self.assertEqual(later, [])                                      # a year after the meeting, items leave the list

    def test_too_many_requests_ends_reading_for_the_run(self):
        import urllib.error
        from datetime import date
        cal = self.cal(*[(f"m{i:07d}-x", "Committee", "2026-12-0" + str(i + 1)) for i in range(4)])
        gets = []

        def get(u):
            gets.append(u)
            raise urllib.error.HTTPError(u, 429, "Too Many Requests", {}, None)
        recs = L.escribe("CA-ON-KIT", {}, None, [], date(2026, 12, 21), lambda u, b: cal, get, lambda s: None)
        self.assertEqual((len(gets), recs), (1, []))

    def test_procedural_items_and_committee_types_are_not_subjects(self):
        for t in ("Declarations Conflict of Interest", "Election of Committee Chair & Vice Chair", "Approval of Minutes",
                  "Nominating Committee - 2026 Appointments to Advisory and Quasi-judicial Committees, COR-20"):
            self.assertTrue(L.PROCEDURAL.match(t), t)
        self.assertFalse(L.PROCEDURAL.match("Waterloo Regional Police Service 2027 Budget"))
        old = [{"jurisdiction": "CA-ON-WR", "id": "x", "meeting_id": "m1", "title": "Declarations Conflict of Interest", "categories": ["oversight"],
                "meeting_date": "2026-12-15", "latest": "2026-12-15"},
               {"jurisdiction": "CA-ON-WR", "id": "y", "meeting_id": "m1", "title": "Police Services Board Report", "categories": [], "latest": "2026-12-15"}]
        self.assertEqual([(r["id"], r["categories"]) for r in L._refilter(old)], [("y", ["policing_security"])])   # stored items re-judged

    def test_agendas_per_run_are_capped(self):
        from datetime import date
        cal = self.cal(*[(f"m{i:07d}-x", "Committee", "2026-12-0" + str(i + 1)) for i in range(5)])
        gets = []
        recs = L.escribe("CA-ON-KIT", {"max_agendas": 2}, None, [], date(2026, 12, 21), lambda u, b: cal, lambda u: gets.append(u) or "", lambda s: None)
        self.assertEqual((len(gets), sum(1 for r in recs if r.get("hidden"))), (2, 2))


class USCongressTest(unittest.TestCase):
    """US Congress (Congress.gov API): bills and joint resolutions; the key goes in a header and nowhere else."""
    PAGE = {"bills": [
        {"congress": 119, "type": "HR", "number": "1234", "title": "Protest Surveillance Limits Act", "originChamber": "House",
         "latestAction": {"actionDate": "2026-12-10", "text": "Referred to the House Committee on the Judiciary."}, "updateDate": "2026-12-11"},
        {"congress": 119, "type": "S", "number": "88", "title": "A bill to rename a post office", "originChamber": "Senate",
         "latestAction": {"actionDate": "2026-12-09", "text": "Became Public Law No: 119-90."}, "updateDate": "2026-12-09"},
        {"congress": 119, "type": "HRES", "number": "5", "title": "Expressing support for press freedom", "originChamber": "House",
         "latestAction": {"actionDate": "2026-12-08", "text": "Submitted in the House"}},
        {"congress": 119, "type": "SJRES", "number": "21", "title": "Joint resolution terminating the national emergency declared on immigration",
         "originChamber": "Senate", "latestAction": {"actionDate": "2026-12-05", "text": "Passed Senate without amendment by Yea-Nay Vote. 51 - 48."}}]}

    def setUp(self):
        self.calls = []

        def fake(url, headers=None, **kw):
            self.calls.append((url, headers))
            return json.dumps(self.PAGE)
        self._orig, L.http_get = L.http_get, fake

    def tearDown(self):
        L.http_get = self._orig

    def test_bills_categorised_staged_and_linked(self):
        recs = L.us_congress({"pages": 1}, key="test-key-not-real")
        self.assertEqual([(r["number"], r["stage"], r["session"]) for r in recs],
                         [("H.R. 1234", "committee", "119th Congress"), ("S.J.Res. 21", "third_reading", "119th Congress")])
        self.assertEqual(recs[0]["url"], "https://www.congress.gov/bill/119th-congress/house-bill/1234")
        self.assertEqual(recs[1]["url"], "https://www.congress.gov/bill/119th-congress/senate-joint-resolution/21")
        url, headers = self.calls[0]
        self.assertNotIn("test-key-not-real", url)                       # the key never travels in a URL
        self.assertEqual(headers["X-Api-Key"], "test-key-not-real")
        self.assertNotIn("test-key-not-real", json.dumps(recs))

    def test_without_a_key_the_source_is_left_out_not_failed(self):
        import os
        old = os.environ.pop("CONGRESS_API_KEY", None)
        try:
            out = L.collect({"jurisdictions": ["US"], "US": {"pages": 1}}, None)
            self.assertEqual((out["jurisdictions"], out["bills"], self.calls), ([], [], []))
            os.environ["CONGRESS_API_KEY"] = "test-key-not-real"
            out = L.collect({"jurisdictions": ["US"], "US": {"pages": 1}}, None)
            self.assertEqual((out["jurisdictions"][0]["id"], out["jurisdictions"][0]["ok"], out["jurisdictions"][0]["bills"]), ("US", True, 2))
        finally:
            os.environ.pop("CONGRESS_API_KEY", None)
            if old is not None:
                os.environ["CONGRESS_API_KEY"] = old

    def test_stage_from_latest_action(self):
        for text, want in [("Became Public Law No: 119-21.", "enacted"), ("Presented to President.", "passed"),
                           ("Vetoed by President.", "defeated"), ("Placed on the Union Calendar, Calendar No. 312.", "second_reading"),
                           ("Read twice and referred to the Committee on Homeland Security.", "committee"), ("Introduced in House", "introduced"),
                           ("Amendment SA 12 not agreed to in Senate.", "second_reading"),
                           ("Passed/agreed to in House: On passage Passed by recorded vote: 220 - 207.", "third_reading")]:
            self.assertEqual(L._stage_us(text), want, text)
