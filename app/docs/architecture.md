# PhantomShield System Architecture

## 1. Executive Summary & Design Philosophy
PhantomShield is a proactive cyber-deception defense platform designed to protect e-commerce, banking, and sensitive web applications from automated scrapers, credential stuffers, account takeover (ATO) bots, and reconnaissance probes.

Rather than relying on brittle IP-blocking or CAPTCHA walls that degrade real user experience and alert attackers to adapt, PhantomShield employs an asymmetric dual-surface defense paradigm:
- **Real Surface**: Serves legitimate authenticated and low-risk users backed by high-performance operational datastores.
- **Decoy Surface (Honey-Storefront)**: A high-fidelity, synthetically isolated shadow environment that traps suspicious sessions without alerting the adversary.

The core guiding principle is: **"Never block; divert, observe, and misinform."**

```mermaid
flowchart TD
    Client["Client / Attacker Request"] --> Ingress["FastAPI Ingress Layer"]
    Ingress --> MW1["Session Routing Middleware"]
    MW1 --> Score["Risk Evaluator Engine + ML Logistic Classifier"]
    Score --> Escalation{"Risk >= Threshold (0.75)?"}
    
    Escalation -- "No (Low Risk)" --> RealFlow["Real Storefront Repositories"]
    RealFlow --> RealDB[("PostgreSQL / MongoDB")]
    
    Escalation -- "Yes (High Risk)" --> DecoyEscalate["Irreversible Decoy Escalation"]
    DecoyEscalate --> DecoyFlow["Decoy Synthetic Repositories"]
    DecoyFlow --> DecoyStore[("Decoy InMemory/Shadow Storage")]
    DecoyFlow --> DecoyRealism["Dynamic Rolling Latency Realism Filter"]
    
    DecoyRealism --> AttackerResponse["Synthetic Response (HTTP 200 OK)"]
    RealDB --> RealResponse["Production Response"]
    
    DecoyFlow -.-> Forensics["Forensic Event Stream (SOC Telemetry)"]
    Forensics --> MongoAudit[("MongoDB / JSONL Audit Logs")]
    MongoAudit --> AdminSOC["Admin SOC Analytics Dashboard"]
```

---

## 2. Core Architectural Pillars

### 2.1 Repository Factory Pattern (Dual-Surface Isolation)
To guarantee strict multi-tenant separation between authentic corporate records and decoy data, every storefront controller requests data through repository factories (`get_cart_repo()`, `get_wishlist_repo()`, `get_order_repo()`, `get_product_repo()`).
- In `REAL` state: Accesses relational models (PostgreSQL) and production databases.
- In `DECOY` state: Routes through deterministic decoy repositories containing poisoned prices, synthesized inventories, and fake order tracking IDs.
- Sensitive production databases are **cryptographically and architecturally unreachable** from the decoy branch.

### 2.2 Middleware Stack & Lifecycle Sequence
Incoming HTTP requests pass through an ordered pipeline of ASGI middleware:
1. **Session Context Middleware**: Reads or provisions persistent session identity cookies (`ps_session_id`, `ps_auth_token`).
2. **Behavioral & Forensic Tracker**: Intercepts request headers, geometric behavioral metrics (mouse movements, keystroke dynamics, rapid clicks), and canary path probes.
3. **Session Routing Middleware**: Computes heuristic risk delta + machine learning anomaly probability (`MLRiskAdapter`). Determines if the session requires one-way transition to `DECOY`.
4. **Decoy Realism Filter (`RollingLatencyTracker`)**: When in `DECOY` state, dynamically measures real database percentile latencies across request categories (`read`, `write`, `checkout`, `auth`) and injects matching millisecond latency deltas to defeat side-channel timing analysis.

### 2.3 One-Way Escalation State Machine
Routing transitions are strictly monotonic:
- Sessions begin in `REAL` (or unclassified guest state).
- As suspicious indicators accumulate (canary traversal, path fuzzing, automated headless browser signatures, high velocity cart additions), the `risk_score` increases from `0.0` to `1.0`.
- Once `risk_score >= 0.75` (or an instant tripwire is triggered), the session state transitions to `DECOY`.
- **Invariance Rule**: A session in `DECOY` state can **never** de-escalate back to `REAL`. Any subsequent login, token refresh, or cart operation remains pinned to the decoy surface.

```mermaid
stateDiagram-v2
    [*] --> REAL: New Visitor / Guest
    REAL --> REAL: Legitimate Browsing (Risk < 0.75)
    REAL --> DECOY: Risk >= 0.75 OR Canary Trigger
    DECOY --> DECOY: Permanent Honey-Surface Isolation
    DECOY --> [*]: Session Termination
```

---

## 3. Data Storage & Persistence Architecture

| Layer | Datastore | Responsibility | Security Baseline |
| :--- | :--- | :--- | :--- |
| **Relational Core** | PostgreSQL 16 (AsyncPG/SQLAlchemy) | Users, Roles, Operators, Product Master Catalog, Validated Orders | Argon2id Hashing, Parameterized Queries, TLS |
| **Document Store** | MongoDB 7.0 | Ephemeral Sessions, Cart State, Wishlists, Audit Trails | Connection Pooling, TTL Indexing, In-memory Fallback |
| **Shadow / Decoy** | In-Memory / Shadow Collections | Poisoned Carts, Synthetic Invoices, Honeypot Credentials | Fully Isolated, Never Committed to Production Tables |
| **Forensic Vault** | Append-Only JSONL & Mongo Logs | High-Resolution SOC Telemetry, Threat Actor Footprints | SHA-256 Event Signatures, Tamper-evident Audit Stream |

---

## 4. SOC Operator Portal & Administration
PhantomShield provides a dedicated Security Operations Center (SOC) dashboard at `/admin`:
- **Real-time Threat Telemetry**: Live stream of session risk evaluations, geo-IP metadata, and detected automated tools.
- **Deception Analytics**: Tracking canary tripwire detonations, fake credential stuffing captures, and decoy cart checkout attempts.
- **Threat Actor Replay**: Chronological forensic breakdown of attacker requests, payload inputs, and synthetic responses served.
