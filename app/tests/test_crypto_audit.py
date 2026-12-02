import json
import os
import pytest
from app.forensics.sink import forensic_sink, verify_log_chain, GENESIS_HASH


@pytest.fixture
def temp_audit_log(tmp_path):
    orig_file = forensic_sink.get_log_file()
    orig_hash = forensic_sink._last_hash
    test_file = tmp_path / "forensic_crypto_audit.jsonl"
    forensic_sink.set_log_file(test_file)
    forensic_sink._last_hash = GENESIS_HASH
    yield test_file
    forensic_sink.set_log_file(orig_file)
    forensic_sink._last_hash = orig_hash


def test_crypto_audit_chain_validates_clean_events(temp_audit_log) -> None:
    """
    Verifies that audit records chained with HMAC-SHA256 signatures validate cleanly.
    """
    event1 = {
        "event_id": "ev_001",
        "action": "session_created",
        "session_id": "sess_101",
        "timestamp": 1700000000.0,
    }
    event2 = {
        "event_id": "ev_002",
        "action": "canary_triggered",
        "session_id": "sess_101",
        "timestamp": 1700000005.0,
    }

    forensic_sink._write_jsonl(event1)
    forensic_sink._write_jsonl(event2)

    result = verify_log_chain(temp_audit_log)
    assert result["status"] == "valid"
    assert result["events_verified"] == 2


def test_crypto_audit_chain_detects_tampering(temp_audit_log) -> None:
    """
    Verifies that altering any historical record invalidates the cryptographic hash chain.
    """
    for i in range(3):
        forensic_sink._write_jsonl({
            "event_id": f"ev_{i}",
            "action": "checkout_step",
            "session_id": "sess_202",
            "timestamp": 1700000010.0 + i,
        })

    # Read and maliciously tamper with line 1
    lines = temp_audit_log.read_text(encoding="utf-8").splitlines()
    tampered_record = json.loads(lines[0])
    tampered_record["action"] = "tampered_fake_action"  # Attacker alters action
    lines[0] = json.dumps(tampered_record)
    temp_audit_log.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Run verification - should detect tamper
    result = verify_log_chain(temp_audit_log)
    assert result["status"] == "tampered"
