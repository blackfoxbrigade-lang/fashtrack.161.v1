"""Release manifest: strict validation (directive 3.3). An empty, partial or inconsistent manifest is never valid."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import release as R  # noqa: E402

GEN = "2026-12-21T06:00:00+00:00"
VERSIONS = {k: "v1" for k in R.VERSION_KEYS}


def good_release(d):
    for n in R.REQUIRED + ["network.json"]:
        with open(os.path.join(d, n), "w") as f:
            json.dump({"generated": GEN, "x": n}, f)
    return R.build(d, GEN, VERSIONS, {})


class ManifestTest(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = self.t.name
        self.m = good_release(self.d)

    def tearDown(self):
        self.t.cleanup()

    def bad(self, m, with_files=True):
        errs = R.verify_manifest(m, self.d if with_files else None)
        self.assertTrue(errs, "accepted an invalid manifest")
        return errs

    def edit(self, fn):
        m = json.loads(json.dumps(self.m))
        fn(m)
        return m

    def test_valid_release_passes(self):
        self.assertEqual(R.verify(self.d), [])

    def test_empty_null_and_non_objects_rejected(self):
        for m in ({}, None, [], "", 0):
            self.assertEqual(R.verify_manifest(m), ["manifest is empty or not an object"])
        with open(os.path.join(self.d, "release.json"), "w") as f:
            f.write("{}")
        self.assertTrue(R.verify(self.d))

    def test_missing_and_unknown_datasets(self):
        self.bad(self.edit(lambda m: m.pop("datasets")))
        self.bad(self.edit(lambda m: m.update(datasets={})))
        self.bad(self.edit(lambda m: m["datasets"].pop("data/countries.json")))
        self.bad(self.edit(lambda m: m["datasets"].__setitem__("data/../../etc/passwd", m["datasets"]["data/meta.json"])))
        self.bad(self.edit(lambda m: m["datasets"]["data/meta.json"].update(required=False)))

    def test_duplicate_dataset_keys_rejected(self):
        raw = open(os.path.join(self.d, "release.json")).read()
        entry = json.dumps(self.m["datasets"]["data/meta.json"])
        raw = raw.replace('"datasets":{', '"datasets":{"data/meta.json":' + entry + ",", 1)
        with open(os.path.join(self.d, "release.json"), "w") as f:
            f.write(raw)
        self.assertTrue(any("duplicate" in e for e in R.verify(self.d)))

    def test_schema_timestamp_and_identifiers(self):
        self.bad(self.edit(lambda m: m.update(schema_version="9.9")))
        self.bad(self.edit(lambda m: m.pop("schema_version")))
        self.bad(self.edit(lambda m: m.update(generated="yesterday")))
        self.bad(self.edit(lambda m: m.update(generated="2026-12-21T06:00:00")))          # no time zone
        self.bad(self.edit(lambda m: m.update(release_id="latest")))
        self.bad(self.edit(lambda m: m.update(release_id="20261221T060000Z-00000000")))  # does not match the files
        self.bad(self.edit(lambda m: m.pop("methodology_version")))

    def test_sizes_checksums_and_validation_state(self):
        self.bad(self.edit(lambda m: m["datasets"]["data/meta.json"].update(bytes=-1)))
        self.bad(self.edit(lambda m: m["datasets"]["data/meta.json"].update(bytes="12")))
        self.bad(self.edit(lambda m: m["datasets"]["data/meta.json"].pop("sha256")))
        self.bad(self.edit(lambda m: m["datasets"]["data/meta.json"].update(sha256="abc")))
        self.bad(self.edit(lambda m: m.update(validation={"status": "invalid", "errors": ["x"]})))
        self.bad(self.edit(lambda m: m.pop("validation")))
        self.bad(self.edit(lambda m: m.update(validation={"status": "valid", "errors": ["leftover"]})))

    def test_mixed_generations_rejected_at_build_and_verify(self):
        self.bad(self.edit(lambda m: m["datasets"]["data/network.json"].update(generation="2026-12-20T06:00:00+00:00")))
        with open(os.path.join(self.d, "network.json"), "w") as f:
            json.dump({"generated": "2026-12-20T06:00:00+00:00"}, f)
        m = R.build(self.d, GEN, VERSIONS, {})
        self.assertEqual(m["validation"]["status"], "invalid")
        self.assertTrue(R.verify(self.d))

    def test_corrupted_file_and_interrupted_release(self):
        with open(os.path.join(self.d, "events.json"), "a") as f:
            f.write(" ")
        errs = R.verify(self.d)
        self.assertTrue(any("checksum" in e for e in errs) and any("bytes" in e for e in errs))
        good_release(self.d)
        open(os.path.join(self.d, "release.json.tmp"), "w").close()
        self.assertTrue(any("interrupted" in e for e in R.verify(self.d)))

    def test_missing_required_file_on_disk(self):
        os.remove(os.path.join(self.d, "places.json"))
        self.assertTrue(any("missing" in e for e in R.verify(self.d)))


if __name__ == "__main__":
    unittest.main()
