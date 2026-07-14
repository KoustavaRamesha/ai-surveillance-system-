import os
import json
import cv2
import numpy as np

def validate_zone(points):
    """Validates that points form a valid polygon (min 3 points)."""
    if not isinstance(points, list) or len(points) < 3:
        return False
    for pt in points:
        if not (isinstance(pt, (list, tuple)) and len(pt) == 2):
            return False
        if not (isinstance(pt[0], (int, float)) and isinstance(pt[1], (int, float))):
            return False
    return True

def load_zone(zone_file_path="zone.json"):
    """Attempts to load a valid zone from a json file."""
    if os.path.exists(zone_file_path):
        try:
            with open(zone_file_path, "r") as f:
                raw_points = json.load(f)
            if validate_zone(raw_points):
                return [tuple(p) for p in raw_points]
        except Exception as e:
            print(f"Warning: Failed to load zone file ({e}).")
    return None

def interactive_draw_zone(first_frame, zone_file_path="zone.json"):
    """Opens a window to interactively draw the zone."""
    zone_points = []
    drawing_done = False

    def draw_callback(event, x, y, flags, param):
        nonlocal drawing_done
        if event == cv2.EVENT_LBUTTONDOWN and not drawing_done:
            zone_points.append((x, y))

    print("\n=== Restricted Zone Setup ===")
    print("Click to draw your restricted zone on the video frame.")
    print("Click at least 3 points to form a polygon.")
    print("Press ENTER to confirm the zone and start detection.")
    print("Press R to reset and redraw.")

    window_name = "Draw Zone"
    cv2.namedWindow(window_name)
    cv2.setMouseCallback(window_name, draw_callback)

    while True:
        display = first_frame.copy()

        for i, pt in enumerate(zone_points):
            cv2.circle(display, pt, 5, (0, 0, 255), -1)
            if i > 0:
                cv2.line(display, zone_points[i-1], pt, (0, 0, 255), 2)

        if len(zone_points) > 2:
            cv2.line(display, zone_points[-1], zone_points[0], (0, 0, 255), 2)

        cv2.putText(display, f"Points: {len(zone_points)} | ENTER=confirm R=reset",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

        cv2.imshow(window_name, display)
        key = cv2.waitKey(1) & 0xFF

        if key == 13 and len(zone_points) >= 3:
            try:
                with open(zone_file_path, "w") as f:
                    json.dump(zone_points, f)
                print(f"Zone saved to {zone_file_path} with {len(zone_points)} points.")
            except Exception as e:
                print(f"Error saving zone file: {e}")
            break
        elif key == 13 and len(zone_points) < 3:
            print(f"Not enough points. Need at least 3, you have {len(zone_points)}.")
            cv2.putText(display, "Need at least 3 points!", (10, 70), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            cv2.imshow(window_name, display)
            cv2.waitKey(1200)
        elif key == ord('r'):
            zone_points = []

    cv2.destroyAllWindows()
    return zone_points
