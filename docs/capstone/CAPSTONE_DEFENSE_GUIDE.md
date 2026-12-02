# PHANTOMSHIELD — CAPSTONE DEFENSE & ACADEMIC VIVA GUIDE
## Subject: Ethical Hacking Lab (Domain 4: Advanced Penetration Testing and Security Hardening Toolkit)

---

## 1. Executive Summary & Domain Alignment

**PhantomShield** is an adaptive, server-side cyber-deception and dynamic honeynet defense engine developed to counter modern automated penetration testing tools, scrapers, credential stuffers, and reconnaissance scanners.

### Academic Domain Justification
- **Assigned Domain**: *Domain 4 — Advanced Penetration Testing and Security Hardening Toolkit*.
- **Core Thesis**: Traditional perimeter security models (WAFs, static IP rate limiters, CAPTCHAs) operate reactively through binary blocking (`403 Forbidden` / `429 Too Many Requests`). This signals detection to an adversary, prompting immediate evasion tactics (residential proxy rotation, header spoofing, distributed slow-rate probing).
- **Hardening Innovation**: PhantomShield inverts the attack economics through **post-authentication cyber-deception**. Instead of blocking, it evaluates behavioral biometrics and deception canaries in real-time, silently quarantining malicious actors into a high-fidelity shadow honeynet (`DECOY`). The adversary expends finite compute and reconnaissance time attacking synthetic assets while production data remains untouched.

---

## 2. Technical Architecture & Defense Lifecycle

```mermaid
flowchart TD
    Client["Client / Automated Scanner"] --> Ingress["FastAPI / ASGI Gateway"]
    Ingress --> RateLimiter["Bounded LRU Rate Limiter (Max 10K IPs)"]
    RateLimiter --> SessionMgmt["Session Manager & Risk Scorer"]
    
    subgraph DetectionEngine["Real-Time Threat Detection"]
        Canary["Zero-False-Positive Canary Tripwires"]
        Behavior["Cadence & Entropy Feature Extractor"]
        ML["HistGradientBoosting ML Risk Adapter (15D)"]
    end
    
    SessionMgmt --> DetectionEngine
    DetectionEngine --> Combiner["Hybrid Scoring Combiner R(t)"]
    
    Combiner --> Threshold{"Risk R(t) >= 0.75?"}
    Threshold -- "Yes (Escalate)" --> DecoyQuarantine["DECOY Honeynet (MongoDB Shadow Store)"]
    Threshold -- "No (Legitimate)" --> RealProd["REAL Engine (PostgreSQL Store)"]
    
    DecoyQuarantine --> ForensicAudit["Forward-Secure HMAC-SHA256 Audit Log"]
    DecoyQuarantine --> WebhookAlert["Signed SIEM / Webhook Alert Dispatcher"]
    
    DecoyQuarantine -.-> StepUp["Self-Healing Step-Up Recovery (/api/auth/step-up-recovery)"]
    StepUp -.-> RealProd
```

---

## 3. Penetration Testing Attack Scenarios & Evaluation

During an external security assessment or laboratory defense, PhantomShield counters four prominent offensive vectors:

### Scenario 1: Automated Directory Fuzzing & Canary Tripwires (`ffuf`, `gobuster`, `dirsearch`)
- **Offensive Technique**: The tester executes a dictionary brute-force against sensitive administrative routes (`/.env`, `/wp-config.php`, `/api/store/products?category=hidden_admin`).
- **Defensive Mechanism**: Zero-false-positive canaries detect the request instantly.
- **Outcome**: The session risk score jumps by $+0.90$, locking the attacker into `DECOY` without generating a tell-tale `403/404` error.

### Scenario 2: High-Velocity Inventory Scraping & Cart Hoarding
- **Offensive Technique**: Multi-threaded scripts query catalog items and dump endpoints at $> 20$ requests/second.
- **Defensive Mechanism**: The sliding-window velocity tracker and 15-dimensional ML adapter detect abnormal burst cadence, high endpoint repetition, and zero UI-to-API delay.
- **Outcome**: The session transitions smoothly to the shadow repository, serving synthetic inventory with dynamic latency padding.

### Scenario 3: Credential Stuffing & Account Takeover (ATO)
- **Offensive Technique**: Fuzzing login endpoints with leaked credential combinations.
- **Defensive Mechanism**: Repeated auth failures trigger high risk delta ($+0.30$ per burst).
- **Outcome**: The attacker is granted simulated `200 OK` authentication with synthetic JWT credentials (`fake_user_id`), isolating them in a sandbox where order placements simulate success without charging credit cards or polluting production databases.

### Scenario 4: Cryptographic Log Tampering & Audit Trail Anti-Forensics
- **Offensive Technique**: Post-exploitation attempt to delete or alter server access logs to hide attacker IP and methodology.
- **Defensive Mechanism**: Forensic logs are structured in a continuous cryptographic hash chain using HMAC-SHA256 (`GENESIS_ROOT_PHANTOM_2026`).
- **Outcome**: Any modification, insertion, or deletion of past records breaks the hash link, detected immediately by `verify_log_chain()`.

---

## 4. Comprehensive Viva Voce Q&A Bank

### Q1: Why use dynamic cyber-deception instead of simply dropping malicious packets with iptables or a WAF?
> **Answer**: When an attacker receives a dropped connection or a `403 Forbidden`, they immediately understand they hit a filter. They change their IP via VPN/Tor, alter their request headers, and continue probing. Deception creates asymmetrical friction: the attacker believes their exploit succeeded, wasting hours analyzing synthetic data, which provides the SOC with high-fidelity threat intelligence.

### Q2: How does the system guarantee that decoy actions never bleed into real customer accounts?
> **Answer**: Strict isolation is enforced at the repository factory layer (`app/repositories/factory.py`). REAL sessions use PostgreSQL with Argon2id password hashing and relational tables. DECOY sessions use completely partitioned MongoDB document collections. Write operations executed in DECOY mode are physically incapable of touching PostgreSQL.

### Q3: What happens if a legitimate human customer is mistakenly classified as an attacker (False Positive)?
> **Answer**: PhantomShield incorporates a **Self-Healing Step-Up Recovery** mechanism (`POST /api/auth/step-up-recovery`). If a valid user triggers an anomaly, they can submit valid primary credentials; the engine verifies credentials against PostgreSQL, resets risk score to $0.05$, resets flags, rotates the session, and seamlessly restores routing to `REAL`.

### Q4: How is memory exhaustion prevented during large-scale distributed attacks?
> **Answer**: In-memory rate limiting and session caches are backed by thread-safe, bounded `OrderedDict` structures (`MAX_TRACKED_IPS = 10000`). When capacity is reached, the least-recently-used (LRU) inactive IPs are automatically evicted in $O(1)$ time, preventing Denial of Service on the defense gateway.

### Q5: What machine learning architecture is deployed, and why not simple logistic regression?
> **Answer**: PhantomShield deploys a `HistGradientBoostingClassifier` trained on a 15-dimensional behavioral telemetry feature vector. It captures non-linear interactions (e.g. burst ratios, route entropy, interval variance) while maintaining sub-millisecond inference latency ($0.28\text{ ms}$ mean, $P99 < 0.65\text{ ms}$).

---

## 5. 10-Minute Live Examination Demonstration Script

| Time | Action | Command / Tool | Expected Result |
| :--- | :--- | :--- | :--- |
| **00:00 - 02:00** | Architectural Walkthrough | Architecture diagram & Codebase | Examiner reviews dual-surface architecture and repository factory |
| **02:00 - 04:00** | Automated Test Verification | `PYTHONPATH=. pytest app/tests/ -v` | All **31 automated tests pass green** (100% success rate in $< 3$ seconds) |
| **04:00 - 06:00** | Canary Tripwire Detonation | `curl -i http://localhost:8000/api/store/products?category=hidden_admin` | Canary triggers; risk rises to 0.95; signed webhook dispatches |
| **06:00 - 08:00** | Post-Exploitation Deception | `curl -X POST http://localhost:8000/api/store/orders/checkout` | Decoy order processed with `fake_order_` ID in MongoDB; PostgreSQL untouched |
| **08:00 - 09:30** | Cryptographic Audit Check | `python3 -c "from app.forensics.sink import verify_log_chain; print(verify_log_chain('...'))"` | Demonstrates clean verification of hash chain and tamper detection |
| **09:30 - 10:00** | Self-Healing Step-Up Recovery | `curl -X POST /api/auth/step-up-recovery` | Session restored from DECOY back to REAL with reset risk score |
