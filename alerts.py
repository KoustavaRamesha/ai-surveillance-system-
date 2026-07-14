import time
import threading
from datetime import datetime
from twilio.rest import Client
import config

ALERT_COOLDOWNS = {"HIGH": 60, "MEDIUM": 300, "LOW": 900}
alert_cooldown_table = {}
last_prune_time = 0
prune_interval = 60  # seconds between prunes

# Initialize Twilio Client
twilio_client = None
if config.TWILIO_SID and config.TWILIO_TOKEN:
    try:
        twilio_client = Client(config.TWILIO_SID, config.TWILIO_TOKEN)
        print("Twilio SMS Client initialized.")
    except Exception as e:
        print(f"Warning: Twilio client failed to initialize: {e}")
else:
    print("Twilio credentials missing in env. SMS alerts will be disabled.")

def compute_severity(event_type, zone_risk, dwell_seconds, confidence):
    """Computes event severity based on type, zone risk, dwell duration, and model confidence."""
    base = {"CRITICAL": 3, "HIGH": 2, "MEDIUM": 1, "LOW": 0.5}.get(zone_risk, 1)
    modifier = {
        "ppe_violation": 1.5,
        "loitering": 1.2,
        "intrusion": 2.0,
        "crowd_anomaly": 1.2,
    }.get(event_type, 1.0)
    dwell_weight = min(dwell_seconds / 30.0, 4.0)
    score = base * modifier * confidence * (1 + 1.5 * dwell_weight)
    
    if score >= 3.0:
        return "HIGH"
    elif score >= 2.0:
        return "MEDIUM"
    else:
        return "LOW"

def prune_cooldowns():
    """Prunes expired entries from alert_cooldown_table to prevent memory leaks."""
    global last_prune_time
    now = time.time()
    if now - last_prune_time < prune_interval:
        return
    
    max_cooldown = max(ALERT_COOLDOWNS.values())
    stale_keys = [
        k for k, timestamp in alert_cooldown_table.items()
        if now - timestamp > max_cooldown
    ]
    for k in stale_keys:
        del alert_cooldown_table[k]
        
    last_prune_time = now

def should_alert(zone_id, event_type, track_id, severity):
    """Checks if an alert should be fired based on the severity's cooldown setting."""
    prune_cooldowns()
    key = (zone_id, event_type, track_id)
    now = time.time()
    cooldown = ALERT_COOLDOWNS.get(severity, 300)
    
    if key in alert_cooldown_table:
        if now - alert_cooldown_table[key] < cooldown:
            return False
            
    alert_cooldown_table[key] = now
    return True

def send_sms_async(body_msg):
    """Sends SMS alerts inside a background thread."""
    if not twilio_client or not config.TWILIO_FROM or not config.TWILIO_TO:
        return
    try:
        twilio_client.messages.create(
            body=body_msg,
            from_=config.TWILIO_FROM,
            to=config.TWILIO_TO
        )
        print("[SMS] Alert delivered successfully.")
    except Exception as e:
        print(f"[SMS ERROR] Failed to send alert: {e}")

def fire_alert(event_type, track_id, severity, db_writer, dwell=0.0, extra=""):
    """Fires alert: prints, runs async SMS, and pushes to background DB queue."""
    zone_id = "zone_01"
    if should_alert(zone_id, event_type, track_id, severity):
        msg = (f"[ALERT] [{severity}] {event_type.upper()} | "
               f"Track ID={track_id} | Dwell={dwell:.1f}s"
               + (f" | {extra}" if extra else ""))
        print(msg)

        if db_writer and db_writer.db_enabled:
            incident = {
                "timestamp": datetime.now(),  # DB writer processes it async
                "event_type": event_type,
                "track_id": track_id,
                "severity": severity,
                "dwell_seconds": round(dwell, 2),
                "zone_id": zone_id,
                "zone_risk": "HIGH",
                "extra": extra
            }
            db_writer.enqueue_incident(incident)

        if severity == "HIGH" and twilio_client:
            threading.Thread(target=send_sms_async, args=(msg,), daemon=True).start()
