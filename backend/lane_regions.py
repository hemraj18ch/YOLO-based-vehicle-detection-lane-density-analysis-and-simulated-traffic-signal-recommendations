"""Create a lane-region image when this file is run directly.

Import lane_config from other modules instead of importing this script.
"""

import cv2
import numpy as np
from pathlib import Path

from lane_config import LANE_COLORS, LANE_REGIONS


BASE_DIR = Path(__file__).resolve().parent
IMAGE_PATH = BASE_DIR / "test_images" / "traffic.png"
OUTPUT_PATH = BASE_DIR / "test_images" / "lane_regions.png"


def draw_lane_regions(image):
    """Return a copy of an image with the configured lane polygons drawn."""
    output = image.copy()

    for lane_name, points in LANE_REGIONS.items():
        polygon = np.array(points, dtype=np.int32)
        color = LANE_COLORS[lane_name]

        cv2.polylines(output, [polygon], True, color, 4)

        overlay = output.copy()
        cv2.fillPoly(overlay, [polygon], color)
        output = cv2.addWeighted(overlay, 0.15, output, 0.85, 0)

        label_x = points[0][0] + 20
        label_y = points[0][1] + 40
        cv2.putText(
            output,
            lane_name,
            (label_x, label_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            color,
            2,
        )

    return output


def main():
    """Generate the saved lane-region visualization for the test image."""
    image = cv2.imread(IMAGE_PATH)

    if image is None:
        raise FileNotFoundError(f"Could not load image: {IMAGE_PATH}")

    height, width = image.shape[:2]
    print(f"Image size: {width} x {height}")

    if not cv2.imwrite(OUTPUT_PATH, draw_lane_regions(image)):
        raise RuntimeError(f"Could not save image to: {OUTPUT_PATH}")

    print(f"Lane region visualization saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
