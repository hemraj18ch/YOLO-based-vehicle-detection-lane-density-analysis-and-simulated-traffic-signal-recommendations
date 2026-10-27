"""Shared lane-region settings for the traffic-image prototype.

The coordinates were drawn for test_images/traffic.png (1536 x 1024 pixels).
Keep the names, polygons, and display colours together so assignment and
visualization always use the same definitions.
"""

# OpenCV uses BGR colour order rather than RGB.
LANE_COLORS = {
    "Lane 1 - Left": (255, 0, 0),
    "Lane 2 - Bottom Left": (0, 255, 0),
    "Lane 3 - Bottom Right": (0, 0, 255),
    "Lane 4 - Right/Top": (255, 0, 255),
}

# Each polygon represents an incoming approach, not the central intersection.
LANE_REGIONS = {
    "Lane 1 - Left": [
        (0, 150), (520, 180), (650, 430), (500, 520), (0, 430),
    ],
    "Lane 2 - Bottom Left": [
        (0, 430), (500, 500), (850, 864), (0, 864),
    ],
    "Lane 3 - Bottom Right": [
        (850, 864), (1536, 864), (1536, 480), (1050, 400), (900, 500),
    ],
    "Lane 4 - Right/Top": [
        (1000, 400), (1536, 450), (1536, 0), (900, 0), (850, 180),
    ],
}
