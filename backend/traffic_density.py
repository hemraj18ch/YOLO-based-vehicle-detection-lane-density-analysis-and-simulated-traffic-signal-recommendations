from pathlib import Path

import cv2

from lane_assignment import (
    assign_lanes,
    count_vehicles_by_lane,
    detect_vehicles,
)


IMAGE_PATH = Path(__file__).resolve().parent / "test_images" / "traffic.png"

# Configured prototype capacity assumption per approach (in vehicles).
# Percentages calculated from this constant represent relative capacity
# utilization for simulation, not real-world measured traffic density.
LANE_CAPACITY = 10


def calculate_density(vehicle_count):
    """Convert vehicle count into a percentage of the assumed approach capacity.

    Note: This is a simulated capacity percentage capped at 100%, not a
    real-world physical traffic-density measurement.
    """
    density = (vehicle_count / LANE_CAPACITY) * 100

    # Prevent density from exceeding 100%
    density = min(density, 100)

    return round(density, 1)


def calculate_lane_densities(lane_counts):
    """Calculate simulated density separately for North, South, East, and West."""
    lane_densities = {}

    for lane_name, vehicle_count in lane_counts.items():
        # Vehicles outside the four approach regions (e.g. central intersection)
        # are excluded from approach density calculations.
        if lane_name == "Unassigned":
            continue

        lane_densities[lane_name] = {
            "vehicles": vehicle_count,
            "density": calculate_density(vehicle_count),
        }

    return lane_densities


if __name__ == "__main__":
    print("\n===== TRAFFIC DENSITY ANALYSIS =====")

    image = cv2.imread(str(IMAGE_PATH))
    image_size = (image.shape[1], image.shape[0]) if image is not None else None

    # 1. Detect vehicles using YOLO
    vehicles = detect_vehicles(IMAGE_PATH)
    print(f"Detected vehicles: {len(vehicles)}")

    # 2. Assign detected vehicles to four-way approach regions
    assigned_vehicles = assign_lanes(vehicles, image_size=image_size)

    # 3. Count vehicles in every approach
    lane_counts = count_vehicles_by_lane(assigned_vehicles)

    # 4. Calculate simulated traffic density per approach
    lane_densities = calculate_lane_densities(lane_counts)

    print("\n===== APPROACH DENSITIES (ASSUMED CAPACITY = 10 VEHICLES) =====")
    for lane_name, data in lane_densities.items():
        print(
            f"{lane_name}: "
            f"{data['vehicles']} vehicles | "
            f"Simulated Density: {data['density']}%"
        )

    print("\n===== UNASSIGNED VEHICLES =====")
    print(f"Unassigned: {lane_counts.get('Unassigned', 0)}")
