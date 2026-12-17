# Architecture Decision Record (ADR-001): PawDividend Runtime & Compliance Boundary

**Date:** 2026-12-17  
**Status:** Accepted for Phase 1 Local Sandbox Prototype  
**Context:** Implement Refined Mechanism A' locally on Apple Silicon M2 (16 GB RAM) under strict `~$1/1k MAU` cost viability (`EXP-012`), Mac ARM64 OpenMP stability, Regulatory Compliance Amendment interface isolation, and readiness for future low-cost deployment without premature cloud provisioning.

---

## 1. Options Considered

### Option A (Selected): Modular Lightweight Python PWA (`FastAPI + Uvicorn + SQLite WAL + Vanilla Mobile-First PWA + ONNX/LightGBM`)
- **Backend / API:** `FastAPI` + `Uvicorn` exposing separated domain services and strict JSON schemas.
- **Persistence:** `SQLite` in `WAL` mode (`BEGIN IMMEDIATE` serialization, `PRAGMA foreign_keys=ON`, integer minor-unit `CHECK` constraints) acting as an atomic reconciliation and audit ledger.
- **Inference:** Strictly PyTorch-free serving path using cached/local `ONNX Runtime CPU` (`MobileNetV3-Large`, `5.8 ms` warm p50) + Open-Domain Austin logistic fallback (`<0.1 ms`) + rules fallback when images/fields are absent.
- **Frontend:** Vanilla HTML5/CSS3/ES2022 Mobile-First Progressive Web App (`manifest.json`, `sw.js`, accessible ARIA tabs, zero heavy JS build toolchain).

### Option B (Deferred Alternative): Edge/Static Serverless (`Cloudflare Pages + Workers + D1 SQLite + Client WASM/TF.js`)
- Ultra-low idle cost and global edge distribution, **but** forces rewriting transaction/reversion logic in TypeScript/Workers, lacks Python data-science ecosystem alignment (Kaggle reproducibility & LightGBM), and introduces cold-start WASM ONNX payload size (`>11 MB` downloaded to mobile browsers).

---

## 2. Decision & Architectural Separation

We adopt **Option A** for Phase 1, designed with cleanly decoupled service boundaries so core SQL ledger schemas and static PWA assets remain portable to Option B or an inexpensive container/VPS host (`~$1.01–$2.58/mo` for 1k–10k MAU per `EXP-012`) in Phase 2:

```
+-------------------------------------------------------------------------+
| Mobile-First PWA UI (Donor / Sponsor / Rescuer / Operator / Research)   |
+------------------------------------+------------------------------------+
                                     | REST + RBAC Header (X-Demo-User-Id)
+------------------------------------v------------------------------------+
| FastAPI Application Layer & Live-Fundraising Hard Kill-Switch Gate      |
+------+---------------+-------------------+---------------+--------------+
       |               |                   |               |
+------v------+ +------v--------+ +--------v------+ +------v-------------+
| Payment     | | Charity Admin | | Accounting    | | Intelligence       |
| Adapter     | | Service       | | Ledger        | | Service            |
| (Sandbox    | | (Org & Need   | | (SQLite WAL   | | (ONNX CPU + Austin |
| Only)       | | Eligibility)  | | Int-Cents)    | | Open + Fallback)   |
+-------------+ +---------------+ +---------------+ +--------------------+
                                           |
                                  +--------v-----------------------------+
                                  | Receipt & Privacy Services (Fernet,  |
                                  | US/MY Templates, Erasure, CSV/JSON)  |
                                  +--------------------------------------+
```

### Enforced Component Boundaries
1. **No `torch` import in serving code:** Prevents the macOS ARM64 dual-`libomp` `SIGSEGV` discovered in Phase 0B (`EXP-012`).
2. **Payment processing separated from accounting:** `PaymentAdapter` only simulates authorization, settlement, failure, cancellation, refund, and reversal events; `AccountingLedger` records immutable entries cleanly separated across `charitable_restricted`, `sponsor_match_pool`, and `platform_operating`.
3. **Production hard lock:** `LIVE_FUNDRAISING_ENABLED = False` by default; `SimulatedPaymentAdapter` rejects non-sandbox configurations or live payment gateway secrets at startup.
4. **Charity administration gates value allocation:** Independent rescuers cannot receive tax-deductible charity status autonomously; needs require explicit operator approval before becoming match- or reversion-eligible.
5. **Reproducible research path:** `allocation_research.py` shares the exact Pareto knapsack math evaluated in Phase 0B (`EXP-010`) and runs multi-regime stress tests independently of untouched Phase 0B holdouts.

---

## 3. Consequences

- **Positive:** One-command local run (`uv run python scripts/run_pawdividend_app.py`), zero cloud spend, zero JS bundler bloat, deterministic Playwright E2E + concurrency testing, full data/model separation.
- **Negative / Migration Debt:** SQLite WAL scales vertically on a single writer node (`9,508.8 RPS` locally in `EXP-012`); multi-region scaling beyond single-host limits would require moving `db.py` / `ledger.py` to PostgreSQL with `SELECT ... FOR UPDATE`.
