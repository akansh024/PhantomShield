# PhantomShield Changelog

All notable changes to the PhantomShield commercial cyber-deception platform are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [2.1.0] - 2026-11-27 — Commercial Enterprise Release & Capstone Submission

### Added
- **Standalone ASGI SDK (`sdk/`)**: Framework-agnostic `PhantomShieldMiddleware` and `PhantomShieldClient` allowing any ASGI application (FastAPI, Starlette, Litestar) to add cyber-deception in $< 15$ lines of code.
- **Hybrid Deployment Orchestration**: Turn-key `docker-compose.saas.yml` (multi-tenant cloud ingress, Redis cache, isolated storage networks) and `docker-compose.selfhosted.yml` (single-tenant on-premise stack).
- **Cryptographic Audit Chaining**: Implemented tamper-evident HMAC-SHA256 forward hash chaining in `app/forensics/sink.py` with standalone `verify_log_chain()` verification utility.
- **Self-Healing Customer Step-Up Recovery**: Added `POST /api/auth/step-up-recovery` allowing false-positive decoy users to verify primary credentials, reset risk score, and rotate back to `REAL` mode.
- **Passive Observation Mode**: Added `OBSERVATION_MODE=true` support in `app/middleware/routing.py` allowing enterprise SOC teams to baseline behavioral anomalies without diverting traffic.
- **Canary Webhook Alert Dispatcher**: Non-blocking, cryptographically signed HTTP alert dispatcher (`app/forensics/webhook.py`) sending real-time alerts to external SIEM / Slack / PagerDuty channels upon canary tripwire detonations.
- **Operator MFA Verification**: Added TOTP verification hook (`X-Operator-TOTP`) in `app/api/admin/routes.py` for high-privilege SOC endpoints.
- **Privacy Compliance Redaction**: Automated pseudonymization of emails and customer identifiers in forensic logs using keyed HMAC-SHA256 (`app/forensics/tracker.py`).
- **Bounded Rate Limiter**: Replaced unbounded IP dictionary with a thread-safe `MAX_TRACKED_IPS = 10000` bounded LRU cache in `app/middleware/rate_limiter.py`.
- **Advanced Research Register**: Published `RESEARCH_REGISTER.md` covering JA4 TLS fingerprinting, WebAssembly GPU shader profiling, and Dynamic Generative Decoy Catalogs.
- **Academic Capstone Package**: Authored `docs/capstone/CAPSTONE_DEFENSE_GUIDE.md` for Ethical Hacking Lab (Domain 4: Advanced Penetration Testing and Security Hardening Toolkit).
- **Commercial Documentation**: Authored `docs/commercial/COMMERCIAL_INSTALLATION_GUIDE.md`, `ENTERPRISE_API_SPECIFICATION.md`, and `PILOT_READINESS_CHECKLIST.md`.
- **Expanded QA Test Suite**: Added 5 new test suites (`test_rate_limiter.py`, `test_crypto_audit.py`, `test_recovery.py`, `test_observation_mode.py`, `test_sdk.py`), bringing automated coverage to **31/31 passed green tests** in 2.68 seconds.

### Changed
- Replaced deprecated `datetime.utcnow()` with `datetime.now(timezone.utc)` across session, auth, orders, and test modules.
- Replaced deprecated FastAPI `regex=` with `pattern=` in `app/api/admin/routes.py`.
- Drastically reduced test runner deprecation warnings from **237 down to 9**.

### Security
- Added strict fail-fast check in `app/db/base.py` preventing silent fallback to in-memory SQLite when `PHANTOM_ENV=production`.
- Enforced exception shielding around forensic file I/O so disk failures never crash client HTTP requests.

---

## [2.0.0] - 2026-11-23 (Phases 1 & 2 Completed)
### Added
- Non-linear `HistGradientBoostingClassifier` trained on 10,000 synthetic session records with 99.95% accuracy and 0.9996 ROC-AUC.
- Dynamic `RollingLatencyTracker` in `DecoyRealismMiddleware` profiling 90th percentile real database latencies to eliminate timing side-channels.
- PostgreSQL relational schemas (`UserDB`, `OperatorDB`, `ProductDB`, `OrderDB`) with SQLite `StaticPool` dev fallback.
- OWASP-standard Argon2id password hashing with transparent legacy bcrypt verification.
- Complete 4-tier Docker Compose orchestration with isolated bridge networks and healthchecks.
- Technical documentation in `app/docs/` (`architecture.md`, `threat_model.md`, `canary_design.md`, `risk_policy.md`, `attack_analysis.md`).

### Fixed
- Guest cart and order state loss across session ID rotation in decoy mode.
- Missing catalog lookups in decoy repositories falling back to real catalog.
- Deferred routing check on unauthenticated guest checkout routes.
- Stabilized test suite achieving 24/24 green passing tests.
