from pathlib import Path
from threading import Lock

from ultralytics import YOLO


# Vehicle classes that our traffic system should count
VEHICLE_CLASSES = {
    "car",
    "motorcycle",
    "bus",
    "truck",
}

# Minimum confidence required to accept a detection
CONFIDENCE_THRESHOLD = 0.50

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "yolo11n.pt"
TEST_IMAGE_PATH = BASE_DIR / "test_images" / "traffic.png"

_model = None
_model_lock = Lock()
_inference_lock = Lock()


def get_model():
    """Load the YOLO model once, then reuse it for later requests."""
    global _model

    with _model_lock:
        if _model is None:
            if not MODEL_PATH.is_file():
                raise FileNotFoundError(f"YOLO model was not found: {MODEL_PATH}")

            _model = YOLO(str(MODEL_PATH))

    return _model


def detect_vehicles(image_path):
    """Detect supported vehicle types in an image file."""
    model = get_model()

    # Serialize prediction calls because one shared model is reused by requests.
    with _inference_lock:
        results = model(str(image_path))

    vehicles = []

    for result in results:
        boxes = result.boxes

        for box in boxes:
            class_id = int(box.cls[0])
            confidence = float(box.conf[0])
            class_name = result.names[class_id]

            # Ignore non-vehicle objects
            if class_name not in VEHICLE_CLASSES:
                continue

            # Ignore low-confidence detections
            if confidence < CONFIDENCE_THRESHOLD:
                continue

            # Get bounding box coordinates
            x1, y1, x2, y2 = box.xyxy[0].tolist()

            # Calculate vehicle center point
            center_x = int((x1 + x2) / 2)
            center_y = int((y1 + y2) / 2)

            vehicles.append({
                "type": class_name,
                "confidence": round(confidence, 2),
                "center": {
                    "x": center_x,
                    "y": center_y,
                },
                "box": {
                    "x1": int(x1),
                    "y1": int(y1),
                    "x2": int(x2),
                    "y2": int(y2),
                },
            })

    return vehicles


if __name__ == "__main__":
    vehicles = detect_vehicles(TEST_IMAGE_PATH)

    print("\n===== VEHICLE DETECTION RESULT =====")
    print(f"Total vehicles detected: {len(vehicles)}")

    for index, vehicle in enumerate(vehicles, start=1):
        print(
            f"{index}. "
            f"{vehicle['type']} | "
            f"confidence={vehicle['confidence']} | "
            f"center={vehicle['center']}"
        )
