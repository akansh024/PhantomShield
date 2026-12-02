# PHANTOMSHIELD — ENTERPRISE API SPECIFICATION
## Version: 2.1.0 (Commercial Edition)

---

## 1. Authentication & Session Model

PhantomShield utilizes a dual-token security architecture:
1. **Public Client Sessions (`Cookie: phantom_session`)**: UUIDv4 tracking identifier used to aggregate behavioral cadence and calculate real-time risk scores $R(t)$.
2. **Operator Bearer Tokens (`Authorization: Bearer <JWT>`)**: RS256/HS256 signed JSON Web Tokens required for SOC administrative endpoints.

---

## 2. Storefront Client API (`/api/store`)

| Method | Endpoint | Description | Protected | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/categories` | List product categories | No | Serves identical category trees in REAL and DECOY |
| `GET` | `/products` | Query catalog products | No | Filterable by `category`, `search`, `limit`, `skip` |
| `GET` | `/products/{id}` | Retrieve product details | No | Returns 404 for unknown products |
| `GET` | `/cart` | Retrieve active cart | Session | Persisted across session rotation |
| `POST` | `/cart/items` | Add product to cart | Session | Evaluates cart velocity heuristics |
| `POST` | `/orders/checkout` | Process order payment | Session | In DECOY mode, simulates credit card charge and generates fake order record |

---

## 3. Threat Mitigation & Recovery API (`/api/auth`)

### `POST /api/auth/step-up-recovery`
Enables legitimate customers falsely classified into `DECOY` mode to verify their identity and restore their session to production.

- **Request Body**:
```json
{
  "email": "customer@company.com",
  "password": "CorrectCustomerPassword123!"
}
```
- **Response (`200 OK`)**:
```json
{
  "status": "success",
  "message": "Identity verified. Session restored to production.",
  "user": {
    "id": "usr_99182312",
    "name": "Alice Customer",
    "email": "customer@company.com"
  }
}
```

---

## 4. Security Operations Center (SOC) API (`/api/admin`)

Requires `Authorization: Bearer <JWT>`. Optional `X-Operator-TOTP` required if `OPERATOR_MFA_REQUIRED=true`.

### `GET /api/admin/summary`
Returns high-level SOC dashboard threat metrics.
- **Response (`200 OK`)**:
```json
{
  "total_sessions": 1420,
  "active_decoy_sessions": 47,
  "canary_tripwires_triggered": 112,
  "average_session_risk": 0.18,
  "threat_level": "MODERATE"
}
```

### `GET /api/admin/sessions`
Lists active sessions with filtering by routing state and risk threshold.
- **Parameters**:
  - `routing_state` (`REAL` | `DECOY`)
  - `min_risk` (`float` between 0.0 and 1.0)
  - `limit` (`int`, max 100)
  - `skip` (`int`)
