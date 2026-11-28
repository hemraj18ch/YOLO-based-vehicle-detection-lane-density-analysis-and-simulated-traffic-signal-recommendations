# Smart Traffic Control Management System

A prototype that analyzes one uploaded traffic image, detects supported
vehicle types, assigns them to four independent intersection approaches
(`North`, `South`, `East`, `West`), and displays a simulated traffic-signal
recommendation in a browser dashboard.

This is a simulation for learning and demonstration. It does **not** control
real traffic lights, and no real-world accuracy or performance claim is made.

## What the project does

- Accepts a JPG, JPEG, PNG, or WEBP image up to 10 MB.
- Uses YOLO (`yolo11n.pt`) to detect cars, motorcycles, buses, and trucks at a
  confidence threshold of `0.50`.
- Assigns each vehicle to at most one approach (`North`, `South`, `East`, or
  `West`) by checking the bottom-centre of its bounding box against normalized
  approach polygons scaled to the uploaded image dimensions.
- Excludes the central intersection from all approach polygons and reports
  vehicles outside all approaches as `Unassigned`.
- Calculates simulated density per approach using a configurable prototype
  capacity assumption (`LANE_CAPACITY = 10` vehicles per approach, capped at
  `100%`). This is a relative capacity indicator, not a real-world measured
  traffic density.
- Selects the highest-density approach and recommends a simulated green-light
  duration between `15` and `60` seconds.
- Detects equal-density ties and resolves them using a deterministic, documented
  tie-breaking rule (higher vehicle count first if capped at `100%`, then fixed
  compass order: `North -> South -> East -> West`).
- Displays all counts, densities, tie status, and the simulated signal
  recommendation in a responsive HTML, CSS, and JavaScript dashboard.

## Four-way approach configuration and calibration

Polygons are stored in normalized `[0.0, 1.0]` coordinates in
`backend/lane_config.py` (`NORMALIZED_LANE_REGIONS`) and scaled dynamically to
each image's `(width, height)` via `get_lane_regions(width, height)`:

- **North**: vehicles approaching from the top of the intersection.
- **South**: vehicles approaching from the bottom.
- **East**: vehicles approaching from the right.
- **West**: vehicles approaching from the left.

The default normalized polygons are calibrated to the included sample image
`backend/test_images/traffic.png` (`1536 x 1024`). If you use an image from a
different camera angle or intersection layout (such as a `1648 x 928` camera
image not stored in this repository), place a sample image from that camera in
`backend/test_images/` and update `NORMALIZED_LANE_REGIONS` in
`backend/lane_config.py`.

## Folder structure

```text
traffic-control-system/
├── index.html                 # Dashboard page
├── style.css                  # Dashboard styles
├── script.js                  # Upload, tie status, and API integration
├── README.md
└── backend/
    ├── main.py                # FastAPI endpoints and upload validation
    ├── vehicle_detection.py   # Reusable YOLO model and detections
    ├── lane_config.py         # Normalized North/South/East/West polygons
    ├── lane_regions.py        # Script to render polygon overlay image
    ├── lane_assignment.py     # Scaled polygon assignment & visual debug output
    ├── traffic_density.py     # Prototype capacity-based density calculation
    ├── traffic_priority.py    # Priority, deterministic tie-breaking, green time
    ├── requirements.txt
    ├── yolo11n.pt             # Local YOLO model used by this project
    ├── test_images/           # Sample image and generated visualizations
    └── tests/                 # Automated unit and API tests
```

## Start the application

Use two PowerShell terminals.

### Terminal 1: backend API

```powershell
cd backend
.\venv\Scripts\uvicorn.exe main:app --reload
```

The API is available at `http://127.0.0.1:8000`.

### Terminal 2: frontend

From the project root:

```powershell
.\backend\venv\Scripts\python.exe -m http.server 5500
```

Open `http://127.0.0.1:5500` in a browser. Select an image and choose
**Analyze Traffic**.

## API usage

### `POST /api/analyze`

Send one multipart form field named `file`.

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/analyze" `
  -F "file=@backend/test_images/traffic.png"
```

The response preserves all dashboard fields and adds `tie_status`:

```json
{
  "success": true,
  "total_vehicles": 17,
  "lane_counts": {
    "North": 3,
    "South": 3,
    "East": 4,
    "West": 1,
    "Unassigned": 6
  },
  "lanes": {
    "North": {"vehicles": 3, "density": 30.0, "priority": 30.0, "green_time": 28},
    "South": {"vehicles": 3, "density": 30.0, "priority": 30.0, "green_time": 28},
    "East": {"vehicles": 4, "density": 40.0, "priority": 40.0, "green_time": 33},
    "West": {"vehicles": 1, "density": 10.0, "priority": 10.0, "green_time": 20}
  },
  "priority_lane": "East",
  "green_time": 33,
  "tie_status": {
    "is_tie": false,
    "tied_lanes": ["East"],
    "reason": null
  },
  "message": "Traffic analysis completed successfully."
}
```

## Testing

Run the automated backend tests from the `backend` folder:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

Check the browser JavaScript syntax from the project root:

```powershell
node --check script.js
```

Generate the four-way approach visual debugging images from the `backend` folder:

```powershell
.\venv\Scripts\python.exe lane_regions.py
.\venv\Scripts\python.exe lane_assignment.py
```

## Limitations

- The default normalized polygons are calibrated to the viewpoint in
  `backend/test_images/traffic.png` (`1536 x 1024`). Images from cameras with
  different viewpoints or road angles require re-calibrating
  `NORMALIZED_LANE_REGIONS` using a sample frame from that camera.
- Density percentages are based on a fixed prototype capacity of 10 vehicles
  per approach, not real-world traffic-engineering measurements.
- A single image cannot measure vehicle speed, queue wait time, or traffic flow
  over time.
- Vehicles inside the central intersection remain `Unassigned` by design.
- Green durations and tie-break selections are simulation outputs only and do
  not control real traffic-signal hardware.
