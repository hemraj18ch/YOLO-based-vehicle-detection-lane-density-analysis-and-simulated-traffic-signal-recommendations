from pathlib import Path

from traffic_density import (
    detect_vehicles,
    assign_lanes,
    count_vehicles_by_lane,
    calculate_lane_densities,
)


IMAGE_PATH = Path(__file__).resolve().parent / "test_images" / "traffic.png"

# Signal timing configuration
MIN_GREEN_TIME = 15
MAX_GREEN_TIME = 60


def calculate_priority(density):
    """
    Convert traffic density into a priority score.

    Higher density = higher priority.
    """

    return density


def calculate_green_time(density):
    """
    Decide green-light duration based on traffic density.
    """

    # Map 0-100% density to 15-60 seconds
    green_time = MIN_GREEN_TIME + (
        density / 100
    ) * (MAX_GREEN_TIME - MIN_GREEN_TIME)

    green_time = round(green_time)

    return max(
        MIN_GREEN_TIME,
        min(green_time, MAX_GREEN_TIME)
    )


def select_priority_lane(lane_densities):
    """
    Select the approach with the highest traffic density.
    """

    if not lane_densities:
        return None

    # A lane with zero assigned vehicles must not receive a signal recommendation.
    if not any(data["vehicles"] > 0 for data in lane_densities.values()):
        return None

    priority_lane = max(
        lane_densities,
        key=lambda lane: (
            lane_densities[lane]["priority"],
            lane_densities[lane]["vehicles"],
        )
    )

    return priority_lane


def analyze_traffic(image_path):
    """
    Complete traffic analysis pipeline.
    """

    # 1. Detect vehicles
    vehicles = detect_vehicles(image_path)

    # 2. Assign vehicles to approaches
    assigned_vehicles = assign_lanes(vehicles)

    # 3. Count vehicles
    lane_counts = count_vehicles_by_lane(
        assigned_vehicles
    )

    # 4. Calculate density
    lane_densities = calculate_lane_densities(
        lane_counts
    )

    # 5. Add priority score and green time
    for lane_name, data in lane_densities.items():

        data["priority"] = calculate_priority(
            data["density"]
        )

        data["green_time"] = calculate_green_time(
            data["density"]
        )

    # 6. Select highest-priority lane
    priority_lane = select_priority_lane(
        lane_densities
    )

    return {
        "detected_vehicles": len(vehicles),
        "lane_counts": lane_counts,
        "lane_densities": lane_densities,
        "priority_lane": priority_lane,
    }


if __name__ == "__main__":

    result = analyze_traffic(IMAGE_PATH)

    print("\n===== SMART TRAFFIC CONTROL =====")

    print(
        f"Total detected vehicles: "
        f"{result['detected_vehicles']}"
    )

    print("\n===== APPROACH ANALYSIS =====")

    for lane_name, data in result[
        "lane_densities"
    ].items():

        print(
            f"{lane_name}: "
            f"{data['vehicles']} vehicles | "
            f"Density: {data['density']}% | "
            f"Priority: {data['priority']} | "
            f"Green time: {data['green_time']} sec"
        )

    print("\n===== SIGNAL DECISION =====")

    if result["priority_lane"]:

        selected = result["priority_lane"]

        print(
            f"GREEN SIGNAL → {selected}"
        )

        print(
            f"Green duration → "
            f"{result['lane_densities'][selected]['green_time']} seconds"
        )

    else:

        print("No traffic approaches available.")
