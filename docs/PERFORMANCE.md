# Performance

Measured values, with how they were measured. Simulated and headless measurements are labelled as such; no physical
low-end device has been tested yet (see "Not yet measured").

## Front end

| Measure | Value | How measured |
|---|---|---|
| Start-up data (decoded JSON loaded on first visit) | about 700 KB, down from about 1,090 KB | Live release manifest, 21 Dec 2026: required files plus optional ones loaded at start. 1.15.1 moved the network data (393 KB) to load only when its tab opens; the sensitivity data (94 KB) is on demand too |
| DOM ready / load (desktop, warm network) | 0.64 s / 2.7 s | Live site, Claude desktop app's browser pane, 21 Dec 2026 (Navigation Timing) |
| Live-check budget | first visit ≤ 1,800 KB transferred, data ready ≤ 3 s | `live-check.yml` after every deploy (real Chromium, software WebGL) |
| 3D network, full overview (253 nodes, 379 connections) | 2.8 ms per frame | Headless Chromium, 60 frames, `n3Render` |
| 3D network, focus views | 0.1 ms per frame | Same |
| Network layout (1,025 nodes, pipeline) | 0.6 s cold, 0.1 s warm restart (median movement 0.9 on a radius of 100) | `network.layout3d` on the live graph, CPU |
| Sensitivity recalculation (177 countries, 979 reports) | 1.3 ms | Node.js, `sensRecompute`, 20 runs |
| Offline start | from the service worker's shell cache | `tests/e2e/resilience.js` (49 checks, offline and failure scenarios) |
| Without WebGL | 2D map, table mode and the flat network drawing need no WebGL; the 3D network is a 2D canvas | `tests/e2e/resilience.js`; `tests/e2e/engines.js` (Firefox, WebKit) |

Rendering stops whenever the network tab is hidden or the browser tab is in the background; the slow turn stops on
the first interaction and never runs with reduced motion. Data saving (Data page or More) starts with the flat map and
the flat network drawing and loads no satellite imagery.

## Pipeline

| Measure | Value | How measured |
|---|---|---|
| Hourly run (no legislation due) | median 4 min of runner time | 63 update runs, 20–21 Dec 2026 |
| Local AI pass | 4.5 headlines/s (English, ONNX float32, 2 threads) | `data/meta.json` counts, live run |
| Offline processing of one run | about 3.5 s | Profiling without network (1.14.0) |

## Not yet measured

* Physical low-end hardware (for example an Intel Pentium N3700 with 8 GB) and a physical Android phone: needs a
  person with the device. CPU throttling in Chromium is a simulation, not a substitute.
* Slow mobile connections: Chromium network throttling is available for a simulated run; not yet recorded here.
