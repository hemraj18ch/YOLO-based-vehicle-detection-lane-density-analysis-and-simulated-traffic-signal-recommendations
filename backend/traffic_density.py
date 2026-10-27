from pathlib import Path

from lane_assignment import (
    detect_vehicles,
    assign_lanes,
    count_vehicles_by_lane,
)


IMAGE_PATH = Path(__file__).resolve().parent / "test_images" / "traffic.png"

# Prototype capacity for each traffic approach.
# This is configurable and will be refined later.
LANE_CAPACITY = 10


def calculate_density(vehicle_count):
    """
    Convert vehicle count into a percentage of the configured
    lane capacity.
    """

    density = (vehicle_count / LANE_CAPACITY) * 100

    # Prevent density from exceeding 100%
    density = min(density, 100)

    return round(density, 1)


def calculate_lane_densities(lane_counts):
    """
    Calculate traffic density for every assigned lane.
    """

    lane_densities = {}

    for lane_name, vehicle_count in lane_counts.items():

        # Vehicles outside our four approach regions
        # are not included in lane density.
        if lane_name == "Unassigned":
            continue

        lane_densities[lane_name] = {
            "vehicles": vehicle_count,
            "density": calculate_density(vehicle_count),
        }

    return lane_densities


if __name__ == "__main__":

    print("\n===== TRAFFIC DENSITY ANALYSIS =====")

    # 1. Detect vehicles using YOLO
    vehicles = detect_vehicles(IMAGE_PATH)

    print(f"Detected vehicles: {len(vehicles)}")

    # 2. Assign detected vehicles to lane regions
    assigned_vehicles = assign_lanes(vehicles)

    # 3. Count vehicles in every lane
    lane_counts = count_vehicles_by_lane(assigned_vehicles)

    # 4. Calculate traffic density
    lane_densities = calculate_lane_densities(lane_counts)

    print("\n===== LANE DENSITIES =====")

    for lane_name, data in lane_densities.items():

        print(
            f"{lane_name}: "
            f"{data['vehicles']} vehicles | "
            f"Density: {data['density']}%"
        )

    print("\n===== UNASSIGNED VEHICLES =====")

    print(
        f"Unassigned: "
        f"{lane_counts.get('Unassigned', 0)}"
    )
