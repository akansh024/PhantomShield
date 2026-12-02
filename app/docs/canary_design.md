# PhantomShield Canary & Honeytoken Architecture

## 1. Principles of Cyber-Deception Canaries
Canaries (or tripwires) in PhantomShield are active defensive traps designed to provide definitive, high-confidence detection of automated malicious activity with near-zero false positive rates.

A legitimate customer following a web browser UI will never intentionally crawl hidden metadata tags, disallow directives, or administrative backup URLs. Therefore, any interaction with these entities is treated as an intentional reconnaissance probe or automated crawler.

```mermaid
sequenceDiagram
    autonumber
    actor Attacker as Reconnaissance Bot
    participant Web as Storefront Ingress
    participant Canary as Canary Tripwire Engine
    participant Router as Session Routing Authority
    participant SOC as Admin SOC Telemetry

    Attacker->>Web: GET /robots.txt
    Web-->>Attacker: Disallow: /api/internal/v1/canary-seed
    Note over Attacker: Bot probes hidden endpoint
    Attacker->>Web: GET /api/internal/v1/canary-seed
    Web->>Canary: Evaluate Path Traversal
    Canary->>Router: Inject Canary Penalty (+0.90 Risk)
    Router->>Router: Immediate Escalation to DECOY
    Canary->>SOC: Log CRITICAL Forensic Event
    Web-->>Attacker: HTTP 200 OK (Synthetic Seeded Data)
    Note over Attacker: Attacker is now permanently quarantined in Decoy
```

---

## 2. Canary Taxonomy & Implementation

### 2.1 Honeypot Routing & Hidden Links
- **Robots.txt Baits**: Disallow directives in `/robots.txt` that lead to realistic yet synthetic endpoints (e.g., `/api/admin/v1/export`, `/internal/schema`).
- **Hidden DOM Anchors**: Zero-pixel or `display:none` HTML anchor tags embedded inside the storefront DOM that only automated scrapers (e.g., BeautifulSoup, Scrapy, Puppeteer) harvest and click.

### 2.2 Canary Honeytokens & Credentials
- **Synthetic Admin Accounts**: Decoy operator credentials seeded into public repositories or fake client-side comments (`<!-- dev_temp_login: debug_admin / canaryPass! -->`).
- **Fake Database Dump Seeds**: Realistic SQL injection honeypots returning synthetic customer credit cards (e.g., using test ranges that trigger SOC alerts upon authorization attempts).

### 2.3 Canary API Endpoints
When an incoming request matches a registered canary pattern in `canary_routes`:
1. **Immediate Score Escalation**: The session's `risk_score` is immediately boosted by `0.90` (guaranteeing transition past the `0.75` threshold into `DECOY`).
2. **Deterministic Canary Response**: The endpoint returns realistic mock JSON payloads (e.g., simulated server diagnostics, fake configuration dumps) rather than 404 or 403 errors, preventing the adversary from realizing they triggered an alarm.
3. **Forensic Event Flagging**: A forensic audit entry is logged with category `CANARY_TRIPWIRE_TRIGGERED`, capturing:
   - Source IP and headers (User-Agent, Accept-Language, Referer).
   - Targeted canary path.
   - Exact timestamp and session ID.

---

## 3. False Positive Mitigation
Because canary tripwires carry severe escalation penalties (one-way routing to `DECOY`), canaries are placed exclusively in namespaces that:
1. Are never rendered in client-side navigation UI.
2. Are excluded from authentic frontend route tables.
3. Are explicitly blocked from benign search engine indexers via `X-Robots-Tag: noindex, nofollow`.
