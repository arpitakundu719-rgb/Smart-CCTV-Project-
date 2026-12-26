import math
from pathlib import Path

import cv2
from ultralytics import YOLO


PROJECT_DIR = Path(__file__).resolve().parent.parent
VIDEO_PATH = r"D:\istockphoto-1995820194-640_adpp_is.mp4"
ALLOWED_OBJECTS ={
    "handbag",
    "suitcase",
    "bottle",
    "cup",
    "plate",
    "laptop",
    "cell phone",
    "book",
    "remote",
    "mouse",
    "keyboard",
    "wallets",
    "watches",
}

HAND_DISTANCE = 80
WRIST_CONFIDENCE_THRESHOLD = 0.25
MIN_OBJECT_TRAVEL = 25
REQUIRED_HAND_FRAMES = 3
REQUIRED_MOVEMENT_FRAMES = 3
ALERT_DURATION = 45

pose_model = None
object_model = None
object_history = {}
person_alerts = {}
debug_frame_count = 0


def _load_models():
    global pose_model, object_model

    if pose_model is None:
        pose_model = YOLO(str(PROJECT_DIR / "yolov8n-pose.pt"))
    if object_model is None:
        object_model = YOLO(str(PROJECT_DIR / "yolov8n.pt"))

    return pose_model, object_model


def calculate_distance(point1, point2):
    x1, y1 = point1
    x2, y2 = point2
    return math.hypot(x2 - x1, y2 - y1)


def hand_to_object_distance(hand, box):
    hx, hy = hand
    x1, y1, x2, y2 = box
    closest_x = max(x1, min(hx, x2))
    closest_y = max(y1, min(hy, y2))
    return calculate_distance((hx, hy), (closest_x, closest_y))


def detect_possible_pickup(frame):
    if frame is None:
        return None, [], 0, 0, 0

    frame = cv2.resize(frame, (720, 480))
    pose_detector, object_detector = _load_models()

    pose_result = pose_detector.track(
        frame,
        persist=True,
        tracker="botsort.yaml",
        conf=0.4,
        verbose=False,
    )[0]
    output = pose_result.plot(boxes=False, kpt_line=True, labels=False)

    persons = []
    if pose_result.boxes is not None:
        for index, box in enumerate(pose_result.boxes):
            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
            person_id = int(box.id[0]) if box.id is not None else None
            wrists = []

            if pose_result.keypoints is not None:
                keypoints = pose_result.keypoints.xy[index]
                keypoint_conf = (
                    pose_result.keypoints.conf[index]
                    if pose_result.keypoints.conf is not None
                    else None
                )

                for wrist_index in (9, 10):
                    wrist_x = float(keypoints[wrist_index][0])
                    wrist_y = float(keypoints[wrist_index][1])
                    confidence_ok = (
                        keypoint_conf is None
                        or float(keypoint_conf[wrist_index])
                        > WRIST_CONFIDENCE_THRESHOLD
                    )
                    if confidence_ok and wrist_x > 0 and wrist_y > 0:
                        wrists.append((int(wrist_x), int(wrist_y)))

            persons.append(
                {
                    "id": person_id,
                    "box": (x1, y1, x2, y2),
                    "wrists": wrists,
                }
            )

    allowed_class_ids = [
        class_id
        for class_id, name in object_detector.names.items()
        if name in ALLOWED_OBJECTS
    ]
    object_result = object_detector.track(
        frame,
        persist=True,
        tracker="bytetrack.yaml",
        classes=allowed_class_ids,
        conf=0.35,
        verbose=False,
    )[0]

    detected_objects = []
    global debug_frame_count
    if object_result.boxes is not None:
        for box in object_result.boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
            class_id = int(box.cls[0])
            object_id = int(box.id[0]) if box.id is not None else None
            detected_objects.append(
                {
                    "id": object_id,
                    "name": object_detector.names[class_id],
                    "box": (x1, y1, x2, y2),
                    "center": ((x1 + x2) // 2, (y1 + y2) // 2),
                }
            )

    debug_frame_count += 1
    if debug_frame_count % 30 == 0:
        print("\n========== PICKUP DEBUG ==========")
        print("Persons detected:", len(persons))
        print("Objects detected:", len(detected_objects))
        for person in persons:
            print(
                "Person ID:", person["id"],
                "| Wrist points:", len(person["wrists"])
            )
        for obj in detected_objects:
            print(
                "Object:", obj["name"],
                "| Object ID:", obj["id"],
                "| Center:", obj["center"]
            )
        print("==================================\n")

    events = []
    for obj in detected_objects:
        object_id = obj["id"]
        if object_id is None:
            continue

        current_center = obj["center"]
        history = object_history.setdefault(
            object_id,
            {
                "candidate_person_id": None,
                "candidate_count": 0,
                "owner_person_id": None,
                "anchor_center": None,
                "movement_count": 0,
                "armed": False,
            },
        )

        closest_person = None
        minimum_distance = float("inf")
        for person in persons:
            if person["id"] is None:
                continue
            for wrist in person["wrists"]:
                distance = hand_to_object_distance(wrist, obj["box"])
                if distance < minimum_distance:
                    minimum_distance = distance
                    closest_person = person

        if debug_frame_count % 30 == 0:
            print(
                "Object ID:", object_id,
                "| Nearest person:",
                closest_person["id"] if closest_person else None,
                "| Hand distance:", round(minimum_distance, 2)
            )

        if not history["armed"]:
            if closest_person is not None and minimum_distance <= HAND_DISTANCE:
                current_person_id = closest_person["id"]
                if history["candidate_person_id"] == current_person_id:
                    history["candidate_count"] += 1
                else:
                    history["candidate_person_id"] = current_person_id
                    history["candidate_count"] = 1

                if history["candidate_count"] >= REQUIRED_HAND_FRAMES:
                    history["owner_person_id"] = current_person_id
                    history["anchor_center"] = current_center
                    history["armed"] = True
                    history["movement_count"] = 0
            else:
                history["candidate_person_id"] = None
                history["candidate_count"] = 0

        if debug_frame_count % 30 == 0:
            print(
                "Object ID:", object_id,
                "| Candidate person:", history["candidate_person_id"],
                "| Candidate frames:", history["candidate_count"],
                "| Armed:", history["armed"]
            )

        if history["armed"]:
            owner_id = history["owner_person_id"]
            # Calculate object movement from its original position
            movement = calculate_distance(
                history["anchor_center"], current_center
            )
            if debug_frame_count % 30 == 0:
                print(
                    "Object ID:", object_id,
                    "| Movement:", round(movement, 2),
                    "| Required movement:", MIN_OBJECT_TRAVEL,
                    "| Movement frames:", history["movement_count"]
                )
            # Check whether the object has moved sufficiently
            if movement >= MIN_OBJECT_TRAVEL:
                history["movement_count"] += 1
            else:
                history["movement_count"] = 0

            # Generate a possible-pickup event
            if history["movement_count"] >= REQUIRED_MOVEMENT_FRAMES:
                if owner_id is not None:
                    person_alerts[owner_id] = ALERT_DURATION
                    events.append(
                        {
                            "type": "possible_pickup",
                            "person_id": owner_id,
                            "object_id": object_id,
                            "object_name": obj["name"],
                        }
                    )

                history["armed"] = False
                history["owner_person_id"] = None
                history["candidate_person_id"] = None
                history["candidate_count"] = 0
                history["movement_count"] = 0
                history["anchor_center"] = None

    for obj in detected_objects:
        x1, y1, x2, y2 = obj["box"]
        cv2.rectangle(output, (x1, y1), (x2, y2), (255, 0, 0), 2)
        label = obj["name"]
        if obj["id"] is not None:
            label += " ID:" + str(obj["id"])
        cv2.putText(
            output,
            label,
            (x1, max(20, y1 - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 0, 0),
            2,
        )

    for person in persons:
        person_id = person["id"]
        alert_active = (
            person_id is not None and person_alerts.get(person_id, 0) > 0
        )
        color = (0, 0, 255) if alert_active else (0, 255, 0)
        status = "SUSPICIOUS ACTIVITY" if alert_active else "NORMAL ACTIVITY"
        x1, y1, x2, y2 = person["box"]
        cv2.rectangle(output, (x1, y1), (x2, y2), color, 3)
        label = (
            "Person ID: " + str(person_id)
            if person_id is not None
            else "Person ID: Unknown"
        )
        cv2.putText(
            output,
            label,
            (x1, max(20, y1 - 30)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2,
        )
        cv2.putText(
            output,
            status,
            (x1, max(40, y1 - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2,
        )
        for wrist in person["wrists"]:
            cv2.circle(output, wrist, 6, (0, 255, 255), -1)

    for person_id in list(person_alerts):
        person_alerts[person_id] -= 1
        if person_alerts[person_id] <= 0:
            del person_alerts[person_id]

    human_count = len(persons)
    object_count = len(detected_objects)
    pickup_count = len(events)

    return output, events, human_count, object_count, pickup_count


def main():
    cap = cv2.VideoCapture(VIDEO_PATH)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {VIDEO_PATH}")

    try:
        while True:
            success, frame = cap.read()
            if not success or frame is None:
                break

            output, _, _, _, _ = detect_possible_pickup(frame)
            cv2.imshow("Human Pose + Object Detection", output)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
