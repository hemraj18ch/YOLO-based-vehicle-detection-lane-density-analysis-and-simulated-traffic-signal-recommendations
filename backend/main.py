import os
import tempfile
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from traffic_priority import analyze_traffic

app = FastAPI(title="Smart Traffic Control System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Development only
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def is_valid_image(contents):
    """Return True only when OpenCV can decode the uploaded image bytes."""
    image_bytes = np.frombuffer(contents, dtype=np.uint8)

    try:
        image = cv2.imdecode(image_bytes, cv2.IMREAD_COLOR)
    except cv2.error:
        return False

    return image is not None


def validate_image_contents(contents):
    """Raise a clear client error when uploaded bytes are not an image."""
    if not is_valid_image(contents):
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid readable image.",
        )


def validate_upload(filename, contents):
    """Validate an upload before it is written to a temporary file."""
    extension = Path(filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Please upload a JPG, JPEG, PNG, or WEBP image.",
        )

    if not contents:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="Image must be 10 MB or smaller.")

    validate_image_contents(contents)
    return extension


def build_analysis_response(result):
    """Keep the dashboard response schema in one easy-to-test place."""
    priority_lane = result["priority_lane"]
    lane_densities = result["lane_densities"]
    green_time = (
        lane_densities[priority_lane]["green_time"]
        if priority_lane else None
    )
    tie_status = {
        "is_tie": bool(result.get("is_tie", False)),
        "tied_lanes": list(result.get("tied_lanes", [])),
        "reason": result.get("tie_rule"),
    }

    return {
        "success": True,
        "total_vehicles": result["detected_vehicles"],
        "lane_counts": result["lane_counts"],
        "lanes": lane_densities,
        "priority_lane": priority_lane,
        "green_time": green_time,
        "tie_status": tie_status,
        "message": "Traffic analysis completed successfully.",
    }


@app.get("/")
def home():
    return {"message": "Smart Traffic Control System API is running"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/api/test")
def test_connection():
    return {
        "success": True,
        "message": "Frontend connected to backend successfully!"
    }


@app.post("/api/analyze")
async def analyze_uploaded_image(file: UploadFile = File(...)):
    temp_path = None

    try:
        contents = await file.read(MAX_FILE_SIZE + 1)
        extension = validate_upload(file.filename, contents)

        # Save the upload temporarily so the existing analysis
        # functions can process it.
        with tempfile.NamedTemporaryFile(
            suffix=extension, delete=False
        ) as temp_file:
            temp_file.write(contents)
            temp_path = temp_file.name

        result = analyze_traffic(temp_path)

        return build_analysis_response(result)

    except HTTPException:
        raise
    except Exception as exc:
        print(f"Traffic analysis failed: {exc}")
        raise HTTPException(
            status_code=500,
            detail="Traffic analysis failed. Check the backend terminal."
        ) from exc
    finally:
        await file.close()
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
