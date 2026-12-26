
import json
from pathlib import Path
from datetime import datetime

PROJECT_DIR = Path(__file__).resolve().parent.parent
JSON_FILE = PROJECT_DIR / "detection_data.json"


def load_detection_data():

    if not JSON_FILE.exists():
        data = {
            "human_count": 0,
            "object_count": 0,
            "pickup_count": 0,
            "latest_alert": "No possible pickup detected",
            "alert_history": []
        }

        save_json(data)
        return data

    with open(JSON_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json(data):

    temp_file = JSON_FILE.with_name("detection_data.tmp")

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

    temp_file.replace(JSON_FILE)


def save_detection_data(
    human_count,
    object_count,
    pickup_count,
    events
):

    data = load_detection_data()

    data["human_count"] = human_count
    data["object_count"] = object_count

    if events:
        for event in events:
            data["alert_history"].insert(0, {
                "time": datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "object": event["object_name"],
                "person_id": event["person_id"],
                "status": "Possible pickup - review required"
            })

        data["alert_history"] = data["alert_history"][:100]

        data["latest_alert"] = (
            "Possible pickup detected: "
            + events[-1]["object_name"]
        )

    data["pickup_count"] = len(data["alert_history"])

    save_json(data)
