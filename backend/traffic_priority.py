from pathlib import Path

import cv2

from lane_config import APPROACH_NAMES
from traffic_density import (
    assign_lanes,
    calculate_lane_densities,
    count_vehicles_by_lane,
    detect_vehicles,
)


IMAGE_PATH = Path(__file__).resolve().parent / "test_images" / "traffic.png"

# Simulated signal timing configuration (seconds).
# Simulation only: these values do not control real traffic-signal hardware.
MIN_GREEN_TIME = 15
MAX_GREEN_TIME = 60

# Deterministic tie-breaking order when approaches have equal priority and count.
TIE_BREAK_ORDER = APPROACH_NAMES


def get_image_size(image_path):
    """Return (width, height) for a readable image file, or None if unavailable."""
    if image_path is None:
        return None

    image = cv2.imread(str(image_path))
    if image is None:
        return None

    height, width = image.shape[:2]
    return width, height


def calculate_priority(density):
    """Convert traffic density into a priority score.

    Higher density = higher priority.
    """
    return density


def calculate_green_time(density):
    """Decide simulated green-light duration based on traffic density."""
    # Map 0-100% density to 15-60 seconds
    green_time = MIN_GREEN_TIME + (
        density / 100
    ) * (MAX_GREEN_TIME - MIN_GREEN_TIME)

    green_time = round(green_time)

    return max(
        MIN_GREEN_TIME,
        min(green_time, MAX_GREEN_TIME),
    )


def _ordered_lane_names(lane_densities):
    """Order known approaches deterministically, preserving any custom keys after."""
    ordered = [lane for lane in TIE_BREAK_ORDER if lane in lane_densities]
    extras = [lane for lane in lane_densities if lane not in TIE_BREAK_ORDER]
    return ordered + extras


def evaluate_priority(lane_densities):
    """Select the highest-priority approach and report equal-density tie status.

    Tie-breaking strategy (deterministic):
    1. Filter to approaches with at least 1 assigned vehicle.
    2. Select the maximum priority score (derived from density).
    3. If multiple approaches share that maximum priority score, report a tie:
       - Prefer a higher raw vehicle count if one exists (e.g. both capped at 100%).
       - Otherwise select the first approach in deterministic compass order:
         North -> South -> East -> West.
    """
    if not lane_densities:
        return {
            "priority_lane": None,
            "is_tie": False,
            "tied_lanes": [],
            "tie_rule": None,
        }

    ordered_lanes = _ordered_lane_names(lane_densities)
    active_lanes = [
        lane for lane in ordered_lanes if lane_densities[lane]["vehicles"] > 0
    ]

    # An approach with zero assigned vehicles must not receive a signal recommendation.
    if not active_lanes:
        return {
            "priority_lane": None,
            "is_tie": False,
            "tied_lanes": [],
            "tie_rule": None,
        }

    max_priority = max(lane_densities[lane]["priority"] for lane in active_lanes)
    tied_lanes = [
        lane for lane in active_lanes
        if lane_densities[lane]["priority"] == max_priority
    ]

    if len(tied_lanes) == 1:
        return {
            "priority_lane": tied_lanes[0],
            "is_tie": False,
            "tied_lanes": tied_lanes,
            "tie_rule": None,
        }

    max_vehicles = max(lane_densities[lane]["vehicles"] for lane in tied_lanes)
    top_by_vehicles = [
        lane for lane in tied_lanes
        if lane_densities[lane]["vehicles"] == max_vehicles
    ]
    selected_lane = top_by_vehicles[0]

    if len(top_by_vehicles) == 1:
        tie_rule = (
            f"Equal density ({max_priority}%) across {', '.join(tied_lanes)}; "
            f"{selected_lane} selected by higher vehicle count ({max_vehicles})."
        )
    else:
        tie_rule = (
            f"Equal density ({max_priority}%) across {', '.join(tied_lanes)}; "
            f"deterministic order ({' -> '.join(TIE_BREAK_ORDER)}) selected {selected_lane}."
        )

    return {
        "priority_lane": selected_lane,
        "is_tie": True,
        "tied_lanes": tied_lanes,
        "tie_rule": tie_rule,
    }


def select_priority_lane(lane_densities):
    """Select the approach with the highest traffic density."""
    return evaluate_priority(lane_densities)["priority_lane"]


def analyze_traffic(image_path):
    """Complete four-way simulated traffic analysis pipeline."""
    image_size = get_image_size(image_path)

    # 1. Detect vehicles
    vehicles = detect_vehicles(image_path)

    # 2. Assign vehicles to four-way approaches using image dimensions when available
    assigned_vehicles = assign_lanes(vehicles, image_size=image_size)

    # 3. Count vehicles
    lane_counts = count_vehicles_by_lane(assigned_vehicles)

    # 4. Calculate density
    lane_densities = calculate_lane_densities(lane_counts)

    # 5. Add priority score and simulated green time
    for lane_name, data in lane_densities.items():
        data["priority"] = calculate_priority(data["density"])
        data["green_time"] = calculate_green_time(data["density"])

    # 6. Select highest-priority approach and capture tie status
    priority_decision = evaluate_priority(lane_densities)

    return {
        "detected_vehicles": len(vehicles),
        "lane_counts": lane_counts,
        "lane_densities": lane_densities,
        "priority_lane": priority_decision["priority_lane"],
        "is_tie": priority_decision["is_tie"],
        "tied_lanes": priority_decision["tied_lanes"],
        "tie_rule": priority_decision["tie_rule"],
    }


if __name__ == "__main__":
    result = analyze_traffic(IMAGE_PATH)

    print("\n===== SMART TRAFFIC CONTROL (SIMULATION ONLY) =====")
    print(f"Total detected vehicles: {result['detected_vehicles']}")

    print("\n===== FOUR-WAY APPROACH ANALYSIS =====")
    for lane_name, data in result["lane_densities"].items():
        print(
            f"{lane_name}: "
            f"{data['vehicles']} vehicles | "
            f"Simulated Density: {data['density']}% | "
            f"Priority: {data['priority']} | "
            f"Simulated Green time: {data['green_time']} sec"
        )

    print(f"Unassigned: {result['lane_counts'].get('Unassigned', 0)}")

    print("\n===== SIMULATED SIGNAL DECISION =====")
    if result["priority_lane"]:
        selected = result["priority_lane"]
        print(f"SIMULATED GREEN SIGNAL -> {selected}")
        print(
            f"Simulated green duration -> "
            f"{result['lane_densities'][selected]['green_time']} seconds"
        )
        if result["is_tie"]:
            print(f"Tie status -> {result['tie_rule']}")
    else:
        print("No traffic approaches available.")
