"""Fast tests for four-way approach assignment, calculations, and API compatibility."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
from fastapi import HTTPException

import main
import vehicle_detection
from lane_assignment import assign_lanes, count_vehicles_by_lane, find_lane
from lane_config import (
    APPROACH_NAMES,
    LANE_COLORS,
    NORMALIZED_LANE_REGIONS,
    REFERENCE_IMAGE_SIZE,
    get_lane_regions,
)
from traffic_density import calculate_density
from traffic_priority import (
    MAX_GREEN_TIME,
    MIN_GREEN_TIME,
    analyze_traffic,
    calculate_green_time,
    evaluate_priority,
    select_priority_lane,
)


def make_vehicle(x1, y1, x2, y2, vehicle_type="car", confidence=0.9):
    """Build a synthetic YOLO-style vehicle dict from bounding-box corners."""
    return {
        "type": vehicle_type,
        "confidence": confidence,
        "center": {"x": int((x1 + x2) / 2), "y": int((y1 + y2) / 2)},
        "box": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
    }


def make_vehicle_at_bottom_center(cx, by, half_w=25, height=50):
    """Build a synthetic vehicle whose bottom-center point is exactly (cx, by)."""
    return make_vehicle(cx - half_w, by - height, cx + half_w, by)


class TrafficCalculationTests(unittest.TestCase):
    def test_yolo_model_is_cached_after_the_first_load(self):
        original_model = vehicle_detection._model
        vehicle_detection._model = None

        try:
            with patch.object(vehicle_detection, "YOLO") as yolo_class:
                fake_model = object()
                yolo_class.return_value = fake_model

                self.assertIs(vehicle_detection.get_model(), fake_model)
                self.assertIs(vehicle_detection.get_model(), fake_model)
                yolo_class.assert_called_once_with(str(vehicle_detection.MODEL_PATH))
        finally:
            vehicle_detection._model = original_model

    def test_density_is_a_percentage_with_a_100_percent_cap(self):
        self.assertEqual(calculate_density(0), 0.0)
        self.assertEqual(calculate_density(5), 50.0)
        self.assertEqual(calculate_density(10), 100.0)
        self.assertEqual(calculate_density(12), 100.0)

    def test_green_time_stays_within_the_configured_limits(self):
        self.assertEqual(calculate_green_time(0), MIN_GREEN_TIME)
        self.assertEqual(calculate_green_time(100), MAX_GREEN_TIME)
        self.assertEqual(calculate_green_time(-10), MIN_GREEN_TIME)
        self.assertEqual(calculate_green_time(150), MAX_GREEN_TIME)

    def test_zero_vehicle_lanes_do_not_get_a_priority(self):
        lanes = {
            "North": {"vehicles": 0, "priority": 0.0},
            "South": {"vehicles": 0, "priority": 0.0},
            "East": {"vehicles": 0, "priority": 0.0},
            "West": {"vehicles": 0, "priority": 0.0},
        }

        self.assertIsNone(select_priority_lane(lanes))
        decision = evaluate_priority(lanes)
        self.assertFalse(decision["is_tie"])
        self.assertEqual(decision["tied_lanes"], [])

    def test_equal_density_priority_reports_tie_and_breaks_deterministically(self):
        lanes = {
            "West": {"vehicles": 1, "priority": 10.0},
            "East": {"vehicles": 3, "priority": 30.0},
            "North": {"vehicles": 3, "priority": 30.0},
            "South": {"vehicles": 2, "priority": 20.0},
        }

        decision = evaluate_priority(lanes)
        self.assertTrue(decision["is_tie"])
        self.assertEqual(decision["tied_lanes"], ["North", "East"])
        self.assertEqual(decision["priority_lane"], "North")
        self.assertIn("North", decision["tie_rule"])
        self.assertIn("East", decision["tie_rule"])
        self.assertNotIn("more traffic", decision["tie_rule"].lower())
        self.assertEqual(select_priority_lane(lanes), "North")

    def test_equal_capped_density_prefers_higher_vehicle_count_and_flags_tie(self):
        lanes = {
            "North": {"vehicles": 10, "priority": 100.0},
            "South": {"vehicles": 12, "priority": 100.0},
            "East": {"vehicles": 4, "priority": 40.0},
            "West": {"vehicles": 2, "priority": 20.0},
        }

        decision = evaluate_priority(lanes)
        self.assertTrue(decision["is_tie"])
        self.assertEqual(decision["tied_lanes"], ["North", "South"])
        self.assertEqual(decision["priority_lane"], "South")
        self.assertIn("12", decision["tie_rule"])

    def test_analysis_with_only_an_unassigned_vehicle_has_no_priority(self):
        unassigned_vehicle = make_vehicle(760, 450, 814, 512)

        # Patch the detector so this test never constructs or downloads YOLO.
        with patch("traffic_priority.detect_vehicles", return_value=[unassigned_vehicle]):
            result = analyze_traffic("not-used-in-this-test.png")

        self.assertEqual(result["lane_counts"]["Unassigned"], 1)
        self.assertIsNone(result["priority_lane"])
        self.assertFalse(result["is_tie"])


class FourWayApproachTests(unittest.TestCase):
    def test_approach_names_and_config_keys_are_consistent(self):
        self.assertEqual(APPROACH_NAMES, ("North", "South", "East", "West"))
        self.assertEqual(set(LANE_COLORS), set(APPROACH_NAMES))
        self.assertEqual(set(NORMALIZED_LANE_REGIONS), set(APPROACH_NAMES))

    def test_approach_polygons_do_not_overlap_and_exclude_center(self):
        for width, height in [REFERENCE_IMAGE_SIZE, (1648, 928), (640, 480)]:
            regions = get_lane_regions(width, height)
            polygons = {
                name: np.array(points, dtype=np.int32)
                for name, points in regions.items()
            }

            # Sample a 40x30 grid across the image; no point may lie inside >1 approach.
            for gx in range(41):
                x = int(round(gx * width / 40))
                for gy in range(31):
                    y = int(round(gy * height / 30))
                    matches = [
                        name
                        for name, poly in polygons.items()
                        if cv2.pointPolygonTest(poly, (float(x), float(y)), False) >= 0
                    ]
                    self.assertLessEqual(
                        len(matches),
                        1,
                        f"Overlap at ({x}, {y}) for {width}x{height}: {matches}",
                    )

            # Central intersection must remain unassigned.
            center_point = (int(0.5 * width), int(0.5 * height))
            self.assertIsNone(find_lane(center_point, image_size=(width, height)))

    def test_vehicles_inside_each_approach_and_different_image_dimensions(self):
        # Normalized interior points verified inside each approach polygon.
        normalized_approach_points = {
            "North": (0.72, 0.28),
            "South": (0.25, 0.80),
            "East": (0.85, 0.65),
            "West": (0.10, 0.35),
        }

        for width, height in [REFERENCE_IMAGE_SIZE, (1648, 928), (800, 600)]:
            vehicles = [
                make_vehicle_at_bottom_center(int(nx * width), int(ny * height))
                for nx, ny in normalized_approach_points.values()
            ]
            assigned = assign_lanes(vehicles, image_size=(width, height))

            self.assertEqual(
                [v["lane"] for v in assigned],
                ["North", "South", "East", "West"],
            )
            counts = count_vehicles_by_lane(assigned)
            self.assertEqual(
                counts,
                {"North": 1, "South": 1, "East": 1, "West": 1, "Unassigned": 0},
            )

    def test_central_intersection_and_outside_vehicles_are_unassigned(self):
        width, height = (1648, 928)
        vehicles = [
            make_vehicle_at_bottom_center(int(0.50 * width), int(0.52 * height)),
            make_vehicle_at_bottom_center(int(0.15 * width), int(0.10 * height)),
        ]
        assigned = assign_lanes(vehicles, image_size=(width, height))
        counts = count_vehicles_by_lane(assigned)

        self.assertEqual([v["lane"] for v in assigned], [None, None])
        self.assertEqual(counts["Unassigned"], 2)
        for approach in APPROACH_NAMES:
            self.assertEqual(counts[approach], 0)

    def test_analyze_traffic_scales_polygons_to_uploaded_image_dimensions(self):
        width, height = (1648, 928)
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
            temp_path = Path(temp_file.name)

        try:
            blank = np.zeros((height, width, 3), dtype=np.uint8)
            self.assertTrue(cv2.imwrite(str(temp_path), blank))

            # Point x=1580 is beyond the old 1536px boundary, inside scaled East.
            east_vehicle = make_vehicle_at_bottom_center(1580, 620)
            with patch("traffic_priority.detect_vehicles", return_value=[east_vehicle]):
                result = analyze_traffic(temp_path)

            self.assertEqual(result["lane_counts"]["East"], 1)
            self.assertEqual(result["lane_counts"]["Unassigned"], 0)
            self.assertEqual(result["priority_lane"], "East")
        finally:
            if temp_path.exists():
                temp_path.unlink()


class UploadValidationTests(unittest.TestCase):
    @staticmethod
    def make_valid_image_bytes(width=2, height=2):
        """Create a tiny in-memory PNG for upload validation tests."""
        success, encoded_image = cv2.imencode(
            ".png", np.zeros((height, width, 3), dtype=np.uint8)
        )
        assert success
        return encoded_image.tobytes()

    def test_invalid_image_bytes_are_rejected_with_http_400(self):
        with self.assertRaises(HTTPException) as error:
            main.validate_upload("not-an-image.jpg", b"This text is not image data.")

        self.assertEqual(error.exception.status_code, 400)
        self.assertIn("valid readable image", error.exception.detail)

    def test_oversized_upload_is_rejected_with_http_413(self):
        too_large = b"x" * (main.MAX_FILE_SIZE + 1)

        with self.assertRaises(HTTPException) as error:
            main.validate_upload("large.jpg", too_large)

        self.assertEqual(error.exception.status_code, 413)

    def test_success_response_has_the_fields_used_by_the_dashboard(self):
        analysis_result = {
            "detected_vehicles": 3,
            "lane_counts": {
                "North": 3,
                "South": 0,
                "East": 0,
                "West": 0,
                "Unassigned": 0,
            },
            "lane_densities": {
                "North": {
                    "vehicles": 3,
                    "density": 30.0,
                    "priority": 30.0,
                    "green_time": 28,
                },
            },
            "priority_lane": "North",
            "is_tie": False,
            "tied_lanes": ["North"],
            "tie_rule": None,
        }

        self.assertEqual(main.validate_upload("traffic.png", self.make_valid_image_bytes()), ".png")
        response = main.build_analysis_response(analysis_result)

        self.assertEqual(
            set(response),
            {
                "success",
                "total_vehicles",
                "lane_counts",
                "lanes",
                "priority_lane",
                "green_time",
                "tie_status",
                "message",
            },
        )
        self.assertEqual(response["total_vehicles"], 3)
        self.assertEqual(response["priority_lane"], "North")
        self.assertEqual(response["green_time"], 28)
        self.assertEqual(
            response["tie_status"],
            {"is_tie": False, "tied_lanes": ["North"], "reason": None},
        )

    def test_no_priority_response_has_no_green_duration(self):
        analysis_result = {
            "detected_vehicles": 1,
            "lane_counts": {"Unassigned": 1},
            "lane_densities": {},
            "priority_lane": None,
        }

        response = main.build_analysis_response(analysis_result)

        self.assertIsNone(response["priority_lane"])
        self.assertIsNone(response["green_time"])
        self.assertFalse(response["tie_status"]["is_tie"])

    def test_fastapi_routes_and_analyze_endpoint_compatibility(self):
        route_paths = {route.path for route in main.app.routes}
        self.assertTrue(
            {"/", "/health", "/api/test", "/api/analyze"}.issubset(route_paths)
        )
        self.assertEqual(main.home(), {"message": "Smart Traffic Control System API is running"})
        self.assertEqual(main.health_check(), {"status": "healthy"})
        self.assertTrue(main.test_connection()["success"])

        image_bytes = self.make_valid_image_bytes(width=16, height=16)

        class FakeUploadFile:
            def __init__(self, filename, content):
                self.filename = filename
                self._content = content
                self.closed = False

            async def read(self, size=-1):
                return self._content if size < 0 else self._content[:size]

            async def close(self):
                self.closed = True

        upload = FakeUploadFile("sample.png", image_bytes)
        fake_analysis = {
            "detected_vehicles": 2,
            "lane_counts": {"North": 1, "South": 1, "East": 0, "West": 0, "Unassigned": 0},
            "lane_densities": {
                "North": {"vehicles": 1, "density": 10.0, "priority": 10.0, "green_time": 20},
                "South": {"vehicles": 1, "density": 10.0, "priority": 10.0, "green_time": 20},
                "East": {"vehicles": 0, "density": 0.0, "priority": 0.0, "green_time": 15},
                "West": {"vehicles": 0, "density": 0.0, "priority": 0.0, "green_time": 15},
            },
            "priority_lane": "North",
            "is_tie": True,
            "tied_lanes": ["North", "South"],
            "tie_rule": "Equal density (10.0%) across North, South; deterministic order (North -> South -> East -> West) selected North.",
        }

        coro = main.analyze_uploaded_image(upload)
        with patch("main.analyze_traffic", return_value=fake_analysis):
            try:
                while True:
                    coro.send(None)
            except StopIteration as stop:
                response = stop.value

        self.assertTrue(upload.closed)
        self.assertTrue(response["success"])
        self.assertEqual(
            set(response),
            {
                "success",
                "total_vehicles",
                "lane_counts",
                "lanes",
                "priority_lane",
                "green_time",
                "tie_status",
                "message",
            },
        )
        self.assertEqual(response["priority_lane"], "North")
        self.assertEqual(response["green_time"], 20)
        self.assertTrue(response["tie_status"]["is_tie"])
        self.assertEqual(response["tie_status"]["tied_lanes"], ["North", "South"])


if __name__ == "__main__":
    unittest.main()
