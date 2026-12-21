# Model comparison and CPU inference

All figures were measured on 19 December 2026. Labels in the real-headline sets were assigned by an AI model (Claude),
not by people; "accuracy" below means agreement with those labels.

## Why the AI pass judged only 96 of 500 candidates (and kept none)

Reproduced with `scripts/bench_nli.py` on a standard free GitHub runner (4 vCPU, torch 2.16, transformers 5.27.1):

1. **Half precision on a CPU.** transformers 5 loads this checkpoint in its saved precision, `float16`, unless told
   otherwise. Half-precision matrix maths is emulated on CPUs without native FP16 support, which explains the
   13-fold swings between runs (0.35 to 4.7 headlines per second on different runners with identical code).
   **Fixed in 1.1:** the model is loaded in `float32`; the log now prints the weight type.
2. **Thread oversubscription.** The runner's 4 vCPUs are 2 physical cores. 2 threads ran 2.33 headlines/s, 4 threads
   1.89. **Fixed:** one thread per physical core by default (`nli.threads: "auto"`).
3. **Dropped, not deferred.** Candidates not reached in the 4-minute budget were discarded. **Fixed:** they carry over
   to the next run (36-hour limit), results are cached by normalised headline and model version (33 of 102 candidates
   were cache hits in the first production run after the change), and candidates are interleaved by country and outlet
   so the budget is not spent on one country or publisher.
4. **The 0.99 threshold keeps few stories by design.** Model-only agreement at 0.99 on the real sets: precision 0.40 to
   0.50, recall 0.10 to 0.13; at 0.90: precision 0.30, recall 0.37 to 0.38. Lowering the threshold would add mostly
   wrong stories, so it stays. The AI pass's contribution remains small.

## INT8 quantization: rejected

| | FP32 (4 threads) | Dynamic INT8 (4 threads) | FP32 (2 threads) |
|---|---|---|---|
| Headlines per second | 1.89 | 3.08 (1.63x) | 2.33 |
| Peak memory | 1.8 GB | 2.2 GB | 2.2 GB |
| Mean / max change in scores vs FP32 | | 0.35 / 0.81 | |
| Same keep/drop decision at 0.99 | | 95 % | |
| Recall on every labelled set at 0.99 and 0.90 | | **0** | |

Dynamic INT8 on DeBERTa-v3's linear layers destroys the zero-shot signal. It stays off (`nli.quantize: false`); the
option remains for other models. Distilled models were not benchmarked (not executed).

**ONNX Runtime (bench-nli, 20 Dec 2026, 240 headlines, 2 threads on a free runner).** float32 export: 3.12
headlines/s against 2.37 for torch float32 (1.32x), largest probability difference 0.0001, decisions identical at the
production threshold (agreement 1.000), precision and recall identical on every labelled set; export takes 3.6 s per
run. Dynamic INT8 through ONNX Runtime: 6.63 headlines/s (2.8x) but recall 0 on every labelled set, the same failure
as torch INT8, so it is rejected. Production uses ONNX Runtime float32 for the English model from 1.14.0, with a
self-check against torch on load and a fall-back to torch if export or the check fails; the multilingual model stays
on torch until it is measured.

## Cheap classical classifiers vs the deployed rules (`scripts/bench_classical.py`)

Relevance (any category), 5 x 5 repeated stratified cross-validation over all 327 real headlines (70 relevant):

| Model | Precision | Recall | F1 | Time per fold |
|---|---|---|---|---|
| Rules (deployed, headline only) | 0.78 ± 0.10 | 0.70 ± 0.13 | 0.73 ± 0.11 | 22 ms |
| TF-IDF words + logistic regression | 0.73 ± 0.26 | 0.23 ± 0.12 | 0.34 ± 0.15 | 23 ms |
| Character 3–5-grams + logistic regression | 0.82 ± 0.18 | 0.43 ± 0.14 | 0.55 ± 0.14 | 66 ms |

The rules' figure is optimistic: they were tuned on part of these headlines (in-sample). Even so, the learned
classifiers trained on about 260 headlines per fold fall well short; with no new labels planned they are not adopted.

## Not executed

Sentence-embedding + linear classifiers, SetFit and fine-tuned small encoders need more labelled data than exists and
model downloads this workspace cannot make; they would run in Actions. The larger zero-shot models (DeBERTa-v3-large,
ModernBERT-large) were compared on 18 December: no consistent gain and under 1 headline/s on free CPUs.

## Production decision

Rules plus the add-only DeBERTa-v3-base pass at 0.99, now in float32 with physical-core threads, caching and carry-over.
Every run logs considered, evaluated, cached, accepted and carried-over counts and throughput in `data/meta.json`.
