# PhantomShield Migration Log

This log records every incremental database schema change, state migration, dependency upgrade, and rollback instruction executed during the development lifecycle.

---

## Migration Entries

### Entry MIG-001: Baseline Establishment (Phase 0)
- **Date:** 2026-11-27
- **Phase:** Phase 0
- **Action:** Baseline feature inventory and management file creation.
- **Affected Files:** All management registers (`MASTER_DEVELOPMENT_PLAN.md`, `FEATURE_PRESERVATION_REGISTER.md`, etc.).
- **Rollback Procedure:** Remove management `.md` files; no code impact.

### Entry MIG-002: Security Foundation Improvements (Phase 1)
- **Date:** 2026-11-27
- **Phase:** Phase 1
- **Action:** 
  1. Add explicit `ENVIRONMENT` mode checks (`production` fail-fast vs `development` SQLite fallback).
  2. Implement SHA-256 HMAC pseudonymization for sensitive customer emails and IPs in telemetry payloads.
- **Affected Files:** `app/core/config.py`, `app/db/base.py`, `app/api/store/auth.py`, `app/forensics/tracker.py`.
- **Rollback Procedure:** Revert git checkpoint.

### Entry MIG-003: Reliability & Resilience Modernization (Phase 2)
- **Date:** 2026-11-27
- **Phase:** Phase 2
- **Action:**
  1. Implement bounded LRU/TTL cache in `RateLimiterMiddleware` (`MAX_TRACKED_IPS = 10000`).
  2. Implement non-blocking try/except error shielding in `ForensicEventSink`.
  3. Implement HMAC-SHA256 chained audit verification in `sink.py` with `verify_log_chain()`.
  4. Implement safe customer step-up identity recovery endpoint (`/api/auth/step-up-recovery`).
  5. Replace deprecated `datetime.utcnow()` with timezone-aware UTC objects.
  6. Modernize FastAPI Query `regex` to `pattern`.
- **Affected Files:** `app/middleware/rate_limiter.py`, `app/forensics/sink.py`, `app/api/admin/routes.py`, `app/session/store.py`, `app/session/models.py`, `app/core/auth.py`.
- **Rollback Procedure:** Revert git checkpoint.

### Entry MIG-004: Machine Learning & Observation Mode (Phase 3)
- **Date:** 2026-11-27
- **Phase:** Phase 3
- **Action:**
  1. Reconcile 15-dimensional ML feature schema and `HistGradientBoostingClassifier` documentation in `app/docs/risk_policy.md`.
  2. Implement passive observation mode in `app/middleware/routing.py` (`OBSERVATION_MODE=true`).
  3. Add model version metadata string and `calculate_feature_drift()` in `app/risk/ml_adapter.py`.
- **Affected Files:** `app/docs/risk_policy.md`, `app/middleware/routing.py`, `app/risk/ml_adapter.py`.

### Entry MIG-005: Standalone SDK & Hybrid Deployment (Phases 4 & 5)
- **Date:** 2026-11-27
- **Phases:** Phase 4 & Phase 5
- **Action:**
  1. Create standalone ASGI SDK (`PhantomShieldMiddleware`, `TenantConfig`, `PhantomShieldClient`, quickstart example) in `sdk/`.
  2. Create production multi-tenant cloud template `docker-compose.saas.yml`.
  3. Create turn-key on-premise template `docker-compose.selfhosted.yml`.
- **Affected Files:** `sdk/*`, `docker-compose.saas.yml`, `docker-compose.selfhosted.yml`.

### Entry MIG-006: Enterprise Capabilities & Capstone Release (Phases 6 - 10)
- **Date:** 2026-11-27
- **Phases:** Phase 6 through Phase 10
- **Action:**
  1. Create non-blocking canary webhook alert dispatcher in `app/forensics/webhook.py`.
  2. Implement operator MFA TOTP hook in `app/api/admin/routes.py`.
  3. Author `RESEARCH_REGISTER.md` for JA4 TLS, WebAssembly, and GenDecoy.
  4. Expand test suite with 5 new test modules (31/31 passed green).
  5. Author academic capstone viva defense guide in `docs/capstone/CAPSTONE_DEFENSE_GUIDE.md`.
  6. Author commercial installation guide, API specs, and pilot checklist in `docs/commercial/`.
- **Affected Files:** `app/forensics/webhook.py`, `app/api/admin/routes.py`, `RESEARCH_REGISTER.md`, `app/tests/*`, `docs/*`.
