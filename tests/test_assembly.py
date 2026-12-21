"""Freedom of assembly (1.18.0): bans on protests, marches and Pride events are events; a protest calling for some
other ban is not, and neither is a peaceful march."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import classify  # noqa: E402

NOW = 2_000_000_000


def kind(title):
    e = classify.classify({"title": title, "url": "https://x.example/1", "ts": NOW, "source": "x"})
    return e and (e["iso3"], e["type"])


class AssemblyTest(unittest.TestCase):
    def test_bans_on_assembly_are_events(self):
        for t, want in [("Argentina bans protests", (["ARG"], "courts")), ("Serbia outlaws street protests ahead of vote", (["SRB"], "courts")),
                        ("Georgia: rallies banned near parliament", (["GEO"], "courts")), ("Kenya imposes protest ban in Nairobi", (["KEN"], "courts")),
                        ("UK curbs right to protest with new public order powers", (["GBR"], "courts")),
                        ("Pakistan bans all gatherings in Islamabad", (["PAK"], "courts")),
                        ("Hungary bans Pride march", (["HUN"], "minorities")), ("Pride parade banned in Budapest", (["HUN"], "minorities"))]:
            self.assertEqual(kind(t), want, t)

    def test_protests_calling_for_bans_and_peaceful_marches_are_not(self):
        for t in ("Protesters demand ban on fracking in Argentina", "Argentina protesters rally against mining ban",
                  "Canada bans single-use plastics", "Pride march draws thousands in Toronto", "Kenya: march for climate peaceful"):
            self.assertIsNone(kind(t), t)


if __name__ == "__main__":
    unittest.main()
