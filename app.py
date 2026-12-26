
import cv2
import numpy as np
import json
import uuid

from pathlib import Path

from flask import (
    Flask,
    render_template,
    Response,
    request,
    redirect,
    url_for,
    jsonify,
    send_file
)

from werkzeug.utils import secure_filename

from backend.video_processing import (
    generate_frames,
    start_detection,
    stop_detection,
    is_detection_running,
    set_video_source,
    set_camera_source,
    set_cctv_source,
    submit_camera_frame
)

from backend.json_storage import (
    load_detection_data,
    save_json
)

app = Flask(
    __name__,
    template_folder="frontend/templates",
    static_folder="frontend/static"
)

BASE_DIR = Path(__file__).resolve().parent
CURRENT_VIDEO_PATH = None
USER_FILE = BASE_DIR / "user_profile.json"
UPLOAD_FOLDER = BASE_DIR / "videos"
UPLOAD_FOLDER.mkdir(exist_ok=True)
ALLOWED_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv"}


@app.route("/")
def home():
    if not USER_FILE.exists():
        return render_template("register.html")

    return render_template("source_selection.html")


@app.route("/register", methods=["POST"])
def register():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    if not name or not email:
        return render_template(
            "register.html",
            error="Please enter your name and email."
        )
    if "@" not in email or "." not in email:
        return render_template(
            "register.html",
            error="Please enter a valid email address."
        )
    user_data = {
        "user_id": "VG-" + uuid.uuid4().hex[:10].upper(),
        "name": name,
        "email": email
    }
    USER_FILE.write_text(
        json.dumps(user_data, indent=4),
        encoding="utf-8"
    )
    return redirect(url_for("home"))


@app.route("/upload")
def upload_page():
    return render_template("upload.html")



@app.route("/upload_video", methods=["POST"])
def upload_video():

    if "video" not in request.files:
        return jsonify({
            "success": False,
            "message": "No video selected."
        }), 400

    video = request.files["video"]

    if not video.filename:
        return jsonify({
            "success": False,
            "message": "Please select a video."
        }), 400

    extension = Path(video.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({
            "success": False,
            "message": "Unsupported video format."
        }), 400

    filename = secure_filename(video.filename)

    if not filename:
        return jsonify({
            "success": False,
            "message": "Invalid filename."
        }), 400

    video_path = UPLOAD_FOLDER / filename

    video.save(video_path)

    global CURRENT_VIDEO_PATH
    CURRENT_VIDEO_PATH = str(video_path)

    set_video_source(video_path)

    return jsonify({
        "success": True,
        "message": "Video uploaded successfully."
    })


@app.route("/dashboard")
def dashboard():
    return render_template("index.html")


@app.route("/connect_source", methods=["POST"])
def connect_source():
    data = request.get_json(silent=True) or {}
    source = data.get("source")

    stop_detection()

    if source == "camera":
        set_camera_source()

        return jsonify({
            "success": True,
            "message": "Computer camera selected."
        })

    elif source == "video":
        if not CURRENT_VIDEO_PATH:
            return jsonify({
                "success": False,
                "message": "Upload a video first."
            }), 400

        set_video_source(CURRENT_VIDEO_PATH)

        return jsonify({
            "success": True,
            "message": "Video selected."
        })

    elif source == "cctv":
        stream_url = data.get("stream_url", "").strip()

        if not stream_url:
            return jsonify({
                "success": False,
                "message": "CCTV stream address is required."
            }), 400

        set_cctv_source(stream_url)

        return jsonify({
            "success": True,
            "message": "CCTV source selected."
        })

    return jsonify({
        "success": False,
        "message": "Invalid source."
    }), 400


@app.route("/start_detection", methods=["POST"])
def start_video_detection():
    start_detection()

    return jsonify({
        "success": True,
        "message": "Detection started."
    })


@app.route("/stop_detection", methods=["POST"])
def stop_video_detection():
    stop_detection()

    return jsonify({
        "success": True,
        "message": "Detection stopped."
    })


@app.route("/start_camera", methods=["POST"])
def start_camera():
    set_camera_source()
    start_detection()

    return jsonify({
        "success": True,
        "message": "Camera monitoring started."
    })


@app.route("/stop_camera", methods=["POST"])
def stop_camera():
    stop_detection()

    return jsonify({
        "success": True,
        "message": "Camera monitoring stopped."
    })


@app.route("/process_camera_frame", methods=["POST"])
def process_camera_frame():
    if "frame" not in request.files:
        return jsonify({
            "success": False,
            "message": "No camera frame received."
        }), 400

    image_bytes = request.files["frame"].read()
    frame_array = np.frombuffer(image_bytes, dtype=np.uint8)
    frame = cv2.imdecode(frame_array, cv2.IMREAD_COLOR)

    if frame is None:
        return jsonify({
            "success": False,
            "message": "Invalid camera frame."
        }), 400

    if not is_detection_running():
        return jsonify({
            "success": False,
            "message": "Detection is not running."
        }), 409

    submit_camera_frame(frame)

    return jsonify({
        "success": True
    })


@app.route("/video_feed")
def video_feed():
    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


@app.route("/detection_status")
def detection_status():
    return jsonify({
        "running": is_detection_running()
    })


@app.route("/dashboard_stats")
def get_dashboard_stats():
    return jsonify(load_detection_data())


@app.route("/clear_alerts", methods=["POST"])
def clear_alerts():
    data = load_detection_data()
    data["pickup_count"] = 0
    data["latest_alert"] = "No possible pickup detected"
    data["alert_history"] = []
    save_json(data)
    return jsonify({
        "success": True,
        "message": "Alert history cleared successfully"
    })


@app.route("/export_json")
def export_json():
    return send_file(
        "detection_data.json",
        as_attachment=True,
        download_name="smart_cctv_detection_data.json",
        mimetype="application/json"
    )

@app.route("/camera")
def camera_page():
    return redirect(url_for("dashboard", source="camera"))

@app.route("/cctv")
def cctv_page():
    return render_template("cctv.html")

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        threaded=True
    )
