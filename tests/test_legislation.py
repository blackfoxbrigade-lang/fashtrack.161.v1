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
        self.assertEqual(b90["categories"], ["expedited_procedure"])               # listed from the procedural record
        self.assertEqual(b90["procedure"], ["time allocation"])
        self.assertTrue(any(e.get("record", "").endswith("bill-90-vote-third-reading") for e in b90["events"]))
        self.assertEqual([e["date"] for e in b90["events"]], sorted(e["date"] for e in b90["events"]))
        self.assertEqual((b90["id"], b90["sponsor"], b90["url"]), ("CA-ON-44-1-90", "Minister, Example",
                                                                  "https://www.ola.org/en/legislative-business/bills/parliament-44/session-1/bill-90"))
        self.assertEqual((bills["Bill 91"]["stage"], bills["Bill 91"]["categories"]), ("committee", ["information"]))

    def test_layout_change_is_an_error_not_an_empty_list(self):
        with mock.patch.object(L, "http_get", return_value="<html><body>Maintenance</body></html>"), self.assertRaises(ValueError):
            L.ontario({})

