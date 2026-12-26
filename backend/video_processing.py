
import cv2
import threading
import queue

from pathlib import Path

from backend.pickup_detection import detect_possible_pickup
from backend.json_storage import save_detection_data


BASE_DIR = Path(__file__).resolve().parent.parent

# Video source settings
VIDEO_PATH = None
CCTV_URL = None
SOURCE_TYPE = None

detection_running = False

# Browser camera frame queue
camera_frames = queue.Queue(maxsize=1)

# Latest processed frame
latest_output = None
latest_lock = threading.Lock()


# =====================================
# 1. SELECT VIDEO SOURCE
# =====================================

def set_video_source(video_path):
    global VIDEO_PATH, CCTV_URL, SOURCE_TYPE

    VIDEO_PATH = str(video_path)
    CCTV_URL = None
    SOURCE_TYPE = "video"

    clear_camera_frames()


def set_camera_source():
    global VIDEO_PATH, CCTV_URL, SOURCE_TYPE

    VIDEO_PATH = None
    CCTV_URL = None
    SOURCE_TYPE = "camera"

    clear_camera_frames()


def set_cctv_source(stream_url):
    global VIDEO_PATH, CCTV_URL, SOURCE_TYPE

    VIDEO_PATH = None
    CCTV_URL = stream_url
    SOURCE_TYPE = "cctv"

    clear_camera_frames()


# =====================================
# 2. CAMERA FRAME QUEUE
# =====================================

def clear_camera_frames():
    while not camera_frames.empty():
        try:
            camera_frames.get_nowait()
        except queue.Empty:
            break


def submit_camera_frame(frame):

    if SOURCE_TYPE != "camera":
        return False

    if camera_frames.full():
        try:
            camera_frames.get_nowait()
        except queue.Empty:
            pass

    try:
        camera_frames.put_nowait(frame)
        return True

    except queue.Full:
        return False


# =====================================
# 3. START AND STOP DETECTION
# =====================================

def start_detection():
    global detection_running
    detection_running = True


def stop_detection():
    global detection_running
    detection_running = False
    clear_camera_frames()


def is_detection_running():
    return detection_running


# =====================================
# 4. COMMON YOLO PROCESSING
# =====================================

def process_frame(frame):
    global latest_output

    output_frame, events, human_count, object_count, pickup_count = (
        detect_possible_pickup(frame)
    )

    save_detection_data(
        human_count,
        object_count,
        pickup_count,
        events
    )

    success, buffer = cv2.imencode(".jpg", output_frame)

    if not success:
        return None

    frame_bytes = buffer.tobytes()

    with latest_lock:
        latest_output = frame_bytes

    return frame_bytes


# =====================================
# 5. GENERATE DASHBOARD VIDEO
# =====================================

def generate_frames():

    source = SOURCE_TYPE

    if source is None:
        print("No video source selected.")
        return

    cap = None

    # Open uploaded video or CCTV
    if source == "video":
        cap = cv2.VideoCapture(VIDEO_PATH)

    elif source == "cctv":
        cap = cv2.VideoCapture(CCTV_URL)

    if source in ("video", "cctv"):

        if cap is None or not cap.isOpened():
            print("Unable to open selected video source.")
            if cap is not None:
                cap.release()
            return

    try:

        while detection_running:

            # Computer camera
            if source == "camera":

                try:
                    frame = camera_frames.get(timeout=1)

                except queue.Empty:
                    continue

            # Uploaded video or CCTV
            else:

                success, frame = cap.read()

                if not success:

                    if source == "video":
                        print("Video playback finished.")

                    elif source == "cctv":
                        print("Unable to read CCTV frame.")

                    break

            # Same YOLO function for every source
            frame_bytes = process_frame(frame)

            if frame_bytes is None:
                continue

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" +
                frame_bytes +
                b"\r\n"
            )

    finally:

        if cap is not None:
            cap.release()

        if detection_running:
            stop_detection()
