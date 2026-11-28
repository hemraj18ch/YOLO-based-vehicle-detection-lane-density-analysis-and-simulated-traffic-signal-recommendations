from pathlib import Path

import cv2
import numpy as np

from lane_config import (
    APPROACH_NAMES,
    LANE_COLORS,
    LANE_REGIONS,
    get_lane_regions,
)
from vehicle_detection import detect_vehicles


BASE_DIR = Path(__file__).resolve().parent
IMAGE_PATH = BASE_DIR / "test_images" / "traffic.png"
OUTPUT_PATH = BASE_DIR / "test_images" / "lane_assignment.png"


def get_bottom_center(vehicle):
    """Calculate the bottom-center point of a vehicle bounding box.

    This point represents where the vehicle contacts the road surface.
    """
    box = vehicle["box"]
    x1 = box["x1"]
    x2 = box["x2"]
    y2 = box["y2"]

    bottom_center_x = int((x1 + x2) / 2)
    bottom_center_y = int(y2)

    return bottom_center_x, bottom_center_y


def resolve_lane_regions(image_size=None, lane_regions=None):
    """Return pixel-space approach polygons for the given image dimensions."""
    if lane_regions is not None:
        return lane_regions

    if image_size is not None:
        width, height = image_size
        return get_lane_regions(width, height)

    return LANE_REGIONS


def find_lane(point, image_size=None, lane_regions=None):
    """Return the approach containing the given point, or None if outside all approaches."""
    x, y = point
    regions = resolve_lane_regions(image_size=image_size, lane_regions=lane_regions)

    for lane_name, points in regions.items():
        polygon = np.array(points, dtype=np.int32)
        result = cv2.pointPolygonTest(polygon, (float(x), float(y)), False)
        if result >= 0:
            return lane_name

    return None


def assign_lanes(vehicles, image_size=None, lane_regions=None):
    """Assign each detected vehicle to at most one approach.

    The original vehicle dictionary is preserved and two additional fields
    are added: ``lane`` and ``assignment_point``.
    """
    regions = resolve_lane_regions(image_size=image_size, lane_regions=lane_regions)
    assigned_vehicles = []

    for vehicle in vehicles:
        bottom_center = get_bottom_center(vehicle)
        lane = find_lane(bottom_center, lane_regions=regions)

        vehicle_with_lane = vehicle.copy()
        vehicle_with_lane["lane"] = lane
        vehicle_with_lane["assignment_point"] = {
            "x": bottom_center[0],
            "y": bottom_center[1],
        }
        assigned_vehicles.append(vehicle_with_lane)

    return assigned_vehicles


def count_vehicles_by_lane(vehicles, lane_names=None):
    """Count assigned vehicles per approach and track unassigned vehicles."""
    names = lane_names if lane_names is not None else APPROACH_NAMES
    counts = {lane_name: 0 for lane_name in names}
    counts["Unassigned"] = 0

    for vehicle in vehicles:
        lane = vehicle.get("lane")
        if lane in counts and lane != "Unassigned":
            counts[lane] += 1
        else:
            counts["Unassigned"] += 1

    return counts


def _polygon_label_position(points, image_width, image_height):
    """Compute a readable interior anchor for an approach polygon label."""
    polygon = np.array(points, dtype=np.int32)
    moments = cv2.moments(polygon)
    if moments["m00"] != 0:
        cx = int(moments["m10"] / moments["m00"])
        cy = int(moments["m01"] / moments["m00"])
    else:
        cx = int(polygon[:, 0].mean())
        cy = int(polygon[:, 1].mean())

    cx = max(20, min(cx - 35, image_width - 120))
    cy = max(35, min(cy, image_height - 20))
    return cx, cy


def visualize_assignments(image, vehicles, lane_regions=None):
    """Draw four-way approach polygons, labels, boxes, and assignment points."""
    output = image.copy()
    height, width = output.shape[:2]
    regions = resolve_lane_regions(
        image_size=(width, height),
        lane_regions=lane_regions,
    )

    # Draw approach polygons and directional labels
    for lane_name, points in regions.items():
        polygon = np.array(points, dtype=np.int32)
        color = LANE_COLORS.get(lane_name, (255, 255, 255))

        cv2.polylines(
            output,
            [polygon],
            isClosed=True,
            color=color,
            thickness=3,
        )

        overlay = output.copy()
        cv2.fillPoly(overlay, [polygon], color)
        output = cv2.addWeighted(overlay, 0.12, output, 0.88, 0)

        label_x, label_y = _polygon_label_position(points, width, height)
        cv2.putText(
            output,
            lane_name,
            (label_x, label_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (0, 0, 0),
            4,
        )
        cv2.putText(
            output,
            lane_name,
            (label_x, label_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            color,
            2,
        )

    counts = count_vehicles_by_lane(vehicles, lane_names=regions.keys())

    # Draw detected vehicles and assignment points
    for vehicle in vehicles:
        box = vehicle["box"]
        x1, y1, x2, y2 = box["x1"], box["y1"], box["x2"], box["y2"]
        lane = vehicle.get("lane")
        assignment_point = vehicle["assignment_point"]
        point_x = assignment_point["x"]
        point_y = assignment_point["y"]

        color = LANE_COLORS.get(lane, (180, 180, 180))

        cv2.rectangle(output, (x1, y1), (x2, y2), color, 2)
        cv2.circle(output, (point_x, point_y), 6, color, -1)
        cv2.circle(output, (point_x, point_y), 6, (255, 255, 255), 1)

        label = f"{vehicle['type']} {vehicle['confidence']:.2f}"
        cv2.putText(
            output,
            label,
            (x1, max(y1 - 8, 20)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 0, 0),
            3,
        )
        cv2.putText(
            output,
            label,
            (x1, max(y1 - 8, 20)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            color,
            2,
        )

        lane_label = lane if lane else "Unassigned"
        cv2.putText(
            output,
            lane_label,
            (x1, min(y2 + 18, height - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (0, 0, 0),
            3,
        )
        cv2.putText(
            output,
            lane_label,
            (x1, min(y2 + 18, height - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            color,
            1,
        )

    # Draw legible summary panel in the top-left corner
    panel_overlay = output.copy()
    cv2.rectangle(panel_overlay, (10, 10), (245, 175), (20, 24, 30), -1)
    output = cv2.addWeighted(panel_overlay, 0.7, output, 0.3, 0)

    y_position = 36
    for lane_name in regions:
        text = f"{lane_name}: {counts[lane_name]}"
        color = LANE_COLORS.get(lane_name, (255, 255, 255))
        cv2.putText(
            output,
            text,
            (22, y_position),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            color,
            2,
        )
        y_position += 30

    cv2.putText(
        output,
        f"Unassigned: {counts['Unassigned']}",
        (22, y_position),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (220, 220, 220),
        2,
    )

    return output


if __name__ == "__main__":
    print("\n===== FOUR-WAY APPROACH ASSIGNMENT =====")
    image = cv2.imread(str(IMAGE_PATH))
    if image is None:
        raise FileNotFoundError(f"Could not load image: {IMAGE_PATH}")

    height, width = image.shape[:2]
    vehicles = detect_vehicles(IMAGE_PATH)
    print(f"Detected vehicles: {len(vehicles)}")

    assigned_vehicles = assign_lanes(vehicles, image_size=(width, height))
    lane_counts = count_vehicles_by_lane(assigned_vehicles)

    print("\n===== APPROACH VEHICLE COUNTS =====")
    for lane_name, count in lane_counts.items():
        print(f"{lane_name}: {count}")

    output = visualize_assignments(image, assigned_vehicles)
    if not cv2.imwrite(str(OUTPUT_PATH), output):
        raise RuntimeError(f"Could not save output image: {OUTPUT_PATH}")

    print(f"\nLane assignment visualization saved to: {OUTPUT_PATH}")
