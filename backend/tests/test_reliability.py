"""Fast tests for calculations and validation that do not load YOLO."""

import unittest
from unittest.mock import patch

import cv2
import numpy as np
from fastapi import HTTPException

import main
import vehicle_detection
from traffic_density import calculate_density
from traffic_priority import (
    MAX_GREEN_TIME,
    MIN_GREEN_TIME,
    analyze_traffic,
    calculate_green_time,
    select_priority_lane,
)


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
            "Lane 1": {"vehicles": 0, "priority": 0},
            "Lane 2": {"vehicles": 0, "priority": 0},
        }

        self.assertIsNone(select_priority_lane(lanes))

    def test_analysis_with_only_an_unassigned_vehicle_has_no_priority(self):
        unassigned_vehicle = {
            "type": "car",
            "confidence": 0.9,
            "center": {"x": 787, "y": 500},
            "box": {"x1": 760, "y1": 450, "x2": 814, "y2": 512},
        }

        # Patch the detector so this test never constructs or downloads YOLO.
        with patch("traffic_priority.detect_vehicles", return_value=[unassigned_vehicle]):
            result = analyze_traffic("not-used-in-this-test.png")

        self.assertEqual(result["lane_counts"]["Unassigned"], 1)
        self.assertIsNone(result["priority_lane"])


class UploadValidationTests(unittest.TestCase):
    @staticmethod
    def make_valid_image_bytes():
        """Create a tiny in-memory PNG for upload validation tests."""
        success, encoded_image = cv2.imencode(
            ".png", np.zeros((2, 2, 3), dtype=np.uint8)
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
                "Lane 1 - Left": 3,
                "Lane 2 - Bottom Left": 0,
                "Lane 3 - Bottom Right": 0,
                "Lane 4 - Right/Top": 0,
                "Unassigned": 0,
            },
            "lane_densities": {
                "Lane 1 - Left": {
                    "vehicles": 3, "density": 30.0,
                    "priority": 30.0, "green_time": 28,
                },
            },
            "priority_lane": "Lane 1 - Left",
        }

        self.assertEqual(main.validate_upload("traffic.png", self.make_valid_image_bytes()), ".png")
        response = main.build_analysis_response(analysis_result)

        self.assertEqual(
            set(response),
            {
                "success", "total_vehicles", "lane_counts", "lanes",
                "priority_lane", "green_time", "message",
            },
        )
        self.assertEqual(response["total_vehicles"], 3)
        self.assertEqual(response["priority_lane"], "Lane 1 - Left")
        self.assertEqual(response["green_time"], 28)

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


if __name__ == "__main__":
    unittest.main()
