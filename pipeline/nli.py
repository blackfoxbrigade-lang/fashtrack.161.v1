"""Free, local AI second pass: zero-shot natural-language-inference over headlines.

Runs an open model (default MoritzLaurer/deberta-v3-base-zeroshot-v2.0, MIT) on CPU in GitHub Actions; no API key,
no cost. Each headline is scored against one plain-English hypothesis per category. Optional: if `transformers`
is not installed the pipeline runs on rules alone.
"""
import os

from .util import log

HYPOTHESES = {
    "press": "This headline reports journalists, writers, media outlets or free expression being attacked, arrested, censored or restricted.",
    "courts": "This headline reports political repression through police, courts or law: arrests or prosecution of activists, critics or political prisoners, or attacks on judicial independence.",
    "elections": "This headline reports an election being manipulated, postponed or rigged, or opposition politicians being arrested, barred or prosecuted.",
    "violence": "This headline reports violence by state forces or political groups against protesters, civilians or political opponents.",
    "minorities": "This headline reports persecution, discrimination, deportation or hate attacks against minorities, migrants, religious groups, women or LGBTQ people.",
    "context": "This headline is about a far-right, fascist, neo-Nazi or authoritarian political movement or party.",
}
DEFAULT_MODEL = "MoritzLaurer/deberta-v3-base-zeroshot-v2.0"


class Scorer:
    def __init__(self, model=None, batch=32):
        import torch
        from transformers import pipeline   # imported lazily: optional dependency
        torch.set_num_threads(max(1, os.cpu_count() or 1))
        log("nli: torch", torch.__version__, "threads", torch.get_num_threads())
        self.model = model or os.environ.get("WWAM_NLI_MODEL") or DEFAULT_MODEL
        self.pipe = pipeline("zero-shot-classification", model=self.model, device=-1)
        self.batch = batch
        self.labels = list(HYPOTHESES.values())
        self.keys = list(HYPOTHESES)

    def score(self, titles):
        """Return one {category: probability} dict per title (multi-label: each is an independent entailment prob)."""
        out = []
        for i in range(0, len(titles), self.batch):
            chunk = titles[i:i + self.batch]
            res = self.pipe(chunk, candidate_labels=self.labels, hypothesis_template="{}", multi_label=True)
            if isinstance(res, dict):
                res = [res]
            for r in res:
                m = dict(zip(r["labels"], r["scores"]))
                out.append({k: round(float(m[HYPOTHESES[k]]), 4) for k in self.keys})
        return out


def load_scorer(cfg):
    if not cfg.get("enabled"):
        return None
    try:
        s = Scorer(cfg.get("model"))
        log("nli model loaded:", s.model)
        return s
    except Exception as e:
        log("nli unavailable, rules only:", e)
        return None


def decide(rule_type, scores, cfg):
    """Combine the rule verdict with model scores. Returns a category or None.
    - rule hit: kept if the model gives any category >= `confirm` (vetoes obvious rule misfires);
      the type follows the model when it is confident (>= `retype`) and disagrees.
    - rule miss: added only if the model is very sure (>= `add`)."""
    best = max(scores, key=scores.get)
    top = scores[best]
    if rule_type and rule_type != "context":
        if top < cfg.get("confirm", 0.5):
            return None
        if best != rule_type and best != "context" and top >= cfg.get("retype", 0.9) and scores.get(rule_type, 0) < cfg.get("confirm", 0.5):
            return best
        return rule_type
    if rule_type == "context":
        return "context" if top >= cfg.get("confirm", 0.5) else None
    return best if top >= cfg.get("add", 0.9) else None
