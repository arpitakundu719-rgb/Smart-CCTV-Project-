
async function updateDashboard() {
    try {
        const response = await fetch("/dashboard_stats");

        if (!response.ok) {
            throw new Error("Unable to fetch dashboard data");
        }

        const data = await response.json();

        // Update detection counters
        document.getElementById("humanCount").textContent =
            data.human_count ?? 0;

        document.getElementById("objectCount").textContent =
            data.object_count ?? 0;

        document.getElementById("pickupCount").textContent =
            data.pickup_count ?? 0;

        // Update latest alert message
        const alertElement = document.getElementById("latestAlert");

        if (alertElement) {
            alertElement.textContent =
                data.latest_alert ?? "No possible pickup detected";
        }

        // Update latest alert details
        const latestAlert =
            data.alert_history && data.alert_history.length > 0
                ? data.alert_history[0]
                : null;

        document.getElementById("alertPersonId").textContent =
            latestAlert?.person_id ?? "--";

        document.getElementById("alertObject").textContent =
            latestAlert?.object ?? "--";

        document.getElementById("alertTime").textContent =
            latestAlert?.time ?? "--";

        // Update alert history table
        const historyBody = document.getElementById("alertHistory");

        if (historyBody) {
            historyBody.replaceChildren();

            if (data.alert_history && data.alert_history.length > 0) {

                data.alert_history.forEach(alert => {
                    const row = document.createElement("tr");

                    const values = [
                        alert.time,
                        alert.object,
                        alert.person_id ?? "Unknown",
                        alert.status
                    ];

                    values.forEach(value => {
                        const cell = document.createElement("td");
                        cell.textContent = value;
                        row.appendChild(cell);
                    });

                    historyBody.appendChild(row);
                });

            } else {
                const row = document.createElement("tr");
                const cell = document.createElement("td");

                cell.colSpan = 4;
                cell.textContent = "No alerts available";

                row.appendChild(cell);
                historyBody.appendChild(row);
            }
        }

    } catch (error) {
        console.error("Dashboard update error:", error);
    }
}


// Update dashboard every second
updateDashboard();
setInterval(updateDashboard, 1000);


// Export JSON
const exportBtn = document.getElementById("exportBtn");

if (exportBtn) {
    exportBtn.addEventListener("click", function () {
        window.location.href = "/export_json";
    });
}


// Clear alert history
const clearBtn = document.getElementById("clearBtn");

if (clearBtn) {
    clearBtn.addEventListener("click", async function () {

        const confirmed = confirm(
            "Are you sure you want to clear alert history?"
        );

        if (!confirmed) return;

        try {
            const response = await fetch("/clear_alerts", {
                method: "POST"
            });

            const result = await response.json();

            if (result.success) {
                alert(result.message);
                updateDashboard();
            }

        } catch (error) {
            console.error("Error clearing alerts:", error);
        }
    });
}


// Start Video
const startBtn = document.getElementById("startBtn");
const stopBtn = document.getElementById("stopBtn");
const videoFeed = document.getElementById("videoFeed");
const cameraCapture = document.getElementById("cameraCapture");
const cameraMode =
    new URLSearchParams(window.location.search).get("source") === "camera";

let cameraStream = null;
let sendingCameraFrames = false;

if (cameraMode) {
    startBtn.textContent = "Start Camera";
    stopBtn.textContent = "Stop Camera";
}

if (startBtn) {
    startBtn.addEventListener("click", async function () {
        startBtn.disabled = true;

        try {
            let response;

            if (cameraMode) {
                cameraStream = await navigator.mediaDevices.getUserMedia({
                    video: true,
                    audio: false
                });
                cameraCapture.srcObject = cameraStream;
                await cameraCapture.play();

                response = await fetch("/start_camera", {
                    method: "POST"
                });
            } else {
                response = await fetch("/start_detection", {
                    method: "POST"
                });
            }

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(result.message || "Unable to start monitoring");
            }

            videoFeed.src = `/video_feed?ts=${Date.now()}`;

            if (cameraMode) {
                sendingCameraFrames = true;
                sendCameraFrames();
            }
        } catch (error) {
            console.error("Start error:", error);
            stopCameraCapture();
            if (cameraMode) {
                try {
                    await fetch("/stop_camera", { method: "POST" });
                } catch (stopError) {
                    console.error("Camera cleanup error:", stopError);
                }
            }
            startBtn.disabled = false;
        }
    });
}


// Stop Video
function stopCameraCapture() {
    sendingCameraFrames = false;

    if (cameraStream) {
        cameraStream.getTracks().forEach(track => track.stop());
        cameraStream = null;
    }

    if (cameraCapture) {
        cameraCapture.srcObject = null;
    }
}

async function sendCameraFrames() {
    const canvas = document.createElement("canvas");
    const context = canvas.getContext("2d");
    canvas.width = 640;
    canvas.height = 480;

    while (sendingCameraFrames && cameraStream) {
        if (cameraCapture.readyState >= 2) {
            context.drawImage(cameraCapture, 0, 0, canvas.width, canvas.height);

            const blob = await new Promise(resolve => {
                canvas.toBlob(resolve, "image/jpeg", 0.8);
            });

            if (!sendingCameraFrames || !blob) break;

            const formData = new FormData();
            formData.append("frame", blob, "frame.jpg");

            try {
                const response = await fetch("/process_camera_frame", {
                    method: "POST",
                    body: formData
                });

                if (!response.ok) {
                    console.error("Camera frame submission failed");
                }
            } catch (error) {
                console.error("Camera frame error:", error);
                break;
            }
        }

        await new Promise(resolve => setTimeout(resolve, 100));
    }
}

if (stopBtn) {
    stopBtn.addEventListener("click", async function () {
        sendingCameraFrames = false;
        stopCameraCapture();

        try {
            const response = await fetch(
                cameraMode ? "/stop_camera" : "/stop_detection",
                { method: "POST" }
            );
            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(result.message || "Unable to stop monitoring");
            }
        } catch (error) {
            console.error("Stop error:", error);
        }

        if (videoFeed) videoFeed.removeAttribute("src");
        if (startBtn) startBtn.disabled = false;
    });
}


// Update detection status
async function updateDetectionStatus() {
    try {
        const response = await fetch("/detection_status");

        if (!response.ok) {
            throw new Error("Unable to fetch detection status");
        }

        const data = await response.json();

        const status = document.getElementById("detectionStatus");

        if (status) {
            status.textContent = data.running ? "Running" : "Stopped";

            status.style.color = data.running ? "#16a34a" : "#dc2626";
        }

    } catch (error) {
        console.error("Status update error:", error);
    }
}

updateDetectionStatus();
setInterval(updateDetectionStatus, 1000);
