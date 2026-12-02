# PhantomShield Feature Preservation Register

This register inventories all existing functional and architectural features of PhantomShield to guarantee that no capability is removed, degraded, disabled, or broken during incremental commercial modernization.

---

## 1. Core Feature Inventory

| ID | Feature Name | Core Implementation Files | Preservation Constraint | Status |
| :--- | :--- | :--- | :--- | :--- |
| **F-01** | **Session Lifecycle & Cookie Scoping** | `app/middleware/session.py`<br>`app/session/store.py` | Must preserve `ps_session_id`, `HttpOnly`, `SameSite=Lax`, and expiry lifecycle. | **Active / Preserved** |
| **F-02** | **Session Fixation Defense (Rotation)** | `app/api/store/auth.py`<br>`app/session/store.py` | Must rotate session ID upon authentication and re-bind guest state across planes. | **Active / Preserved** |
| **F-03** | **Server-Side Routing Authority** | `app/middleware/routing.py`<br>`app/session/models.py` | Routing state must never be stored in client JWT; must remain strictly server-side. | **Active / Preserved** |
| **F-04** | **Immediate Request Token Scorer** | `app/risk/scorer.py` | Must detect SQLi, XSS, and path traversal tokens in query parameters without false positives. | **Active / Preserved** |
| **F-05** | **Canary Bait & Reconnaissance Traps** | `app/canary/detector.py`<br>`app/api/sensitive.py`<br>`app/api/robots.py` | Must maintain `/robots.txt` bait paths and instant $+0.90$ risk escalation. | **Active / Preserved** |
| **F-06** | **Behavioral Feature Extractor** | `app/behavior/features.py` | Pure deterministic extraction of 15 behavioral metrics from session timestamps. | **Active / Preserved** |
| **F-07** | **Rule-Based Risk Engine** | `app/behavior/rules.py` | Auditable heuristic rules for request rate, error rate, sensitive hits, capped at 0.50. | **Active / Preserved** |
| **F-08** | **Machine Learning Anomaly Adapter** | `app/risk/ml_adapter.py`<br>`models/phantomshield_model.pkl` | Sub-millisecond `HistGradientBoostingClassifier` with tiered confidence reporting. | **Active / Preserved** |
| **F-09** | **One-Way Decoy Escalation Lock** | `app/policy/engine.py`<br>`app/policy/rules.py` | Decoy state cannot revert to real unless verified through authentic step-up recovery. | **Active / Preserved** |
| **F-10** | **Dynamic Decoy Latency Matching** | `app/middleware/realism.py` | Profiles 90th percentile real database latencies to eliminate timing side-channels. | **Active / Preserved** |
| **F-11** | **Repository Factory Pattern** | `app/repositories/factory.py` | Strict dependency-injected decoupling between real and decoy data stores. | **Active / Preserved** |
| **F-12** | **Decoy Product & Order Repositories** | `app/repositories/decoy/` | Perturbed pricing, synthetic order IDs (`ORD-`), and isolated cart state. | **Active / Preserved** |
| **F-13** | **PostgreSQL Relational Storage Core** | `app/db/postgres/models.py`<br>`app/db/postgres/repo.py` | Relational tables for Users, Operators, Products, and Orders with Argon2id hashing. | **Active / Preserved** |
| **F-14** | **Dual-Sink Forensic Audit Vault** | `app/forensics/sink.py`<br>`app/forensics/tracker.py` | Thread-safe append-only JSONL logs and indexed MongoDB forensic collections. | **Active / Preserved** |
| **F-15** | **SOC Administration Dashboard API** | `app/api/dashboard/`<br>`app/api/admin/` | Real-time overview, trend analytics, attack insights, and session chronologies. | **Active / Preserved** |
| **F-16** | **Red-Team Attack Simulation Suite** | `app/attacks/scenarios/`<br>`scripts/validate_system.py` | Pre-built automated attack drivers for enumeration, sensitive probes, and slow bots. | **Active / Preserved** |
| **F-17** | **Container Orchestration Stack** | `docker-compose.yml`<br>`Dockerfile`<br>`frontend/Dockerfile` | 4-tier containerized stack with health checks and network segmentation. | **Active / Preserved** |
| **F-18** | **Dual-Surface React Frontend SPA** | `frontend/src/` | Customer storefront and SOC operations portal built on React 19 and TailwindCSS 4. | **Active / Preserved** |

---

## 2. Invariant Rules
1. Any optimization, refactoring, or enterprise extension must maintain 100% backward compatibility with the routes, models, and contracts listed above.
2. Under no circumstances will a feature be removed or disabled without prior documentation in `PENDING_OWNER_APPROVALS.md` and explicit signoff.
