# PhantomShield Test Results & Validation Record

## 1. Test Suite Summary (APV-001 Container Split Execution)
- **Execution Date:** 2026-11-27
- **Test Runner:** `pytest 9.2.0` on Python 3.14.7 (`venv/bin/python3 -m pytest app/tests/ -v`)
- **Total Test Cases:** 35
- **Passed:** 35 (`100%`)
- **Failed:** 0
- **Execution Duration:** 2.61 seconds
- **Warning Reduction:** Reduced from **237 down to 9** (all legacy `utcnow()` and `regex` deprecations eliminated).

---

## 2. Test Execution Details

| Test File | Test Case Name | Objective / Assertion | Result | Duration |
| :--- | :--- | :--- | :---: | :---: |
| `test_apv001_container_split.py` | `test_apv001_real_backend_role_isolation` | Verified real-backend strictly locks to Real repos | **PASSED** | 0.02s |
| `test_apv001_container_split.py` | `test_apv001_decoy_backend_role_isolation` | Verified decoy-backend strictly locks to Decoy repos | **PASSED** | 0.02s |
| `test_apv001_container_split.py` | `test_apv001_gateway_target_upstream_routing` | Verified gateway routes to correct container URLs | **PASSED** | 0.02s |
| `test_apv001_container_split.py` | `test_apv001_status_reports_container_split_architecture` | Verified /status reflects APV-001 architecture | **PASSED** | 0.03s |
| `test_phase1_session.py` | `test_creates_session_cookie_for_store_requests` | Verified `ps_session_id` cookie provisioning | **PASSED** | 0.08s |
| `test_phase1_session.py` | `test_reuses_existing_session_on_next_request` | Verified session state persistence across requests | **PASSED** | 0.04s |
| `test_phase1_session.py` | `test_replaces_expired_session_with_new_cookie` | Verified automatic replacement of expired sessions | **PASSED** | 0.04s |
| `test_phase1_session.py` | `test_login_rotates_session_and_jwt_uses_new_session_id` | Verified fixation prevention & ID rotation | **PASSED** | 0.05s |
| `test_phase1_session.py` | `test_logout_clears_session_cookie_and_deletes_server_session` | Verified complete server session teardown | **PASSED** | 0.04s |
| `test_phase2_products.py` | `test_products_endpoint_works_for_real_session` | Verified authentic catalog response | **PASSED** | 0.05s |
| `test_phase2_products.py` | `test_products_endpoint_schema_matches_between_real_and_decoy` | Verified exact key-by-key schema parity | **PASSED** | 0.04s |
| `test_phase2_products.py` | `test_featured_products_endpoint_exists` | Verified featured listing schema | **PASSED** | 0.03s |
| `test_phase2_products.py` | `test_product_details_and_categories_endpoints` | Verified category filtering & details | **PASSED** | 0.04s |
| `test_phase2_products.py` | `test_product_not_found_returns_404` | Verified 404 error schema compliance | **PASSED** | 0.03s |
| `test_phase3_cart_wishlist.py`| `test_guest_can_use_cart_and_wishlist_without_login` | Verified unauthenticated cart state | **PASSED** | 0.04s |
| `test_phase3_cart_wishlist.py`| `test_update_and_remove_cart_item` | Verified cart quantity mutations | **PASSED** | 0.04s |
| `test_phase3_cart_wishlist.py`| `test_cart_and_wishlist_survive_login_session_rotation_in_decoy_mode` | Verified decoy guest state migration | **PASSED** | 0.05s |
| `test_phase4_orders.py` | `test_real_checkout_flow_places_order_and_clears_cart` | Verified real transaction workflow | **PASSED** | 0.06s |
| `test_phase4_orders.py` | `test_decoy_checkout_succeeds_even_when_cart_empty` | Verified believable decoy checkout | **PASSED** | 0.05s |
| `test_phase4_orders.py` | `test_decoy_order_history_survives_login_session_rotation`| Verified decoy order persistence | **PASSED** | 0.05s |
| `test_phase4_orders.py` | `test_order_detail_returns_404_for_unknown_order` | Verified order 404 handling | **PASSED** | 0.04s |
| `test_phase5_forensics.py` | `test_track_session_event_writes_required_schema` | Verified ForensicEvent schema compliance | **PASSED** | 0.04s |
| `test_phase5_forensics.py` | `test_track_event_from_request_context` | Verified request context binding | **PASSED** | 0.04s |
| `test_phase5_forensics.py` | `test_store_logger_uses_same_forensic_pipeline` | Verified store event dispatch | **PASSED** | 0.04s |
| `test_phase7_decoy_integration.py` | `test_public_decoy_routes_are_not_mounted` | Verified zero public `/decoy` paths | **PASSED** | 0.03s |
| `test_phase7_decoy_integration.py` | `test_suspicious_session_is_only_routed_to_decoy_after_login` | Verified deferred routing triggers | **PASSED** | 0.06s |
| `test_phase7_decoy_integration.py` | `test_real_and_decoy_share_identical_api_schema` | Verified deep payload equivalency | **PASSED** | 0.05s |
| `test_phase7_decoy_integration.py` | `test_decoy_login_returns_success_and_identity_cookie` | Verified decoy authentication flow | **PASSED** | 0.06s |
| `test_rate_limiter.py` | `test_rate_limiter_memory_bound_eviction` | Verified MAX_TRACKED_IPS 10K LRU cache bound | **PASSED** | 0.02s |
| `test_crypto_audit.py` | `test_crypto_audit_chain_validates_clean_events` | Verified HMAC-SHA256 log chain validation | **PASSED** | 0.02s |
| `test_crypto_audit.py` | `test_crypto_audit_chain_detects_tampering` | Verified detection of altered historical log records | **PASSED** | 0.02s |
| `test_recovery.py` | `test_step_up_recovery_restores_decoy_session_to_real` | Verified de-escalation from DECOY back to REAL | **PASSED** | 0.06s |
| `test_observation_mode.py` | `test_observation_mode_prevents_decoy_diversion` | Verified passive observation mode suppression | **PASSED** | 0.05s |
| `test_sdk.py` | `test_sdk_middleware_injects_security_headers` | Verified standalone ASGI SDK middleware headers & diversion | **PASSED** | 0.03s |
| `test_sdk.py` | `test_sdk_client_reporting` | Verified SDK client reporting & risk inspection | **PASSED** | 0.02s |

---

## 3. Status
**ALL 35 TESTS PASSED ✓** (100% success rate across all modules).
