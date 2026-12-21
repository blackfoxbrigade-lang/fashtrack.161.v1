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


class OrtNet:
    """Stands in for the torch model inside nli.Scorer: same call, logits from an ONNX Runtime session."""

    def __init__(self, sess, names, torch):
        self.sess, self.names, self.torch = sess, names, torch

    def __call__(self, **enc):
        from types import SimpleNamespace
        feed = {k: enc[k].numpy() for k in self.names if k in enc}
        return SimpleNamespace(logits=self.torch.from_numpy(self.sess.run(["logits"], feed)[0]))


def onnx_scorer(model, quantize=False, threads=2):
    """Export the classifier to ONNX (TorchScript exporter, opset 17), optionally quantize it (dynamic INT8), and load
    it in ONNX Runtime; returns (scorer, export_seconds, file_mb)."""
    import onnxruntime as ort
    import torch
    s = nli.Scorer(model)
    enc = s.tok(["a headline"], ["a hypothesis"], return_tensors="pt", padding=True)
    names = [k for k in ("input_ids", "attention_mask", "token_type_ids") if k in enc]
    path = f"/tmp/nli{'-int8' if quantize else ''}.onnx"
    t0 = time.time()
    kw = {"input_names": names, "output_names": ["logits"], "opset_version": 17,
          "dynamic_axes": {**{k: {0: "batch", 1: "seq"} for k in names}, "logits": {0: "batch"}}}
    try:
        torch.onnx.export(s.net, tuple(enc[k] for k in names), "/tmp/nli.onnx", dynamo=False, **kw)
    except TypeError:
        torch.onnx.export(s.net, tuple(enc[k] for k in names), "/tmp/nli.onnx", **kw)
    if quantize:
        from onnxruntime.quantization import QuantType, quantize_dynamic
        quantize_dynamic("/tmp/nli.onnx", path, weight_type=QuantType.QInt8)
    export_s = time.time() - t0
    so = ort.SessionOptions()
    so.intra_op_num_threads, so.inter_op_num_threads = threads, 1
    so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    sess = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
    s.net = OrtNet(sess, [i.name for i in sess.get_inputs()], torch)      # the exporter drops inputs the model ignores
    return s, export_s, round(os.path.getsize(path) / 1e6, 1)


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
    # ONNX Runtime (fp32 and dynamic INT8), 2 threads like production
    for name, q in (("onnx_fp32", False), ("onnx_int8", True)):
        try:
            s, export_s, mb = onnx_scorer(model, quantize=q)
            s.score(sample[:12])
            t1 = time.time()
            sc = s.score([classify.strip_site_suffix(h) for h in sample])
            dt = time.time() - t1
            out["runs"][name] = {"export_s": round(export_s, 1), "file_mb": mb, "headlines": len(sample), "seconds": round(dt, 1),
                                 "headlines_per_s": round(len(sample) / dt, 2), "threads": 2,
                                 "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)}
            scores[name] = sc
            res = {}
            for f, rows in sets.items():
                ss = s.score([classify.strip_site_suffix(h) for _, h in rows])
                res[f] = prf(rows, [max(x.values()) >= CFG.get("add", 0.99) for x in ss])
            out["runs"][name]["by_set"] = res
            del s
        except Exception as e:
            out["runs"][name] = {"error": f"{type(e).__name__}: {str(e)[:300]}"}
    base = scores["fp32"]
    for name in ("onnx_fp32", "onnx_int8"):
        if name in scores:
            d = [abs(x[k] - y[k]) for x, y in zip(base, scores[name]) for k in x]
            agree = sum(1 for x, y in zip(base, scores[name]) if (max(x.values()) >= CFG.get("add", 0.99)) == (max(y.values()) >= CFG.get("add", 0.99)))
            out[name + "_vs_fp32"] = {"max_abs_diff": round(max(d), 4), "mean_abs_diff": round(sum(d) / len(d), 4),
                                      "decision_agreement_at_add": round(agree / len(base), 3),
                                      "speedup_vs_fp32_2threads": round(out["runs"][name]["headlines_per_s"] / out["runs"]["fp32_2threads"]["headlines_per_s"], 2)}
    a, b = scores["fp32"], scores["int8"]
    diffs = [abs(x[k] - y[k]) for x, y in zip(a, b) for k in x]
    agree = sum(1 for x, y in zip(a, b) if (max(x.values()) >= CFG.get("add", 0.99)) == (max(y.values()) >= CFG.get("add", 0.99)))
    out["int8_vs_fp32"] = {"max_abs_diff": round(max(diffs), 4), "mean_abs_diff": round(sum(diffs) / len(diffs), 4),
                           "decision_agreement_at_add": round(agree / len(a), 3),
                           "speedup": round(out["runs"]["int8"]["headlines_per_s"] / out["runs"]["fp32"]["headlines_per_s"], 2)}
    print("BENCH_JSON " + json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
