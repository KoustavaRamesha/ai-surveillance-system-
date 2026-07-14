import time
import pytest
from unittest.mock import patch

import zone as zone_mod
import alerts as alert_mod

# ── Zone Validation Tests ──────────────────────────────────────────

def test_validate_zone_empty():
    assert zone_mod.validate_zone([]) is False
    assert zone_mod.validate_zone(None) is False

def test_validate_zone_insufficient_points():
    assert zone_mod.validate_zone([(100, 100), (200, 200)]) is False

def test_validate_zone_invalid_points_types():
    assert zone_mod.validate_zone([(100, 100), (200, 200), ("300", 300)]) is False
    assert zone_mod.validate_zone([(100, 100), (200, 200), (300, 300, 300)]) is False

def test_validate_zone_valid():
    points = [(100, 100), (200, 200), (300, 300)]
    assert zone_mod.validate_zone(points) is True


# ── Severity Computation Tests ─────────────────────────────────────

@pytest.mark.parametrize(
    "event_type, zone_risk, dwell_seconds, confidence, expected_severity",
    [
        ("intrusion", "HIGH", 0, 0.9, "HIGH"),           # Intrusion in high risk is high score
        ("loitering", "LOW", 5.0, 0.6, "LOW"),           # Low risk, low confidence, short dwell is low
        ("ppe_violation", "HIGH", 0.0, 0.8, "MEDIUM"),   # Medium severity mapping
        ("ppe_violation", "HIGH", 60.0, 0.9, "HIGH"),    # High severity due to prolonged dwell
    ]
)
def test_compute_severity(event_type, zone_risk, dwell_seconds, confidence, expected_severity):
    severity = alert_mod.compute_severity(event_type, zone_risk, dwell_seconds, confidence)
    assert severity == expected_severity


# ── Alert Cooldown Tests ───────────────────────────────────────────

def test_should_alert_cooldown_trigger():
    # Reset cooldown table
    alert_mod.alert_cooldown_table.clear()
    
    zone_id = "test_zone"
    event_type = "intrusion"
    track_id = 99
    severity = "HIGH"  # Cooldown is 60 seconds
    
    # First alert should fire
    assert alert_mod.should_alert(zone_id, event_type, track_id, severity) is True
    
    # Immediate subsequent alert should be blocked by cooldown
    assert alert_mod.should_alert(zone_id, event_type, track_id, severity) is False

def test_should_alert_cooldown_expiration():
    alert_mod.alert_cooldown_table.clear()
    
    zone_id = "test_zone"
    event_type = "intrusion"
    track_id = 99
    severity = "HIGH"
    
    # Set initial alert time back by 70 seconds (cooldown is 60s)
    alert_mod.should_alert(zone_id, event_type, track_id, severity)
    alert_mod.alert_cooldown_table[(zone_id, event_type, track_id)] = time.time() - 70
    
    # Should alert again as cooldown expired
    assert alert_mod.should_alert(zone_id, event_type, track_id, severity) is True

def test_prune_cooldowns_clean():
    alert_mod.alert_cooldown_table.clear()
    alert_mod.last_prune_time = 0
    
    now = time.time()
    # Populate alert table with normal and stale items
    # Max cooldown is 900 seconds (LOW)
    alert_mod.alert_cooldown_table[("zone1", "loitering", 1)] = now - 1000  # Stale
    alert_mod.alert_cooldown_table[("zone1", "loitering", 2)] = now - 50    # Active
    
    # Force run prune
    alert_mod.prune_cooldowns()
    
    assert ("zone1", "loitering", 1) not in alert_mod.alert_cooldown_table
    assert ("zone1", "loitering", 2) in alert_mod.alert_cooldown_table
