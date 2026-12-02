# PhantomShield Threat Model

## 1. Scope & System Boundaries
This document details the threat landscape, adversary personas, attack vectors, and defensive controls embedded within the PhantomShield platform.

```mermaid
graph LR
    subgraph UntrustedZone["Untrusted External Zone"]
        Attacker["Adversary / Scraper / Botnet"]
        Legit["Legitimate Customer"]
    end

    subgraph DemilitarizedZone["Reverse Proxy & Ingress"]
        Nginx["Nginx Reverse Proxy"]
        WAF["Edge Gateway"]
    end

    subgraph PhantomShieldCore["PhantomShield Application Boundary"]
        Router["Dynamic Session Router"]
        RiskEngine["Risk Engine + ML Classifier"]
        RealApp["Real Storefront Engine"]
        DecoyApp["Decoy Deception Engine"]
    end

    subgraph DataPerimeter["Isolated Data Perimeter"]
        PostgresDB[("PostgreSQL Master DB")]
        DecoyShadow[("Decoy Memory Store")]
    end

    Attacker --> Nginx
    Legit --> Nginx
    Nginx --> Router
    Router --> RiskEngine
    RiskEngine -->|Low Risk| RealApp
    RiskEngine -->|High Risk| DecoyApp
    RealApp --> PostgresDB
    DecoyApp --> DecoyShadow
    DecoyApp -.->|Blocked| PostgresDB
```

---

## 2. Adversary Personas & Objectives

### Persona A: The Distributed Scraper / Price Scalper
- **Profile**: Automated scripts utilizing Headless Chrome, Playwright, or Puppeteer to harvest inventory quantities, pricing variations, and flash sale discounts.
- **Objective**: Undercut real-time pricing on third-party aggregators or hoard inventory using lightning-fast automated checkout bots.
- **PhantomShield Defense**: Detects non-human velocity, robotic mouse trajectories, and canary URLs. Silently routes the scraper to synthetic pricing catalogs where synthetic discounts and phantom stock levels poison their downstream scrapers.

### Persona B: Credential Stuffer / Account Takeover (ATO) Actor
- **Profile**: Cybercrime syndicates testing breached combo lists (`email:password`) against customer authentication endpoints.
- **Objective**: Hijack authentic user accounts, drain reward points, and utilize saved credit card tokens.
- **PhantomShield Defense**: Captures high-frequency auth attempts; immediately isolates the session in `DECOY` state upon canary account usage or risk threshold breach. All subsequent login attempts succeed with simulated JWT tokens and synthetic account profiles, burning attacker compute while protecting authentic customer accounts.

### Persona C: Reconnaissance / Directory Fuzzing Auditor
- **Profile**: Vulnerability bounty hunters or malicious penetration testers running tools like `ffuf`, `dirsearch`, or `Gobuster` seeking administrative portals or exposed configuration endpoints.
- **Objective**: Locate administrative endpoints, unsecured `.git` directories, or unauthenticated internal APIs.
- **PhantomShield Defense**: Disperses canary tripwires (e.g., hidden links in `robots.txt`, fake `/admin_backup.sql`, `/internal/metrics`). Immediate detonation pins the IP/session directly into permanent `DECOY` routing.

---

## 3. STRIDE Threat Analysis Matrix

| Threat (STRIDE) | Attack Surface | Vulnerability / Threat Vector | PhantomShield Architectural Mitigation |
| :--- | :--- | :--- | :--- |
| **Spoofing** | Storefront Auth & Sessions | Stolen cookie impersonation or session fixation attacks | Session ID is cryptographically rotated upon login; server-side session stores hold immutable routing state; Argon2id passwords prevent brute-force cracking. |
| **Tampering** | Decoy State Flags | Client modifying JWT payload to switch `routing_state` from `DECOY` back to `REAL` | JWT tokens are strictly identity-only (`sub`, `sid`). The routing authority is strictly stored in server-side session storage (`SessionState.routing_state`). |
| **Repudiation** | Operator Actions & Attacks | Threat actors wiping audit logs or operators modifying canary alerts | All forensic events are appended to tamper-resistant JSONL records and MongoDB forensic collections with UTC millisecond timestamps and unique trace IDs. |
| **Information Disclosure** | Timing Side-Channels | Scraper measuring database query response times to differentiate PostgreSQL query times from mock decoy objects | Dynamic `RollingLatencyTracker` models real 90th percentile database latencies per endpoint category and injects calibrated delays into decoy responses. |
| **Denial of Service** | Resource Exhaustion | Flood of fake orders or recursive catalog scraping exhaust database pool | Decoy sessions run on ultra-lightweight memory abstractions, shielding PostgreSQL connection pools and write IOPS from being depleted by bots. |
| **Elevation of Privilege** | Admin / SOC Portal | Attacker attempting to exploit storefront vulnerabilities to gain access to SOC dashboards | Strict role-based JWT validation (`OperatorDB`), separate administrative credential storage with Argon2id hashing, and distinct API prefixes (`/api/admin` vs `/api/store`). |

---

## 4. Verification & Continuous Testing Controls
- Unit test validation covering session rotation, cart isolation, and routing state immutability.
- Synthetic penetration testing scripts (`verify_dashboard_clean.py`) simulating multi-vector attacks against canary endpoints.
- Machine learning confidence calibration to minimize false positive diversions of legitimate customers.
