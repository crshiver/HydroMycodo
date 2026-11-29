import threading
import time
from pathlib import Path

from . import state
from .config import BASE_DIR, CAMERA_INTERVAL, CAMERA_MODEL

try:
    import cv2
except ImportError:
    cv2 = None
try:
    from picamera2 import Picamera2
except ImportError:
    Picamera2 = None
try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None

STATIC_DIR = BASE_DIR / "app" / "static"
LATEST_IMAGE = STATIC_DIR / "latest.jpg"
model = None


def _load_model():
    global model
    if model is None and YOLO is not None:
        model = YOLO(CAMERA_MODEL)
    return model


def analyze(image):
    detector = _load_model()
    if detector is None:
        return "unavailable"
    health = "Healthy"
    for result in detector(image, imgsz=640, conf=0.4):
        for label in getattr(getattr(result, "boxes", None), "cls", []):
            name = detector.names[int(label)]
            if "deficiency" in name or "disease" in name:
                health = name.replace("_", " ").title()
    return health


def camera_loop():
    picam = Picamera2()
    picam.start()
    while True:
        try:
            image = picam.capture_array()
            state.update("ai/plant_health", analyze(image))
            STATIC_DIR.mkdir(parents=True, exist_ok=True)
            if cv2 is not None:
                cv2.imwrite(str(LATEST_IMAGE), image)
        except Exception:
            state.update("ai/plant_health", "error")
        time.sleep(max(1, CAMERA_INTERVAL))


def start_camera():
    if Picamera2 is None or YOLO is None:
        return
    threading.Thread(target=camera_loop, name="camera", daemon=True).start()
