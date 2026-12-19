"""Benchmark cheap classical relevance classifiers against the deployed rules on the real-headline sets.

Usage: python scripts/bench_classical.py   (needs scikit-learn; dev-only, never a pipeline dependency)
Repeated stratified 5-fold cross-validation (5 repeats) over all real headlines (labels assigned by an AI model, not by
people). Reports precision, recall and F1 for "relevant" (any category) as mean ± standard deviation across folds,
plus fit and predict time. Rules are evaluated on the same folds (they need no training)."""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pipeline import classify  # noqa: E402


def load(fn):
    out = []
    for line in open(os.path.join(ROOT, "tests", fn), encoding="utf-8"):
        if line.strip() and not line.startswith("#") and "|" in line:
            t, h = line.rstrip("\n").split("|", 1)
            out.append((h.strip(), int(t.strip() != "none")))
    return out


def main():
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import f1_score, precision_score, recall_score
    from sklearn.model_selection import RepeatedStratifiedKFold
    from sklearn.pipeline import make_pipeline
    data = load("headlines_real_tuning.txt") + load("headlines_real_holdout.txt") + load("headlines_real_blind2.txt")
    X = np.array([classify.strip_site_suffix(h) for h, _ in data]); y = np.array([v for _, v in data])
    models = {
        "rules (deployed, headline only)": None,
        "TF-IDF words + logistic regression": lambda: make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True), LogisticRegression(max_iter=2000, class_weight="balanced")),
        "character 3-5-grams + logistic regression": lambda: make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True), LogisticRegression(max_iter=2000, class_weight="balanced")),
    }
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=5, random_state=0)
    print(f"{len(y)} real headlines, {int(y.sum())} relevant (AI-assigned labels)")
    print("| Model | Precision | Recall | F1 | Fit + predict per fold |\n|---|---|---|---|---|")
    for name, mk in models.items():
        P, R, F, T = [], [], [], []
        for tr, te in cv.split(X, y):
            t0 = time.time()
            if mk is None:
                pred = np.array([int(bool(classify.rule_type(x))) for x in X[te]])
            else:
                m = mk().fit(X[tr], y[tr]); pred = m.predict(X[te])
            T.append(time.time() - t0)
            P.append(precision_score(y[te], pred, zero_division=0)); R.append(recall_score(y[te], pred, zero_division=0)); F.append(f1_score(y[te], pred, zero_division=0))
        print(f"| {name} | {np.mean(P):.2f} ± {np.std(P):.2f} | {np.mean(R):.2f} ± {np.std(R):.2f} | {np.mean(F):.2f} ± {np.std(F):.2f} | {np.mean(T) * 1000:.0f} ms |")


if __name__ == "__main__":
    main()
