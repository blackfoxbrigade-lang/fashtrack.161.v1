"""Learned relevance model: logistic regression over rule and AI features.

Trained offline by scripts/train_relevance.py (coefficients in config/relevance_model.json); applied here with plain
Python so the pipeline needs no ML library beyond the zero-shot model itself."""
import math

from . import classify
from .nli import HYPOTHESES

CATS = list(HYPOTHESES)
FEATURES = [f"nli_{c}" for c in CATS] + ["nli_max", "rule", "cand", "crime", "hazard"]


def features(title, rule, scores):
    """title: headline without publisher suffix; rule: rule verdict or None; scores: {category: entailment prob}."""
    return [scores[c] for c in CATS] + [max(scores.values()), 1.0 if rule else 0.0,
                                        1.0 if classify.CAND.search(title) else 0.0,
                                        1.0 if classify.CRIME.search(title) and not classify.POLITICAL.search(title) else 0.0,
                                        1.0 if classify.HAZARD.search(title) else 0.0]


class Model:
    def __init__(self, spec):
        assert spec["features"] == FEATURES, "relevance model was trained on a different feature set"
        self.w, self.b, self.threshold = spec["coef"], spec["intercept"], spec["threshold"]

    def prob(self, title, rule, scores):
        z = self.b + sum(w * x for w, x in zip(self.w, features(title, rule, scores)))
        return 1 / (1 + math.exp(-z))

    def decide(self, title, rule, scores):
        """Returns (category or None, probability). Category: the rule's when a rule matched, else the AI's best."""
        p = self.prob(title, rule, scores)
        if p < self.threshold:
            return None, p
        return (rule or max(scores, key=scores.get)), p
