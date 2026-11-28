"""Create a lane-region image when this file is run directly.

Import lane_config from other modules instead of importing this script.
"""

from pathlib import Path

import cv2
import numpy as np

from lane_config import LANE_COLORS, get_lane_regions


BASE_DIR = Path(__file__).resolve().parent
IMAGE_PATH = BASE_DIR / "test_images" / "traffic.png"
OUTPUT_PATH = BASE_DIR / "test_images" / "lane_regions.png"


def _polygon_label_anchor(points, image_width, image_height):
    """Return a readable (x, y) anchor near the polygon centroid."""
    polygon = np.array(points, dtype=np.int32)
    moments = cv2.moments(polygon)
    if moments["m00"] != 0:
        cx = int(moments["m10"] / moments["m00"])
        cy = int(moments["m01"] / moments["m00"])
    else:
        cx = int(polygon[:, 0].mean())
        cy = int(polygon[:, 1].mean())

    cx = max(20, min(cx - 35, image_width - 120))
    cy = max(30, min(cy, image_height - 20))
    return cx, cy


def draw_lane_regions(image, lane_regions=None):
    """Return a copy of an image with the configured four-way approach polygons drawn."""
    output = image.copy()
    height, width = output.shape[:2]
    regions = lane_regions or get_lane_regions(width, height)

    for lane_name, points in regions.items():
        polygon = np.array(points, dtype=np.int32)
        color = LANE_COLORS.get(lane_name, (255, 255, 255))

        cv2.polylines(output, [polygon], True, color, 4)

        overlay = output.copy()
        cv2.fillPoly(overlay, [polygon], color)
        output = cv2.addWeighted(overlay, 0.15, output, 0.85, 0)

        label_x, label_y = _polygon_label_anchor(points, width, height)
        cv2.putText(
            output,
            lane_name,
            (label_x, label_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (255, 255, 255),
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

    return output


def main():
    """Generate the saved lane-region visualization for the test image."""
    image = cv2.imread(str(IMAGE_PATH))

    if image is None:
        raise FileNotFoundError(f"Could not load image: {IMAGE_PATH}")

    height, width = image.shape[:2]
    print(f"Image size: {width} x {height}")

    if not cv2.imwrite(str(OUTPUT_PATH), draw_lane_regions(image)):
        raise RuntimeError(f"Could not save image to: {OUTPUT_PATH}")

    print(f"Lane region visualization saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
