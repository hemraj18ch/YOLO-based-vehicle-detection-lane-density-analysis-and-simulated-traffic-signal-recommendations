"""Shared four-way intersection approach settings.

Approaches represent the four incoming/directional intersection arms:
- North: vehicles approaching from the top of the intersection
- South: vehicles approaching from the bottom
- East: vehicles approaching from the right
- West: vehicles approaching from the left

The central intersection box is intentionally excluded from all four regions.

Coordinates are stored in normalized [0.0, 1.0] image space and scaled to any
image dimensions (width, height) at runtime. The default normalized polygons are
calibrated to the project sample image ``test_images/traffic.png``
(1536 x 1024). If you switch to a camera with a different viewpoint or road
geometry (for example, a 1648 x 928 overhead camera not yet in ``test_images/``),
supply that sample image and update ``NORMALIZED_LANE_REGIONS`` accordingly.
"""

APPROACH_NAMES = ("North", "South", "East", "West")

# Reference dimensions of backend/test_images/traffic.png (width, height).
REFERENCE_IMAGE_SIZE = (1536, 1024)

# OpenCV uses BGR colour order rather than RGB.
LANE_COLORS = {
    "North": (255, 0, 0),
    "South": (0, 200, 0),
    "East": (0, 0, 255),
    "West": (255, 0, 255),
}

# Normalized (x, y) polygons in [0.0, 1.0] calibrated to traffic.png (1536 x 1024).
# Each polygon covers one approach arm outside the central intersection box
# and does not overlap any other approach polygon.
NORMALIZED_LANE_REGIONS = {
    "North": [
        (0.4167, 0.2637),
        (0.8333, 0.1123),
        (0.9570, 0.1123),
        (0.9180, 0.4297),
        (0.7031, 0.4053),
        (0.5859, 0.4004),
        (0.4167, 0.3320),
    ],
    "South": [
        (0.0000, 0.5469),
        (0.2734, 0.6055),
        (0.3581, 0.7031),
        (0.5729, 0.7520),
        (0.6120, 1.0000),
        (0.0000, 1.0000),
    ],
    "East": [
        (0.7227, 0.4492),
        (0.9245, 0.4492),
        (1.0000, 0.4688),
        (1.0000, 0.8984),
        (0.7292, 0.8789),
        (0.7031, 0.6055),
    ],
    "West": [
        (0.0000, 0.2295),
        (0.2279, 0.2832),
        (0.2051, 0.4297),
        (0.0000, 0.4639),
    ],
}


def scale_polygon(normalized_points, image_width, image_height):
    """Scale normalized (x, y) polygon points to pixel coordinates."""
    if image_width <= 0 or image_height <= 0:
        raise ValueError(
            f"Image dimensions must be positive, got {image_width}x{image_height}."
        )

    return [
        (int(round(nx * image_width)), int(round(ny * image_height)))
        for nx, ny in normalized_points
    ]


def get_lane_regions(
    image_width=None,
    image_height=None,
    normalized_regions=None,
):
    """Return pixel-coordinate approach polygons for the given image size.

    Defaults to ``REFERENCE_IMAGE_SIZE`` when dimensions are not provided.
    """
    if image_width is None or image_height is None:
        image_width, image_height = REFERENCE_IMAGE_SIZE

    regions = normalized_regions or NORMALIZED_LANE_REGIONS
    return {
        lane_name: scale_polygon(points, image_width, image_height)
        for lane_name, points in regions.items()
    }


# Default reference-size pixel polygons (1536 x 1024).
LANE_REGIONS = get_lane_regions(*REFERENCE_IMAGE_SIZE)
