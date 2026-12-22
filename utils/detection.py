from pathlib import Path
from ultralytics import YOLO

MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "yolo11n.pt"
CLASSES = {2: "Car", 3: "Motorcycle", 5: "Bus", 7: "Truck"}  # COCO ids
COLORS = {"Car": (238, 211, 34), "Motorcycle": (250, 139, 167),
          "Bus": (246, 130, 59), "Truck": (36, 191, 251)}  # BGR

def load_model():
    """A fresh model per video, so tracking IDs start again. Downloads once."""
    MODEL_PATH.parent.mkdir(exist_ok=True)
    return YOLO(str(MODEL_PATH))

def track(model, frame, confidence):
    r = model.track(frame, persist=True, conf=confidence, classes=list(CLASSES),
                    tracker="bytetrack.yaml", verbose=False)[0]
    found = []
    for b in r.boxes:
        found.append({"box": [int(v) for v in b.xyxy[0]], "label": CLASSES[int(b.cls[0])],
                      "conf": float(b.conf[0]), "id": int(b.id[0]) if b.id is not None else None})
    return found
