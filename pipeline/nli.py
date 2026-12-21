"""Free, local AI second pass: zero-shot natural-language-inference over headlines.

Runs an open model (default MoritzLaurer/deberta-v3-base-zeroshot-v2.0, MIT) on CPU in GitHub Actions; no API key,
no cost. Each headline is scored against one plain-English hypothesis per category. Optional: if `transformers`
is not installed the pipeline runs on rules alone.
"""
import hashlib
import os
import time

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
# Veto used by the multilingual pass, which has none of the English filters for crime, accidents and wars between states
VETO = ("none", "This headline is about ordinary crime, corruption, an accident, sport, business, or fighting between countries, "
                "not about political repression or democratic rights.")
HYP_VERSION = hashlib.sha256(repr(sorted(HYPOTHESES.items())).encode()).hexdigest()[:8]


class _OrtNet:
    """Stands in for the torch model: same call, logits from an ONNX Runtime session (fed only the inputs it keeps)."""

    def __init__(self, sess, torch):
        self.sess, self.torch, self.names = sess, torch, [i.name for i in sess.get_inputs()]

    def __call__(self, **enc):
        from types import SimpleNamespace
        return SimpleNamespace(logits=self.torch.from_numpy(self.sess.run(["logits"], {k: enc[k].numpy() for k in self.names if k in enc})[0]))


def to_onnx(scorer, threads):
    """Export the loaded float32 model to ONNX (TorchScript exporter, opset 17) and run it in ONNX Runtime. Measured on
    the runner (bench-nli, 20 Dec 2026): identical decisions (largest probability difference 0.0001) and 1.32x the
    throughput. Raises on any problem; the caller keeps the torch model."""
    import os as _os
    import tempfile

    import onnxruntime as ort
    torch = scorer.torch
    enc = scorer.tok(["a headline"], ["a hypothesis"], return_tensors="pt", padding=True)
    names = [k for k in ("input_ids", "attention_mask", "token_type_ids") if k in enc]
    path = _os.path.join(tempfile.mkdtemp(prefix="wwam-onnx-"), "nli.onnx")
    kw = {"input_names": names, "output_names": ["logits"], "opset_version": 17,
          "dynamic_axes": {**{k: {0: "batch", 1: "seq"} for k in names}, "logits": {0: "batch"}}}
    try:
        torch.onnx.export(scorer.net, tuple(enc[k] for k in names), path, dynamo=False, **kw)
    except TypeError:
        torch.onnx.export(scorer.net, tuple(enc[k] for k in names), path, **kw)
    so = ort.SessionOptions()
    so.intra_op_num_threads, so.inter_op_num_threads = threads, 1
    so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    net = _OrtNet(ort.InferenceSession(path, so, providers=["CPUExecutionProvider"]), torch)
    with torch.inference_mode():                                    # check before switching: same answer on a sample
        a = torch.softmax(scorer.net(**enc).logits, dim=-1)
        b = torch.softmax(net(**enc).logits, dim=-1)
    if float((a - b).abs().max()) > 1e-3:
        raise ValueError("ONNX output differs from the torch model")
    return net


class Scorer:
    """Direct batched inference (the transformers zero-shot pipeline ran 20-50x slower on GitHub's runners)."""

    def __init__(self, model=None, batch=48, max_len=96, quantize=False, threads="auto", veto=False, backend="torch"):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer  # optional dependency
        # "auto": one thread per physical core. GitHub's 4-vCPU runners are 2 cores with hyper-threading, and the
        # benchmark measured 2 threads faster than 4 (2.33 vs 1.89 headlines/s).
        n = os.cpu_count() or 1
        torch.set_num_threads(max(1, n // 2 if threads == "auto" and n >= 4 else n if threads == "auto" else int(threads)))
        try:
            torch.set_num_interop_threads(1)          # one pool of intra-op threads; avoids oversubscribing the runner
        except RuntimeError:
            pass
        self.torch = torch
        self.model = model or os.environ.get("WWAM_NLI_MODEL") or DEFAULT_MODEL
        self.tok = AutoTokenizer.from_pretrained(self.model)
        # load in float32: transformers 5 keeps a checkpoint's saved half precision by default, and half-precision
        # matrix maths on a CPU without native FP16 support is many times slower (and blocks INT8 quantization)
        try:
            net = AutoModelForSequenceClassification.from_pretrained(self.model, dtype=torch.float32)
        except TypeError:
            net = AutoModelForSequenceClassification.from_pretrained(self.model, torch_dtype=torch.float32)
        self.net = net.float().eval()
        self.dtype = str(next(self.net.parameters()).dtype)
        self.quantized = False
        if quantize:
            # dynamic INT8 for the Linear layers: smaller and usually faster on CPU; accuracy effect measured by bench_nli.py
            self.net = torch.ao.quantization.quantize_dynamic(self.net, {torch.nn.Linear}, dtype=torch.qint8)
            self.quantized = True
        self.version = f"{self.model}|{HYP_VERSION}{'+veto' if veto else ''}|{'int8' if self.quantized else 'fp32'}|{max_len}"
        labels = {v.lower(): int(k) for k, v in self.net.config.id2label.items()}
        self.ent = next(i for l, i in labels.items() if l.startswith("entail"))
        self.batch, self.max_len = batch, max_len
        self.keys = list(HYPOTHESES) + ([VETO[0]] if veto else [])
        self.hyp = {**HYPOTHESES, **({VETO[0]: VETO[1]} if veto else {})}
        self.backend = "torch"
        if backend == "onnx" and not self.quantized:
            try:
                self.net = to_onnx(self, torch.get_num_threads())
                self.backend = "onnx"
            except Exception as e:                                   # missing package, export or check failure: stay on torch
                log("nli: ONNX Runtime unavailable, using torch:", str(e)[:160])
        log("nli: torch", torch.__version__, "threads", torch.get_num_threads(), "weights", self.dtype, "int8 linear layers" if self.quantized else "",
            "backend", self.backend)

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
                pairs = [(t, self.hyp[k]) for t in chunk for k in self.keys]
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
        s = Scorer(cfg.get("model"), quantize=bool(cfg.get("quantize")), threads=cfg.get("threads", "auto"), veto=bool(cfg.get("veto")),
                   backend=cfg.get("backend", "torch"))
        log("nli model loaded:", s.model)
        return s
    except Exception as e:
        log("nli unavailable, rules only:", e)
        LAST_ERROR[0] = str(e)[:160]
        return None


def cache_key(title, version):
    """Normalised headline + model, hypotheses, precision and input length: never the URL alone."""
    t = " ".join(title.lower().split())
    return hashlib.sha1(f"{version}|{t}".encode()).hexdigest()[:20]


def fair_order(events):
    """Interleave candidates by country, then by outlet, newest first within each, so a time budget never spends itself
    on one country or one publisher."""
    from collections import defaultdict, deque
    by = defaultdict(lambda: defaultdict(deque))
    for e in sorted(events, key=lambda e: -e["ts"]):
        by[e["iso3"][0]][(e.get("domains") or ["?"])[0]].append(e)
    queues = {c: deque(sorted(outs.values(), key=lambda q: -q[0]["ts"])) for c, outs in by.items()}
    order, countries = [], deque(sorted(queues, key=lambda c: -queues[c][0][0]["ts"]))
    while countries:
        c = countries.popleft()
        q = queues[c]
        outlet = q.popleft()
        order.append(outlet.popleft())
        if outlet:
            q.append(outlet)
        if q:
            countries.append(c)
    return order


def run_pass(scorer, todo, cfg, cache, now):
    """Judge candidates within the time budget, using and filling the result cache. Returns (judged pairs, stats);
    candidates not reached are returned in stats["left"] so the caller can carry them to the next run."""
    t0, stats = time.time(), {"considered": len(todo), "cache_hits": 0, "evaluated": 0, "accepted": 0}
    todo = fair_order(todo)
    from .classify import strip_site_suffix
    keys = [cache_key(strip_site_suffix(e["title"]), getattr(scorer, "version", "unversioned")) for e in todo]
    hit = [cache.get(k) for k in keys]
    stats["cache_hits"] = sum(1 for h in hit if h)
    need = [i for i, h in enumerate(hit) if not h]
    scores = scorer.score([strip_site_suffix(todo[i]["title"]) for i in need], budget_s=cfg.get("time_budget_s", 240))
    for i, sc in zip(need, scores):
        hit[i] = {"s": sc, "t": now}
        cache[keys[i]] = hit[i]
    stats["evaluated"] = len(scores)
    secs = time.time() - t0
    stats["seconds"] = round(secs, 1)
    stats["throughput_per_s"] = round(len(scores) / secs, 2) if secs > 0 and scores else 0.0
    judged = [(e, h["s"]) for e, h in zip(todo, hit) if h]
    stats["left"] = [e for e, h in zip(todo, hit) if not h]
    return judged, stats


def decide(rule_type, scores, cfg):
    """Combine the rule verdict with model scores. Returns a category or None.
    - rule hit: kept if the model gives any category >= `confirm` (vetoes obvious rule misfires);
      the type follows the model when it is confident (>= `retype`) and disagrees.
    - rule miss: added only if the model is very sure (>= `add`)."""
    veto = scores.get(VETO[0])
    scores = {k: v for k, v in scores.items() if k != VETO[0]}
    best = max(scores, key=scores.get)
    top = scores[best]
    if veto is not None and veto >= top:
        return None                   # the model finds "ordinary crime / accident / war" at least as likely
    if rule_type and rule_type != "context":
        if top < cfg.get("confirm", 0.5):
            return None
        if best != rule_type and best != "context" and top >= cfg.get("retype", 0.9) and scores.get(rule_type, 0) < cfg.get("confirm", 0.5):
            return best
        return rule_type
    if rule_type == "context":
        return "context" if top >= cfg.get("confirm", 0.5) else None
    return best if top >= cfg.get("add", 0.9) else None
