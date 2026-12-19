"""Benchmark the AI pass on the actual CPU runner: FP32 vs dynamic INT8, thread counts, and the effect on decisions.

Usage: python scripts/bench_nli.py [model] > bench.json   (run by .github/workflows/bench-nli.yml)
Reports throughput (headlines/s), model load time, peak memory, score drift between FP32 and INT8, and precision and
recall at the production thresholds on every labelled set. Labels in tests/headlines_real_*.txt were assigned by an AI
model (Claude) before the classifier ran, not by people; results measure agreement with those labels."""
import json
import os
import resource
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import classify, nli  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config", "config.json")))["nli"]


def load_set(fn):
    rows = []
    for line in open(os.path.join(ROOT, "tests", fn), encoding="utf-8"):
        if line.strip() and not line.startswith("#") and "|" in line:
            t, h = line.rstrip("\n").split("|", 1)
            rows.append((t.strip(), h.strip()))
    return rows


def prf(rows, verdicts):
    tp = sum(1 for (t, _), v in zip(rows, verdicts) if t != "none" and v)
    fp = sum(1 for (t, _), v in zip(rows, verdicts) if t == "none" and v)
    fn = sum(1 for (t, _), v in zip(rows, verdicts) if t != "none" and not v)
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    return {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 3) if p is not None else None, "recall": round(r, 3) if r is not None else None}


def main(model=None):
    import torch
    sets = {f: load_set(f) for f in sorted(os.listdir(os.path.join(ROOT, "tests"))) if f.startswith("headlines_") and f.endswith(".txt")}
    sample = [h for rows in sets.values() for _, h in rows][:240]
    import transformers
    out = {"cpu_count": os.cpu_count(), "torch": torch.__version__, "transformers": transformers.__version__, "runs": {}}
    # what the checkpoint loads as without forcing float32 (the pre-1.1 behaviour), and how fast that is
    from transformers import AutoModelForSequenceClassification
    raw = AutoModelForSequenceClassification.from_pretrained(model or nli.DEFAULT_MODEL)
    out["default_load_dtype"] = str(next(raw.parameters()).dtype)
    del raw
    scores = {}
    for name, q, threads in [("fp32", False, os.cpu_count()), ("int8", True, os.cpu_count()), ("fp32_2threads", False, 2)]:
        t0 = time.time()
        s = nli.Scorer(model, quantize=q)
        torch.set_num_threads(threads)
        load = time.time() - t0
        s.score(sample[:12])                                   # warm-up
        t1 = time.time()
        sc = s.score([classify.strip_site_suffix(h) for h in sample])
        dt = time.time() - t1
        out["runs"][name] = {"load_s": round(load, 1), "weights_dtype": getattr(s, "dtype", "?"), "headlines": len(sample), "seconds": round(dt, 1),
                             "headlines_per_s": round(len(sample) / dt, 2), "threads": threads,
                             "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)}
        if name != "fp32_2threads":
            scores[name] = sc
            res = {}
            for f, rows in sets.items():
                ss = s.score([classify.strip_site_suffix(h) for _, h in rows])
                # model-only verdict at the production 'add' threshold (rules not included: this isolates the model)
                res[f] = prf(rows, [max(x.values()) >= CFG.get("add", 0.99) for x in ss])
                res[f]["at_0.9"] = prf(rows, [max(x.values()) >= 0.9 for x in ss])
            out["runs"][name]["by_set"] = res
        del s
    a, b = scores["fp32"], scores["int8"]
    diffs = [abs(x[k] - y[k]) for x, y in zip(a, b) for k in x]
    agree = sum(1 for x, y in zip(a, b) if (max(x.values()) >= CFG.get("add", 0.99)) == (max(y.values()) >= CFG.get("add", 0.99)))
    out["int8_vs_fp32"] = {"max_abs_diff": round(max(diffs), 4), "mean_abs_diff": round(sum(diffs) / len(diffs), 4),
                           "decision_agreement_at_add": round(agree / len(a), 3),
                           "speedup": round(out["runs"]["int8"]["headlines_per_s"] / out["runs"]["fp32"]["headlines_per_s"], 2)}
    print("BENCH_JSON " + json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
