
import cv2
from ultralytics import YOLO

# Load YOLO model
model = YOLO("yolov8n.pt")


def detect_humans(frame):

    # Perform human detection
    results = model(
        frame,
        classes=[0],
        conf=0.40,
        verbose=False
    )

    # Get the first result
    result = results[0]

    human_count = 0

    # Check all detected bounding boxes
    for box in result.boxes:

        # Get class ID
        class_id = int(box.cls[0])

        # Check whether detected object is a person
        if class_id == 0:

            human_count += 1

            # Get bounding box coordinates
            x1, y1, x2, y2 = map(
                int, box.xyxy[0].tolist()
            )

            # Get confidence
            confidence = float(box.conf[0])

            # Draw green bounding box
            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                (0, 255, 0),
                2
            )

            # Display person label
            label = f"Person {confidence:.2f}"

            cv2.putText(
                frame,
                label,
                (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

    return frame, human_count


# Test with video
if __name__ == "__main__":

    video_path = r"D:\istockphoto-1995820194-640_adpp_is.mp4"

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        print("Error: Cannot open video")
        exit()

    while True:

        ret, frame = cap.read()

        if not ret:
            break

        # Call human detection function
        output_frame, count = detect_humans(frame)

        # Display human count
        cv2.putText(
            output_frame,
            f"Human Count: {count}",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 255),
            2
        )

        # Display output video
        cv2.imshow(
            "YOLO Human Detection",
            output_frame
        )

        # Press Q to close
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
