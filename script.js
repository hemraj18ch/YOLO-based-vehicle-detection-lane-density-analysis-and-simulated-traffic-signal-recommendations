// Frontend behavior for the local FastAPI traffic-analysis endpoint.
const imageInput = document.getElementById("traffic-image");
const previewImage = document.getElementById("preview-image");
const previewContainer = document.getElementById("image-preview");
const fileName = document.getElementById("file-name");
const analyzeButton = document.getElementById("analyze-button");
const analyzeButtonText = document.getElementById("analyze-button-text");
const actionMessage = document.getElementById("action-message");
const unassignedCount = document.getElementById("unassigned-count");

let selectedFile = null;

function setMessage(message, type = "") {
  actionMessage.textContent = message;
  actionMessage.className = `action-message ${type}`.trim();
}

function setLoading(isLoading) {
  analyzeButton.disabled = isLoading || !selectedFile;
  imageInput.disabled = isLoading;
  analyzeButton.classList.toggle("is-loading", isLoading);
  analyzeButtonText.textContent = isLoading ? "Analyzing..." : "Analyze Traffic";
  analyzeButton.setAttribute("aria-busy", String(isLoading));
}

function resetLaneCard(card) {
  card.classList.remove("priority-card");
  card.querySelector(".tag").className = "tag";
  card.querySelector(".tag").textContent = "Awaiting data";
  card.querySelector(".metric-value").firstChild.textContent = "— ";
  card.querySelector(".density-row strong").textContent = "—";
  card.querySelector(".progress span").style.width = "0%";
  card.querySelector(".signal-label").textContent = "Simulation: Awaiting analysis";
}

function resetDashboard() {
  document.querySelectorAll(".lane-card").forEach(resetLaneCard);
  document.querySelector(".priority-number").textContent = "--";
  document.querySelector(".priority-content h3").textContent =
    "No recommendation available";
  document.querySelector(".priority-content p").textContent =
    "Analyze an image to receive a simulated recommendation.";
  document.querySelector(".priority-note").textContent = "";
  document.querySelector(".updated-time").textContent = "Awaiting analysis";
  unassignedCount.textContent = "Unassigned: —";
  document.querySelectorAll(".traffic-light .light").forEach((light) => {
    light.classList.remove("active");
  });
  document.querySelector(".signal-panel .muted").textContent =
    "Simulation only — not connected to real traffic hardware.";
}

function updateLaneCard(card, laneName, values, priorityLane) {
  if (!values) {
    resetLaneCard(card);
    return;
  }

  const density = Number(values.density);
  const isPriority = laneName === priorityLane;
  const tag = card.querySelector(".tag");

  card.querySelector("h3").textContent = laneName;
  card.classList.toggle("priority-card", isPriority);
  card.querySelector(".metric-value").firstChild.textContent =
    `${values.vehicles} `;
  card.querySelector(".density-row strong").textContent = `${density}%`;
  card.querySelector(".progress span").style.width =
    `${Math.min(100, Math.max(0, density))}%`;

  tag.className = "tag";
  tag.classList.add(density >= 70 ? "high" : density >= 35 ? "medium" : "low");
  tag.textContent = density >= 70 ? "High" : density >= 35 ? "Moderate" : "Low";

  const signalLabel = card.querySelector(".signal-label");
  signalLabel.replaceChildren();

  const light = document.createElement("span");
  light.className = `small-light ${isPriority ? "green" : "red"}`;
  signalLabel.append(
    light,
    document.createTextNode(
      isPriority ? "Simulation: Green recommended" : "Simulation: Not selected"
    )
  );
}

function updateDashboard(data) {
  const laneEntries = Object.entries(data.lanes || {});
  const laneCards = document.querySelectorAll(".lane-card");

  laneCards.forEach((card, index) => {
    const lane = laneEntries[index];
    updateLaneCard(card, lane?.[0], lane?.[1], data.priority_lane);
  });

  const unassigned = data.lane_counts?.Unassigned ?? 0;
  document.querySelector(".updated-time").textContent =
    `Detected vehicles: ${data.total_vehicles}`;
  unassignedCount.textContent = `Unassigned: ${unassigned}`;

  const priorityNumber = document.querySelector(".priority-number");
  const priorityTitle = document.querySelector(".priority-content h3");
  const priorityDescription = document.querySelector(".priority-content p");
  const priorityNote = document.querySelector(".priority-note");
  const selectedLane = data.lanes?.[data.priority_lane];

  if (data.priority_lane && selectedLane && data.green_time != null) {
    const laneIndex = laneEntries.findIndex(([name]) => name === data.priority_lane);

    priorityNumber.textContent = String(laneIndex + 1).padStart(2, "0");
    priorityTitle.textContent = data.priority_lane;
    priorityDescription.textContent = `Highest density: ${selectedLane.density}%`;
    priorityNote.textContent =
      `Simulated green duration: ${data.green_time} seconds`;
  } else {
    priorityNumber.textContent = "--";
    priorityTitle.textContent = "No recommendation available";
    priorityDescription.textContent = "No approach has assignable vehicles.";
    priorityNote.textContent = "";
  }

  const lights = document.querySelectorAll(".traffic-light .light");
  lights.forEach((light) => light.classList.remove("active"));

  const signalMessage = document.querySelector(".signal-panel .muted");
  if (data.priority_lane && selectedLane && data.green_time != null) {
    document.querySelector(".green-light").classList.add("active");
    signalMessage.textContent =
      `Simulation only: ${data.priority_lane} recommended for ${data.green_time} seconds.`;
  } else {
    signalMessage.textContent = "Simulation only: No recommendation available.";
  }
}

imageInput.addEventListener("change", () => {
  selectedFile = imageInput.files[0] || null;
  resetDashboard();

  if (!selectedFile) {
    previewImage.removeAttribute("src");
    previewContainer.classList.remove("has-image");
    fileName.textContent = "No image selected";
    setMessage("");
    setLoading(false);
    return;
  }

  const reader = new FileReader();
  reader.addEventListener("load", (event) => {
    previewImage.src = event.target.result;
    previewContainer.classList.add("has-image");
  });
  reader.addEventListener("error", () => {
    setMessage("The selected image could not be previewed.", "error");
  });
  reader.readAsDataURL(selectedFile);

  fileName.textContent = `Selected: ${selectedFile.name}`;
  setMessage("New image selected. Previous analysis results were cleared.");
  setLoading(false);
});

analyzeButton.addEventListener("click", async () => {
  if (!selectedFile) {
    setMessage("Please select a traffic image first.", "error");
    return;
  }

  setLoading(true);
  setMessage("Analyzing image with YOLO. This may take a little while...");

  try {
    const formData = new FormData();
    formData.append("file", selectedFile);

    const response = await fetch("http://127.0.0.1:8000/api/analyze", {
      method: "POST",
      body: formData,
    });
    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(data.detail || "Traffic analysis failed.");
    }

    updateDashboard(data);
    setMessage(
      `${data.message} ${data.total_vehicles} vehicles detected; ${data.lane_counts?.Unassigned ?? 0} unassigned.`,
      "success"
    );
  } catch (error) {
    console.error(error);
    setMessage(`Unable to analyze traffic: ${error.message}`, "error");
  } finally {
    setLoading(false);
  }
});
