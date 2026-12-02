# PHANTOMSHIELD — COMMERCIAL INSTALLATION & DEPLOYMENT GUIDE

## 1. Overview & Deployment Topologies

PhantomShield is engineered for enterprise adaptability, supporting two primary deployment topologies:
1. **Self-Hosted On-Premise Stack (`docker-compose.selfhosted.yml`)**: Single-tenant, turn-key deployment for private clouds and air-gapped security enclaves.
2. **SaaS Multi-Tenant Architecture (`docker-compose.saas.yml`)**: Multi-tenant cloud topology with decoupled Redis caching, reverse proxy ingress, and scalable workers.

---

## 2. System Requirements

### Hardware Sizing
| Deployment Tier | Concurrency (RPS) | CPU Cores | Memory (RAM) | Storage |
| :--- | :--- | :--- | :--- | :--- |
| **Evaluation / POC** | Up to 250 RPS | 2 vCPU | 4 GB | 20 GB SSD |
| **Standard Enterprise** | Up to 2,500 RPS | 4 vCPU | 8 GB | 100 GB NVMe |
| **High-Volume SaaS** | Up to 25,000 RPS | 16 vCPU (Clustered) | 32 GB | 500 GB NVMe |

### Software Prerequisites
- Docker Engine $\ge 24.0$ & Docker Compose $\ge 2.20$
- Python 3.10+ (if running bare-metal)
- PostgreSQL 15+ & MongoDB 7.0+ (if using managed cloud DBs)

---

## 3. Environment Configuration (`.env`)

Create a `.env` file in the root directory:

```env
# Runtime Environment (production | development | testing)
PHANTOM_ENV=production
OBSERVATION_MODE=false

# Security & Secrets
JWT_SECRET=replace-with-a-64-character-cryptographically-random-secret
TELEMETRY_SALT=replace-with-unique-privacy-salt-2026
ADMIN_OPERATOR_ID=admin_secops
ADMIN_PASSCODE=StrongArgon2idAdminPasscode!
OPERATOR_MFA_REQUIRED=true

# Transactional Relational Database (PostgreSQL)
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_USER=phantom_admin
POSTGRES_PASSWORD=strong_postgres_password
POSTGRES_DB=phantomshield_real

# Forensic Telemetry Database (MongoDB)
MONGODB_URI=mongodb://phantom_admin:strong_mongo_pass@mongodb:27017/phantomshield?authSource=admin
MONGODB_DB_NAME=phantomshield
MONGODB_TIMEOUT_MS=1500

# Security Alerts & Webhooks
CANARY_WEBHOOK_URL=https://siem.enterprise.corp/api/v1/alerts/phantomshield
```

---

## 4. Turn-Key Deployment Procedures

### Scenario A: Self-Hosted Deployment
```bash
# 1. Clone repository
git clone https://github.com/organization/phantomshield.git
cd phantomshield

# 2. Start all services in detached mode
docker compose -f docker-compose.selfhosted.yml up -d --build

# 3. Verify health checks
docker compose -f docker-compose.selfhosted.yml ps
```

### Scenario B: Cloud SaaS Multi-Tenant Deployment
```bash
# 1. Start multi-tenant cluster
docker compose -f docker-compose.saas.yml up -d --scale backend=3

# 2. Check cluster ingress logs
docker logs -f phantomshield-saas-edge
```

---

## 5. Post-Deployment Verification Checklist

1. **Verify Backend Health**: `curl -f http://localhost:8000/api/store/categories` (Returns `200 OK`).
2. **Verify Deception Ingress**: Ensure `/decoy/*` endpoints return `404 Not Found` to public scrapers.
3. **Verify SOC Admin Portal**: Navigate to `http://localhost/admin` and log in with operator credentials.
4. **Verify Cryptographic Audit**: Execute `python3 -m pytest app/tests/test_crypto_audit.py` to ensure local audit chain integrity.
