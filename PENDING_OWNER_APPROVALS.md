# PhantomShield Pending Owner Approvals Register

This register records all major architectural changes, destructive migrations, paid dependencies, or external infrastructure deployments that require explicit owner authorization prior to execution.

---

## 1. Owner Approval Requests & Status

| Request ID | Category | Proposal Description | Impact / Risk | Alternative Considered | Owner Decision | Execution Date |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **APV-001** | **Architecture** | Physical container splitting: separate `real-backend` and `decoy-backend` into two distinct containers on isolated Docker networks. | Increases Docker Compose operational footprint; requires gateway sub-request proxying. | Retain current single-container repository factory pattern with software-enforced isolation. | **APPROVED BY OWNER ✓** | 2026-11-27 |
| **APV-002** | **Infrastructure** | Introduction of a distributed Redis / Dragonfly container for shared session state and rate limiting across multi-node clusters. | Adds a new container dependency in `docker-compose.yml`. | Retain MongoDB / in-memory session store for local single-node deployments. | **PENDING OWNER REVIEW** | — |
| **APV-003** | **External Deployment**| Provisioning cloud infrastructure (AWS/GCP/DigitalOcean) for live public beta deployment. | Incurs external hosting costs; exposes system to public internet. | Keep deployment strictly containerized on local docker/localhost for Capstone evaluation. | **PENDING OWNER REVIEW** | — |

---

## 2. APV-001 Execution Record
- **Approval Timestamp:** 2026-11-27
- **Implementation:**
  - Implemented `PHANTOM_SERVICE_ROLE` (`gateway`, `real`, `decoy`, `all`) in `app/core/config.py`.
  - Updated `app/repositories/factory.py` to strictly lock concrete repository instances based on role.
  - Implemented streaming reverse proxy in `app/gateway/proxy.py`.
  - Updated `docker-compose.yml` to a 6-service stack with 5 isolated networks (`public_net`, `real_net`, `decoy_net`, `internal_net`, `forensic_net`).
  - Added automated test suite `app/tests/test_apv001_container_split.py`.
- **Outcome:** Complete process, container, network, and database-level isolation between real and decoy traffic.
