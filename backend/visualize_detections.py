import cv2
from pathlib import Path

from vehicle_detection import detect_vehicles


BASE_DIR = Path(__file__).resolve().parent
IMAGE_PATH = BASE_DIR / "test_images" / "traffic.png"
OUTPUT_PATH = BASE_DIR / "test_images" / "detection_centers.png"


# Read the original image
image = cv2.imread(IMAGE_PATH)

# Get vehicle detections
vehicles = detect_vehicles(IMAGE_PATH)

# Draw the center point and vehicle type
for index, vehicle in enumerate(vehicles, start=1):
    x = vehicle["center"]["x"]
    y = vehicle["center"]["y"]

    # Draw center point
    cv2.circle(image, (x, y), 8, (0, 255, 255), -1)

    # Label each vehicle
    label = f"{index}: {vehicle['type']}"

    cv2.putText(
        image,
        label,
        (x + 10, y - 10),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (0, 255, 255),
        2,
    )


# Save the result
cv2.imwrite(OUTPUT_PATH, image)

print(f"Detected vehicles: {len(vehicles)}")
print(f"Visualization saved to: {OUTPUT_PATH}")
