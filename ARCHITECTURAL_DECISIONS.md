# PhantomShield Architectural Decision Records (ADRs)

This document records the key architectural choices, trade-offs, and design rationales made during the development of PhantomShield.

---

## ADR-001: Hybrid PostgreSQL and MongoDB Split Architecture
- **Status:** Accepted (Phase 0)
- **Context:** An adaptive cyber-deception system must guarantee that malicious queries in decoy mode cannot read or overwrite legitimate customer records, credentials, or transactions.
- **Decision:** Utilize a dual-database model:
  1. **PostgreSQL 16**: Primary relational store for legitimate customer accounts, product catalog, orders, and administrative operators.
  2. **MongoDB 7.0**: Document store dedicated to high-volume telemetry, attacker session tracking, decoy shopping carts, and synthetic orders.
- **Consequences:** Provides architectural separation between real and honeynet data; requires distinct repository abstractions.

---

## ADR-002: Server-Side Mode-Agnostic Client Transparency
- **Status:** Accepted (Phase 0)
- **Context:** If a web frontend knows whether a user is in `REAL` or `DECOY` mode, an attacker inspecting client-side JavaScript, network payloads, or Redux state can instantly detect that they are in a honeynet.
- **Decision:** The frontend remains completely mode-agnostic. All routing and risk evaluation occur strictly server-side in ASGI middleware. Both real and decoy backends return identical JSON shapes, identical status codes (200 OK), and identical response headers.
- **Consequences:** Eliminates client-side side-channel leakage; simplifies frontend maintenance.

---

## ADR-003: Sub-Millisecond Behavioral ML Adapter with Graceful Fallback
- **Status:** Accepted (Phase 0)
- **Context:** Evaluating session risk on every HTTP request requires ML inference that executes without adding latency to customer page loads.
- **Decision:** Deploy a lightweight Scikit-Learn `HistGradientBoostingClassifier` trained on a 15-dimensional behavioral telemetry feature vector. Inference takes $< 0.35$ ms. If the model file or scikit-learn dependency is unavailable, the adapter gracefully falls back to a deterministic heuristic scorer.
- **Consequences:** No request is ever dropped due to ML inference failure; ensures sub-millisecond overhead.

---

## ADR-004: Rolling Latency Tracker for Decoy Realism
- **Status:** Accepted (Phase 0)
- **Context:** Real database queries (PostgreSQL with disk joins) have different response time profiles than in-memory or document decoy queries, creating a side-channel timing vulnerability.
- **Decision:** Implemented `DecoyRealismMiddleware` featuring a thread-safe `RollingLatencyTracker` that dynamically profiles 90th percentile real database response times and applies adaptive padding to decoy responses.
- **Consequences:** Defeats differential timing attacks without introducing artificial static delays.

---

## ADR-005: Physical Container Splitting and Network-Level Honeynet Isolation (APV-001)
- **Status:** Accepted & Executed (2026-11-27)
- **Context:** While the application-layer repository factory prevents cross-database queries under normal execution, a severe vulnerability (such as remote code execution or arbitrary file read) inside a monolithic container could allow an attacker to probe PostgreSQL network sockets or memory space.
- **Decision:** Physically split the backend into three distinct container tiers:
  1. `phantomshield-gateway`: Edge security broker. Evaluates sessions, detects canaries, scores risk, and forwards traffic. Connected to `public_net`, `real_net`, `decoy_net`, and `forensic_net`.
  2. `phantomshield-real-backend`: Connected **only** to `real_net` and `internal_net` (PostgreSQL). Has zero connection to MongoDB or Decoy networks.
  3. `phantomshield-decoy-backend`: Connected **only** to `decoy_net` and `forensic_net` (MongoDB). Has zero connection to PostgreSQL or Real networks.
- **Consequences:** Provides true defense-in-depth: even if an attacker executes arbitrary code inside `decoy-backend`, Docker bridge network isolation makes it physically impossible to reach the PostgreSQL container or legitimate customer data.
