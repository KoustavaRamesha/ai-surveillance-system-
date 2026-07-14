import os
import cv2
import time
import numpy as np
from ultralytics import YOLO

import config
import zone as zone_mod
import db as db_mod
import alerts as alert_mod

def find_nearest_dweller(cx, cy, new_tid, dwellers, radius):
    """Finds the nearest person track ID within a matching radius."""
    best_id, best_dist = None, radius
    for tid, data in dwellers.items():
        if tid == new_tid:
            continue
        dist = np.sqrt((cx - data["last_cx"])**2 + (cy - data["last_cy"])**2)
        if dist < best_dist:
            best_dist = dist
            best_id = tid
    return best_id

def process_frame(frame, model, zone_polygon, db_writer, state):
    """Processes a single frame: performs tracking, checks zone occupancy, and fires alerts."""
    current_time = time.time()
    
    # Track detections
    results = model.track(frame, tracker="bytetrack_custom.yaml", persist=True, verbose=False)[0]
    active_ids_in_zone = set()

    if results.boxes.id is not None:
        model_classes = model.names
        for box, track_id in zip(results.boxes, results.boxes.id):
            cls = int(box.cls[0])
            conf = float(box.conf[0])
            label = model_classes[cls]
            tid = int(track_id)
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            cx = (x1 + x2) // 2
            cy = (y1 + y2) // 2
            bbox_color = (0, 255, 0)

            # Determine zone containment
            is_in_zone = cv2.pointPolygonTest(zone_polygon, (cx, cy), False) >= 0

            # ── Optional PPE violation check (if model supports it) ──
            ppe_flag = False
            if label in state["no_ppe_classes"] and conf > 0.5:
                ppe_flag = True
                if tid not in state["ppe_violations"]:
                    state["ppe_violations"][tid] = {
                        "violation": label,
                        "first_seen": current_time
                    }
                ppe_dwell = current_time - state["ppe_violations"][tid]["first_seen"]
                severity = alert_mod.compute_severity("ppe_violation", "HIGH", ppe_dwell, conf)
                alert_mod.fire_alert("ppe_violation", tid, severity, db_writer, ppe_dwell, extra=label)
                
                # Draw PPE alert label
                bbox_color = alert_mod.ALERT_COOLDOWNS.get(severity, 300) # placeholder logic for labels
                color_map = {"HIGH": (0, 0, 255), "MEDIUM": (0, 140, 255), "LOW": (0, 200, 0)}
                bbox_color = color_map.get(severity, (255, 255, 255))
                cv2.putText(frame, f"ID:{tid} PPE:{label} [{severity}]", (x1, y1 - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, bbox_color, 2)
                cv2.rectangle(frame, (x1, y1), (x2, y2), bbox_color, 2)

            # ── Person zone / loitering check ──
            if label == "person" and conf > 0.5:
                if is_in_zone:
                    active_ids_in_zone.add(tid)

                    if tid not in state["zone_dwellers"]:
                        inherited_id = find_nearest_dweller(
                            cx, cy, tid, state["zone_dwellers"], state["position_match_radius"]
                        )
                        if inherited_id is not None:
                            state["zone_dwellers"][tid] = state["zone_dwellers"].pop(inherited_id)
                            print(f"Track ID={tid} inherited dwell from ID={inherited_id}")
                        else:
                            state["zone_dwellers"][tid] = {
                                "entry_time": current_time,
                                "last_cx": cx,
                                "last_cy": cy
                            }
                            intrusion_sev = alert_mod.compute_severity("intrusion", "HIGH", 0, conf)
                            alert_mod.fire_alert("intrusion", tid, intrusion_sev, db_writer, extra="entered zone")

                    state["zone_dwellers"][tid]["last_cx"] = cx
                    state["zone_dwellers"][tid]["last_cy"] = cy

                    dwell = current_time - state["zone_dwellers"][tid]["entry_time"]
                    event_type = "loitering" if dwell >= state["loiter_threshold_seconds"] else "intrusion"
                    severity = alert_mod.compute_severity(event_type, "HIGH", dwell, conf)

                    if dwell >= state["loiter_threshold_seconds"]:
                        alert_mod.fire_alert(event_type, tid, severity, db_writer, dwell)

                    label_text = f"ID:{tid} {event_type.upper()} {dwell:.1f}s [{severity}]"
                    color_map = {"HIGH": (0, 0, 255), "MEDIUM": (0, 140, 255), "LOW": (0, 200, 0)}
                    bbox_color = color_map.get(severity, (255, 255, 255))
                    cv2.putText(frame, label_text, (x1, y1 - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, bbox_color, 2)
                else:
                    if tid in state["zone_dwellers"]:
                        del state["zone_dwellers"][tid]
                        print(f"Track ID={tid} left the zone")
                    if tid in state["ppe_violations"]:
                        del state["ppe_violations"][tid]

                    cv2.putText(frame, f"ID:{tid}", (x1, y1 - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

                if not ppe_flag:
                    if is_in_zone:
                        dwell = current_time - state["zone_dwellers"][tid]["entry_time"] if tid in state["zone_dwellers"] else 0
                        bbox_color = (0, 0, 255) if dwell >= state["loiter_threshold_seconds"] else (0, 165, 255)
                    else:
                        bbox_color = (0, 255, 0)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), bbox_color, 2)
                cv2.circle(frame, (cx, cy), 4, bbox_color, -1)

    # Clean up stale IDs
    for tid in list(state["zone_dwellers"].keys()):
        if tid not in active_ids_in_zone:
            del state["zone_dwellers"][tid]
            
    return active_ids_in_zone

def main():
    # Load YOLO model safely
    print(f"Loading YOLO model config path: {config.VIDEO_SOURCE}")
    model_name = "yolov8s.pt"
    if not os.path.exists(model_name):
        print(f"Warning: Local model file {model_name} not found. YOLO will download it.")
    model = YOLO(model_name)
    
    # Initialize background DB writer
    db_writer = db_mod.DatabaseWriter()
    db_writer.start()

    # Open video capture source
    cap = cv2.VideoCapture(config.VIDEO_SOURCE)
    ret, first_frame = cap.read()
    if not ret:
        print(f"Error: Could not read video source '{config.VIDEO_SOURCE}'")
        db_writer.stop()
        exit(1)

    # Load zone file or start setup UI
    zone_points = zone_mod.load_zone()
    if zone_points is None:
        zone_points = zone_mod.interactive_draw_zone(first_frame)
        if not zone_points:
            print("Error: No zone drawn. Exiting.")
            cap.release()
            db_writer.stop()
            exit(1)
            
    zone_polygon = np.array(zone_points, dtype=np.int32)

    # Setup pipeline state configuration
    model_classes = list(model.names.values())
    no_ppe_classes = ["no-helmet", "no-vest", "no-hardhat"]
    supported_ppe_classes = [c for c in no_ppe_classes if c in model_classes]
    
    if not supported_ppe_classes:
        print("[Surveillance] PPE compliance features disabled (model classes lack no-helmet/no-vest).")
    else:
        print(f"[Surveillance] PPE compliance active for: {supported_ppe_classes}")

    state = {
        "zone_dwellers": {},
        "ppe_violations": {},
        "no_ppe_classes": supported_ppe_classes,
        "loiter_threshold_seconds": 2,
        "position_match_radius": 40
    }

    frame_count = 0
    print("\nStarting video surveillance feed. Press 'q' to quit.")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            frame_count += 1
            if frame_count % 3 != 0:
                continue

            # Draw zone boundaries
            cv2.polylines(frame, [zone_polygon], isClosed=True, color=(0, 0, 255), thickness=2)
            cv2.putText(frame, "RESTRICTED ZONE [HIGH]", (zone_points[0][0], zone_points[0][1] - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            # Process frame logic
            active_ids = process_frame(frame, model, zone_polygon, db_writer, state)

            # Draw HUD
            cv2.putText(frame, f"Zone Occupants: {len(active_ids)}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 0), 2)

            cv2.imshow("Surveillance Feed", frame)

            key = cv2.waitKey(25) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('r'):
                if os.path.exists("zone.json"):
                    os.remove("zone.json")
                print("Saved zone cleared. Restart to redraw.")
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
        db_writer.stop()
        print("Pipeline stopped.")

if __name__ == "__main__":
    main()
