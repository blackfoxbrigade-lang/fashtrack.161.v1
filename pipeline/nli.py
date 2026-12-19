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
    """Direct batched inference (the transformers zero-shot pipeline ran 20-50x slower on GitHub's runners)."""

    def __init__(self, model=None, batch=48, max_len=96):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer  # optional dependency
        torch.set_num_threads(max(1, os.cpu_count() or 1))
        self.torch = torch
        self.model = model or os.environ.get("WWAM_NLI_MODEL") or DEFAULT_MODEL
        self.tok = AutoTokenizer.from_pretrained(self.model)
        self.net = AutoModelForSequenceClassification.from_pretrained(self.model).eval()
        labels = {v.lower(): int(k) for k, v in self.net.config.id2label.items()}
        self.ent = next(i for l, i in labels.items() if l.startswith("entail"))
        self.batch, self.max_len = batch, max_len
        self.keys = list(HYPOTHESES)
        log("nli: torch", torch.__version__, "threads", torch.get_num_threads())

    def score(self, titles, budget_s=None):
        """One {category: entailment probability} dict per title, in order. With budget_s, stops once the time is up
        and returns scores for a prefix only (callers pass titles in priority order). Pairs are length-sorted within
        each chunk to minimise padding."""
        import time
        t0, out, n = time.time(), [], len(self.keys)
        step = max(1, self.batch // n)                    # headlines per forward pass
        with self.torch.inference_mode():
            for i in range(0, len(titles), step * 4):
                if budget_s is not None and time.time() - t0 > budget_s:
                    break
                chunk = titles[i:i + step * 4]
                pairs = [(t, HYPOTHESES[k]) for t in chunk for k in self.keys]
                order = sorted(range(len(pairs)), key=lambda j: len(pairs[j][0]))
                probs = [0.0] * len(pairs)
                for b in range(0, len(order), self.batch):
                    idx = order[b:b + self.batch]
                    enc = self.tok([pairs[j][0] for j in idx], [pairs[j][1] for j in idx], truncation=True,
                                   max_length=self.max_len, padding=True, return_tensors="pt")
                    for j, p in zip(idx, self.torch.softmax(self.net(**enc).logits, dim=-1)[:, self.ent].tolist()):
                        probs[j] = p
                out += [{k: round(probs[h * n + c], 4) for c, k in enumerate(self.keys)} for h in range(len(chunk))]
        return out


LAST_ERROR = [None]


def load_scorer(cfg):
    if not cfg.get("enabled"):
        return None
    try:
        s = Scorer(cfg.get("model"))
        log("nli model loaded:", s.model)
        return s
    except Exception as e:
        log("nli unavailable, rules only:", e)
        LAST_ERROR[0] = str(e)[:160]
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
