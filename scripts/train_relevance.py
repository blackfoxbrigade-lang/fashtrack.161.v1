"""Train and cross-validate the learned relevance model (logistic regression over rule + AI features).

Features per headline: six zero-shot entailment probabilities (and their max), whether a rule matched, whether it
uses broad political vocabulary, an ordinary-crime flag and a natural-hazard flag. Evaluation: repeated stratified
5-fold cross-validation on the REAL labelled headlines only (synthetic sets may be added to training folds), compared
on the same folds with the deployed baseline (rules + add-only AI at 0.99). Writes config/relevance_model.json.
Usage: python scripts/train_relevance.py nli_scores.json [--write]"""
import json
import os
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import RepeatedStratifiedKFold

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import classify, nli
from pipeline.relevance import FEATURES, features

REAL = ["headlines_real_tuning.txt", "headlines_real_holdout.txt", "headlines_real_blind2.txt"]
SYN = ["headlines_tuning.txt", "headlines_holdout.txt"]
d = json.load(open(sys.argv[1]))["sets"]


def rows(names):
    out = []
    for n in names:
        for r in d[n]:
            rt = classify.strip_site_suffix(r["title"])
            rule = classify.rule_type(rt) or ("context" if classify.ideology_mentions(rt) else None)
            out.append((features(rt, rule, r["scores"]), int(r["label"] != "none"), rule, r["scores"], n))
    return out


real, syn = rows(REAL), rows(SYN)
X = np.array([r[0] for r in real]); y = np.array([r[1] for r in real])
Xs = np.array([r[0] for r in syn]); ys = np.array([r[1] for r in syn])
base_cfg = {"confirm": 0.0, "add": 0.99, "retype": 1.01}


def baseline_pred(r):
    rt_feats, _, rule, sc, _ = r
    if rule:
        return 1
    cand = rt_feats[FEATURES.index("cand")] > 0 and rt_feats[FEATURES.index("hazard")] == 0 and rt_feats[FEATURES.index("crime")] == 0
    return int(cand and nli.decide(None, sc, base_cfg) is not None)


def prf(t, p):
    tp = int(((p == 1) & (t == 1)).sum()); fp = int(((p == 1) & (t == 0)).sum()); fn = int(((p == 0) & (t == 1)).sum())
    P = tp / (tp + fp) if tp + fp else 0; R = tp / (tp + fn) if tp + fn else 0
    return P, R, (2 * P * R / (P + R) if P + R else 0)


def fit(Xtr, ytr, C):
    m = LogisticRegression(C=C, class_weight="balanced", max_iter=2000)
    m.fit(Xtr, ytr)
    return m


res = {"baseline": [], "model": [], "model+syn": []}
cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=5, random_state=7)
for tr, te in cv.split(X, y):
    yb = np.array([baseline_pred(real[i]) for i in te])
    res["baseline"].append(prf(y[te], yb))
    for key, (Xa, ya) in {"model": (X[tr], y[tr]), "model+syn": (np.vstack([X[tr], Xs]), np.concatenate([y[tr], ys]))}.items():
        # pick C and threshold by inner CV-free heuristic: fit, then choose the threshold maximising F1 on training data
        m = fit(Xa, ya, 1.0)
        pt = m.predict_proba(X[tr])[:, 1]
        th = max(np.arange(.2, .91, .05), key=lambda t: prf(y[tr], (pt >= t).astype(int))[2])
        res[key].append(prf(y[te], (m.predict_proba(X[te])[:, 1] >= th).astype(int)))
for k, v in res.items():
    a = np.array(v)
    print(f"{k:10} relevance P={a[:,0].mean():.2f}±{a[:,0].std():.2f} R={a[:,1].mean():.2f}±{a[:,1].std():.2f} F1={a[:,2].mean():.2f}±{a[:,2].std():.2f}  (5x5 CV on {len(y)} real headlines, {y.sum()} relevant)")

if "--write" in sys.argv:
    use_syn = np.mean([r[2] for r in res["model+syn"]]) > np.mean([r[2] for r in res["model"]])
    Xa, ya = (np.vstack([X, Xs]), np.concatenate([y, ys])) if use_syn else (X, y)
    m = fit(Xa, ya, 1.0)
    pt = m.predict_proba(X)[:, 1]
    th = float(max(np.arange(.2, .91, .05), key=lambda t: prf(y, (pt >= t).astype(int))[2]))
    cvk = "model+syn" if use_syn else "model"
    a = np.array(res[cvk]); b = np.array(res["baseline"])
    json.dump({"features": FEATURES, "coef": [round(float(c), 5) for c in m.coef_[0]], "intercept": round(float(m.intercept_[0]), 5),
               "threshold": round(th, 3), "trained_on": f"{len(ya)} headlines ({'real + synthetic' if use_syn else 'real only'})",
               "nli_model": json.load(open(sys.argv[1]))["model"],
               "cv": {"method": "5x5 repeated stratified k-fold on real headlines",
                      "model": {"precision": round(a[:, 0].mean(), 3), "recall": round(a[:, 1].mean(), 3), "f1": round(a[:, 2].mean(), 3)},
                      "baseline_rules_plus_ai": {"precision": round(b[:, 0].mean(), 3), "recall": round(b[:, 1].mean(), 3), "f1": round(b[:, 2].mean(), 3)}}},
              open("config/relevance_model.json", "w"), indent=2)
    print("wrote config/relevance_model.json, threshold", th)
