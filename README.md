# Pixel Watch – Smart CCTV Monitoring System

## 1. Project Overview

Pixel Watch is a Smart CCTV Monitoring System developed using Python, Flask, OpenCV, and YOLO.

The main objective of this project is to monitor live camera feeds, CCTV footage, and uploaded video footage using computer vision and deep learning techniques.

The system detects humans and objects and identifies possible pickup events. It displays detection results and counts on a centralized dashboard.

## 2. Key Features

- Human Detection
- Object Detection
- Possible Pickup Detection
- Live Computer Camera Monitoring
- CCTV Camera Integration
- Uploaded Video Monitoring
- Real-Time YOLO Detection
- Automatic Detection Counting
- Live Dashboard Updates
- Alert History Management
- Detection Data Storage

## 3. Technology Stack

**Frontend:**
- HTML
- CSS
- JavaScript

**Backend:**
- Python
- Flask

**Computer Vision:**
- OpenCV
- YOLOv8
- Pose Estimation
- Object Tracking

**Data Storage:**
- JSON (current prototype)

## 4. Project Structure

```text
Smart_CCTV_Project/
│
├── app.py
├── requirements.txt
├── detection_data.json
├── user_profile.json
│
├── backend/
│   ├── __init__.py
│   ├── video_processing.py
│   ├── human_detection.py
│   ├── object_detection.py
│   ├── pose_estimation.py
│   ├── tracking.py
│   ├── pickup_detection.py
│   ├── cctv_connection.py
│   └── json_storage.py
│
├── frontend/
│   ├── templates/
│   │   ├── index.html
│   │   ├── register.html
│   │   ├── source_selection.html
│   │   ├── upload.html
│   │   ├── camera.html
│   │   └── cctv.html
│   │
│   └── static/
│       ├── css/
│       └── js/
│
├── models/
├── videos/
├── snapshots/
└── logs/
```

## 5. System Workflow

1. User opens the Pixel Watch application.
2. User registers or accesses the monitoring dashboard.
3. User selects a video source:
   - Computer Camera
   - CCTV Camera
   - Uploaded Video
4. OpenCV captures video frames.
5. YOLO processes the frames.
6. The system performs human and object detection.
7. Pickup detection logic analyses possible pickup events.
8. Detection counts are updated.
9. Processed video is displayed on the dashboard.
10. Detection information is stored for future review.

## 6. Detection Modules

### Human Detection
Detects people appearing in the video feed using YOLO.

### Object Detection
Identifies supported objects appearing in the monitored footage.

### Possible Pickup Detection
Uses object detection and pose-related information to identify possible pickup events for human review.

### Object Tracking
Tracks detected objects across video frames to support consistent monitoring.

## 7. Installation and Setup

### Step 1: Clone the Repository

```bash
git clone <your-repository-url>
cd Smart_CCTV_Project
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

If requirements.txt is not available:

```bash
pip install flask opencv-python numpy ultralytics
```

Install any additional packages required by your detection modules.

### Step 4: Run the Application

```bash
python app.py
```

### Step 5: Open the Application

```text
http://127.0.0.1:5000/
```

## 8. Dashboard Features

The Pixel Watch dashboard provides:

- Human Detection Counter
- Object Detection Counter
- Possible Pickup Counter
- Live Video Feed
- Monitoring Controls
- Camera and CCTV Source Selection
- Alert History
- Detection Status

## 9. Future Enhancements

- Multiple CCTV Camera Management
- Advanced Object Tracking
- Improved Pickup Detection Accuracy
- Real-Time Alert Notifications
- Event Snapshot Storage
- Analytics Dashboard
- Daily and Monthly Reports
- SQLite Database Integration
- User Authentication and Access Control
- Improved Monitoring Performance

## 10. Security and Privacy

- Connect only authorized cameras.
- Keep CCTV credentials private.
- Avoid storing passwords in source code.
- Restrict access to live camera feeds.
- Protect stored detection data.
- Follow applicable privacy and monitoring regulations.

## 11. Disclaimer

Pixel Watch is a computer-vision-based monitoring project. Detection results may contain errors and should be reviewed by a human operator. A possible pickup alert is not proof of wrongdoing.

## 12. Project Information

**Project Name:** Pixel Watch

**Project Type:** Smart CCTV Monitoring System

**Backend:** Python and Flask

**Frontend:** HTML, CSS and JavaScript

**Detection Technology:** YOLOv8 and OpenCV

**Primary Objective:** Intelligent video monitoring through human detection, object detection and possible pickup-event identification.
