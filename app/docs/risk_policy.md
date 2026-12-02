# PhantomShield Risk Scoring Policy & Engine Specification

## 1. Mathematical Formulation

The cumulative session risk score $R(t) \in [0.0, 1.0]$ at time $t$ is calculated through a hybrid evaluation combining deterministic rule-based heuristics with probabilistic machine learning anomaly scoring:

$$R(t) = \min\left(1.0, \; \alpha \cdot R_{\text{heuristic}}(t) + \beta \cdot P_{\text{ML}}(\text{anomaly} \mid \mathbf{x}_t)\right)$$

Where:
- $\alpha = 0.65$ (Heuristic weighting factor)
- $\beta = 0.35$ (Machine learning model confidence factor)
- $\mathbf{x}_t$ represents the current 15-dimensional runtime feature vector of behavioral signals.

```mermaid
flowchart LR
    subgraph Inputs["Telemetry Signals"]
        Canary["Canary Tripwire (+0.90)"]
        Velocity["Request Velocity Spike (+0.35)"]
        AuthFail["Credential Failure (+0.25)"]
        BotSig["Headless UserAgent (+0.40)"]
        GeoAnomaly["ASN / IP Anomaly (+0.20)"]
    end

    subgraph Engine["Hybrid Scoring Engine"]
        RuleAgg["Deterministic Heuristic Aggregator"]
        MLClassifier["HistGradientBoosting Anomaly Adapter"]
        Combiner["Weighted Fusion Engine"]
    end

    Inputs --> RuleAgg
    Inputs --> MLClassifier
    RuleAgg --> Combiner
    MLClassifier --> Combiner
    Combiner --> Threshold{"Score >= 0.75?"}
    Threshold -- "Yes" --> DecoyAction["Quarantine to DECOY"]
    Threshold -- "No" --> RealAction["Permit in REAL"]
```

---

## 2. Heuristic Signal Matrix & Weights

| Signal Identifier | Description | Delta ($\Delta R$) | Decay Half-Life | Category |
| :--- | :--- | :--- | :--- | :--- |
| `CANARY_TRIPWIRE_TRIGGER` | Request targeting a known deception decoy path | **+0.90** | No Decay ($\infty$) | Critical Recon |
| `AUTOMATION_HEADER_DETECTED` | Missing standard browser headers (`Accept-Language`, `Sec-Fetch-*`) or `HeadlessChrome` | **+0.45** | 60 minutes | Fingerprint |
| `RAPID_BURST_REQUESTS` | $> 15$ API requests within a 3-second window | **+0.35** | 15 minutes | Velocity |
| `FAILED_AUTH_BURST` | $> 3$ consecutive password rejections | **+0.30** | 30 minutes | Credential Stuffing |
| `ERRATIC_CART_VELOCITY` | Adding $> 10$ distinct inventory items in $< 5$ seconds | **+0.30** | 10 minutes | Inventory Hoarding |
| `ROBOTIC_MOUSE_TRAJECTORY` | Linear cursor trajectories or instantaneous coordinate jumps | **+0.25** | 20 minutes | Biometrics |
| `NORMAL_CHECKOUT_COMPLETE` | Successful legitimate purchase with validated card | **-0.20** | N/A | Trust Reward |

---

## 3. Machine Learning Scoring (`MLRiskAdapter`)
The platform integrates an optimized Scikit-Learn `HistGradientBoostingClassifier` pipeline (`models/phantomshield_model.pkl`) with graceful fallback to logistic regression (`models/phantomshield_lr.pkl`) and heuristic fallback:
- **Production 15-Dimensional Feature Schema** (`scripts/ml/feature_schema.json`):
  1. `avg_requests_per_min`: Cadence of incoming requests.
  2. `request_interval_variance`: Variance in inter-request timing (robotic vs organic).
  3. `session_duration_sec`: Total elapsed session lifetime in seconds.
  4. `pages_visited_count`: Count of unique page routes traversed.
  5. `api_calls_count`: Raw API interaction count.
  6. `ui_to_api_ratio`: Ratio of visual page loads to background API invocations.
  7. `sensitive_endpoint_hits`: Count of administrative or sensitive routes probed.
  8. `api_404_rate`: Proportion of requests returning 404 Not Found.
  9. `api_403_rate`: Proportion of requests returning 403 Forbidden.
  10. `rapid_navigation_score`: High-velocity navigation index.
  11. `repeated_endpoint_hits`: Redundant querying of identical endpoints.
  12. `canary_trigger_count`: Total active deception tripwires contacted.
  13. `abnormal_request_burst`: Request burst frequency exceeding 15 req/sec.
  14. `session_action_entropy`: Information entropy across session action sequences.
  15. `endpoint_scan_score`: Ratio of distinct routes indicating directory enumeration.
- **Inference Latency Benchmark**:
  - `HistGradientBoostingClassifier`: Mean 0.28 ms, P99 < 0.65 ms.
  - Fallback Heuristic: Mean 0.03 ms.
- **Synthetic Training Dataset & Bias Notice**:
  - Model was trained on synthetic session profiles (`data/phantomshield_sessions.csv`, 10,000 samples).
  - *Bias Disclosure*: The synthetic generator establishes sharp, non-overlapping distributions between benign shoppers (low request burst, uniform browsing) and synthetic scrapers/attackers (tight intervals, 404 bursts, canary triggers). While this achieves 99.95% synthetic classification accuracy, real-world multi-step human users or legitimate bulk shoppers require passive observation calibration.
- **Passive Observation Mode**:
  - Controlled by `OBSERVATION_MODE=true` in environment configuration.
  - When active, the full behavioral telemetry, ML inference, and risk scoring pipelines execute normally and log all signals to audit logs, but automatic session diversion to `DECOY` is suppressed (`session.routing_state` remains `REAL`). Suppressed diversions are explicitly recorded as `observation_mode_diversion_suppressed` events for risk baselining before production enforcement.

---

## 4. Policy Thresholds & Enforcement Actions

```mermaid
flowchart TD
    Score["Calculated Risk Score R(t)"]
    Score --> Zone{"Threshold Zone"}
    
    Zone -- "0.00 <= R < 0.50" --> Green["Green Zone: REAL"]
    Zone -- "0.50 <= R < 0.75" --> Amber["Amber Zone: ELEVATED"]
    Zone -- "0.75 <= R <= 1.00" --> Red["Red Zone: DECOY"]
    
    Green --> ActionGreen["Full Production Experience"]
    Amber --> ActionAmber["Enhanced Telemetry Sampling + Friction"]
    Red --> ActionRed["Irreversible Divergence to Shadow Honeynet"]
```

1. **Low Risk (`0.00 <= R < 0.50`)**:
   - Routing: `REAL`.
   - Actions: Standard operational flow, full transactional processing.
2. **Elevated Risk (`0.50 <= R < 0.74`)**:
   - Routing: `REAL` (Monitored).
   - Actions: Telemetry sampling rate increased to 100%; high-risk write endpoints audited.
3. **Decoy Quarantine (`0.75 <= R <= 1.00`)**:
   - Routing: `DECOY`.
   - Actions: Permanent, silent one-way migration to shadow repositories. Responses maintain normal `200 OK` status with synthesized fake data. Dynamic latency padding active.
