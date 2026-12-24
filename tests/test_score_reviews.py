import unittest

from scripts.score_reviews import score


class ReviewTest(unittest.TestCase):
    def test_disagreement_and_release(self):
        sample = {"release": "r", "items": [{"id": str(i), "verdict": v}
                                            for i, v in enumerate(["press", "none", "context", "courts"])]}
        a = {"release": "r", "reviewer": "a", "decisions": [{"id": str(i), "label": "relevant"} for i in range(3)]}
        b = {**a, "reviewer": "b", "decisions": a["decisions"][:2] + [{"id": "2", "label": "unclear"}]}
        result = score(sample, a, b)
        self.assertEqual(result["consensus_recall"], 0.5)
        self.assertEqual(result["needs_review"], ["2"])
        self.assertEqual(result["unpaired"], ["3"])
        for invalid in (a, {**b, "release": "old"}, {**b, "decisions": b["decisions"] * 2}):
            with self.assertRaises(ValueError):
                score(sample, a, invalid)
        third = {"release": "r", "reviewer": "c", "decisions": [{"id": "2", "label": "unrelated"}]}
        reviewed = score(sample, a, b, third)
        self.assertEqual(reviewed["adjudicated"], 1)
        self.assertFalse(reviewed["complete"])
        self.assertEqual(reviewed["agreement"], result["agreement"])
        self.assertEqual(reviewed["per_language"]["unknown"]["tn"], 1)
        with self.assertRaises(ValueError):
            score(sample, a, b, a)
