# Smart Traffic Control Management System

A college project that analyzes one uploaded traffic image, detects supported
vehicle types, groups them into configured road approaches, and displays a
simulated traffic-signal recommendation in a browser dashboard.

This is a prototype for learning and demonstration. It does **not** control
real traffic lights, and no detection-accuracy or performance claim is made.

## What the project does

- Accepts a JPG, JPEG, PNG, or WEBP image up to 10 MB.
- Uses YOLO to detect cars, motorcycles, buses, and trucks at a confidence
  threshold of 0.50.
- Assigns a vehicle to an approach by checking the bottom-centre of its
  bounding box against manually configured lane polygons.
- Counts vehicles per approach and reports vehicles outside all polygons as
  `Unassigned`.
- Calculates density using a prototype capacity of 10 vehicles per approach.
- Selects the highest-density approach and recommends a simulated green-light
  duration between 15 and 60 seconds.
- Shows the returned data in a responsive HTML, CSS, and JavaScript dashboard.

## Architecture

```text
Browser dashboard
  HTML + CSS + JavaScript
          |
          | POST /api/analyze (image file)
          v
FastAPI backend
          |
          v
YOLO vehicle detection -> lane polygons -> density -> priority recommendation
          |
          v
JSON response shown by the dashboard
```

## Technology roles, in simple terms

- **HTML** creates the dashboard structure: upload controls, lane cards, and
  result sections.
- **CSS** gives the dashboard its responsive visual layout for desktop and
  mobile screens.
- **JavaScript** previews the selected image, sends it to the API, and places
  the returned values into the dashboard.
- **Python** contains the analysis logic.
- **FastAPI** provides the local web API that receives image uploads and
  returns JSON.
- **OpenCV** validates image bytes, draws visualizations, and checks whether a
  point lies inside a lane polygon.
- **YOLO (Ultralytics)** finds vehicle bounding boxes in an image.
- **Lane polygons** are manually drawn shapes that describe the four incoming
  approaches in the supplied test image.
- **Density calculation** converts each approach count to a percentage of the
  prototype capacity.
- **Priority selection** chooses the assigned lane with the highest density;
  it returns no recommendation when no approach has assigned vehicles.

## Folder structure

```text
traffic-control-system/
├── index.html                 # Dashboard page
├── style.css                  # Dashboard styles
├── script.js                  # Upload and API integration
├── README.md
└── backend/
    ├── main.py                # FastAPI endpoints and upload validation
    ├── vehicle_detection.py   # Reusable YOLO model and detections
    ├── lane_config.py         # Shared lane names, polygons, and colours
    ├── lane_assignment.py     # Polygon-based lane assignment
    ├── traffic_density.py     # Density calculation
    ├── traffic_priority.py    # Priority and green-duration calculation
    ├── requirements.txt
    ├── yolo11n.pt             # Local YOLO model used by this project
    ├── test_images/           # Supplied image and generated visualizations
    └── tests/                 # Lightweight automated tests
```

## Installation on Windows

Open PowerShell in the project root:

```powershell
py -m venv backend\venv
.\backend\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
```

The project expects `backend\yolo11n.pt` to be present. The supplied project
already contains this model file. Do not remove it unless you also update the
model configuration.

If PowerShell blocks activation, use the environment executable directly in
the commands below instead of changing your system execution policy.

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

The response includes these dashboard fields:

```json
{
  "success": true,
  "total_vehicles": 17,
  "lane_counts": {"...": 0, "Unassigned": 0},
  "lanes": {"Lane 1 - Left": {"vehicles": 0, "density": 0.0}},
  "priority_lane": "Lane 1 - Left",
  "green_time": 15,
  "message": "Traffic analysis completed successfully."
}
```

The numbers above only demonstrate the response shape. Actual values depend
on the uploaded image. When there is no eligible approach, `priority_lane` and
`green_time` are `null`.

## Testing

Run the lightweight automated tests from the `backend` folder:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

Check the browser JavaScript syntax from the project root:

```powershell
node --check script.js
```

The automated tests mock detection where necessary, so they do not download or
run YOLO. They cover density limits, green-time limits, priority selection,
invalid image bytes, oversized uploads, the API response fields, and the
no-priority response.

## Limitations

- Lane polygons are manually configured for the included camera view and need
  adjustment for a different camera or intersection.
- A single image cannot measure vehicle speed, waiting time, or traffic flow
  over time.
- Vehicles in the central intersection can correctly remain `Unassigned`.
- The green duration is a prototype recommendation, not a real signal plan.
- The system has not been evaluated to produce a measured accuracy score.
- The dashboard is local development software, not production traffic-control
  software.

## Possible future improvements

- Support video streams and vehicle tracking across frames.
- Build a calibration screen for drawing lane polygons per camera.
- Store historical results and add traffic trend charts.
- Add more test images with documented expected assignments.
- Evaluate detections against labelled ground-truth images before reporting
  any accuracy metrics.
- Integrate with hardware only after separate safety, security, and regulatory
  work.
