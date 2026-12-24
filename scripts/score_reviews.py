"""Score two independent Desk exports against their frozen release.

python scripts/score_reviews.py original.json first.json second.json [adjudicator.json]
Reviewer codes cannot authenticate identities. Never use this to tune a held-out set.
"""
import json
import sys
from pathlib import Path


def ratio(n, d):
    return round(n / d, 5) if d else None


def score(sample, first, second, adjudicator=None):
    release = sample["release"]
    codes = [r["reviewer"].strip().casefold() for r in (first, second)]
    if not release or not all(codes) or codes[0] == codes[1]:
        raise ValueError("Two distinct reviewer codes required")
    truth = {"violence", "courts", "press", "minorities", "elections"}
    predictions = {}
    for row in sample["items"]:
        key = row["id"]
        if not key or key in predictions or row["verdict"] not in truth | {"context", "none"}:
            raise ValueError("Invalid sample")
        predictions[key] = row["verdict"] in truth

    def labels(review):
        if review["release"] != release:
            raise ValueError("Mixed releases")
        result = {}
        for decision in review["decisions"]:
            key, label = decision["id"], decision["label"]
            if key in result or key not in predictions or label not in {"relevant", "unrelated", "unclear"}:
                raise ValueError("Invalid decision")
            result[key] = label
        return result

    a, b = labels(first), labels(second)
    common = a.keys() & b.keys()
    if not common:
        raise ValueError("No overlapping decisions")
    disputed = sorted(k for k in common if a[k] != b[k] or a[k] == "unclear")
    accepted = common.difference(disputed)
    agreement = ratio(sum(a[k] == b[k] for k in common), len(common))
    initial = len(accepted)
    if adjudicator is not None:
        name = adjudicator["reviewer"].strip().casefold()
        if not name or name in codes:
            raise ValueError("Independent third reviewer code required")
        extra = labels(adjudicator)
        for k in disputed:
            if extra.get(k) in {"relevant", "unrelated"}:
                accepted.add(k)
                a[k] = extra[k]
    languages = {r["id"]: r.get("lang") or "unknown" for r in sample["items"]}
    per_language = {}
    counts = dict.fromkeys(["tp", "fp", "tn", "fn"], 0)
    for k in accepted:
        predicted = predictions[k]
        outcome = ("t" if predicted == (a[k] == "relevant") else "f") + ("p" if predicted else "n")
        counts[outcome] += 1
        per_language.setdefault(languages[k], dict.fromkeys(counts, 0))[outcome] += 1
    return {"release": release, "sample": len(predictions), "double_reviewed": len(common),
            "consensus": initial, "needs_review": sorted(common - accepted), "unpaired": sorted(predictions.keys() - common),
            "agreement": agreement, "adjudicated": len(accepted) - initial, "per_language": per_language, **counts,
            "complete": len(accepted) == len(predictions),
            ("reviewed_precision" if adjudicator else "consensus_precision"): ratio(counts["tp"], counts["tp"] + counts["fp"]),
            ("reviewed_recall" if adjudicator else "consensus_recall"): ratio(counts["tp"], counts["tp"] + counts["fn"])}


if __name__ == "__main__":
    print(json.dumps(score(*(json.loads(Path(p).read_text(encoding="utf-8")) for p in sys.argv[1:])), indent=2))
