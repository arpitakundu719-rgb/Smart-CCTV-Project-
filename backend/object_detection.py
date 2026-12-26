
import cv2
from ultralytics import YOLO

# Load YOLO model
model = YOLO("yolov8n.pt")


# Objects that we want to detect
allowed_objects = [
    "handbag",
    "suitcase",
    "bottle",
    "cup",
    "laptop",
    "cell phone",
    "book",
    "remote",
    "mouse",
    "keyboard",
    "backpack",
    "wallet",
    "watch"
]


def detect_objects(frame):

    # Detect only selected objects
    results = model(
        frame,
        conf=0.35,
        verbose=False
    )

    result = results[0]

    object_count = 0

    # Check detected objects
    for box in result.boxes:

        # Get class ID
        class_id = int(box.cls[0])

        # Get object name
        object_name = model.names[class_id]

        # Check whether object is in our list
        if object_name in allowed_objects:

            object_count += 1

            # Get bounding box coordinates
            x1, y1, x2, y2 = map(
                int,
                box.xyxy[0].tolist()
            )

            # Get confidence
            confidence = float(box.conf[0])

            # Draw blue bounding box
            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                (255, 0, 0),
                2
            )

            # Display object name
            label = f"{object_name} {confidence:.2f}"

            cv2.putText(
                frame,
                label,
                (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 0, 0),
                2
            )

    return frame, object_count


# Test object detection using video
if __name__ == "__main__":

    video_path = "D:\istockphoto-1995820194-640_adpp_is.mp4"
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        print("Error: Cannot open video")
        exit()

    while True:

        ret, frame = cap.read()

        if not ret:
            break

        # Call object detection function
        output_frame, count = detect_objects(frame)

        # Display object count
        cv2.putText(
            output_frame,
            f"Object Count: {count}",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 255),
            2
        )

        # Display video
        cv2.imshow(
            "YOLO Object Detection",
            output_frame
        )

        # Press Q to close
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
