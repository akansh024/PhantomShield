# PhantomShield Security & Reliability Issues Register

This register documents all technical, security, and operational concerns identified in PhantomShield, along with their root causes, mitigations, and resolution status.

---

## 1. Active & Remediated Issues

| Issue ID | Severity | Category | Description | Root Cause | Remediation Strategy | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **SEC-001** | **CRITICAL** | **Data Loss / Integrity** | PostgreSQL connection failure silently falls back to in-memory SQLite in production. | `app/db/base.py` creates `:memory:` SQLite engine without verifying whether runtime is production or development. | Enforce `ENVIRONMENT` flag: in `production`, raise fatal startup error; in `development`/`testing`, allow SQLite fallback with explicit warning. | **RESOLVED ✓** |
| **SEC-002** | **HIGH** | **Privacy / Compliance** | Plaintext customer emails and names written to forensic audit logs. | `app/api/store/auth.py` passes raw user input directly to `track_event()`. | Introduce one-way HMAC-SHA256 pseudonymization for customer emails and IPs in telemetry payloads. | **RESOLVED ✓** |
| **REL-001** | **HIGH** | **Denial of Service** | Unbounded memory growth in `RateLimiterMiddleware`. | Global `request_log` dict retains IP keys indefinitely. | Implement an LRU cache with time-to-live (TTL) eviction for IP tracking buckets (`MAX_TRACKED_IPS = 10000`). | **RESOLVED ✓** |
| **REL-002** | **CRITICAL** | **Availability** | Forensic logging write errors can crash user HTTP requests with 500 error. | `forensics/sink.py` executes synchronous file I/O without try/except handling in request thread. | Wrap file writes with non-blocking error handling and provide an asynchronous worker queue. | **RESOLVED ✓** |
| **SEC-003** | **MEDIUM** | **Evidentiary Integrity** | Forensic audit logs lack cryptographic proof of non-tampering. | Events are written as raw JSON lines without cryptographic hash chaining. | Add HMAC-SHA256 chained sequence hashes linking each event to the previous event hash (`verify_log_chain`). | **RESOLVED ✓** |
| **SEC-004** | **HIGH** | **Customer Experience** | Legitimate users mistakenly classified as malicious have no self-healing recovery. | `ONE_WAY_ESCALATION = True` locks session in `DECOY` permanently with no MFA challenge. | Implement a secure step-up identity recovery endpoint (`/api/auth/step-up-recovery`) with verified credentials. | **RESOLVED ✓** |
| **WAR-001** | **LOW** | **Code Hygiene** | 234 `datetime.utcnow()` deprecation warnings and 2 FastAPI `regex` warnings. | Use of deprecated Python 3.12+ APIs and Starlette parameters. | Modernize to `datetime.now(timezone.utc)` and `pattern="^..."` (reduced warnings from 237 to 9). | **RESOLVED ✓** |
| **DOC-001** | **LOW** | **Documentation** | Documented 7-D ML feature schema conflicts with implemented 15-D vector. | Architectural docs lagged behind production feature expansion. | Update `app/docs/risk_policy.md` to reconcile 7-D conceptual design with 15-D implementation. | **RESOLVED ✓** |
