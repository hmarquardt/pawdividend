# Computational Efficiency and Projected Cost Report (EXP-012)

**Evidence classification:** Latency, artifact sizes, throughput, and peak RSS are **observed** on local Apple Silicon M2 (`arm64`, 8 logical cores, 16 GB unified RAM). Monthly cloud hosting bills at 1k/10k/100k MAU are **estimated** from transparent workload assumptions.

---

## 1. Measured Local Footprint & Runtime Benchmarks (`Observed`)

| Component | Format / Runtime | Artifact Size | Cold Latency | Warm p50 (Batch=1) | Warm p95 (Batch=1) | Batch Throughput |
|---|---|---:|---:|---:|---:|---:|
| **MobileNetV3-Large (224×224)** | ONNX Runtime CPU (4 threads) | **11.33 MB** | 44.46 ms | **5.816 ms** | 6.553 ms | **194.4 img/s** (batch 32) |
| **MobileNetV3-Large (224×224)** | PyTorch CPU | n/a | n/a | 51.472 ms | 66.544 ms | n/a |
| **Adoption Difficulty Scorer** | LightGBM (350 trees, 64 feats) | **1.156 MB** | 7.226 ms | **0.040 ms** | 0.098 ms | **158,651 rows/s** (batch 256) |
| **Sponsor Policy Scorer** | Ridge Linear (17 feats) | < 0.01 MB | < 1.0 ms | **0.032 ms** | 0.048 ms | > 250k rows/s |
| **8-Thread LightGBM + SQLite WAL Ledger** | Per-thread Booster + `BEGIN IMMEDIATE` | 1.16 MB + DB | n/a | **0.529 ms** | 1.260 ms | **9,508.8 RPS** (800 reqs / 0.084s) |

- **Process memory & CPU (`EXP-012`):** Total benchmark script peak OS RSS = **`679.05 MB`**; LightGBM training (5,000 × 64) took **`1.035s`**.
- **Critical operational finding (macOS `libomp` isolation):** Importing `torch` and `lightgbm` inside the same Python process on macOS `arm64` triggers a `SIGSEGV` (exit `139`) due to conflicting OpenMP runtimes (`torch`'s bundled `libomp` vs. Homebrew `libomp`), AND sharing one LightGBM `Booster` across threads is unsafe. Exporting vision models to **ONNX Runtime** eliminates PyTorch from serving entirely (`8.8×` faster warm latency: `5.82 ms` vs. `51.47 ms`) and coexists cleanly with per-thread LightGBM instances.

---

## 2. Projected Monthly Hosting Costs (`Estimated`)

**Workload assumptions per MAU/month:** `12` API/page requests, `0.15` new uncached photo embeddings (catalog photos cached by image SHA-256), `1.5` atomic integer-cent ledger writes.  
**Comparator:** External multimodal foundation-model architecture calling an API (~1,000 input tokens + image tile + 150 output tokens at `~$0.0015/call`) at either `0.5` calls/MAU (heavily cached) or `4` calls/MAU (uncached).

| Scale Tier | API Reqs / Mo | New Photo Embeds / Mo | Lightweight + Cached (Est. $/mo) | Cost / 1k MAU | Foundation Model Cached (Est. $/mo) | Foundation Model Uncached (Est. $/mo) |
|---|---:|---:|---:|---:|---:|---:|
| **1,000 MAU** | 12,000 | 150 | **$1.01** | $1.01 | $1.76 | $7.01 |
| **10,000 MAU** | 120,000 | 1,500 | **$2.58** | $0.26 | $10.07 | $62.58 |
| **100,000 MAU** | 1,200,000 | 15,000 | **$16.25** | $0.16 | $91.25 | $616.25 |

**Takeaway:** A lightweight LightGBM + linear policy + cached ONNX embedding stack easily meets sub-10 ms warm inference and scales to `100,000` MAU at **~$16.25/month** estimated compute/storage overhead (excluding optional payment gateway MDR fees, which scale with gross payment volume).
