
import cv2
from ultralytics import YOLO

# Load YOLO pose estimation model
pose_model = YOLO("yolov8n-pose.pt")


def estimate_pose(frame):

    # Perform pose estimation
    results = pose_model(
        frame,
        conf=0.40,
        verbose=False
    )

    result = results[0]

    # Draw human skeleton
    output_frame = result.plot(
        boxes=False,
        kpt_line=True,
        labels=False
    )

    # Store wrist positions
    all_wrists = []

    # Check detected persons
    if result.keypoints is not None:

        for person_index in range(len(result.keypoints.xy)):

            # Get keypoint coordinates
            keypoints = result.keypoints.xy[person_index]

            # Get keypoint confidence
            keypoint_conf = result.keypoints.conf

            # Left wrist = 9
            # Right wrist = 10
            for wrist_index in [9, 10]:

                wrist_x = int(keypoints[wrist_index][0])
                wrist_y = int(keypoints[wrist_index][1])

                confidence = 1.0

                if keypoint_conf is not None:
                    confidence = float(
                        keypoint_conf[person_index][wrist_index]
                    )

                # Check whether wrist is visible enough
                if confidence > 0.40 and wrist_x > 0 and wrist_y > 0:

                    all_wrists.append(
                        (person_index, wrist_x, wrist_y)
                    )

                    # Draw wrist point
                    cv2.circle(
                        output_frame,
                        (wrist_x, wrist_y),
                        7,
                        (0, 0, 255),
                        -1
                    )

                    # Display wrist label
                    cv2.putText(
                        output_frame,
                        f"Wrist {wrist_index}",
                        (wrist_x + 5, wrist_y - 5),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5,
                        (0, 0, 255),
                        2
                    )

    return output_frame, all_wrists


# Test pose estimation using video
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

        # Call pose estimation function
        output_frame, wrists = estimate_pose(frame)

        # Display wrist coordinates
        for person_index, wrist_x, wrist_y in wrists:

            print(
                f"Person {person_index}: "
                f"Wrist X={wrist_x}, Wrist Y={wrist_y}"
            )

        # Display output video
        cv2.imshow(
            "Human Pose Estimation",
            output_frame
        )

        # Press Q to close
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
