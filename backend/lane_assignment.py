import cv2
import numpy as np
from pathlib import Path

from lane_config import LANE_COLORS, LANE_REGIONS
from vehicle_detection import detect_vehicles


BASE_DIR = Path(__file__).resolve().parent
IMAGE_PATH = BASE_DIR / "test_images" / "traffic.png"
OUTPUT_PATH = BASE_DIR / "test_images" / "lane_assignment.png"


# ---------------------------------------------------------
# Lane / approach regions
# ---------------------------------------------------------
#
# These coordinates are the same regions defined in
# lane_regions.py.
#
# Each vehicle will be assigned to a lane based on the
# bottom-center point of its bounding box.
#

# Lane names, polygons, and colours come from lane_config.py.


# ---------------------------------------------------------
# Find the bottom-center point of a vehicle
# ---------------------------------------------------------

def get_bottom_center(vehicle):
    """
    Calculate the bottom-center point of a vehicle bounding box.

    This point is more useful for lane assignment because it
    represents where the vehicle is touching/occupying the road.
    """

    box = vehicle["box"]

    x1 = box["x1"]
    y1 = box["y1"]
    x2 = box["x2"]
    y2 = box["y2"]

    bottom_center_x = int((x1 + x2) / 2)
    bottom_center_y = y2

    return bottom_center_x, bottom_center_y


# ---------------------------------------------------------
# Determine which lane contains a point
# ---------------------------------------------------------

def find_lane(point):
    """
    Return the lane containing the given point.

    Returns:
        lane name if the point is inside a lane
        None if the point is outside all lane regions
    """

    x, y = point

    for lane_name, points in LANE_REGIONS.items():

        polygon = np.array(points, dtype=np.int32)

        result = cv2.pointPolygonTest(
            polygon,
            (float(x), float(y)),
            False,
        )

        if result >= 0:
            return lane_name

    return None


# ---------------------------------------------------------
# Assign lanes to detected vehicles
# ---------------------------------------------------------

def assign_lanes(vehicles):
    """
    Assign every detected vehicle to a lane.

    The original vehicle dictionary is preserved and two
    additional fields are added:

        lane
        assignment_point
    """

    assigned_vehicles = []

    for vehicle in vehicles:

        bottom_center = get_bottom_center(vehicle)

        lane = find_lane(bottom_center)

        vehicle_with_lane = vehicle.copy()

        vehicle_with_lane["lane"] = lane
        vehicle_with_lane["assignment_point"] = {
            "x": bottom_center[0],
            "y": bottom_center[1],
        }

        assigned_vehicles.append(vehicle_with_lane)

    return assigned_vehicles


# ---------------------------------------------------------
# Count vehicles in each lane
# ---------------------------------------------------------

def count_vehicles_by_lane(vehicles):
    """
    Count assigned vehicles for every lane.

    Vehicles outside all lane regions are placed under
    'Unassigned'.
    """

    counts = {
        lane_name: 0
        for lane_name in LANE_REGIONS
    }

    counts["Unassigned"] = 0

    for vehicle in vehicles:

        lane = vehicle.get("lane")

        if lane in counts:
            counts[lane] += 1
        else:
            counts["Unassigned"] += 1

    return counts


# ---------------------------------------------------------
# Draw lane regions and vehicle assignments
# ---------------------------------------------------------

def visualize_assignments(image, vehicles):
    """
    Draw lane regions, vehicle boxes, assignment points,
    lane labels, and vehicle counts.
    """

    output = image.copy()

    # Draw lane polygons
    for lane_name, points in LANE_REGIONS.items():

        polygon = np.array(points, dtype=np.int32)

        color = LANE_COLORS[lane_name]

        # Boundary
        cv2.polylines(
            output,
            [polygon],
            isClosed=True,
            color=color,
            thickness=3,
        )

        # Transparent overlay
        overlay = output.copy()

        cv2.fillPoly(
            overlay,
            [polygon],
            color,
        )

        output = cv2.addWeighted(
            overlay,
            0.10,
            output,
            0.90,
            0,
        )

    # Count vehicles
    counts = count_vehicles_by_lane(vehicles)

    # Draw vehicle information
    for vehicle in vehicles:

        box = vehicle["box"]

        x1 = box["x1"]
        y1 = box["y1"]
        x2 = box["x2"]
        y2 = box["y2"]

        lane = vehicle.get("lane")

        assignment_point = vehicle["assignment_point"]

        point_x = assignment_point["x"]
        point_y = assignment_point["y"]

        if lane in LANE_COLORS:
            color = LANE_COLORS[lane]
        else:
            color = (128, 128, 128)

        # Vehicle bounding box
        cv2.rectangle(
            output,
            (x1, y1),
            (x2, y2),
            color,
            2,
        )

        # Bottom-center assignment point
        cv2.circle(
            output,
            (point_x, point_y),
            6,
            color,
            -1,
        )

        # Vehicle label
        vehicle_type = vehicle["type"]
        confidence = vehicle["confidence"]

        label = f"{vehicle_type} {confidence:.2f}"

        cv2.putText(
            output,
            label,
            (x1, max(y1 - 8, 20)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            color,
            2,
        )

        # Lane label
        lane_label = lane if lane else "Unassigned"

        cv2.putText(
            output,
            lane_label,
            (x1, min(y2 + 20, output.shape[0] - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            color,
            1,
        )

    # Draw lane count summary
    y_position = 30

    for lane_name in LANE_REGIONS:

        text = f"{lane_name}: {counts[lane_name]}"

        color = LANE_COLORS[lane_name]

        cv2.putText(
            output,
            text,
            (20, y_position),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            color,
            2,
        )

        y_position += 30

    # Unassigned count
    text = f"Unassigned: {counts['Unassigned']}"

    cv2.putText(
        output,
        text,
        (20, y_position),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (128, 128, 128),
        2,
    )

    return output


# ---------------------------------------------------------
# Main test
# ---------------------------------------------------------

if __name__ == "__main__":

    print("\n===== LANE ASSIGNMENT =====")

    # Run YOLO vehicle detection
    vehicles = detect_vehicles(IMAGE_PATH)

    print(f"Detected vehicles: {len(vehicles)}")

    # Assign every vehicle to a lane
    assigned_vehicles = assign_lanes(vehicles)

    # Count vehicles
    lane_counts = count_vehicles_by_lane(assigned_vehicles)

    print("\n===== LANE VEHICLE COUNTS =====")

    for lane_name, count in lane_counts.items():
        print(f"{lane_name}: {count}")

    # Load image for visualization
    image = cv2.imread(IMAGE_PATH)

    if image is None:
        raise FileNotFoundError(
            f"Could not load image: {IMAGE_PATH}"
        )

    # Draw assignments
    output = visualize_assignments(
        image,
        assigned_vehicles,
    )

    # Save result
    success = cv2.imwrite(
        OUTPUT_PATH,
        output,
    )

    if not success:
        raise RuntimeError(
            f"Could not save output image: {OUTPUT_PATH}"
        )

    print(
        f"\nLane assignment visualization saved to: "
        f"{OUTPUT_PATH}"
    )
